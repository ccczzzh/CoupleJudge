"""Offline static source inventory, not a render or device storage test.
Reads the reported frozen stage and prior evidence only; writes a new report.
"""
import hashlib,json,re,sys,uuid
from datetime import datetime
from pathlib import Path
ROOT=Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
RUN='B5_2E5D_ASYNC_ISOLATION_20261127_223227_efd873aa'
RESULT='0ba6bd9c0f820a0558a5bf848e8089951863219ed5d369024f43727580b03280'
STAGE=Path('Development/Stage/B5_2D1_20261127_173711_d3846b21/frontend/src')
FREEZE='B5_2E5D_ACCESS_EVIDENCE_FREEZE_20261127_222909_f8ce937c'
MAN='12e3c07bce738766d7fd4670fb02b9b280f9c1f014fca6c4e99424087a49af32'
FROZEN={'REPORTED_DEVICE_A.json':'404438373165e9d793093534cd5a64100a14b9aa4465a9ef78879d636dd1f4da','REPORTED_DEVICE_B.json':'bc8b781b3b95d47db0fedfa95333b96c58a405e5e681da44317e21197be97306','PRESERVATION_SUMMARY.json':'70f856470a97727d25075ce856ef913ec3ec252451a07fbd799261c2849f9a82'}
PINS={'api-client.ts':'701e3af5d04267b40df49e4a2c8b89f0e6791366cf11745219d31a5e8c3180f2','auth-session.ts':'eee34b859f851588a42b681146c80a4518bbb74ac92da6d44060486d90428d36','relationship-privacy.ts':'029449d707edd5ea922416160d19a91e4b995e7916f4daae73246f2a0066d524','page-privacy.ts':'3f8ba154f4c403a79cfb3dc20dced2518fcb6395a48540a41517bce4d56fc4f4'}
PAGES={'index':'5566ab5eef8c11bfdc1991de559ff141bbca5000','decisions':'98dd14cca8331b677bb55b2da1f7795d4181a1bd','love-bank':'18b806350de264bc5debf35aad15665c86c3f75b','profile':'5b87d319872961b0b86c3ee093df16cb71349db2','couple-link':'1b01cdf7eccf94ef4c096b9b4985c1ad368c101f','decision-invite':'82efaabcd9d8a1c01dadae18b9bad895480187cb','my-proposal':'98f5c73b71f487d52f04723c19086c76cb6d51c5','decision-recommendation':'628e8f729c07f614c3dab01b0ed8dd78052eae48','decision-outcome':'a1846b94173cb16cd34970c282dee460b82fd264'}
HOC='95754460a82f9c2ab7ce468ae6485df19db4ef66'
DEMO='decision-invite'
MOCK_NAMES='CURRENT_RESPONSE_ACCEPTED LATE_OLD_RESPONSE_AFTER_REBIND OLD_RECEIPT_ON_NEW_REQUEST WRONG_VERSION_ON_NEW_REQUEST LATE_RESPONSE_AFTER_INVALIDATE_AND_REBIND LATE_401_AFTER_ACCOUNT_SWITCH LATE_200_AFTER_ACCOUNT_SWITCH CLOSED_PAGE_LEASE_REJECTS_LATE_RESULT OLD_LEASE_REJECTS_AFTER_REBIND SUPERSEDED_PROBE_CANNOT_RESTORE_OLD LATE_TERMINAL_RECEIPT_CANNOT_CLEAR_NEW FRESH_PAGE_LEASE_ACCEPTS_CURRENT OLD_SESSION_TICKET_REJECTS_SAME_USER_NEW_TOKEN WRONG_STATUS_RECEIPT_REJECTED'.split()
# Conservative text inventory: reports even comments/string occurrences, no dynamic-code proof.
STORAGE=re.compile(r'\b(?:setStorageSync|setStorage|setStorageItem|getStorageSync|getStorage|getStorageInfoSync|getStorageInfo|removeStorageSync|removeStorage|clearStorageSync|clearStorage|localStorage|sessionStorage|indexedDB|getFileSystemManager|writeFileSync|writeFile|appendFileSync|appendFile|saveFile|openDatabase|setBackgroundFetchToken|getBackgroundFetchData)\b')
AUTH_METHODS={'setStorageSync','getStorageSync','removeStorageSync'}
GUARD=re.compile(r'\bguard\s*\.\s*(run|current|fire|assert)\s*\(')
WRAP=re.compile(r'\bexport\s+default\s+privacyPage\s*\(')
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def mode(b,h):return 'EXACT' if blob(b)==h else 'LF_NORMALIZED' if blob(b.replace(b'\r\n',b'\n'))==h else 'DIFFERENT_REVIEW'
def need(ok,code):
    if not ok:raise RuntimeError(code)
