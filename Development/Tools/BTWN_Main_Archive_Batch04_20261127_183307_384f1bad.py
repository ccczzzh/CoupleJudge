"""Prepare and optionally publish redacted historical references as inert text.
Fourth batch: inspect ZIP text members without extracting or uploading raw packages.
"""
import io, zipfile, argparse, ast, collections, hashlib, json, os, re, stat, subprocess, sys, tempfile, threading, time, uuid
from pathlib import Path, PurePosixPath
from datetime import datetime
ROOT=Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
BASE='87af030a99241259e98172ee3911217614e70f91'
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
 return x['result']=='MANUAL_BINARY_OR_FORMAT'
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
TEXT_EXT={'.py','.ts','.tsx','.js','.cjs','.scss','.css','.md','.txt','.json','.sql','.ini','.cfg','.toml','.yaml','.yml','.conf','.diff','.patch','.ps1','.sh'}
def package_allowed(x):
 return path_ok(x['path']) and x['path'].startswith(('Development/Patches/','Development/Review/')) and PurePosixPath(x['path']).suffix.lower() in {'.zip','.diff'}
def member_allowed(name):
 return path_ok(name) and len(name)<240 and bool(re.fullmatch(r'[A-Za-z0-9_./ -]+',name)) and not any(v.startswith('.') or v in {'local-private','credentials','secrets','node_modules','dist','__pycache__','venv'} for v in name.casefold().split('/')) and not re.search(r'(?i)(?:credential|secret|private|token|session|\.env|password|\.pem|\.key)',PurePosixPath(name).name) and PurePosixPath(name).suffix.lower() in TEXT_EXT

def inspect_text(b,name):
 if len(b)>2*1024*1024:return 'SIZE_LIMIT'
 try:s=b.decode('utf-8-sig')
 except UnicodeError:return 'ENCODING'
 if any(ord(c)<32 and c not in '\r\n\t' for c in s):return 'CONTROL_BYTES'
 hits=sorted(k for k,v in SCAN.items() if v.search(s))
 # A source runner may contain the report heading, but hold rather than guess.
 if hits:return '+'.join(hits)
 if re.search(r'(?i)\b(?:session_key|access_token|refresh_token|app_secret|openid|unionid)\b\s*[:=]\s*["\x27][^"\x27]+',s):return 'SENSITIVE_LITERAL'
 if PurePosixPath(name).suffix.lower()=='.py':
  try:ast.parse(s)
  except SyntaxError:return 'SYNTAX'
 return None

def inspect_package(b,name):
 if name.lower().endswith('.diff'):
  f=inspect_text(b,name);return ([(name,b)] if not f else []), ([(name,f)] if f else [])
 out=[];held=[]
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  infos=z.infolist();need(len(infos)<=1000,'ZIP entry limit');need(sum(i.file_size for i in infos)<=20*1024*1024,'ZIP expansion limit')
  seen=set()
  for i in infos:
   n=i.filename.rstrip('/');need(path_ok(n) and n.casefold() not in seen,'Unsafe or duplicate ZIP path');seen.add(n.casefold())
   mode=(i.external_attr>>16)&0o170000
   need(mode in (0,0o100000,0o040000) and not (i.flag_bits&1),'ZIP link/special/encrypted member')
   if i.is_dir():continue
   if not member_allowed(n) or i.file_size>2*1024*1024 or i.file_size>max(1,i.compress_size)*250:
    held.append((n,'MEMBER_SCOPE_OR_LIMIT'));continue
   with z.open(i) as f:raw=f.read(2*1024*1024+1)
   need(len(raw)==i.file_size,'ZIP member length mismatch');why=inspect_text(raw,n)
   if why:held.append((n,why))
   else:out.append((n,raw))
 return out,held

def selftest():
 def fixture(items):
  buf=io.BytesIO()
  with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED) as z:
   for n,b in items:z.writestr(n,b)
  return buf.getvalue()
 def rejects(items):
  try:inspect_package(fixture(items),'a.zip');return False
  except RuntimeError:return True
 out,held=inspect_package(fixture([('src/a.py',b'print(1)\n'),('src/a.png',b'abc')]),'a.zip')
 checks={'ZIP_TEXT':out==[('src/a.py',b'print(1)\n')],'ZIP_BINARY_HELD':held==[('src/a.png','MEMBER_SCOPE_OR_LIMIT')],'ZIP_TRAVERSAL':rejects([('../a.py',b'x')]),'ZIP_CASE_COLLISION':rejects([('A.py',b'x'),('a.py',b'x')]),'PRIVATE_PATH':not member_allowed('local-private/a.txt'),'SECRET_NAME':not member_allowed('src/credentials.json'),'DIFF_TEXT':inspect_package(b'diff --git a/a b/a\n','a.diff')[0]!=[],'SECRET_TEXT':inspect_text(('x="ghp_'+'a'*32+'"').encode(),'a.py') is not None,'BAD_PYTHON':inspect_text(b'def :','a.py')=='SYNTAX','CONTROL':inspect_text(b'a\0b','a.txt')=='CONTROL_BYTES','LOCAL_PATH':inspect_text(b'x="D:/private"','a.txt') is not None,'HUSKY_EXCLUDED':not package_allowed({'path':'frontend/.husky/_/h'}),'NO_RAW_ZIP':all(isinstance(b,bytes) and n.endswith('.py') for n,b in out)}
 need(all(checks.values()),'Self-test failed');return checks

