"""Read-only local archive review, with new evidence only. No Git write/push.
Heuristic scanning is triage, not secret clearance or upload approval.
"""
import argparse, collections, hashlib, json, os, re, stat, subprocess, sys, tempfile, threading, time, uuid
from pathlib import Path, PurePosixPath
from datetime import datetime
ROOT=Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
RUN='Main_Sync_Review_20261127_180723_2e4d4b65'
B4='2629a28217bb3ff14bc64809ac3908a7afe1f718'
OLD='1dc533f86e8a5fd5a0bb6ab7ef500b8ad3227e77'
CATS={'CODE_REVIEW','DOCUMENT_REVIEW','OTHER_REVIEW'}
LIMIT=8*1024*1024
TEXT={'.py','.ps1','.bat','.cmd','.js','.cjs','.ts','.tsx','.cs','.sh','.sql','.css','.scss','.html','.md','.txt','.json','.yaml','.yml','.toml','.ini','.csv','.xml','.log'}
SECRET_NAME=re.compile(r'(?i)(^\.env(?:\.|$)|credential|secret|password|token|private[_. -]?key|^project\.private\.config|^id_rsa|^id_ed25519|\.(pem|key|pfx|p12|sqlite3?|db|dump)$)')
PATTERNS={
 'PRIVATE_KEY':r'-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----',
 'KNOWN_TOKEN_FORMAT':r'\b(?:gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{20,}|AIza[A-Za-z0-9_-]{30,}|AKIA[A-Z0-9]{16}|tskey-[A-Za-z0-9_-]{12,})\b',
 'CREDENTIAL_URL':r'(?i)\b(?:https?|mysql(?:\+pymysql)?|postgres(?:ql)?)://[^\s/"\x27:@]+:[^\s/"\x27@]+@',
 'BEARER_LITERAL':r'(?i)\bBearer\s+[A-Za-z0-9_\-]{30,}\b',
 'JWT':r'\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b',
 'SENSITIVE_ASSIGNMENT':r'(?i)["\x27]?(?:[a-z_]*?(?:secret|password|passwd|access_token|refresh_token|api_key|openid|session_key|token_hash))["\x27]?\s*[:=]\s*["\x27][^"\x27\r\n]{8,}["\x27]',
 'EMAIL':r'(?i)\b[A-Z0-9._%+\-]+@[A-Z0-9.\-]+\.[A-Z]{2,}\b',
 'LOCAL_PATH':r'(?i)(?:[A-Z]:[\\/]|/home/|/Users/)',
 'PRIVATE_ENDPOINT':r'(?i)\b(?:[a-z0-9-]+\.)+[a-z0-9-]+\.ts\.net\b',
 'APPID_LITERAL':r'\bwx[0-9a-fA-F]{16}\b',
 'RUNTIME_OR_USER_EVIDENCE':r'(?i)(?:FINAL REPORT|"(?:user_id|wechat_openid|access_token|case_id|partner_a_id|partner_b_id)"\s*:\s*"[0-9a-z_-]{12,}")',
}
COMPILED={k:re.compile(v) for k,v in PATTERNS.items()}
ALLOWED={'https://github.com/ccczzzh/couplejudge','https://github.com/ccczzzh/couplejudge.git','git@github.com:ccczzzh/couplejudge.git','git@github.com:ccczzzh/couplejudge','ssh://git@github.com/ccczzzh/couplejudge.git','ssh://git@github.com/ccczzzh/couplejudge'}
def need(b,m):
 if not b:raise RuntimeError(m)
def git(root,*args):
 env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')};env.update(GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0')
 p=subprocess.run(['git','-c','core.longpaths=true','-c','core.fsmonitor=false',*args],cwd=root,env=env,capture_output=True,timeout=90)
 need(p.returncode==0,'Git operation failed: '+args[0]);return p.stdout

def safe_path(root,rel):
 need(isinstance(rel,str) and '\\' not in rel and ':' not in rel and '\0' not in rel,'Unsafe path')
 parts=rel.split('/');need(all(p and p not in ('.','..') and p.rstrip(' .')==p for p in parts),'Unsafe path component')
 p=root
 for part in parts:
  p=p/part;s=p.lstat();need(not stat.S_ISLNK(s.st_mode) and not (getattr(s,'st_file_attributes',0)&0x400),'Linked/reparse path')
 need(p.is_file(),'Not a regular file');return p

def read_text(data):
 if data.startswith((b'\xff\xfe',b'\xfe\xff')):s=data.decode('utf-16')
 else:s=data.decode('utf-8-sig')
 need('\0' not in s,'Binary NUL');return s

