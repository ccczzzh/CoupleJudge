"""Prepare and optionally publish redacted historical references as inert text.
Third-batch scope is pinned to the reviewed 434-entry inventory. Manual inspection required.
"""
import argparse, ast, collections, hashlib, json, os, re, stat, subprocess, sys, tempfile, threading, time, uuid
from pathlib import Path, PurePosixPath
from datetime import datetime
ROOT=Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
BASE='5838d275da1bb94042958bdd6844c45ec17bbbdd'
REVIEW='Main_Archive_Review_20261127_181218_81cf5441'
MANIFEST_SHA='fe28f71cfa5b48f5940d764906c0b1bb0d82ff3ce44d8c9b40eafd043c1feac4'
ALLOWED={'https://github.com/ccczzzh/couplejudge','https://github.com/ccczzzh/couplejudge.git','git@github.com:ccczzzh/couplejudge','git@github.com:ccczzzh/couplejudge.git','ssh://git@github.com/ccczzzh/couplejudge','ssh://git@github.com/ccczzzh/couplejudge.git'}
SUFFIXES={'.json','.md','.txt'}
PATTERNS={
 'PERSONAL_ID_FIELD':r'(?i)["\x27](?:user_id|openid|unionid|wechat_openid|session_id|session_key|access_token|refresh_token|phone_number|partner_a_id|partner_b_id|case_id|couple_id)["\x27]\s*:\s*["\x27][^"\x27\r\n]{4,}["\x27]',
 'PRIVATE_KEY':r'-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----',
 'KNOWN_TOKEN':r'\b(?:gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{20,}|AIza[A-Za-z0-9_-]{30,}|(?:AKIA|ASIA)[A-Z0-9]{16}|tskey-[A-Za-z0-9_-]{12,})\b',
 'CREDENTIAL_URL':r'(?i)\b(?:https?|mysql(?:\+pymysql)?|postgres(?:ql)?)://[^\s/"\x27:@]+:[^\s/"\x27@]+@',
 'BEARER':r'(?i)\bBearer\s+[A-Za-z0-9_\-]{20,}\b',
 'JWT':r'\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b',
 'SENSITIVE_ASSIGNMENT':r'(?i)["\x27]?(?:[a-z_]*?(?:secret|password|passwd|access_token|refresh_token|api_key|openid|session_key|token_hash|authorization))["\x27]?\s*[:=]\s*["\x27][^"\x27\r\n]{4,}["\x27]',
 'EMAIL':r'(?i)\b[A-Z0-9._%+\-]+@[A-Z0-9.\-]+\.[A-Z]{2,}\b',
 'LOCAL_PATH':r'(?i)(?:[A-Z]:[\\/]|/home/|/Users/)',
 'PRIVATE_ENDPOINT':r'(?i)\b(?:[a-z0-9-]+\.)+[a-z0-9-]+\.ts\.net\b',
 'APPID':r'\bwx[0-9a-fA-F]{16}\b',
 'RUNTIME_EVIDENCE':r'(?i)(?:FINAL REPORT|"(?:user_id|wechat_openid|access_token|case_id|partner_a_id|partner_b_id)"\s*:\s*"[0-9a-z_-]{12,}")',
 'LONG_ENCODED_LITERAL':r'["\x27][A-Za-z0-9+/=_-]{160,}["\x27]',
 'PRIVATE_IP':r'\b(?:10\.(?:\d{1,3}\.){2}\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b',
}
SCAN={k:re.compile(v) for k,v in PATTERNS.items()}
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def path_ok(rel):
 return isinstance(rel,str) and bool(rel) and all(p and p not in ('.','..') and p.rstrip(' .')==p and not p.lower().startswith('.git') and not any(ord(c)<32 or c in '<>:"\\|?*' for c in p) and not re.fullmatch(r'(?i)(?:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?',p) for p in rel.split('/'))
def safe_dir(p):
 s=p.lstat();need(stat.S_ISDIR(s.st_mode) and not stat.S_ISLNK(s.st_mode) and not(getattr(s,'st_file_attributes',0)&0x400),'Unsafe directory')
