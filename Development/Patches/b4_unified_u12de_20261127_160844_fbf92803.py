import hashlib
import json
import os
import re
import subprocess
import threading
import time

from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd().resolve()

WORKTREE = ROOT.parent / (
    "CoupleJudge-B4-candidate-20261127_160345_21bc8688"
)

BRANCH = "candidate/b4-unified-20261127_160345_21bc8688"

BASE = "1dc533f86e8a5fd5a0bb6ab7ef500b8ad3227e77"
CHECKPOINT = "e8683e824d352e35c72aa5e4f2deb51b4ace0509"
OLD_MAIN = "48831852e3b9c7e29384fa10092e366910ae5317"

BC = ROOT / (
    "Testing/Runs/"
    "B4_UNIFIED_U12BC_20261127_160345_21bc8688"
)

D2 = ROOT / (
    "Testing/Runs/"
    "B4_UNIFIED_U12D_R2_20261127_160630_1f751308"
)

R11 = ROOT / (
    "Testing/Runs/"
    "B4_UNIFIED_U11I_R11_20261127_155828_4cec7aaa"
)

RUN = ROOT / "Testing/Runs" / (
    "B4_UNIFIED_U12DE_"
    + datetime.now().strftime("%Y%m%d_%H%M%S")
    + "_" + uuid4().hex[:8]
)

RUN.mkdir(parents=True,exist_ok=False)

START = time.monotonic()
STOP = threading.Event()
stage = {"p":0,"message":"Starting"}

results = {}
exit_code = 1

def need(ok,message):
    if not ok:
        raise RuntimeError(message)

def progress(p,message):
    stage.update(p=p,message=message)
    n = int(p*30/100)

    print(
        f"[{'#'*n}{'-'*(30-n)}] "
        f"{p}% | {message} | "
        f"{time.monotonic()-START:.1f}s",
        flush=True
    )

def heartbeat():
    while not STOP.wait(5):
        progress(stage["p"],stage["message"])

threading.Thread(
    target=heartbeat,daemon=True
).start()

def sha(data):
    return hashlib.sha256(data).hexdigest()

def git(*args,cwd=WORKTREE,allowed=(0,)):
    env = os.environ.copy()
    env["GIT_OPTIONAL_LOCKS"] = "0"
    env["LC_ALL"] = "C"

    p = subprocess.run(
        ["git","-c","color.ui=false",*args],
        cwd=cwd,env=env,
        capture_output=True,timeout=60
    )

    need(
        p.returncode in allowed,
        "Git operation failed: "+args[0]
    )

    return p.stdout

def txt(*args,cwd=WORKTREE):
    return git(*args,cwd=cwd).decode(
        "utf-8"
    ).strip()

def paths(data):
    return {
        p.decode("utf-8")
        for p in data.split(b"\0")
        if p
    }

def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )

def staged_paths():
    return paths(git(
        "diff","--cached","--name-only","-z"
    ))

def original_protected():
    return (
        txt("rev-parse","HEAD",cwd=ROOT)
            == CHECKPOINT
        and txt(
            "rev-parse","refs/heads/main",cwd=ROOT
        ) == OLD_MAIN
        and not txt(
            "status","--porcelain=v1",
            "--untracked-files=no",cwd=ROOT
        )
    )

def check_candidate():
    need(
        txt("rev-parse","HEAD") == BASE
        and txt("branch","--show-current") == BRANCH
        and original_protected(),
        "Candidate or original Git state changed"
    )

def whitespace_report(output,blobs):
    rows = []
    unexpected = []

    for line in output.decode(
        "utf-8",errors="replace"
    ).splitlines():

        if line.startswith("+"):
            continue

        match = re.fullmatch(
            r"(.+?):(\d+):\s*(.+)",
            line
        )

        if not match:
            if line.strip():
                unexpected.append(
                    "UNRECOGNIZED_OUTPUT"
                )
            continue

        rel = match.group(1)
        number = int(match.group(2))
        reason = match.group(3).rstrip(".")

        if rel not in blobs:
            unexpected.append("UNAPPROVED_PATH")
            continue

        lines = blobs[rel].split(b"\n")

        if not 1 <= number <= len(lines):
            unexpected.append("INVALID_LINE")
            continue

        actual = lines[number-1].rstrip(b"\r")

        verified = False

        if reason == "trailing whitespace":
            verified = actual.endswith(
                (b" ",b"\t")
            )

        elif reason == "new blank line at EOF":
            verified = (
                not actual.strip()
                and all(
                    not x.strip()
                    for x in lines[number-1:]
                )
            )

        rows.append({
            "file":rel,
            "line":number,
            "type":reason,
            "blank_line":not bool(actual.strip()),
            "verified":verified
        })

    return rows,unexpected

