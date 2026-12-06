"""Finalize the scoped E5C acceptance from frozen local evidence and reported UI.
No database, network, Git, or application operations. Does not re-test live state.
"""
import hashlib
import json
import sys
import tempfile
import uuid
from pathlib import Path
from datetime import datetime

ROOT = Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
FREEZE = 'B5_2E5C_EVIDENCE_FREEZE_20261127_215401_19dcc4aa'
SOURCE_HASHES = {
 'B5_2E5C_ACCESS_API_PRECHECK_R2_20261127_214952_5d57585a': '713321f528e94ce8b8a19cdac5f059f0ccddcf510683c7521d8a63c8ccbab287',
 'B5_2E5C_ACCESS_EXTENDED_PREP_20261127_214308_7d31c9c8': '22e0c10036208724d171746a3238cb162a664d4f6ac0d9d457ef1f6d0a091dea',
 'B5_2E5C_ACCESS_EXTENDED_CONTRACT_20261127_214117_7d3a760a': 'a8b9822a9c7f5c4391629ff45c84576a14d4743694b6ba0d9e601b469e5863d5',
}
FROZEN_HASHES = {
 'REPORTED_DEVICE_A.json': '7cb1cb7058772f317d80562eb57e0d96ef7dff177d0a554cfab246c5671d3a12',
 'REPORTED_DEVICE_B.json': '5604e29ac3e8c30593d5a70058b743d17aa30f991aa4c0d5968435e7191c2b48',
 'FINAL_PRESERVATION_PROJECTION.json': '1bad54f738029deac7a1d8fbedf185b5259510b6ee2657b824a4abedac9eb888',
}
UI = {'provenance':'USER_SUBMITTED_UI_CHECKLIST_TRANSCRIBED', 'reported_date':'2026-11-27',
      'checks':{f'{role}_{test}':True for role in ('A','B') for test in ('PROFILE_UNBOUND','CASE_NO_OLD_PRIVATE_CONTENT','LOVE_BANK_NO_OLD_DATA','NO_LOADING_ERROR_HANG_OR_CRASH')},
      'passed':8,'planned':8,'notes':None,'notes_status':'NOT_FILLED_BY_USER'}
LIMITS = [
 'Scope is mutual unlink E5C in the isolated test environment only; no release approval.',
 'Device reports and UI are user-submitted transcriptions, not independent raw network or screen capture.',
 'Final recorded DB/session/environment check preceded the last UI checklist; this gate does not query live state.',
 'Some legitimately changed tables lack complete pre-unlink row snapshots; unobserved fields are not certified.',
 'GET tests cover 12 registered route classes, two old cases and one old relation, with identity hint controls; decoded response privacy only, not raw wire or timing side-channel audit.',
 'Earlier UI detail entries absent: N/A; supplemental UI 8/8 reported; no free-text remarks supplied.',
 'BUG-001 and OBS-001 remain independently open for E5E regression; E5D rebind, other E4C limitations, production and release remain outside this gate.',
]

def need(ok,code):
    if not ok: raise RuntimeError(code)
def sha(b): return hashlib.sha256(b).hexdigest()
def encode(obj): return (json.dumps(obj,indent=2,sort_keys=True,ensure_ascii=True)+'\n').encode('utf-8')
def verify_manifest(m, sources, frozen):
    expected={'STATUS':'PASS','DEVICE_REPORT_PROVENANCE':'USER_SUBMITTED_COMPLETE_PROMISE_RESULTS_TRANSCRIBED_NOT_RAW_CAPTURE','A':'18/18 PASS','B':'18/18 PASS','FINAL_PRESERVATION':'PASS_RECORDED_LOCAL_REPORT','SOURCE_REPORT_SHA256':sources,'FROZEN_FILE_SHA256':frozen,'UI_SCOPE':'PARTIALLY_CONFIRMED_REMAINDER_OPEN','FORMAL_E5C_GATE_CREATED':'NO','RELEASE_GATE':'V1_NO_GO','DB_WRITES':'NO','NETWORK_REQUESTS':0,'APP_CODE_CHANGES':'NO','EXIT_CODE':0}
    need(encode(m)==encode(expected),'FREEZE_MANIFEST_MISMATCH')
def verified_bytes(path,expected):
    raw=path.read_bytes();need(sha(raw)==expected,'EVIDENCE_HASH_MISMATCH');return raw

def verify_ui(ui):
    need(encode(ui)==encode(UI) and len(ui['checks'])==8 and all(x is True for x in ui['checks'].values()),'UI_SCOPE_MISMATCH')

def read_evidence(runs):
    base=runs/FREEZE
    mp=base/'MANIFEST.json';mraw=mp.read_bytes();verify_manifest(json.loads(mraw),SOURCE_HASHES,FROZEN_HASHES)
    paths={runs/n/'RESULTS.json':h for n,h in SOURCE_HASHES.items()}
    paths.update({base/n:h for n,h in FROZEN_HASHES.items()})
    for path,h in paths.items(): verified_bytes(path,h)
    verify_ui(UI)
    return mp,mraw,paths

