"""One read-only comparison with the exact R7 field evidence. No rule changes."""
import hashlib
import json
import runpy
from datetime import datetime, timezone
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parent
run = root / "resume-1eb8cf2dcc0f42a299fb3c9a7b165e54"
report = {"utc": datetime.now(timezone.utc).isoformat(), "checks": [], "rules": "NOT_EXECUTED"}


def check(condition, label):
    if not condition:
        raise RuntimeError(label)
    report["checks"].append(label)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    field = root / "r7-execution-6320851402/field-execution.json"
    check(digest(field) == "74580c5b1f4635039d4494960c32839586eaf00784e8b442f4cba5dd4e4790eb", "R7 field summary")
    hashes = json.loads(field.read_bytes())["hashes_sha256"]
    for name, value in hashes.items():
        folder = root if name == "resume-execution-after-start.json" else run
        if name in ("execution.json", "stdout.txt", "stderr.txt"):
            folder = field.parent
        check(digest(folder/name) == value, name)
    r7 = runpy.run_path(str(run/"stage_resume.py"))
    read = r7["read"]
    docker = r7["docker"]
    for name, value in r7["HASHES"].items():
        check(digest(root/name) == value, name)
    r7["verify_payload"](root)
    report["checks"].append("offline archive 13 members")
    expected = read(run/"final.json")
    result = read(run/"result.json")
    check(docker("context","inspect","desktop-linux","--format","{{.Endpoints.docker.Host}}") == "npipe:////./pipe/dockerDesktopLinuxEngine", "engine context")
    check(docker("version","--format","{{.Server.Version}}") == "29.10.1", "engine version")
    now = r7["inventory"]()
    report["changed"] = [k for k in expected if now[k] != expected[k]]
    report["bridge"] = [{k:n[k] for k in ("Id","Created")} for n in now["networks"].values() if n["Name"]=="bridge"]
    report["states"] = {role:now["containers"].get(result[role]) for role in ("main","helper")}
    check(now == expected, "exact R7 final inventory")
    for role, fifo, mask in (("main","g02-start",r7["MAIN_MASK"]),("helper","g02-finish",4096)):
        cid = result[role]
        obj = json.loads(docker("inspect",cid))[0]
        h = obj["HostConfig"]
        check(obj["Id"] == cid and obj["Image"] == r7["IMAGE"] and obj["State"]["Running"] and obj["RestartCount"] == 0, role+" identity")
        check(not h["Privileged"] and not h["Binds"] and not h.get("Devices") and not h.get("Mounts") and h["CapDrop"] == ["ALL"] and "no-new-privileges" in str(h["SecurityOpt"]),role+" restrictions")
        if role == "main":
            r7["verify_existing_command"](obj)
            r7["configured_caps"](h["CapAdd"],r7["MAIN_CAPS"])
            check({k:v for k,v in obj["NetworkSettings"]["Ports"].items() if v}==r7["MAIN_PORT"],"loopback")
        else:
            r7["helper_limits"](h)
            r7["configured_caps"](h["CapAdd"],{"NET_ADMIN"})
            check(h["NetworkMode"]=="container:"+result["main"],"shared network")
        check(docker("exec",cid,"readlink","/proc/1/ns/net")==result["namespace"],role+" namespace")
        check(docker("exec",cid,"bash","-c","test -p /dev/shm/"+fifo+" && cat /proc/1/comm")=="bash",role+" FIFO and PID1")
        lines=docker("exec",cid,"grep","-E","^(CapEff|CapBnd):","/proc/1/status")
        caps={k:int(v,16) for k,v in (row.split() for row in lines.splitlines())}
        r7["check_caps"](caps,mask)
        report[role+"_caps"]=caps
    tools=read(root/"tools.json")["files"]
    paths={"/g02tool/"+name:meta["sha256"] for name,meta in tools.items()}
    lines=docker("exec",result["helper"],"sha256sum",*paths)
    check({p:h for h,p in (row.split() for row in lines.splitlines())}==paths,"13 live tool hashes")
    check(r7["inventory"]()==expected,"final snapshot")


if __name__=="__main__":
    with (here/"live.json").open("x") as f:
        try:
            main()
            report["status"]="PASS_SCOPED"
        except Exception as exc:
            report["status"]="FAIL_STOPPED"
            report["reason"]=str(exc) if isinstance(exc,RuntimeError) else type(exc).__name__
            raise SystemExit(1)
        finally:
            report["source_sha256"]=digest(Path(__file__))
            json.dump(report,f,indent=2)
            print(json.dumps(report))
