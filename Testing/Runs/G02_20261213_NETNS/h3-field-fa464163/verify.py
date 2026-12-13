import hashlib
import json
import runpy
import subprocess
from datetime import datetime, timezone
from pathlib import Path

out = Path(__file__).resolve().parent
root = out.parent
fixture = root/"egress-review/h3/fixture"
elf = fixture/"revision2/h3-fixture.elf"
revision = "fa46416334baab1f55e987adb91bc33baef89d23"

def check(ok, reason):
    if not ok:
        raise RuntimeError(reason)

def save(name,data):
    with (out/name).open("xb") as f:
        f.write(data)

def source():
    for name in ("SHA256SUMS","host.py","fixture.c","revision2/build.txt","../h3_preflight.py"):
        target=(fixture/name).resolve()
        path="Development/Review/G02_R7_20261213/egress-review/"+target.relative_to(root/"egress-review").as_posix()
        check(target.read_bytes()==subprocess.check_output(["git","show",revision+":"+path]),"source drift "+name)
    host=runpy.run_path(str(fixture/"host.py"))
    check(hashlib.sha256(elf.read_bytes()).hexdigest()==host["ELF_SHA"],"ELF drift")
    return host

if __name__=="__main__":
    report=dict(candidate=revision,utc=datetime.now(timezone.utc).isoformat(),status="STOPPED")
    with (out/"guard.json").open("x") as record:
        try:
            host=source()
            report["elf"]=host["ELF_SHA"]
            guard=host["read_guard"]()
            path,before,installed=guard["receipt"](root)
            report["receipt"]=hashlib.sha256(installed).hexdigest()
            mod=runpy.run_path(str(path))
            check(mod["api"]("commits/main")["sha"]==guard["MERGE"],"main drift")
            mod["verify"](before,installed)
            live=mod["live_guard"]()
            report["identity"]=live["status"] if "status" in live else live["checks"][-1]
            first=mod["nft"](guard["LIST"])
            save("rules-before.json",first)
            mod["verify"](before,first)
            report["counters"]=guard["compare"](installed,first)
            for role,cid in [("main",guard["MAIN"]),("helper",mod["HELPER"])]:
                code='set -eu; for f in /proc/[0-9]*/comm; do if read -r n < "$f"; then echo "$f $n"; fi; done'
                result=subprocess.run(["docker","--context","desktop-linux","exec","--user","65534:65534",cid,"bash","-c",code],capture_output=True,timeout=10)
                save(role+"-proc.txt",result.stdout)
                check(result.returncode==0 and not result.stderr,"process inventory failed")
                rows=result.stdout.decode().splitlines()
                check(len(rows)==2 and "/proc/1/comm bash" in rows and all(line.endswith(" bash") for line in rows),role+" other processes")
                report[role+"_idle"]=True
            last=mod["nft"](guard["LIST"])
            save("rules-idle.json",last)
            check(guard["compare"](first,last)==report["counters"],"background traffic")
            report["status"]="GUARDED"
        except Exception as exc:
            report["reason"]=str(exc) if type(exc) is RuntimeError else type(exc).__name__
            raise SystemExit(1)
        finally:
            json.dump(report,record,indent=2)
            print(report)