def safe_file(root,rel):
 need(path_ok(rel),'Unsafe path');safe_dir(root);p=root
 for part in rel.split('/')[:-1]:p=p/part;safe_dir(p)
 p=p/rel.split('/')[-1];s=p.lstat();need(stat.S_ISREG(s.st_mode) and not stat.S_ISLNK(s.st_mode) and not(getattr(s,'st_file_attributes',0)&0x400),'Unsafe file');return p
def read_exact(root,row):
 p=safe_file(root,row['path']);need(0<=row['bytes']<=2*1024*1024 and p.stat().st_size==row['bytes'],'Source size mismatch');b=p.read_bytes();need(len(b)==row['bytes'] and sha(b)==row['sha256'],'Source digest mismatch');return b
def eligible(x):
 return x['result']=='MANUAL_CONTENT_REVIEW'
def allowed_source(x):
 p=x['path']; suffix=PurePosixPath(p).suffix.lower()
 if not path_ok(p):return False
 if any(v in p.casefold().split('/') for v in ('local-private','.env','.git','credentials','secrets','node_modules')):return False
 if set(x['flags']) & {'CREDENTIAL_URL','SENSITIVE_ASSIGNMENT'}:return False
 if x['category']=='CODE_REVIEW':return suffix in {'.py','.ps1'} and p.startswith(('Development/Patches/','Development/Tools/','Development/Review/','Testing/Scripts/'))
 return x['category']=='DOCUMENT_REVIEW' and suffix in {'.md','.txt'} and p.startswith(('Development/Review/','Development/Downloads_Archive/Documents/')) and 'RUNTIME_OR_USER_EVIDENCE' not in x['flags']
# The archived copy is inert text, not a runnable or equivalent script.
ROOT_PATTERN=re.compile(r'(?i)E:[\\/]+Code[\\/]+Unity Hub[\\/]+Code[\\/]+CoupleJudge(?:-[A-Za-z0-9_-]+)?')
USER_PATTERN=re.compile(r'(?i)[A-Z]:[\\/]+Users[\\/]+[A-Za-z0-9_. -]+')
def redact(b,suffix):
 try:s=b.decode('utf-8-sig')
 except UnicodeError:return None,['ENCODING'],{}
 if '\0' in s:return None,['NUL'],{}
 # Never attempt to salvage suspect credential-bearing or personal-ID content.
 hard=set(SCAN)-{'LOCAL_PATH','EMAIL','APPID','PRIVATE_ENDPOINT','RUNTIME_EVIDENCE'}
 f=sorted(k for k in hard if SCAN[k].search(s))
 if f:return None,f,{}
 if suffix not in {'.py','.ps1'} and SCAN['RUNTIME_EVIDENCE'].search(s):return None,['RUNTIME_EVIDENCE'],{}
 changes={}
 for label,pat,repl in [('PROJECT_PATH',ROOT_PATTERN,'<PROJECT_ROOT>'),('USER_PATH',USER_PATTERN,'<USER_HOME>'),('EMAIL',SCAN['EMAIL'],'<EMAIL_REDACTED>'),('APPID',SCAN['APPID'],'<APPID_REDACTED>'),('PRIVATE_ENDPOINT',SCAN['PRIVATE_ENDPOINT'],'<PRIVATE_ENDPOINT_REDACTED>')]:
  s,n=pat.subn(repl,s)
  if n:changes[label]=n
 # A literal FINAL REPORT heading in a script is not by itself private user data;
 # personal ID fields are separately blocked above. Other paths are held.
 f=sorted(k for k,p in SCAN.items() if k!='RUNTIME_EVIDENCE' and p.search(s))
 if f:return None,f,changes
 return (s.encode('utf-8') if changes else b),[],changes
def group(rows):
 groups={}
 for x in rows:
  if eligible(x):groups.setdefault(x['sha256'],[]).append(x)
 return groups

def git(root,*args,index=None,data=None):
 env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')};env.update(GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0')
 if index is not None:env['GIT_INDEX_FILE']=str(index)
 r=subprocess.run(['git','-c','core.longpaths=true','-c','core.fsmonitor=false',*args],cwd=root,env=env,input=data,capture_output=True,timeout=180)
 need(r.returncode==0,'Git failed: '+args[0]);return r.stdout