def verify_prior(runs):
    d=runs/FREEZE;need(sha((d/'MANIFEST.json').read_bytes())==MAN,'MANIFEST_DRIFT')
    for name,h in FROZEN.items():need(sha((d/name).read_bytes())==h,'FROZEN_DRIFT')
    raw=(runs/RUN/'RESULTS.json').read_bytes();need(sha(raw)==RESULT,'ASYNC_RESULT_HASH')
    r=json.loads(raw);need(all(r.get(k)==v for k,v in {'STATUS':'PASS','SCOPE':'E5D_5_PINNED_SERVICE_MODULES_OFFLINE_MOCK_ONLY','E5D_4_MANIFEST_SHA256':MAN,'SOURCE_SHA256':PINS,'MOCK_CHECKS':dict.fromkeys(MOCK_NAMES,True),'MOCK_PASSED':'14/14','FAILED_CHECKS':[],'REAL_DEVICE_ASYNC_TIMING':'NOT_TESTED','REACT_PAGE_RENDER_AND_PERSISTED_CACHE':'NOT_TESTED','DB_WRITES':'NO','REAL_NETWORK_REQUESTS':0,'APP_CODE_CHANGES':'NO','EXIT_CODE':0}.items()),'ASYNC_SCOPE')
    return 5

def scan(texts):
    storage=[]
    for path,txt in sorted(texts.items()):
        for i,line in enumerate(txt.splitlines(),1):
            for m in sorted(set(STORAGE.findall(line))):storage.append({'file':path,'line':i,'symbol':m,'expected_auth_module':path=='services/auth-session.ts' and m in AUTH_METHODS})
    return storage

def page_check(text):return {'wrapped':bool(WRAP.search(text)),'guard_calls':len(GUARD.findall(text))}
def selftest():
    need(page_check('export default privacyPage(Page); guard.run(f)')=={'wrapped':True,'guard_calls':1},'WRAPPER_TEST')
    need(not page_check('export default function Demo() {}')['wrapped'],'DEMO_TEST')
    need(scan({'pages/x.tsx':'wx.setStorageSync(k,v)'})[0]['expected_auth_module'] is False,'STORAGE_REJECT')
    need(scan({'services/auth-session.ts':'Taro.getStorageSync(k)'})[0]['expected_auth_module'] is True,'AUTH_ALLOW')
    need(scan({'pages/x.tsx':'window.localStorage.setItem(k,v)'})[0]['symbol']=='localStorage','WEB_STORAGE')
    need(mode(b'',blob(b''))=='EXACT','BLOB_TEST')
    return '6/6 PASS'