def flags(s):return sorted(k for k,p in COMPILED.items() if p.search(s))
def digest(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(('blob %d\0'%len(b)).encode()+b).hexdigest()
def classify(rel,data,known):
 h=digest(data)
 if blob(data) in known:return 'DUPLICATE_TRACKED_B4',[],h
 if PurePosixPath(rel).suffix.lower() not in TEXT:return 'MANUAL_BINARY_OR_FORMAT',[],h
 try:s=read_text(data)
 except (UnicodeError,RuntimeError):return 'MANUAL_BINARY_OR_ENCODING',[],h
 f=flags(s)
 return ('MANUAL_CONTENT_REVIEW' if f else 'TEXT_CANDIDATE_NOT_APPROVED'),f,h

def tests():
 with tempfile.TemporaryDirectory() as tmp:
  p=Path(tmp);(p/'a.py').write_bytes(b'print(1)');out={}
  out['REGULAR']=safe_path(p,'a.py')==p/'a.py'
  for label,path in [('TRAVERSAL','../a.py'),('ABSOLUTE','/a.py'),('DRIVE','C:/a.py'),('BACKSLASH','x\\a.py')]:
   try:safe_path(p,path);out[label]=False
   except (RuntimeError,OSError):out[label]=True
  out.update(DUPLICATE=classify('a.py',b'print(1)',{blob(b'print(1)')})[0]=='DUPLICATE_TRACKED_B4', CLEAN=classify('a.py',b'print(1)',set())[0]=='TEXT_CANDIDATE_NOT_APPROVED', BINARY=classify('a.zip',b'PK',set())[0]=='MANUAL_BINARY_OR_FORMAT', NULL=classify('a.txt',b'a\0b',set())[0]=='MANUAL_BINARY_OR_ENCODING', SECRET='KNOWN_TOKEN_FORMAT' in flags('ghp_'+'x'*32), URL='CREDENTIAL_URL' in flags('mysql://u:p@host/db'), ASSIGNMENT='SENSITIVE_ASSIGNMENT' in flags('app_secret="sample-secret"'), EVIDENCE='RUNTIME_OR_USER_EVIDENCE' in flags('FINAL REPORT'), UTF16=read_text('test'.encode('utf-16'))=='test', SECRET_NAME=bool(SECRET_NAME.search('.env.production')), SAME_HASH=digest(b'a')==digest(b'a'), DIFF_HASH=digest(b'a')!=digest(b'b'))
 need(all(out.values()),'Self-test failure');return out

def main():
 a=argparse.ArgumentParser();a.add_argument('--self-test',action='store_true');opt=a.parse_args();selftest=tests()
 if opt.self_test:print(json.dumps(selftest));return 0
 root=ROOT;start=time.monotonic();need(root.is_dir(),'Missing root');need(Path(git(root,'rev-parse','--show-toplevel').decode().strip()).resolve()==root.resolve(),'Wrong Git root')
 base=root/'Testing'/'Runs';prior=base/RUN
 # Parent checks before evidence writes.
 for p in (root,root/'Testing',base,prior):
  s=p.lstat();need(p.is_dir() and not stat.S_ISLNK(s.st_mode) and not(getattr(s,'st_file_attributes',0)&0x400),'Unsafe evidence directory')
 ev=base/('Main_Archive_Review_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);ev.mkdir()
 report={'STATUS':'FAIL','SELF_TEST':selftest,'EVIDENCE_PATH':str(ev),'REMOTE_PUSH':'NO','LOCAL_STAGE_COMMIT':'NO','RELEASE_GATE':'V1_NO_GO'}
 stage=['Validating prior evidence'];stop=threading.Event()
 def beat():
  while not stop.wait(5):print(f'Working | {stage[0]} | {time.monotonic()-start:.1f}s',flush=True)
 t=threading.Thread(target=beat,daemon=True);t.start()
 def progress(n,s):stage[0]=s;print(f'[{"#"*(n//5):<20}] {n}% | {s} | {time.monotonic()-start:.1f}s',flush=True)
 def save(name,obj):
  with (ev/name).open('x',encoding='utf-8') as f:json.dump(obj,f,ensure_ascii=False,indent=2)
 try:
  progress(5,'Checking exact prior publication and inventory')
  old=json.loads(safe_path(prior,'FINAL_REPORT.json').read_text(encoding='utf-8'));inv=json.loads(safe_path(prior,'LOCAL_FILE_REVIEW.json').read_text(encoding='utf-8'))
  need(old['STATUS']=='B4_PUBLISHED_LOCAL_ARCHIVE_REVIEW_PENDING' and old['REMOTE_AFTER']['refs/heads/main']==B4 and old['EXIT_CODE']==0,'Prior publication evidence not accepted')
  need(isinstance(inv,list) and len({i['path'].casefold() for i in inv})==len(inv),'Duplicate inventory path')
  need(dict(collections.Counter(i['category'] for i in inv))==old['LOCAL_FILE_CATEGORIES'],'Inventory counts differ')
  items=[i for i in inv if i['category'] in CATS];need(len(items)==434,'Expected 434 prior review entries')
  for args in [('remote','get-url','--all','origin'),('remote','get-url','--push','--all','origin')]:
   v=git(root,*args).decode().strip().splitlines();need(len(v)==1 and v[0].lower() in ALLOWED,'Wrong remote')
  remote=git(root,'ls-remote','--refs','origin','refs/heads/main').decode().strip();need(remote==B4+'\trefs/heads/main','Remote main changed; stop')
  before=git(root,'status','--porcelain=v1','-z','--untracked-files=no');head=git(root,'rev-parse','HEAD').decode().strip();need(head in (OLD,B4) and not before,'Unexpected local tracked changes')
  progress(15,'Indexing exact published B4 Git blobs')
  known=set();paths={}
  for line in git(root,'ls-tree','-r','-z',B4).split(b'\0'):
   if not line:continue
   meta,path=line.split(b'\t',1);mode,kind,sha=meta.decode().split()
   if kind=='blob':known.add(sha);paths[path.decode('utf-8').casefold()]=sha
  report['PUBLISHED_BLOBS']=len(known);out=[];seen={};errors=0
  for n,i in enumerate(items,1):
   rel=i['path'];row={'path':rel,'category':i['category'],'inventory_bytes':i['bytes']}
   try:
    p=safe_path(root,rel);size=p.stat().st_size;row['bytes']=size
    if any(SECRET_NAME.search(x) for x in rel.split('/')):row['result']='SENSITIVE_LOCAL_ONLY'
    elif size!=i['bytes']:row['result']='CHANGED_SINCE_INVENTORY'
    elif size>LIMIT:row['result']='MANUAL_LARGE_FILE'
    else:
     with p.open('rb') as f:data=f.read(LIMIT+1)
     need(len(data)==size and p.stat().st_size==size,'Changed while reading')
     kind,f,h=classify(rel,data,known);row.update(result=kind,flags=f,sha256=h)
     if rel.casefold() in paths and blob(data)!=paths[rel.casefold()]:row['result']='MANUAL_PATH_CONFLICT'
     if h in seen:row['duplicate_local_of']=seen[h]
     else:seen[h]=rel
   except (OSError,RuntimeError,UnicodeError):row['result']='MISSING_UNSAFE_OR_CHANGED';errors+=1
   out.append(row)
   if n%20==0 or n==len(items):progress(15+int(70*n/len(items)),f'Content review {n}/{len(items)}')
  progress(90,'Saving review metadata and checking preservation')
  save('ARCHIVE_CONTENT_REVIEW.json',out)
  counts=dict(collections.Counter(x['result'] for x in out));flagcounts=dict(collections.Counter(f for x in out for f in x.get('flags',[])))
  need(git(root,'status','--porcelain=v1','-z','--untracked-files=no')==before and git(root,'rev-parse','HEAD').decode().strip()==head,'Local tracked state changed')
  need(git(root,'ls-remote','--refs','origin','refs/heads/main').decode().strip()==remote,'Remote changed during review')
  report.update(STATUS='REVIEW_COMPLETE_WITH_UNREADABLE_ITEMS' if errors else 'REVIEW_COMPLETE',REVIEWED=len(out),RESULT_COUNTS=counts,FLAG_COUNTS=flagcounts,LOCAL_DUPLICATE_ENTRIES=sum('duplicate_local_of' in x for x in out),ERRORS=errors,LOCAL_HEAD=head,REMOTE_MAIN=B4,LOCAL_TRACKED_UNCHANGED=True,CONTENT_UPLOADED='NO',SECRET_SCAN='HEURISTIC_TRIAGE_ONLY',INVENTORY_SCOPE='EXACT_PRIOR_434_ENTRIES; NO_SKIPPED_SUBTREES',NEXT='REVIEW_MANIFEST_AND_PREPARE_APPROVED_ARCHIVE')
 except Exception as e:report['ERROR_TYPE']=type(e).__name__;report['ERROR']='Review stopped; inspect local inputs and gate. No content was uploaded.'
 finally:
  stop.set();t.join(1);progress(100,'Archive review finished');report['ELAPSED_SECONDS']=round(time.monotonic()-start,2);report['EXIT_CODE']=int(report['STATUS']=='FAIL');save('FINAL_REPORT.json',report);print('===== MAIN ARCHIVE REVIEW FINAL REPORT =====');print(json.dumps(report,indent=2,ensure_ascii=False));print('===== END FINAL REPORT =====')
 return report['EXIT_CODE']
if __name__=='__main__':sys.exit(main())