def remote(root):
 for a in [('remote','get-url','--all','origin'),('remote','get-url','--push','--all','origin')]:
  u=git(root,*a).decode().strip().splitlines();need(len(u)==1 and u[0].lower() in ALLOWED,'Wrong remote')
 v=git(root,'ls-remote','--refs','origin','refs/heads/main').decode().strip();need(v==BASE+'\trefs/heads/main','Remote main changed')
def diff_exact(root,commit,paths):
 raw=git(root,'diff-tree','--no-commit-id','--name-status','--no-renames','-r','-z',BASE,commit).split(b'\0');need(raw[-1]==b'','Bad diff');raw=raw[:-1];need(len(raw)%2==0,'Bad diff pairs');return len(raw)==2*len(paths) and all(raw[i]==b'A' for i in range(0,len(raw),2)) and {raw[i].decode('utf-8') for i in range(1,len(raw),2)}==set(paths)
def selftest():
 row={'path':'Development/Patches/a.py','category':'CODE_REVIEW','result':'MANUAL_CONTENT_REVIEW','flags':['LOCAL_PATH'],'sha256':sha(b'abc'),'bytes':3}
 orig=b'root = r"E:\\Code\\Unity Hub\\Code\\CoupleJudge"\nprint("FINAL REPORT")\n'
 r,f,c=redact(orig,'.py');out={'ELIGIBLE':eligible(row),'SOURCE_ALLOWED':allowed_source(row),'PRIVATE_REJECT':not allowed_source(dict(row,path='docs/local-private/a.py')),'EVIDENCE_REJECT':not allowed_source(dict(row,path='Testing/Evidence/a.py')),'SECRET_FLAG_REJECT':not allowed_source(dict(row,flags=['CREDENTIAL_URL'])),'TRAVERSAL_REJECT':not path_ok('../a.py'),'WINDOWS_DEVICE_REJECT':not path_ok('x/CON.py'),'UNICODE_PATH':path_ok('Testing/Scripts/中文.py'),'DUPLICATE_GROUP':len(group([row,dict(row,path='Development/Patches/b.py')]))==1,'ROOT_REDACT':r is not None and b'<PROJECT_ROOT>' in r and not f and c.get('PROJECT_PATH')==1,'CLEAN_EXACT':redact(b'print(1)\n','.py')[0]==b'print(1)\n','SECRET_REJECT':redact(('x="ghp_'+'a'*32+'"').encode(),'.py')[0] is None,'PERSONAL_ID_REJECT':redact(b'{"user_id":"synthetic-identifier"}', '.py')[0] is None,'UNKNOWN_PATH_HELD':redact(b'x="D:/unknown"','.py')[0] is None,'REPORT_HELD':redact(b'FINAL REPORT','.md')[0] is None,'NUL_REJECT':redact(b'a\0b','.py')[0] is None,'EMAIL_REDACT':redact(b'x="test@example.com"','.py')[0]==b'x="<EMAIL_REDACTED>"','APPID_REDACT':b'<APPID_REDACTED>' in redact(b'x="wx0123456789abcdef"','.py')[0]}
 with tempfile.TemporaryDirectory() as td:
  p=Path(td);(p/'Development'/'Patches').mkdir(parents=True);(p/row['path']).write_bytes(b'abc');out['EXACT_READ']=read_exact(p,row)==b'abc'
  try:read_exact(p,dict(row,sha256='0'*64));out['HASH_REJECT']=False
  except RuntimeError:out['HASH_REJECT']=True
 need(all(out.values()),'Self-test failed');return out