def main():
    t=selftest()
    if '--self-test' in sys.argv:print('SELF_TEST: '+t);return 0
    runs=ROOT/'Testing/Runs';print('[######------------------------] 20% | Verify frozen access and async evidence',flush=True);n=verify_prior(runs);src=ROOT/STAGE
    need(src.is_dir(),'STAGE_MISSING')
    for name,h in PINS.items():need(sha((src/'services'/name).read_bytes())==h,'SERVICE_PIN_DRIFT')
    raw={p.relative_to(src).as_posix():p.read_bytes() for p in src.rglob('*') if p.is_file() and p.suffix.lower() in {'.ts','.tsx','.js','.jsx','.wxs'}}
    need(0<len(raw)<=1500 and sum(map(len,raw.values()))<=20_000_000,'SOURCE_INVENTORY_BOUNDS')
    texts={k:v.decode('utf-8-sig') for k,v in raw.items()};hoc=raw['components/privacy-page.tsx'];hoc_mode=mode(hoc,HOC)
    routes=set(re.findall(r"['\"]pages/([a-z-]+)/index['\"]",texts['app.config.ts']))
    info={}
    for name,h in PAGES.items():
        p='pages/'+name+'/index.tsx';info[name]={**page_check(texts[p]),'sha256':sha(raw[p]),'main_blob_match':mode(raw[p],h)}
    storage=scan(texts);unexpected=[x for x in storage if not x['expected_auth_module']]
    auth_symbols={x['symbol'] for x in storage if x['expected_auth_module']}
    checks={'ROUTE_SET_MATCH':routes==set(PAGES),'HOC_MAIN_BLOB_MATCH':hoc_mode!='DIFFERENT_REVIEW','EIGHT_BUSINESS_PAGES_WRAPPED_AND_GUARDED':all(info[x]['wrapped'] and info[x]['guard_calls']>0 for x in PAGES if x!=DEMO),'DEMO_PAGE_EXACT_REFERENCE':info[DEMO]['main_blob_match']!='DIFFERENT_REVIEW' and not info[DEMO]['wrapped'],'NO_UNEXPECTED_EXPLICIT_PERSISTENCE_SYMBOLS':not unexpected,'AUTH_STORAGE_SYMBOLS_PRESENT':auth_symbols==AUTH_METHODS}
    print('[#####################---------] 70% | Source inventory and static predicates evaluated',flush=True)
    need(all((src/k).read_bytes()==b for k,b in raw.items()),'SOURCE_DRIFT_DURING_SCAN');need(verify_prior(runs)==n,'EVIDENCE_DRIFT')
    ok=all(checks.values());out=runs/('B5_2E5D_PAGE_CACHE_AUDIT_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);out.mkdir()
    r={'STATUS':'PASS' if ok else 'REVIEW_REQUIRED','SCOPE':'STATIC_PAGE_AND_EXPLICIT_PERSISTENCE_INVENTORY_ONLY','SELF_TEST':t,'PRIOR_EVIDENCE_HASHES':f'{n}/{n} PASS','ASYNC_MOCK':'14/14 RECORDED_PASS','SERVICE_PINS':'4/4 PASS','SOURCE_PATH':str(STAGE),'SOURCE_FILES_SCANNED':len(raw),'PAGE_INVENTORY':info,'HOC_MAIN_BLOB_MATCH':hoc_mode,'STORAGE_SYMBOLS':storage,'UNEXPECTED_STORAGE_SYMBOLS':unexpected,'STATIC_CHECKS':checks,'STATIC_CHECKS_PASSED':f'{sum(checks.values())}/{len(checks)}','PAGE_PROVENANCE_LIMIT':'PAGES_HASHED_AT_SCAN; MAIN_BLOB_DIFFERENCES_RECORDED_NOT_INDEPENDENTLY_D1_PINNED','REAL_REACT_RENDER':'NOT_TESTED','REAL_DEVICE_STORAGE':'NOT_TESTED','REAL_DEVICE_ASYNC_TIMING':'NOT_TESTED','DYNAMIC_STORAGE_AND_NATIVE_CACHE':'NOT_PROVEN','DB_WRITES':'NO','REAL_NETWORK_REQUESTS':0,'APP_CODE_CHANGES':'NO','FORMAL_E5D_GATE_CREATED':'NO','RELEASE_GATE':'V1_NO_GO','EVIDENCE_PATH':str(out),'EXIT_CODE':0 if ok else 1}
    data=(json.dumps(r,sort_keys=True,indent=2,ensure_ascii=True)+'\n').encode();p=out/'RESULTS.json';p.write_bytes(data);need(p.read_bytes()==data,'READBACK');r['RESULTS_SHA256']=sha(data)
    print('[##############################] 100% | Static page/cache audit finished',flush=True);report(r);return r['EXIT_CODE']
def report(r):
    print('===== B5.2E5D-PAGE-CACHE-AUDIT FINAL REPORT =====')
    for k,v in r.items():print(k+': '+json.dumps(v,ensure_ascii=True))
    print('===== END FINAL REPORT =====')
if __name__=='__main__':
    try:sys.exit(main())
    except Exception as e:
        report({'STATUS':'FAIL','ERROR_TYPE':type(e).__name__,'ERROR':str(e) if isinstance(e,RuntimeError) else 'LOCAL_READ_OR_SCHEMA_ERROR','DB_WRITES':'NO','REAL_NETWORK_REQUESTS':0,'APP_CODE_CHANGES':'NO','RELEASE_GATE':'V1_NO_GO','EXIT_CODE':1});sys.exit(1)