try:
    progress(5,"Checking previous audit evidence")

    check_candidate()

    d2 = read_json(D2/"RESULTS.json")
    bc = read_json(BC/"RESULTS.json")
    r11 = read_json(R11/"RESULTS.json")

    need(
        d2["U12D_CONTENT_GATE"] == "PASS"
        and d2["STAGED_FILES"] == 73
        and d2["INHERITED_EXTRA_FILES_PASSED"] == 9
        and bc["U12BC_GATE"] == "PASS"
        and r11["STATUS"] == "PASS"
        and r11["CONTROLLED_PERSISTENCE_GATE"] == "PASS",
        "Required prior evidence is missing"
    )

    source_paths = (
        set(bc["CANDIDATE_ADDITIONS"])
        | set(bc["CANDIDATE_UPDATES"])
    )

    need(
        len(source_paths) == 73
        and staged_paths() == source_paths
        and not git("diff","--name-only","-z")
        and not git(
            "ls-files","--others",
            "--exclude-standard","-z"
        ),
        "Candidate staging state changed"
    )

    manifest_file = D2/"GIT_BLOB_SHA256.json"

    need(
        sha(manifest_file.read_bytes()) ==
        "494543cf872f7040ccf66864d3e45b1e5"
        "c0e08791f98999c48959ebcf13a0f75",
        "Previous Git blob manifest changed"
    )

    manifest = read_json(manifest_file)

    need(
        len(manifest) == 143,
        "Unexpected Git blob manifest"
    )

    progress(10,"Confirming existing staged content")

    blobs = {}

    for i,(rel,expected) in enumerate(
        sorted(manifest.items()),1
    ):
        blob = git(
            "cat-file","blob",":"+rel
        )

        need(
            sha(blob) == expected,
            "Staged blob changed: "+rel
        )

        blobs[rel] = blob

        if i%25 == 0 or i == 143:
            progress(
                10+int(20*i/143),
                f"Index verification {i}/143"
            )

    results["STAGED_SOURCE_BLOBS_MATCHED"] = len(blobs)

    progress(35,"Reviewing actual whitespace warnings")

    warning_output = git(
        "diff","--cached","--check",
        allowed=(0,1,2)
    )

    review,unexpected = whitespace_report(
        warning_output,blobs
    )

    previous_locations = {
        (x["file"],x["line"])
        for x in d2["WHITESPACE_LOCATIONS"]
    }

    current_locations = {
        (x["file"],x["line"])
        for x in review
    }

    results["WHITESPACE_COUNT"] = len(review)
    results["WHITESPACE_REVIEW"] = review
    results["UNEXPECTED_WARNING_OUTPUT"] = unexpected

    need(
        len(review) == len(previous_locations)
        and current_locations == previous_locations
        and all(x["verified"] for x in review)
        and not unexpected,
        "Whitespace exception review failed"
    )

    results["U12D_FINAL_GATE"] = (
        "PASS_WITH_DOCUMENTED_WHITESPACE_EXCEPTION"
    )

    results["SOURCE_FORMATTING_CHANGED"] = False

    progress(45,"Preparing handover documentation")

    todo_rel = "TODOLIST.md"

    archive_rel = (
        "archive/todolist/"
        "TODOLIST_2026-11-27_pre-B4-unified.md"
    )

    index_rel = "archive/todolist/README.md"

    handover_rel = (
        "docs/BTWN_V1_0_Daily_Handover_2026-11-27.md"
    )

    old_todo = git(
        "cat-file","blob",BASE+":"+todo_rel
    )

    old_index = git(
        "cat-file","blob",BASE+":"+index_rel
    )

    old_text = old_todo.decode("utf-8-sig")

    global_start = (
        "## 4. \u5168\u5c40 P0"
    )

    global_end = (
        "## 5. \u8bc1\u636e\u53ca\u7ba1\u7406"
    )

    need(
        old_text.count(global_start) == 1
        and old_text.count(global_end) == 1,
        "Global release-blocker section missing"
    )

    global_section = old_text[
        old_text.index(global_start):
        old_text.index(global_end)
    ]

    for rel in (archive_rel,handover_rel):
        need(
            not (WORKTREE/rel).exists(),
            "Documentation target already exists"
        )

    for rel,expected in (
        (todo_rel,old_todo),
        (index_rel,old_index)
    ):
        raw = (WORKTREE/rel).read_bytes()

        need(
            raw.replace(b"\r\n",b"\n") ==
            expected.replace(b"\r\n",b"\n"),
            "Existing document changed: "+rel
        )

    todo_head = """# BTWN / CoupleJudge - Development TODO

Updated: 2026-11-27 (Europe/London).

**B4 unified integration: 11/13 (84.6%).**
**Release: V1_NO_GO | G02_S2_P0_OPEN | F5C2_READ_TIMING_RISK_OPEN.**

The historical overall V1 estimate of approximately 86%
and F01-F12 estimate of approximately 93% are retained
only as historical estimates, not new measurements.

## 1. B4 unified integration

- [x] U01-U05: Environment, dependency and source integration.
- [x] U06: Frontend privacy and runtime validation.
- [x] U07: Backend and isolated MySQL regression.
- [x] U08: TypeScript noEmit, zero diagnostics in validated candidate.
- [x] U09: Frozen WeChat build and private HTTPS test stack.
- [x] U10: Business workflow acceptance.
- [x] U11: Two-device controlled persistence acceptance.
- [ ] U12: Candidate Git integration.
  - [x] U12A: Inventory.
  - [x] U12B-C: Separate candidate worktree and source integration.
  - [x] U12D: Git content verification; documented whitespace exception.
  - [ ] U12E: Handover documentation final review.
  - [ ] U12F: Authorized candidate commit and push.
- [ ] U13: Reusable asset and development-standard archival.

## 2. Next priorities

- Review and save the candidate branch. No main merge or deployment.
- Finish U13, preserving historical scripts and failed audit revisions.
- Investigate U10-BUG-001 simulator identity/role discrepancy.
- Review unbound-state repeated HTTP 404 requests.
- Complete remaining release-grade security and privacy acceptance.
- Maintain all G02-G05 and F5C2 release gates.

## 3. Evidence boundaries

- 89/89 earlier manual checkpoints were user-reported.
- R11 verified 14 completed-case checks and 9 post-exit checks.
- Five decision records and two Love Bank records were retained.
- Current relationship memberships were cleared.
- R11 recommendation digests matched before and after safety exit.
- Earlier reopen checks do not establish cross-run text identity.
- H5, production deployment and final release are outside this PASS.

"""

    todo_tail = """
## 5. Evidence and management

- [2026-11-27 handover](docs/BTWN_V1_0_Daily_Handover_2026-11-27.md)
- [2026-11-26 handover](docs/BTWN_V1_0_Daily_Handover_2026-11-26.md)
- [Previous TODO snapshot](archive/todolist/TODOLIST_2026-11-27_pre-B4-unified.md)
- [Archive index](archive/todolist/README.md)
- [CJ-STD-001](docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md)

All local test artifacts remain in their original directories.
Do not commit raw logs, credentials, user data, databases,
private configuration, node_modules or dist.

**Release gate: V1_NO_GO.**
"""

    warning_count = len(review)

    handover = f"""# BTWN V1.0 - Daily Handover

Date: 2026-11-27 (Europe/London)

Status: B4 candidate integration, not production release.

## 1. Progress

B4 unified integration: 11/13 (84.6%).
U01-U11 completed within their recorded evidence scopes.
U12 and U13 remain open pending document review,
authorized Git save and reusable asset archival.

## 2. Validated candidate

- Integrated source: 139 files.
- Additional checkpoint tools: 3 files.
- Candidate Nginx configuration: 1 file.
- Total candidate asset manifest: 143 files.
- Git source changes: 73 files, 38 additions and 35 updates.
- Git blobs: 111 byte-exact, 32 EOL-normalized only.
- Nine inherited extra files reviewed and retained.
- No custom Git conversion or unexpected content mismatch.
- {warning_count} whitespace locations reviewed.
- Preserve the tested source rather than reformat it.
- Heuristic sensitive-pattern scan found no matches in scope.

Base commit: {BASE}

Checkpoint commit: {CHECKPOINT}

Candidate branch: {BRANCH}

Frozen WeChat payload: 56 files.

Build fingerprint:
0868263fdb577cd8151009676ce85cf0cddad10817d9c8b4e98c017fac55a609

## 3. Validation evidence

| Stage | Recorded result |
| --- | --- |
| U07B R3 | Isolated MySQL integration PASS |
| U07C R2 | 30/30 API routes; 184/184 supervisor leases |
| U08 | TypeScript noEmit, zero diagnostics |
| U09A | Frozen WeChat production-mode test build |
| U09B4 | 88/88 HTTP contract checks |
| U10-U11 | 89/89 earlier user-reported manual checkpoints |
| U11I R11 | 14/14 completed-case checks; 9/9 final checks |

### Final controlled database audit

| Item | Before exit | After exit |
| --- | ---: | ---: |
| Relationships | 3 | 3 |
| Active relationships | 1 | 0 |
| Unlinked relationships | 2 | 3 |
| Current memberships | 2 | 0 |
| Decisions | 5 | 5 |
| Love Bank records | 2 | 2 |

The current case had two partner confirmations and one
Love Bank record. Positive and conflict reminders were
verified using the correct recommendation field.

R11 confirmed unchanged decision metadata and matching
recommendation/reason digests within the exit test.
Both-device exit UI verification was user-reported.

## 4. Audit corrections and limitations

- R6 initial mismatch followed incomplete manual rebind.
- R7 initially captured conditions before recommendation generation.
- R8 warning classification inspected the wrong field.
- R9 corrected warning classification and verified numeric inputs.
- R9/R10 encountered a legitimate completed-outcome transition.
- R11 accepted the completed-case state and verified retention.
- Preserve all unsuccessful reports and original runner versions.
- Different runs used different salts; cross-run content digest
  equality is not established.
- Prior read-only reopen acceptance is not equivalent to
  a fully instrumented no-write regression.

## 5. Local evidence references

All paths are repository-relative local evidence directories.
Raw reports and private test data are not included in Git.

- Testing/Runs/B4_UNIFIED_U11I_R11_20261127_155828_4cec7aaa
- Testing/Runs/B4_UNIFIED_U12A_20261127_160206_e02d5856
- Testing/Runs/B4_UNIFIED_U12BC_20261127_160345_21bc8688
- Testing/Runs/B4_UNIFIED_U12D_R2_20261127_160630_1f751308
- Testing/Runs/{RUN.name}

R11 runner SHA256:
d1d8e100b080e8a33514b07aa9634f1b0909ad07449151702da0aaec690a7578

Candidate worktree manifest SHA256:
0e62babf44373cda719c90c68f80cdf195aefdbaf93cc3d72da7551e95f2e774

Git blob manifest SHA256:
494543cf872f7040ccf66864d3e45b1e5c0e08791f98999c48959ebcf13a0f75

## 6. Remaining release blockers

- U10-BUG-001 simulator role discrepancy: OPEN.
- Repeated unbound-state HTTP 404: review required.
- G02_S2_P0: OPEN.
- F5C2_READ_TIMING_RISK: OPEN.
- G02 account deletion, G03 data export, G04 retention
  and G05 privacy-policy alignment remain open.
- Release-grade weak-network, concurrency, deployment,
  migration, backup/recovery and platform acceptance remain open.

See TODOLIST.md for inherited global release requirements.

## 7. Next actions

1. Review the candidate staged files and documentation.
2. Obtain authorization before commit and candidate push.
3. Do not merge main or deploy production.
4. Complete U13 archival and test development standards.
5. Resume release-blocker work after B4 integration closure.

**V1_NO_GO.**
"""

    archive_index = (
        old_index.decode("utf-8-sig").rstrip()
        + "\n\n"
        + "- 2026-11-27: "
        + "[2026-11-26 TODO snapshot]"
        + "(./TODOLIST_2026-11-27_pre-B4-unified.md)"
        + " preserved from base commit `"
        + BASE
        + "`. See [2026-11-27 handover]"
        + "(../../docs/BTWN_V1_0_Daily_Handover_2026-11-27.md).\n"
    )

    docs = {
        todo_rel:(
            todo_head+global_section+todo_tail
        ).encode("utf-8"),

        archive_rel:old_todo,

        index_rel:archive_index.encode("utf-8"),

        handover_rel:handover.encode("utf-8")
    }

    need(
        global_section in docs[todo_rel].decode("utf-8"),
        "Inherited global release gates lost"
    )

    results["GLOBAL_RELEASE_BLOCKERS_PRESERVED"] = True

    progress(65,"Saving four reviewed documentation files")

    for rel,data in docs.items():
        target = WORKTREE/rel

        target.parent.mkdir(
            parents=True,exist_ok=True
        )

        target.write_bytes(data)

        need(
            target.read_bytes() == data,
            "Document write verification failed"
        )

    progress(75,"Staging documentation only")

    git("add","--",*sorted(docs))

    need(
        staged_paths() == source_paths|set(docs),
        "Final staged file inventory mismatch"
    )

    progress(85,"Checking final document and source state")

    for rel in docs:
        actual = git(
            "cat-file","blob",":"+rel
        )

        need(
            actual == docs[rel],
            "Staged document content mismatch: "+rel
        )

    results["OLD_TODO_ARCHIVE_BYTE_EXACT"] = (
        git(
            "cat-file","blob",":"+archive_rel
        ) == old_todo
    )

    # The archive must retain original Markdown bytes,
    # including any historical trailing spaces.
    archive_warnings = git(
        "diff","--cached","--check","--",
        archive_rel,allowed=(0,1,2)
    )

    results["ARCHIVE_WARNING_OUTPUT_LINES"] = len(
        archive_warnings.splitlines()
    )

    need(
        not git(
            "diff","--cached","--check","--",
            todo_rel,index_rel,handover_rel,
            allowed=(0,1,2)
        ).strip(),
        "New documentation whitespace review required"
    )

    final_source_warnings = git(
        "diff","--cached","--check","--",
        *sorted(source_paths),
        allowed=(0,1,2)
    )

    need(
        final_source_warnings == warning_output,
        "Source warning inventory changed"
    )

    need(
        not git("diff","--name-only","-z")
        and not git(
            "ls-files","--others",
            "--exclude-standard","-z"
        ),
        "Unexpected unstaged candidate files"
    )

    check_candidate()

    final_index = git("ls-files","--stage","-z")

    (RUN/"FINAL_INDEX_MANIFEST_SHA256.txt").write_text(
        sha(final_index)+"\n",encoding="utf-8"
    )

    results["FINAL_INDEX_SHA256"] = sha(final_index)

    results["DOCUMENT_SHA256"] = {
        rel:sha(data)
        for rel,data in docs.items()
    }

    results["DOCUMENTS_STAGED"] = sorted(docs)
    results["SOURCE_FILES_STAGED"] = 73
    results["DOCUMENT_FILES_STAGED"] = 4
    results["TOTAL_STAGED_FILES"] = len(staged_paths())

    results["STAGED_DELETIONS"] = len(paths(git(
        "diff","--cached","--name-only","-z",
        "--diff-filter=D"
    )))

    need(
        results["TOTAL_STAGED_FILES"] == 77
        and results["STAGED_DELETIONS"] == 0
        and results["OLD_TODO_ARCHIVE_BYTE_EXACT"],
        "Final staged inventory failed"
    )

    results["ORIGINAL_WORKTREE_UNCHANGED"] = True
    results["U12E_DOCUMENT_PREPARATION"] = "PASS"
    results["U12E_FINAL_REVIEW"] = "PENDING"
    results["U12F"] = "AWAITING_AUTHORIZATION"

    exit_code = 0

