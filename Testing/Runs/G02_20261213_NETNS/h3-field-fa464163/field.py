import hashlib
import io
import json
from pathlib import Path
import runpy
import subprocess
import tarfile
from datetime import datetime,timezone

out=Path(__file__).resolve().parent
local=runpy.run_path(str(out/"verify.py"))
check=local["check"]
save=local["save"]
host=local["source"]()
guard=host["read_guard"]()
root=local["root"]
check(json.loads((out/"guard.json").read_bytes())["status"]=="GUARDED","guard missing")
path,prior,installed=guard["receipt"](root)
mod=runpy.run_path(str(path))
docker=["docker","--context","desktop-linux"]
main=guard["MAIN"]
helper=mod["HELPER"]

def call(args,name,data=None):
    p=subprocess.run(docker+args,input=data,capture_output=True,timeout=15)
    save(name+".stdout",p.stdout)
    save(name+".stderr",p.stderr)
    check(p.returncode==0 and not p.stderr,name+" exit "+str(p.returncode))
    return p.stdout.decode().strip()

def stage():
    baseline,live=host["observe"]()
    check(baseline==installed and guard["compare"](installed,live)==guard["compare"](installed,installed),"pre-stage drift")
    args=["exec","--user","65534:65534",main,"bash","-c"]
    state=call(args+['set -eu; test ! -L /tmp/h3-fixture; if test -e /tmp/h3-fixture; then echo present; else echo absent; fi'],"target")
    check(state in ("present","absent"),"staging path")
    if state=="absent":
        blob=local["elf"].read_bytes()
        check(hashlib.sha256(blob).hexdigest()==host["ELF_SHA"],"source ELF drift")
        buf=io.BytesIO()
        with tarfile.open(fileobj=buf,mode="w") as tar:
            member=tarfile.TarInfo("h3-fixture")
            member.size=len(blob)
            member.mode=0o555
            tar.addfile(member,io.BytesIO(blob))
        save("stage-intent.txt",host["ELF_SHA"].encode())
        call(["cp","-",main+":/tmp/"],"stage",buf.getvalue())
    digest=call(args+['set -eu; test ! -L /tmp/h3-fixture; test -f /tmp/h3-fixture; test -x /tmp/h3-fixture; test ! -w /tmp/h3-fixture; sha256sum /tmp/h3-fixture'],"target-hash")
    check(digest==host["ELF_SHA"]+"  /tmp/h3-fixture","staged ELF hash")
    return state

def idle(tag):
    for role,cid in (("main",main),("helper",helper)):
        code='set -eu; for f in /proc/[0-9]*/comm; do if read -r n < "$f"; then echo "$f $n"; fi; done'
        lines=call(["exec","--user","65534:65534",cid,"bash","-c",code],tag+"-"+role).splitlines()
        check(len(lines)==2 and "/proc/1/comm bash" in lines and all(row.endswith(" bash") for row in lines),role+" concurrent process")

sizes={"udp4":60,"udp6":80,"dns-udp4":86,"dns-udp6":106}
summary={"utc":datetime.now(timezone.utc).isoformat(),"status":"STOPPED","windows":[]}
with (out/"field.json").open("x") as f:
    try:
        summary["prior_target"]=stage()
        previous=(out/"rules-idle.json").read_bytes()
        for case in [*sizes,"tcp4","tcp6","dns-tcp4","dns-tcp6","new3306","echo"]:
            summary["current"]=case
            idle(case+"-before")
            run=host["run_case"](case)
            record=json.loads((run/"record.json").read_bytes())
            check(record["status"]=="SCOPED_WINDOW_ONLY" and record["case"]==case and record["token"]==run.name,"receipt")
            for name,digest in record["files"].items():
                check(hashlib.sha256((run/name).read_bytes()).hexdigest()==digest,"evidence drift")
            quiet=(run/"quiet.json").read_bytes()
            check(guard["compare"](previous,quiet)==guard["compare"](installed,previous),"between-window traffic")
            previous=(run/"tail.json").read_bytes()
            packets,size=record["delta"][host["FAMILIES"][case]]
            if case in sizes:
                check([packets,size]==[1,sizes[case]],"ambiguous datagram delta")
            elif case!="echo":
                check(packets==1 and size==(80 if case.endswith("6") else 60),"ambiguous TCP SYN delta")
            else:
                check(record["peer"] and packets>=2 and record["client_result"]=="ECHO_MATCH","echo evidence")
            idle(case+"-after")
            summary["windows"].append(dict(case=case,packets=packets,bytes=size,record_sha256=hashlib.sha256((run/"record.json").read_bytes()).hexdigest()))
            print(case,packets,size,flush=True)
        summary["status"]="WINDOWS_RECORDED_PENDING_ATTRIBUTION"
    except Exception as error:
        summary["reason"]=str(error) if type(error) in (ValueError,RuntimeError) else type(error).__name__
        raise SystemExit(1)
    finally:
        summary["end"]=datetime.now(timezone.utc).isoformat()
        json.dump(summary,f,indent=2)
        print(summary["status"],summary.get("current"),summary.get("reason"))
