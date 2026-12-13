"""Once-only resource creation, exact before/after inventory, and fail-closed gate."""
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import uuid
from datetime import datetime, timezone

out = Path(__file__).resolve().parent
old = Path(os.environ["LOCALAPPDATA"])/"CJ-G02/d0627a1c9ee344b0a3749ba0cd1447a9/evidence"
sys.dont_write_bytecode = True
sys.path.insert(0,str(old))
import prepare as prior

bridge = "24e8a9b5eab4658d9450d86e72d7f76330a36914489c8285a028b23e7ef36973"
oldcid = "4606867dea9831ebf45ef040e5cf0d1ad9dd21da5448ad0c11baed7095fe4e8a"
oldnet = "33bc6adff3220ad08243192e48f242b79a1840340e91c0e2c40435c406a702ac"
def save(name, obj):
    with (out/name).open("x",encoding="utf8") as f: json.dump(obj,f,indent=2)
def read(name): return json.loads((out/name).read_text())
def cmd(*args, data=None, env=None, binary=False):
    p = subprocess.run(["docker","--context","desktop-linux",*args],input=data,capture_output=True,env=env,timeout=90)
    if p.returncode: raise RuntimeError(f"docker {args[0]} exit {p.returncode}: "+p.stderr.decode(errors="replace")[:400])
    return p.stdout if binary else p.stdout.decode().strip()
def inspect(cid): return json.loads(cmd("inspect",cid))[0]
def snap(nid=None,cids=()):
    now=prior.inventory()
    for cid in cids: assert now["containers"].pop(cid,None) is not None
    if nid: assert now["networks"].pop(nid,None) is not None
    assert now==read("before.json"),"protected resource drift"
def make():
    b=prior.inventory()
    histfile=old/"after-start.json"
    assert hashlib.sha256(histfile.read_bytes()).hexdigest()=="0fdc6036d580bda4d4760ed90eb689c9d2d7672aa833648a806e11535cbafb5e"
    hist=json.loads(histfile.read_text())
    assert b["images"]==hist["images"] and b["volumes"]==hist["volumes"]
    assert set(b["containers"])==set(hist["containers"])
    assert all(s==hist["containers"][k] for k,s in b["containers"].items() if k!=oldcid)
    assert b["containers"][oldcid]==["exited","2026-12-13T12:13:58.96520978Z","2026-12-13T13:24:42.757665122Z","no","0"]
    oldbridge=prior.bridge
    assert set(b["networks"])==(set(hist["networks"])-{oldbridge})|{bridge}
    for k,n in b["networks"].items():
        if k not in (bridge,oldnet): assert n==hist["networks"][k],n["Name"]
    assert not b["networks"][bridge]["Containers"] and not b["networks"][oldnet]["Containers"]
    assert prior.image in b["images"]
    save("before.json",b)
    nonce=uuid.uuid4().hex
    name="btwn-b4-"+nonce[:14]; net="btwn-g02-"+nonce[:14]+"-net"
    label="btwn.b4.nonce="+nonce
    save("intent.json",dict(nonce=nonce,name=name,net=net,helper=name+"-netsetup",utc=datetime.now(timezone.utc).isoformat()))
    nid=cmd("network","create","--driver","bridge","--ipv6=false","--opt","com.docker.network.bridge.enable_icc=false","--label",label,net)
    save("network.json",nid); snap(nid)
    n=json.loads(cmd("network","inspect",nid))[0]
    assert n["Driver"]=="bridge" and not n["Internal"] and n["Labels"]["btwn.b4.nonce"]==nonce and not n["Containers"] and not n["EnableIPv6"]
    gate='set -eu; umask 077; rm -f /dev/shm/g02-start; mkfifo /dev/shm/g02-start; IFS= read -r permit </dev/shm/g02-start; rm -f /dev/shm/g02-start; test "$permit" = "$1"; shift; exec /usr/local/bin/docker-entrypoint.sh "$@"'
    env=dict(os.environ,MYSQL_ROOT_PASSWORD=secrets.token_hex(24),MYSQL_PASSWORD=secrets.token_hex(24))
    cid=cmd("create","--pull=never","--name",name,"--label",label,"--network",net,"--publish","127.0.0.1::3306/tcp","--cap-drop","NET_ADMIN","--cap-drop","NET_RAW","--security-opt","no-new-privileges=true","--tmpfs","/var/lib/mysql:rw,size=1024m","--memory","1536m","--cpus","2","--pids-limit","256","--restart=no","--entrypoint","/bin/bash","-e","MYSQL_ROOT_PASSWORD","-e","MYSQL_PASSWORD","-e","MYSQL_DATABASE=btwn_b4_synthetic","-e","MYSQL_USER=btwn_b4_test",prior.image,"-c",gate,"g02",nonce,"mysqld","--character-set-server=utf8mb4","--collation-server=utf8mb4_0900_bin","--skip-log-bin","--mysqlx=0",env=env)
    save("main.json",cid); snap(nid,[cid]); d=inspect(cid); h=d["HostConfig"]
    assert d["Image"]==prior.image and not h["Privileged"] and not h["Binds"] and not h["CapAdd"] and h["RestartPolicy"]["Name"]=="no" and set(h["CapDrop"])=={"NET_ADMIN","NET_RAW"}
    assert h["NetworkMode"] in (nid,net) and h["PortBindings"]=={"3306/tcp":[{"HostIp":"127.0.0.1","HostPort":""}]} and h["Tmpfs"]=={"/var/lib/mysql":"rw,size=1024m"}
    cmd("start",cid); snap(nid,[cid]); d=inspect(cid)
    ports={k:v for k,v in d["NetworkSettings"]["Ports"].items() if v}
    assert set(ports)=={"3306/tcp"} and len(ports["3306/tcp"])==1 and ports["3306/tcp"][0]["HostIp"]=="127.0.0.1"
    save("binding.json",ports)
    assert cmd("exec",cid,"bash","-c","test -p /dev/shm/g02-start && test -x /usr/local/bin/docker-entrypoint.sh && cat /proc/1/comm")=="bash"
    helper='set -eu; umask 077; mkfifo /dev/shm/g02-finish; read -r done </dev/shm/g02-finish; test "$done" = finish'
    hid=cmd("create","--pull=never","--name",name+"-netsetup","--label","btwn.g02.setup="+nonce,"--network","container:"+cid,"--cap-drop","ALL","--cap-add","NET_ADMIN","--security-opt","no-new-privileges=true","--tmpfs","/var/lib/mysql:rw,size=1m","--memory","96m","--pids-limit","24","--restart=no","--entrypoint","/bin/bash",prior.image,"-c",helper)
    save("helper.json",hid); snap(nid,[cid,hid]); d=inspect(hid); h=d["HostConfig"]
    assert d["Image"]==prior.image and h["NetworkMode"]=="container:"+cid and not h["Privileged"] and not h["Binds"] and h["CapDrop"]==["ALL"] and h["CapAdd"]==["NET_ADMIN"] and not h["PortBindings"] and not h.get("Mounts") and h["Tmpfs"]=={"/var/lib/mysql":"rw,size=1m"}
    cmd("cp","-",hid+":/",data=(out/"offline.tar").read_bytes())
    cmd("start",hid); snap(nid,[cid,hid])
    print("Gated candidate and setup helper created",cid,hid,ports)
if __name__=="__main__": make()
