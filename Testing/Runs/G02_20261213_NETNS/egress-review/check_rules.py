"""Check the proposed transaction without committing it. No probe traffic."""
import json
import runpy
import subprocess
from check_live import main, here, run, digest, report

with (here/"dry-run.json").open("x") as output:
    try:
        main()
        result = json.loads((run/"result.json").read_bytes())
        rules = here/"g02-egress.nft"
        report["candidate_sha256"] = digest(rules)
        report["source_sha256"] = digest(here/"check_rules.py")
        command = ["docker","--context","desktop-linux","exec","-i",result["helper"],
                   "/g02tool/ld-linux-x86-64.so.2","--inhibit-cache","--library-path","/g02tool","/g02tool/nft"]
        def tables():
            data = subprocess.check_output(command+["-j","list","tables"],timeout=15)
            return [item["table"] for item in json.loads(data)["nftables"] if "table" in item]
        before = tables()
        if any(t["name"]=="btwn_g02" for t in before):
            raise RuntimeError("candidate table exists")
        p = subprocess.run(command+["--check","--file","-"],input=rules.read_bytes(),capture_output=True,timeout=15)
        report["check_exit"]=p.returncode
        if p.returncode or p.stderr:
            with (here/"check.stderr").open("xb") as err:
                err.write(p.stderr)
            raise RuntimeError("nft check diagnostic")
        if tables()!=before:
            raise RuntimeError("table listing changed")
        report["status"]="CHECK_ONLY_PASS"
    except Exception as exc:
        report["status"]="FAIL_STOPPED"
        report["reason"]=str(exc) if isinstance(exc,RuntimeError) else type(exc).__name__
        raise SystemExit(1)
    finally:
        json.dump(report,output,indent=2)
        print(json.dumps(report))