def selftest():
    from copy import deepcopy
    m={'STATUS':'PASS','DEVICE_REPORT_PROVENANCE':'USER_SUBMITTED_COMPLETE_PROMISE_RESULTS_TRANSCRIBED_NOT_RAW_CAPTURE','A':'18/18 PASS','B':'18/18 PASS','FINAL_PRESERVATION':'PASS_RECORDED_LOCAL_REPORT','SOURCE_REPORT_SHA256':SOURCE_HASHES,'FROZEN_FILE_SHA256':FROZEN_HASHES,'UI_SCOPE':'PARTIALLY_CONFIRMED_REMAINDER_OPEN','FORMAL_E5C_GATE_CREATED':'NO','RELEASE_GATE':'V1_NO_GO','DB_WRITES':'NO','NETWORK_REQUESTS':0,'APP_CODE_CHANGES':'NO','EXIT_CODE':0}
    verify_manifest(m,SOURCE_HASHES,FROZEN_HASHES);verify_ui(UI)
    def rejected(fn):
        try: fn()
        except RuntimeError: return
        raise RuntimeError('SELFTEST_NEGATIVE_NOT_REJECTED')
    for key,value in [('A','17/18 PASS'),('FORMAL_E5C_GATE_CREATED','YES'),('DB_WRITES','YES')]:
        bad=deepcopy(m);bad[key]=value;rejected(lambda:verify_manifest(bad,SOURCE_HASHES,FROZEN_HASHES))
    bad=deepcopy(UI);bad['checks']['A_PROFILE_UNBOUND']=False;rejected(lambda:verify_ui(bad))
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'x';p.write_bytes(b'ok');verified_bytes(p,sha(b'ok'));p.write_bytes(b'changed');rejected(lambda:verified_bytes(p,sha(b'ok')))
    print('SELF_TEST: 6/6 PASS (manifest/UI acceptance, three manifest negatives, UI negative, byte hash tamper)')

def main():
    if '--self-test' in sys.argv: selftest();return 0
    runs=ROOT/'Testing'/'Runs'
    print('[######------------------------] 20% | Validating frozen evidence and reported UI',flush=True)
    mp,mraw,paths=read_evidence(runs)
    print('[#####################---------] 70% | All six evidence hashes and UI predicates matched',flush=True)
    out=runs/('B5_2E5C_FINAL_GATE_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);out.mkdir(exist_ok=False)
    ui_raw=encode(UI);ui_path=out/'REPORTED_UI_FINAL.json';ui_path.write_bytes(ui_raw);need(ui_path.read_bytes()==ui_raw,'UI_WRITE_VERIFY')
    # Verify inputs again immediately before writing the scoped acceptance marker.
    need(mp.read_bytes()==mraw,'MANIFEST_CHANGED')
    for path,h in paths.items(): verified_bytes(path,h)
    gate={'status':'PASS','scope':'B5.2E5C_MUTUAL_UNLINK_ACCEPTANCE_WITH_EXPLICIT_LIMITS','release_gate':'V1_NO_GO','freeze_run':FREEZE,'freeze_manifest_sha256':sha(mraw),'source_report_sha256':SOURCE_HASHES,'frozen_file_sha256':FROZEN_HASHES,'reported_ui_sha256':sha(ui_raw),'reported_ui':'8/8 PASS','authenticated_extended_gets':'36/36 PASS','recorded_final_preservation':'PASS','db_core':'29/29 PASS','limits':LIMITS,'rebind_authorization':'NOT_GRANTED_BY_THIS_SCRIPT','live_revalidation':'NO','db_writes':'NO','network_requests':0,'app_code_changes':'NO'}
    raw=encode(gate);gp=out/'B5_2E5C_GATE.json';tmp=out/'gate.tmp';tmp.write_bytes(raw);need(tmp.read_bytes()==raw,'GATE_WRITE_VERIFY');tmp.rename(gp);need(gp.read_bytes()==raw,'GATE_FINAL_VERIFY')
    report={'STATUS':'PASS','B5_2E5C_GATE':'PASS_WITH_EXPLICIT_LIMITS','FORMAL_E5C_GATE_CREATED':'YES','GATE_SHA256':sha(raw),'FROZEN_EVIDENCE_HASHES':'6/6 PASS','UI_FINAL':'8/8 USER_REPORTED_PASS','AUTHENTICATED_EXTENDED_GETS':'36/36 RECORDED_PASS','FINAL_PRESERVATION':'RECORDED_PASS','LIVE_REVALIDATION':'NO','BUG_001':'OPEN_E5E','OBS_001':'OPEN_E5E_REGRESSION','E5D':'NOT_STARTED','RELEASE_GATE':'V1_NO_GO','DB_WRITES':'NO','NETWORK_REQUESTS':0,'APP_CODE_CHANGES':'NO','EVIDENCE_PATH':str(out),'EXIT_CODE':0}
    print('[##############################] 100% | Scoped E5C gate written and verified',flush=True)
    print('===== B5.2E5C-FINAL-GATE FINAL REPORT =====')
    for k,v in report.items(): print(k+': '+json.dumps(v))
    print('===== END FINAL REPORT =====');return 0

if __name__=='__main__':
    try: sys.exit(main())
    except Exception as e:
        print('===== B5.2E5C-FINAL-GATE FINAL REPORT =====')
        print('STATUS: "FAIL"\nB5_2E5C_GATE: "NOT_FINALIZED"\nERROR_TYPE: '+type(e).__name__)
        if isinstance(e,RuntimeError):print('ERROR: '+str(e))
        print('RELEASE_GATE: "V1_NO_GO"\nEXIT_CODE: 1\n===== END FINAL REPORT =====');sys.exit(1)
