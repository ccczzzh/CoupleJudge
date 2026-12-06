"""BTWN B5.1A: prepare an isolated release worktree and documentation only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import time
from datetime import datetime
from uuid import uuid4

ROOT = Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
B4 = '2629a28217bb3ff14bc64809ac3908a7afe1f718'
B4_TREE = 'ad2f9fe61d89509f634a4db9a0be6246c216bf34'
BASE = '1dc533f86e8a5fd5a0bb6ab7ef500b8ad3227e77'
CHECKPOINT = 'e8683e824d352e35c72aa5e4f2deb51b4ace0509'
OLD_MAIN = '48831852e3b9c7e29384fa10092e366910ae5317'
REUSABLE = '8a5ea64a1056f31f7bc35fc1dfc5845dc7a44ffd'
B4_BRANCH = 'candidate/b4-unified-20261127_160345_21bc8688'
B4_FOLDER = 'CoupleJudge-B4-candidate-20261127_160345_21bc8688'
TODO = 'TODOLIST.md'
INDEX = 'archive/todolist/README.md'
ARCHIVE = 'archive/todolist/TODOLIST_2026-11-27_pre-B5-release.md'
CLOSURE = 'docs/BTWN_B4_Closure_and_B5_Plan_2026-11-27.md'


def need(ok, message):
    if not ok:
        raise RuntimeError(message)


def git(cwd, *args, timeout=120):
    env = os.environ.copy()
    env.update(GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0')
    p = subprocess.run(['git', '-c', 'core.longpaths=true', '-c', 'color.ui=false', *args],
                       cwd=cwd, env=env, capture_output=True, timeout=timeout)
    if p.returncode != 0:
        err = p.stderr.decode('utf-8', 'replace').lower()
        category = ('AUTH_OR_ACCESS' if any(s in err for s in ('authentication', 'permission denied', 'repository not found', 'could not read username'))
                    else 'NETWORK' if any(s in err for s in ('could not resolve', 'failed to connect', 'timed out'))
                    else 'PATH_LENGTH' if 'filename too long' in err else 'REVIEW_REQUIRED')
        raise RuntimeError(f'Git {args[0]} failed: exit {p.returncode}; {category}')
    return p.stdout


def txt(cwd, *args):
    return git(cwd, *args).decode('utf-8').strip()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def paths(raw):
    return {p.decode('utf-8') for p in raw.split(b'\0') if p}


def head(cwd):
    return txt(cwd, 'rev-parse', 'HEAD')


def replace_once(s, old, new):
    need(s.count(old) == 1, 'Unexpected documentation anchor: ' + old[:70])
    return s.replace(old, new, 1)


def plan_docs(old_todo, old_index):
    s = old_todo.decode('utf-8')
    start = '## 4. 全局 P0'
    end = '## 5. Evidence and management'
    need(s.count(start) == 1 and s.count(end) == 1, 'Missing global release requirements')
    blockers = s[s.index(start):s.index(end)]
    s = replace_once(s, '**B4 unified integration: 11/13 (84.6%).**', '**B4 unified integration: 13/13 (100%); scoped candidate work complete.**')
    for old, new in [
        ('- [ ] U12: Candidate Git integration.', '- [x] U12: Candidate Git integration.'),
        ('  - [ ] U12E: Handover documentation final review.', '  - [x] U12E: Handover documentation final review.'),
        ('  - [ ] U12F: Authorized candidate commit and push.', '  - [x] U12F: Authorized candidate commit and push.'),
        ('- [ ] U13: Reusable asset and development-standard archival.', '- [x] U13: Reusable asset and development-standard archival.'),
        ('- Review and save the candidate branch. No main merge or deployment.', '- B4 candidate saved and verified; no main merge or production deployment.'),
        ('- Finish U13, preserving historical scripts and failed audit revisions.', '- U13 archived and verified; historical scripts and failed audit revisions preserved.'),
    ]:
        s = replace_once(s, old, new)
    s = replace_once(s, '## 3. Evidence boundaries', '''## B5. Release security and account lifecycle — proposed execution plan

- [ ] B5.1: Freeze B4 baseline; isolated branch, closure documentation and review.
- [ ] B5.2: U10-BUG-001 identity/role diagnosis and OBS-001 unbound 404 review.
- [ ] B5.3: Release-grade privacy, transport and weak-network/idempotency acceptance.
- [ ] B5.4: Joint account/data lifecycle design, ownership and retention policy.
- [ ] B5.5: G02 account cancellation.
- [ ] B5.6: G03 personal data export.
- [ ] B5.7: G04 deletion/anonymisation/retention.
- [ ] B5.8: G05 privacy notice and terms aligned with actual behaviour.
- [ ] B5.9: Integrated regression and outstanding risk review.
- [ ] B5.10: Reviewed Git integration and reusable assets.

Production database migration, hosting, RC, platform review and release remain separate gates. No release percentage recalculation yet. The B5 label here refers to the new release workstream, not earlier B5 patch names.

## 3. Evidence boundaries''')
    s = replace_once(s, '## 5. Evidence and management', '## 5. Evidence and management\n\n- [B4 closure and B5 plan](docs/BTWN_B4_Closure_and_B5_Plan_2026-11-27.md)')
    need(blockers == s[s.index(start):s.index(end)], 'Global blockers changed')
    note = f'''# BTWN — B4 closure and B5 release workstream\n\nDate: 2026-11-27 (Europe/London).\n\nB4 scoped integration: 13/13, 100%. V1 release: **NO-GO**. The original daily handover is preserved as a historical pre-U12/U13 snapshot.\n\n## Verified Git baselines\n\n- B4 candidate: `{B4}`; tree `{B4_TREE}`; parent `{BASE}`. 77 files (40 added, 37 modified, zero deleted).\n- Reusable archive: `{REUSABLE}`; 66 files (56 added, 10 modified, zero deleted).\n- 50 exact and 8 EOL-equivalent technical assets referenced, 15 new/updated assets collected, 16 historical runners archived. Independent tool acceptance not executed.\n- Business main unchanged; no production deployment.\n\n## Evidence\n\n- U12F R2: `Testing/Runs/B4_UNIFIED_U12F_R2_20261127_161149_a1c8d568`\n- U13 final R2: `Testing/Runs/B4_UNIFIED_U13_FINAL_R2_20261127_162825_03dd096f`\n- [Historical daily handover](BTWN_V1_0_Daily_Handover_2026-11-27.md)\n- [RDC-STD-003 test runner standard](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/{REUSABLE}/standards/TEST_RUNNER_STANDARD.md)\n\n## Next work\n\nB5.1 establishes an isolated release worktree; no application change or main merge. B5.2 starts with evidence-driven diagnosis of U10-BUG-001, then OBS-001. A confirmed identity/authorization breach is P0. G02_S2_P0_OPEN and F5C2_READ_TIMING_RISK_OPEN remain open. Weak-network duplicate POST, G02–G05 and all production release gates remain open.\n\nThe existing user-reported and synthetic B4 results remain limited to their tested scope. Historical V1/F01–F12 percentages are not recalculated.\n'''
    index = old_index.decode('utf-8').rstrip() + f'\n\n- 2026-11-27: [Pre-B5 TODO]({Path(ARCHIVE).name}) preserved byte-for-byte from B4 candidate `{B4}`. [Closure and next plan](../../{CLOSURE}).\n'
    return {TODO:s.encode('utf-8'), INDEX:index.encode('utf-8'), ARCHIVE:old_todo, CLOSURE:note.encode('utf-8')}


def prepare_docs(repo, dest, branch, base, progress):
    old_todo = git(repo, 'cat-file', 'blob', base+':'+TODO)
    old_index = git(repo, 'cat-file', 'blob', base+':'+INDEX)
    docs = plan_docs(old_todo, old_index)
    for rel in (ARCHIVE, CLOSURE):
        need(not git(repo, 'ls-tree', base, '--', rel), 'Document already exists: '+rel)
    need(not dest.exists(), 'New worktree path exists')
    progress(45, 'Creating isolated B5 worktree')
    git(repo, 'worktree', 'add', '-b', branch, str(dest), base)
    need(head(dest) == base and txt(dest, 'branch', '--show-current') == branch, 'Worktree identity mismatch')
    need(not txt(dest, 'status', '--porcelain=v1', '--untracked-files=all'), 'New worktree not clean')
    progress(65, 'Writing four documentation files only')
    for rel,data in docs.items():
        p = dest/rel
        need(p.resolve().is_relative_to(dest.resolve()) and not p.is_symlink(), 'Unsafe document path')
        p.parent.mkdir(parents=True, exist_ok=True)
        if rel in (ARCHIVE,CLOSURE):
            with p.open('xb') as f:
                f.write(data)
        else:
            p.write_bytes(data)
        need(p.read_bytes()==data, 'Document content mismatch: '+rel)
    progress(85, 'Verifying exact documentation-only changes')
    need(paths(git(dest,'diff','--name-only','-z'))=={TODO,INDEX}, 'Unexpected tracked changes')
    need(paths(git(dest,'ls-files','--others','--exclude-standard','-z'))=={ARCHIVE,CLOSURE}, 'Unexpected untracked files')
    need(not git(dest,'diff','--cached','--name-only','-z'), 'Unexpected staged changes')
    need((dest/ARCHIVE).read_bytes()==old_todo, 'Archive bytes changed')
    return {k:sha(v) for k,v in docs.items()}


def self_test_mode(mode):
    # Real disposable Git fixture; never uses a live repository or historical code.
    with tempfile.TemporaryDirectory(prefix='btwn-b5-selftest-') as d:
        base = Path(d); repo=base/'source'; repo.mkdir()
        git(repo,'init','-q'); git(repo,'config','user.name','Fixture'); git(repo,'config','user.email','fixture@example.invalid')
        git(repo,'config','core.autocrlf',mode)
        git(repo,'config','commit.gpgsign','false')
        hooks=base/'empty-hooks'; hooks.mkdir()
        git(repo,'config','core.hooksPath',str(hooks))
        fixture = '''**B4 unified integration: 11/13 (84.6%).**\n- [ ] U12: Candidate Git integration.\n  - [ ] U12E: Handover documentation final review.\n  - [ ] U12F: Authorized candidate commit and push.\n- [ ] U13: Reusable asset and development-standard archival.\n- Review and save the candidate branch. No main merge or deployment.\n- Finish U13, preserving historical scripts and failed audit revisions.\n## 3. Evidence boundaries\n## 4. 全局 P0\n- [ ] PRESERVE\n## 5. Evidence and management\n'''.encode('utf-8')
        (repo/TODO).write_bytes(fixture); (repo/INDEX).parent.mkdir(parents=True); (repo/INDEX).write_bytes(b'# Historical index\n'); (repo/'business.py').write_bytes(b'print(1)\n')
        git(repo,'add','--',TODO,INDEX,'business.py'); git(repo,'commit','-qm','fixture'); h=head(repo)
        # The committed blob is the content authority; checkout EOL is a separate property.
        before={rel:(repo/rel).read_bytes() for rel in (TODO,INDEX,'business.py')}
        blob=git(repo,'cat-file','blob',h+':business.py')
        todo_blob=git(repo,'cat-file','blob',h+':'+TODO)
        need(blob==b'print(1)\n', f'Fixture {mode}: unexpected committed business blob')
        dest=base/'new'; hashes=prepare_docs(repo,dest,'release/b5-fixture',h,lambda *_:None)
        checkout=(dest/'business.py').read_bytes()
        checks={
            'FOUR_DOCUMENTS':len(hashes)==4,
            'ORIGINAL_HEAD':head(repo)==h,
            'ORIGINAL_CLEAN':not txt(repo,'status','--porcelain=v1','--untracked-files=all'),
            'ORIGINAL_BYTES':all((repo/rel).read_bytes()==raw for rel,raw in before.items()),
            'CHECKOUT_EXACT_OR_EOL_ONLY':checkout==blob or checkout.replace(b'\r\n',b'\n')==blob,
            'BUSINESS_BLOB_EXACT':git(dest,'cat-file','blob','HEAD:business.py')==blob,
            'BUSINESS_NOT_MODIFIED':not git(dest,'diff','--name-only','--','business.py'),
            'ARCHIVE_BLOB_EXACT':(dest/ARCHIVE).read_bytes()==todo_blob,
            'BLOCKER_PRESERVED':'- [ ] PRESERVE' in (dest/TODO).read_text(encoding='utf-8'),
        }
        failed=[key for key,value in checks.items() if not value]
        need(not failed,f'Fixture {mode} failed: '+','.join(failed))
        try: plan_docs(fixture.replace(b'11/13',b'12/13'),b'# Index\n')
        except RuntimeError: pass
        else: raise RuntimeError('Fixture bad anchor accepted')
        try: prepare_docs(repo,dest,'release/b5-fixture-two',h,lambda *_:None)
        except RuntimeError: pass
        else: raise RuntimeError('Fixture existing target accepted')

        checks.update(BAD_ANCHOR_REJECTED=True, EXISTING_TARGET_REJECTED=True)
        return {'requested_autocrlf':mode,'effective_autocrlf':txt(repo,'config','--get','core.autocrlf'),
                'checkout_eol':'EXACT' if checkout==blob else 'CRLF_ONLY', 'checks':checks}


def self_test():
    return [self_test_mode(mode) for mode in ('false','true','input')]


def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--self-test',action='store_true'); args=ap.parse_args()
    if args.self_test:
        tests=self_test(); print(json.dumps({'SELF_TEST':'PASS','FIXTURES':tests},ensure_ascii=True,indent=2)); return 0
    root=ROOT.resolve(); need(root.is_dir() and (root/'Development/Patches').is_dir(), 'Canonical project root missing')
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8]
    run=root/'Testing/Runs'/('B5_1A_R2_'+stamp); run.mkdir(parents=True,exist_ok=False)
    dest=root.parent/('CoupleJudge-B5-'+stamp); branch='release/b5-'+stamp
    start=time.monotonic(); stop=threading.Event(); state=[0,'Starting']; result={'B4_COMMIT':B4,'NEW_WORKTREE':str(dest),'NEW_BRANCH':branch,'REAL_WORKTREE_PREPARATION_STARTED':False,'STATUS':'FAIL'}
    def progress(p,msg):
        state[:]=[p,msg]; n=int(p*30/100); print(f"[{'#'*n}{'-'*(30-n)}] {p}% | {msg} | {time.monotonic()-start:.1f}s",flush=True)
    def heartbeat():
        while not stop.wait(5): progress(*state)
    threading.Thread(target=heartbeat,daemon=True).start()
    try:
        progress(5,'Checking runner with three disposable Git EOL fixtures'); result['RUNNER_SELF_TEST_DETAILS']=self_test(); result['RUNNER_SELF_TEST']='PASS'
        progress(15,'Checking preserved B4 and original worktrees')
        candidate=root.parent/B4_FOLDER
        def original_ok():
            return head(root)==CHECKPOINT and txt(root,'branch','--show-current')=='checkpoint/parser-runtime-20261127' and txt(root,'rev-parse','refs/heads/main')==OLD_MAIN and not txt(root,'status','--porcelain=v1','--untracked-files=no')
        def candidate_ok():
            return head(candidate)==B4 and txt(candidate,'branch','--show-current')==B4_BRANCH and txt(candidate,'rev-parse','HEAD^{tree}')==B4_TREE and not txt(candidate,'status','--porcelain=v1','--untracked-files=all')
        need(original_ok() and candidate_ok(),'Preserved Git baseline changed; stop for review')
        progress(30,'Checking remote candidate and main (read only)')
        urls=txt(candidate,'remote','get-url','--all','origin').splitlines()
        approved={'https://github.com/ccczzzh/couplejudge','https://github.com/ccczzzh/couplejudge.git','git@github.com:ccczzzh/couplejudge.git','ssh://git@github.com/ccczzzh/couplejudge.git'}
        need(len(urls)==1 and urls[0].lower().rstrip('/') in approved,'Unexpected origin URL')
        raw=txt(candidate,'ls-remote','--refs','origin','refs/heads/main','refs/heads/'+B4_BRANCH)
        refs={ref:commit for commit,ref in (line.split() for line in raw.splitlines())}
        need(refs=={'refs/heads/main':BASE,'refs/heads/'+B4_BRANCH:B4},'Remote refs changed; stop for review')
        result['REMOTE_BASELINE']='PASS'
        result['REAL_WORKTREE_PREPARATION_STARTED']=True
        result['DOCUMENT_SHA256']=prepare_docs(candidate,dest,branch,B4,progress)
        need(original_ok() and candidate_ok(),'Original worktree state changed')
        result.update(ORIGINAL_WORKTREE_UNCHANGED=True,B4_WORKTREE_UNCHANGED=True,B5_BASE_COMMIT=head(dest),DOCUMENT_FILES=4,BUSINESS_SOURCE_CHANGED=False,B5_1A_GATE='PASS',STATUS='PASS')
    except Exception as exc:
        result.update(ERROR_TYPE=type(exc).__name__,ERROR=str(exc) if isinstance(exc,RuntimeError) else 'Unexpected error; inspect local evidence',RECOVERY='Preserve new worktree and evidence; do not reset or rerun blindly.')
    finally:
        stop.set(); result['NEW_WORKTREE_PATH_EXISTS']=dest.exists(); result.update(GIT_STAGE_COMMIT_PUSH='NO',MAIN_MERGE='NO',DATABASE_ACCESSED='NO',CONTAINERS_MODIFIED='NO',PRODUCTION_DEPLOYMENT='NO',RELEASE_GATE='V1_NO_GO',ELAPSED_SECONDS=round(time.monotonic()-start,2),EVIDENCE_PATH=str(run),EXIT_CODE=0 if result['STATUS']=='PASS' else 1)
        report='===== B5.1A R2 FINAL REPORT =====\n'+'\n'.join(k+': '+json.dumps(v,ensure_ascii=True) for k,v in result.items())+'\n===== END FINAL REPORT ====='
        (run/'RESULTS.json').write_text(json.dumps(result,indent=2,ensure_ascii=True),encoding='utf-8'); (run/'FINAL_REPORT.txt').write_text(report,encoding='utf-8'); progress(100,'Preparation finished'); print(report)
    return result['EXIT_CODE']

if __name__=='__main__':
    raise SystemExit(main())
