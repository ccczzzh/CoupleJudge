"""R16 inert worker for independent process tests; NEVER invokes application tools."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import secrets
import sys
import time

from guard import Coordinator, Refused, owner_id

def atomic_json(path: Path, value):
    tmp=path.parent/(".reply-"+secrets.token_hex(8)+".tmp")
    try:
        with tmp.open("x",encoding="utf-8") as file:
            json.dump(value,file,sort_keys=True)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--root",required=True)
    p.add_argument("--role",required=True)
    p.add_argument("--instance",required=True)
    p.add_argument("--nonce",required=True)
    args=p.parse_args()
    if os.environ.get("BTWN_R16_TEMP_ONLY")!="1" or len(args.nonce)!=32:
        return 3
    try:
        c=Coordinator(Path(args.root))
        key=owner_id(args.role,args.instance)
        tag=args.role+"__"+args.instance
        c.register(args.role,args.instance)
        base=c.root
        atomic_json(base/"ready"/(tag+"."+args.nonce+".json"),
                    {"pid":os.getpid(),"nonce":args.nonce,"owner":key,"temp_only":True})
        seq=1
        deadline=time.monotonic()+90
        while time.monotonic()<deadline:
            cmdpath=base/"commands"/(tag+"."+str(seq)+".json")
            if not cmdpath.exists():
                time.sleep(.015)
                continue
            command=json.loads(cmdpath.read_text(encoding="utf-8"))
            if command.get("nonce")!=args.nonce:
                raise Refused("R16_COMMAND_NONCE_MISMATCH")
            action=command.get("action")
            try:
                if action=="begin":
                    value=c.admit(key,args.role)
                    # This is NOT an original backup, startup, CLI or migration.
                    (base/"effects"/(tag+"."+str(seq)+".synthetic")).write_text(
                        "INERT_TEST_ONLY\n",encoding="utf-8")
                elif action=="release":
                    value=c.release_handle(key,command.get("lease"))
                elif action=="finish":
                    value=c.finish(key,command.get("lease"))
                elif action=="ack":
                    value=c.ack(key)
                elif action=="stop":
                    value="STOP"
                else:
                    raise Refused("R16_UNKNOWN_SYNTHETIC_COMMAND")
                reply={"ok":True,"value":value}
            except Refused as exc:
                reply={"ok":False,"error":str(exc)}
            atomic_json(base/"replies"/(tag+"."+str(seq)+".json"),reply)
            seq+=1
            if action=="stop":
                return 0
        return 3
    except (OSError,Refused,ValueError,KeyError) as exc:
        print("R16_SYNTHETIC_CHILD_FAIL_CLOSED:"+type(exc).__name__,file=sys.stderr)
        return 3

if __name__=="__main__":
    raise SystemExit(main())