def main():
 a=argparse.ArgumentParser();a.add_argument('--self-test',action='store_true');opt=a.parse_args();checks=selftest()
 if opt.self_test:print(json.dumps(checks));return 0
 root=ROOT;safe_dir(root);safe_dir(root/'Testing');safe_dir(root/'Testing'/'Runs');ev=root/'Testing'/'Runs'/('Main_Archive_Batch04_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);ev.mkdir();start=time.monotonic();stop=threading.Event();stage=['Starting'];report={'STATUS':'FAIL','SELF_TEST':checks,'EVIDENCE_PATH':str(ev),'REMOTE_PUSH':'NO','RELEASE_GATE':'V1_NO_GO'}
 def progress(p,s):stage[0]=s;print(f'[{"#"*(p//5):<20}] {p}% | {s} | {time.monotonic()-start:.1f}s',flush=True)
 def heartbeat():
  while not stop.wait(5):print(f'Working | {stage[0]} | {time.monotonic()-start:.1f}s',flush=True)
 t=threading.Thread(target=heartbeat,daemon=True);t.start()
 def save(name,obj): (ev/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf-8')
 try:
  progress(5,'Checking pinned manifest and main')
  raw=safe_file(root,f'Testing/Runs/{REVIEW}/ARCHIVE_CONTENT_REVIEW.json').read_bytes();need(sha(raw)==MANIFEST_SHA,'Manifest hash differs from reviewed upload');rows=json.loads(raw.decode('utf-8-sig'));need(len(rows)==434 and len({x['path'].casefold() for x in rows})==434,'Manifest entry count');groups=group(rows);need(sum(map(len,groups.values()))==32 and len(groups)==16,'Selection count differs')
  need(Path(git(root,'rev-parse','--show-toplevel').decode().strip()).resolve()==root.resolve(),'Wrong Git root');remote(root);head=git(root,'rev-parse','HEAD');status=git(root,'status','--porcelain=v1','-z','--untracked-files=no');need(not status,'Tracked local changes: stop')
  prefix='archive/development/2026-11-27_batch04';need(not git(root,'ls-tree','-r','--name-only',BASE,'--',prefix),'Archive destination already exists')
  progress(15,'Inspecting ZIP members and text diffs');preview=ev/'PREVIEW';preview.mkdir();approved={};held=[];local_map=[];packages=[];mapped=0;member_seen={}
  for n,(h,items) in enumerate(sorted(groups.items()),1):
   try:
    if not all(package_allowed(x) for x in items):held.append({'sha256':h,'paths':[z['path'] for z in items],'reason':'GENERATED_OR_PRIVATE_SCOPE'});continue
    for x in items:b=read_exact(root,x)
    x=items[0];members,blocked=inspect_package(b,PurePosixPath(x['path']).name)
    paths=[]
    for name,raw in members:
     digest=sha(raw)
     if digest not in member_seen:
      basename=PurePosixPath(name).name;dest=f'{prefix}/references/{digest[:16]}/{basename}.txt';need(path_ok(dest) and dest not in approved,'Unsafe or duplicate destination')
      q=preview/dest;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(raw);approved[dest]=digest;member_seen[digest]=dest;local_map.append({'archive_path':dest,'sha256':digest,'bytes':len(raw)})
     paths.append({'member':name,'archive_path':member_seen[digest],'sha256':digest})
    if paths:packages.append({'original_paths':[z['path'] for z in items],'original_sha256':h,'original_bytes':len(b),'scope':'EXACT_DIFF_TEXT' if x['path'].endswith('.diff') else 'ZIP_TEXT_MEMBERS_ONLY_NOT_ORIGINAL_PACKAGE','members':paths,'held_member_count':len(blocked)})
    if x['path'].endswith('.diff') and paths:mapped+=len(items)
    if blocked or not paths:held.append({'sha256':h,'paths':[z['path'] for z in items],'blocked_members':blocked,'reason':'PARTIAL_OR_HELD'})
   except (OSError,RuntimeError,zipfile.BadZipFile,NotImplementedError,ValueError) as e:held.append({'sha256':h,'paths':[z['path'] for z in items],'reason':'PACKAGE_VALIDATION_FAILED','type':type(e).__name__})
   finally:progress(15+int(55*n/len(groups)),f'Historical package group {n}/{len(groups)}')
  save('LOCAL_PACKAGE_MAP.json',packages);save('HELD.json',held)
  idx=preview/prefix/'INDEX.json';idx.parent.mkdir(parents=True,exist_ok=True);idx.write_text(json.dumps({'base':BASE,'scope':'Exact inspected text member copies only; original ZIP containers are local; not release approval','files':local_map,'packages':packages},indent=2,ensure_ascii=False),encoding='utf-8');approved[f'{prefix}/INDEX.json']=sha(idx.read_bytes())
  rd=preview/prefix/'README.md';rd.write_text('# Historical package reference archive — batch 04\n\nOnly screened text members and diffs are archived as inert text. No original ZIP, binary, executable or generated hook is uploaded. Original packages remain local; member copies do not constitute full ZIP backups. Some members are held. Do not execute historical files. V1 release remains NO-GO.\n',encoding='utf-8');approved[f'{prefix}/README.md']=sha(rd.read_bytes())
  save('PREVIEW_SHA256.json',approved);report.update(CANDIDATE_ENTRIES=32,UNIQUE_CANDIDATES=16,PROJECT_PACKAGE_OR_DIFF_ENTRIES=sum(len(v) for v in groups.values() if all(package_allowed(x) for x in v)),PREVIEW_REFERENCE_FILES=len(local_map),PACKAGES_WITH_REFERENCES=len(packages),EXACT_DIFF_ENTRIES_MAPPED=mapped,RAW_ZIP_UPLOADED='NO',HELD_GROUPS=len(held),PREVIEW_PATH=str(preview),MANIFEST_SHA256=MANIFEST_SHA,REVIEW_SCOPE='ZIP_TEXT_MEMBERS_ONLY_AND_EXACT_DIFF; HUMAN_CONTENT_REVIEW_REQUIRED')
  progress(75,'Awaiting optional manual archive approval');print('Preview folder:',preview,flush=True);print('Inspect all reference copies and INDEX.json for remaining sensitive content. ZIP containers are not included. Excluded files remain local. If you approve every preview file and confirm no external auto-deploy, type PUBLISH REVIEWED PACKAGE REFERENCES; otherwise press Enter to keep preview only.',flush=True)
  if input().strip()!='PUBLISH REVIEWED PACKAGE REFERENCES':report['STATUS']='PREVIEW_READY_NOT_PUBLISHED';return 0
  need(local_map,'No reference files approved');remote(root);need(git(root,'rev-parse','HEAD')==head and git(root,'status','--porcelain=v1','-z','--untracked-files=no')==status,'Local tracked state changed')
  progress(82,'Verifying approved preview bytes and preparing isolated Git index')
  # No checkout, no staging in the user's index. Raw blobs bypass line-ending filters.
  index=ev/'archive.index';need(not index.exists(),'Index already exists');git(root,'read-tree',BASE,index=index)
  for dest,h in approved.items():
   b=safe_file(preview,dest).read_bytes();need(sha(b)==h,'Preview changed after preparation');oid=git(root,'hash-object','-w','--stdin',data=b).decode().strip();git(root,'update-index','--add','--cacheinfo',f'100644,{oid},{dest}',index=index)
  tree=git(root,'write-tree',index=index).decode().strip();commit=git(root,'-c','commit.gpgsign=false','commit-tree',tree,'-p',BASE,'-m','archive: preserve reviewed package text references batch 04').decode().strip();need(diff_exact(root,commit,approved),'Unexpected commit path changes')
  for dest,h in approved.items():need(sha(git(root,'cat-file','blob',f'{commit}:{dest}'))==h,'Git blob differs')
  report.update(ARCHIVE_COMMIT=commit,ARCHIVE_TREE=tree,ADDED_FILES=len(approved),MODIFIED_FILES=0,DELETED_FILES=0)
  remote(root);progress(95,'Publishing exact archive commit without force');report['REMOTE_PUSH']='ATTEMPTED_VERIFY_REQUIRED';git(root,'push','origin',f'{commit}:refs/heads/main');actual=git(root,'ls-remote','--refs','origin','refs/heads/main').decode().strip();need(actual==commit+'\trefs/heads/main','Remote verification failed');report['REMOTE_PUSH']='VERIFIED';need(git(root,'rev-parse','HEAD')==head and git(root,'status','--porcelain=v1','-z','--untracked-files=no')==status,'Local tracked state changed');report['STATUS']='ARCHIVE_BATCH04_PUBLISHED';report['LOCAL_TRACKED_UNCHANGED']=True
 except Exception as e:report['ERROR_TYPE']=type(e).__name__;report['ERROR']=str(e) if isinstance(e,RuntimeError) else 'Stopped; inspect local evidence. Do not blindly rerun after a push attempt.'
 finally:
  stop.set();t.join(1);progress(100,'Archive preparation finished');report['ELAPSED_SECONDS']=round(time.monotonic()-start,2);report['EXIT_CODE']=int(report['STATUS']=='FAIL');save('FINAL_REPORT.json',report);print('===== MAIN ARCHIVE BATCH04 FINAL REPORT =====');print(json.dumps(report,indent=2,ensure_ascii=False));print('===== END FINAL REPORT =====')
 return report['EXIT_CODE']
if __name__=='__main__':sys.exit(main())