except Exception as error:
    results["ERROR_TYPE"] = type(error).__name__
    results["ERROR"] = (
        str(error)
        if isinstance(error,RuntimeError)
        else "Unexpected audit or documentation error"
    )

finally:
    STOP.set()

    results["GIT_COMMIT_OR_PUSH"] = "NO"
    results["MAIN_MERGED"] = "NO"
    results["DATABASE_ACCESSED"] = "NO"
    results["CONTAINERS_MODIFIED"] = "NO"
    results["PRODUCTION_DEPLOYMENT"] = "NO"
    results["RELEASE_GATE"] = "V1_NO_GO"

    results["STATUS"] = (
        "PASS" if exit_code == 0
        else "REVIEW_REQUIRED"
    )

    results["ELAPSED_SECONDS"] = round(
        time.monotonic()-START,2
    )

    results["EVIDENCE_PATH"] = str(RUN)
    results["EXIT_CODE"] = exit_code

    lines = [
        "===== B4 UNIFIED U12DE FINAL REPORT ====="
    ]

    for k,v in results.items():
        lines.append(
            k+": "+json.dumps(v,ensure_ascii=True)
        )

    lines.append("===== END FINAL REPORT =====")

    report = "\n".join(lines)

    (RUN/"FINAL_REPORT.txt").write_text(
        report,encoding="utf-8"
    )

    (RUN/"RESULTS.json").write_text(
        json.dumps(
            results,ensure_ascii=True,indent=2
        ),
        encoding="utf-8"
    )

    progress(100,"Final review finished")
    print("\n"+report)

raise SystemExit(exit_code)
