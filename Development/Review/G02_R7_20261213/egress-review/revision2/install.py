"""Run only from the R7 evidence tree with python -I -B install.py COMMIT REVIEW OWNER."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import types

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
BASE = "9160cd70f9eb14637f9d6c0927348a67c8f2530b"
DOCS = {"TODOLIST.md", "docs/BASELINE_REGISTRY.json", "docs/LESSONS_LEARNED.md",
        "docs/BTWN_V1_0_Daily_Handover_2026-12-09_EOD.md"}
REPO = "repos/ccczzzh/CoupleJudge"
PATH = "Development/Review/G02_R7_20261213/egress-review/revision2"
RULE_HASH = "e9fbb13b948c7c79a18f1eb7d8b0404ed89c46015fe47455c9336edbce44cf33"
LIVE_HASH = "5fc7716e0c901a3faf268fc9be8c7d2d20decb47c987e3f918c76220c001d51b"
HELPER = "3e4419565b992248a9fdef5307947927ed4bb39cf9dff8f4fd48a83e9a68e5ac"
NS = "net:[4026532388]"
TABLE = "btwn_g02"


def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def api(endpoint):
    raw = subprocess.check_output(["gh","api","--hostname","github.com","--method","GET",
                                   REPO+"/"+endpoint], timeout=45, stderr=subprocess.DEVNULL)
    return json.loads(raw)


def reviewed_baseline(review_id):
    pr = api("pulls/113")
    head, merge = pr["head"]["sha"], pr["merge_commit_sha"]
    require(pr["number"] == 113 and pr["merged"] is True and pr["state"] == "closed"
            and pr["base"]["ref"] == "main" and pr["base"]["repo"]["full_name"] == REPO[6:]
            and pr["head"]["repo"]["full_name"] == REPO[6:]
            and all(re.fullmatch("[0-9a-f]{40}", s) for s in (head, merge)), "PR113 identity")
    current = api("commits/main")
    require(current["sha"] == merge and [p["sha"] for p in current["parents"]] == [BASE, head],
            "main or merge parents drift")
    candidate = api("commits/"+head)
    require(candidate["sha"] == head and candidate["commit"]["tree"]["sha"] == current["commit"]["tree"]["sha"],
            "merge tree differs from reviewed candidate")
    diff = api(f"compare/{BASE}...{head}")
    files = diff["files"]
    require(diff["merge_base_commit"]["sha"] == BASE and diff["status"] == "ahead"
            and len(files) == len(DOCS) and {f["filename"] for f in files} == DOCS
            and all(f["status"] == "modified" for f in files), "unexpected documentation delta")
    # Keep the original immutable comment contract. The signed-off first line
    # binds the exact reviewed head, before its merge SHA can be known.
    review = api("issues/comments/"+review_id)
    require(str(review["id"]) == review_id
            and review["issue_url"] == "https://api.github.com/"+REPO+"/issues/113"
            and review["created_at"] == review["updated_at"]
            and review["created_at"] <= pr["merged_at"], "PR113 review binding")
    reviewer, author = review["user"]["id"], pr["user"]["id"]
    require(type(reviewer) is int and reviewer > 0 and type(author) is int and author > 0
            and (reviewer not in (28344912, author) or reviewer == author == 28344912),
            "independent reviewer identity")
    return head, merge, review, pr["merged_at"]


def authorize(commit, review_id, owner_id, source, rules):
    require(re.fullmatch("[0-9a-f]{40}",commit) and review_id.isdecimal()
            and owner_id.isdecimal() and review_id != owner_id, "invalid binding")
    head, merge, review, merged_at = reviewed_baseline(review_id)
    for name, data in [("install.py",source), ("g02-egress.nft",rules)]:
        blob = api(f"contents/{PATH}/{name}?ref={commit}")
        require(blob["encoding"]=="base64" and base64.b64decode(blob["content"])==data,"delivery drift")
    owner = api("issues/comments/"+owner_id)
    require(owner["issue_url"]=="https://api.github.com/"+REPO+"/issues/111"
            and str(owner["id"])==owner_id and owner["created_at"]==owner["updated_at"],"comment binding")
    binding = f"G02_EGRESS {commit} {sha(source)} {RULE_HASH} PR113 {BASE} {head}"
    require(review["body"].splitlines()[0]=="PASS_SCOPED "+binding and review["user"]["id"]>0,
            "independent review missing")
    expected = (f"AUTHORIZE_INSTALL_ONLY {binding} {merge} {review_id} {review['user']['id']} "
                f"{sha(review['body'].encode())} INDEPENDENT_SESSION_CONFIRMED NO_FIFO")
    if review["user"]["id"] == 28344912:
        expected = expected.replace(" NO_FIFO", " SAME_ACCOUNT_REVIEW_NO_DEVELOPMENT_ATTESTED NO_FIFO")
    require(owner["author_association"]=="OWNER" and owner["user"]["id"]==28344912
            and owner["user"]["login"]=="ccczzzh" and owner["created_at"]>merged_at
            and owner["body"].strip()==expected,"Owner authorization missing")
    require(api("commits/main")["sha"] == merge, "main drift during authorization")
    return {"base":BASE,"head":head,"merge":merge}


def match(left, right, op="=="):
    return {"match":{"op":op,"left":left,"right":right}}


def verify(before, after):
    def split(raw):
        old, new = [], []
        entries = json.loads(raw)["nftables"]
        require(entries and list(entries[0])==["metainfo"],"missing nft metadata")
        for entry in entries[1:]:
            (kind, obj), = entry.items()
            name = obj.get("name") if kind=="table" else obj.get("table")
            if obj.get("family")=="inet" and name==TABLE:
                require(type(obj.pop("handle")) is int, "missing handle")
                new.append((kind,obj))
            else:
                old.append(entry)
        return old,new

    original, conflict = split(before)
    require(not conflict,"table already present")
    if after is None:
        return
    retained, items = split(after)
    require(original==retained,"existing ruleset changed")
    base = dict(family="inet",table=TABLE)
    chains, rules = [], []
    for kind,obj in items:
        if kind=="chain":
            chains.append(obj)
        elif kind=="rule":
            expr = obj["expr"]
            counter = expr[-2]["counter"]
            require(set(counter)=={"packets","bytes"} and all(type(x) is int and x>=0 for x in counter.values()),
                    "counter format")
            expr[-2]={"counter":None}
            rules.append(obj)
        else:
            require(kind=="table" and obj==dict(family="inet",name=TABLE),"unexpected object")
    require(len(items)==7 and items[0][0]=="table","object count")
    require(chains==[dict(base,name=n,type="filter",hook=h,prio=0,policy="drop")
                     for n,h in [("outbound","output"),("transit","forward")]],"chain contract")
    ipv4 = match({"meta":{"key":"nfproto"}},"ipv4")
    ipv6 = match({"meta":{"key":"nfproto"}},"ipv6")
    sport = match({"payload":{"protocol":"tcp","field":"sport"}},3306)
    reply = match({"ct":{"key":"direction"}},"reply")
    established = match({"ct":{"key":"state"}},"established","in")
    drop = [{"counter":None},{"drop":None}]
    require(len(rules)==4,"rule count")
    if rules[0]["expr"][3]==match({"ct":{"key":"state"}},"established"):
        established = rules[0]["expr"][3]
    require(rules==[
        dict(base,chain="outbound",expr=[ipv4,sport,reply,established,{"counter":None},{"accept":None}]),
        dict(base,chain="outbound",expr=[ipv4]+drop),
        dict(base,chain="outbound",expr=[ipv6]+drop),
        dict(base,chain="transit",expr=drop)],"ordered expressions")


def live_guard():
    path = HERE.parent/"check_live.py"
    data = path.read_bytes()
    require(sha(data)==LIVE_HASH,"live guard drift")
    module = types.ModuleType("pinned_live")
    module.__file__ = str(path)
    exec(compile(data,str(path),"exec"),module.__dict__)
    module.main()
    return module.report


def nft(args, data=None):
    # Check this exec process in the target namespace immediately before execve.
    gate = ('set -eu; test "$(readlink /proc/self/ns/net)" = "$1"; shift; '
            'exec /g02tool/ld-linux-x86-64.so.2 --inhibit-cache --library-path /g02tool /g02tool/nft "$@"')
    p = subprocess.run(["docker","--context","desktop-linux","exec","-i",HELPER,
                        "bash","-c",gate,"g02",NS,*args],input=data,capture_output=True,timeout=30)
    require(p.returncode==0 and not p.stderr, f"nft exit {p.returncode}, stderr SHA256 {sha(p.stderr)}")
    return p.stdout


def save(path, data):
    with path.open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


def install(folder, rules, binding):
    require(sha(rules)==RULE_HASH,"policy changed")
    folder.mkdir()
    save(folder/"binding.json",json.dumps(binding).encode())
    listing = ["-j","-a","list","ruleset"]
    save(folder/"identity.json",json.dumps(live_guard()).encode())
    before = nft(listing)
    save(folder/"before.json",before)
    verify(before,None)
    nft(["--check","--file","-"],rules)
    save(folder/"precommit.json",json.dumps(live_guard()).encode())
    latest = nft(listing)
    save(folder/"latest.json",latest)
    require(before==latest,"ruleset changed before commit")
    save(folder/"intent",RULE_HASH.encode())
    nft(["--file","-"],rules)
    after = nft(listing)
    save(folder/"after.json",after)
    verify(before,after)
    save(folder/"final.json",json.dumps(live_guard()).encode())
    save(folder/"verified",sha(after).encode())


if __name__=="__main__":
    require(sys.flags.isolated and len(sys.argv)==4,"use -I and exact approval arguments")
    require(Path(__file__).resolve()==HERE/"install.py","installer path")
    source = Path(__file__).read_bytes()
    policy = HERE.joinpath("g02-egress.nft").read_bytes()
    baseline = authorize(*sys.argv[1:],source,policy)
    target = ROOT/"g02-egress-install"
    require(not target.exists(),"existing attempt")
    try:
        install(target,policy,{"review":sys.argv[1:],"source":sha(source),"rules":sha(policy),"baseline":baseline})
    except Exception as error:
        if target.is_dir() and not isinstance(error,FileExistsError):
            save(target/"failure.json",json.dumps({"error":type(error).__name__,
                "reason":str(error) if type(error) is RuntimeError else "STOP",
                "review":sys.argv[1:],"source":sha(source)}).encode())
        raise SystemExit(1)