def main():
 a=argparse.ArgumentParser();a.add_argument('--self-test',action='store_true');opt=a.parse_args();checks=selftest()
 if opt.self_test:print(json.dumps(checks));return 0
 root=ROOT;safe_dir(root);safe_dir(root/'Testing');safe_dir(root/'Testing'/'Runs');ev=root/'Testing'/'Runs'/('Main_Archive_Batch03_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);ev.mkdir();start=time.monotonic();stop=threading.Event();stage=['Starting'];report={'STATUS':'FAIL','SELF_TEST':checks,'EVIDENCE_PATH':str(ev),'REMOTE_PUSH':'NO','RELEASE_GATE':'V1_NO_GO'}
 def progress(p,s):stage[0]=s;print(f'[{"#"*(p//5):<20}] {p}% | {s} | {time.monotonic()-start:.1f}s',flush=True)
 def heartbeat():
  while not stop.wait(5):print(f'Working | {stage[0]} | {time.monotonic()-start:.1f}s',flush=True)
 t=threading.Thread(target=heartbeat,daemon=True);t.start()
 def save(name,obj): (ev/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf-8')
 try:
  progress(5,'Checking pinned manifest and main')
  raw=safe_file(root,f'Testing/Runs/{REVIEW}/ARCHIVE_CONTENT_REVIEW.json').read_bytes();need(sha(raw)==MANIFEST_SHA,'Manifest hash differs from reviewed upload');rows=json.loads(raw.decode('utf-8-sig'));need(len(rows)==434 and len({x['path'].casefold() for x in rows})==434,'Manifest entry count');groups=group(rows);need(sum(map(len,groups.values()))==162 and len(groups)==140,'Selection count differs')
  need(Path(git(root,'rev-parse','--show-toplevel').decode().strip()).resolve()==root.resolve(),'Wrong Git root');remote(root);head=git(root,'rev-parse','HEAD');status=git(root,'status','--porcelain=v1','-z','--untracked-files=no');need(not status,'Tracked local changes: stop')
  prefix='archive/development/2026-11-27_batch03';need(not git(root,'ls-tree','-r','--name-only',BASE,'--',prefix),'Archive destination already exists')
  progress(15,'Preparing inert reviewed and redacted copies');preview=ev/'PREVIEW';preview.mkdir();approved={};held=[];local_map=[]
  for n,(h,items) in enumerate(sorted(groups.items()),1):
   try:
    if not all(allowed_source(x) for x in items):held.append({'sha256':h,'paths':[z['path'] for z in items],'reason':['SCOPE_OR_PRIOR_SENSITIVE_FLAG']});continue
    for x in items:b=read_exact(root,x)
    x=items[0];suffix=PurePosixPath(x['path']).suffix.lower();out,f,changes=redact(b,suffix)
    if f:held.append({'sha256':h,'paths':[z['path'] for z in items],'reason':f});continue
    name=re.sub(r'[^A-Za-z0-9_.-]','_',PurePosixPath(x['path']).name)
    dest=f'{prefix}/references/{h[:16]}/{name}.txt';need(path_ok(dest),'Unsafe destination');need(dest not in approved,'Destination collision')
    q=preview/dest;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(out);approved[dest]=sha(out);local_map.append({'archive_path':dest,'sha256':sha(out),'original_sha256':h,'bytes':len(out),'original_bytes':len(b),'redactions':changes,'mode':'REDACTED_INERT_REFERENCE' if changes else 'EXACT_INERT_REFERENCE','original_paths':[z['path'] for z in items]})
   except (OSError,RuntimeError) as e:held.append({'sha256':h,'paths':[z['path'] for z in items],'reason':['INPUT_OR_PATH_CHECK_FAILED']})
   finally:
    if n%5==0 or n==len(groups):progress(15+int(55*n/len(groups)),f'Historical reference {n}/{len(groups)}')
  save('LOCAL_REVIEW_MAP.json',local_map);save('HELD.json',held)
  # Index contains only relative names of included source entries, never flagged entries.
  idx=preview/prefix/'INDEX.json';idx.parent.mkdir(parents=True,exist_ok=True);idx.write_text(json.dumps({'base':BASE,'scope':'Historical references; redacted copies are not byte-equivalent or runnable; not release approval','files':local_map},indent=2,ensure_ascii=False),encoding='utf-8');approved[f'{prefix}/INDEX.json']=sha(idx.read_bytes())
  rd=preview/prefix/'README.md';rd.write_text('# Historical development reference archive — batch 03\n\nThese are historical references, not current release approval. Redacted references are not byte-equivalent and must not be executed. Original files remain local. The `.txt` suffix is intentional. Historical reports are not independent confirmation of present behavior. The index maps retained contents to original relative locations. Automated screening is not a guarantee of secret absence. V1 release remains NO-GO.\n',encoding='utf-8');approved[f'{prefix}/README.md']=sha(rd.read_bytes())
  save('PREVIEW_SHA256.json',approved);report.update(CANDIDATE_ENTRIES=162,UNIQUE_CANDIDATES=140,PREVIEW_REFERENCE_FILES=len(local_map),EXACT_REFERENCES=sum(not x["redactions"] for x in local_map),REDACTED_REFERENCES=sum(bool(x["redactions"]) for x in local_map),ORIGINAL_PATHS_MAPPED=sum(len(x["original_paths"]) for x in local_map),HELD_UNIQUE=len(held),HELD_ENTRIES=sum(len(x["paths"]) for x in held),PREVIEW_PATH=str(preview),MANIFEST_SHA256=MANIFEST_SHA,REVIEW_SCOPE='AUTOMATED_TRIAGE_AND_REDACTION; HUMAN_CONTENT_REVIEW_REQUIRED')
  progress(75,'Awaiting optional manual archive approval');print('Preview folder:',preview,flush=True);print('Inspect all reference copies and INDEX.json for remaining sensitive content. Redacted copies are not originals. Excluded files remain local. If you approve every preview file and confirm no external auto-deploy, type PUBLISH REVIEWED REDACTED ARCHIVE; otherwise press Enter to keep preview only.',flush=True)
  if input().strip()!='PUBLISH REVIEWED REDACTED ARCHIVE':report['STATUS']='PREVIEW_READY_NOT_PUBLISHED';return 0
  need(local_map,'No reference files approved');remote(root);need(git(root,'rev-parse','HEAD')==head and git(root,'status','--porcelain=v1','-z','--untracked-files=no')==status,'Local tracked state changed')
  progress(82,'Verifying approved preview bytes and preparing isolated Git index')
  # No checkout, no staging in the user's index. Raw blobs bypass line-ending filters.
  index=ev/'archive.index';need(not index.exists(),'Index already exists');git(root,'read-tree',BASE,index=index)
  for dest,h in approved.items():
   b=safe_file(preview,dest).read_bytes();need(sha(b)==h,'Preview changed after preparation');oid=git(root,'hash-object','-w','--stdin',data=b).decode().strip();git(root,'update-index','--add','--cacheinfo',f'100644,{oid},{dest}',index=index)
  tree=git(root,'write-tree',index=index).decode().strip();commit=git(root,'-c','commit.gpgsign=false','commit-tree',tree,'-p',BASE,'-m','archive: preserve reviewed historical redacted references batch 03').decode().strip();need(diff_exact(root,commit,approved),'Unexpected commit path changes')
  for dest,h in approved.items():need(sha(git(root,'cat-file','blob',f'{commit}:{dest}'))==h,'Git blob differs')
  report.update(ARCHIVE_COMMIT=commit,ARCHIVE_TREE=tree,ADDED_FILES=len(approved),MODIFIED_FILES=0,DELETED_FILES=0)
  remote(root);progress(95,'Publishing exact archive commit without force');report['REMOTE_PUSH']='ATTEMPTED_VERIFY_REQUIRED';git(root,'push','origin',f'{commit}:refs/heads/main');actual=git(root,'ls-remote','--refs','origin','refs/heads/main').decode().strip();need(actual==commit+'\trefs/heads/main','Remote verification failed');report['REMOTE_PUSH']='VERIFIED';need(git(root,'rev-parse','HEAD')==head and git(root,'status','--porcelain=v1','-z','--untracked-files=no')==status,'Local tracked state changed');report['STATUS']='ARCHIVE_BATCH03_PUBLISHED';report['LOCAL_TRACKED_UNCHANGED']=True
 except Exception as e:report['ERROR_TYPE']=type(e).__name__;report['ERROR']=str(e) if isinstance(e,RuntimeError) else 'Stopped; inspect local evidence. Do not blindly rerun after a push attempt.'
 finally:
  stop.set();t.join(1);progress(100,'Archive preparation finished');report['ELAPSED_SECONDS']=round(time.monotonic()-start,2);report['EXIT_CODE']=int(report['STATUS']=='FAIL');save('FINAL_REPORT.json',report);print('===== MAIN ARCHIVE BATCH03 FINAL REPORT =====');print(json.dumps(report,indent=2,ensure_ascii=False));print('===== END FINAL REPORT =====')
 return report['EXIT_CODE']
if __name__=='__main__':sys.exit(main())
