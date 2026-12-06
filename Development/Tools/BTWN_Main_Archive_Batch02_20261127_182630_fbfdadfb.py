"""Prepare and optionally publish historical documents and evidence as inert text.
Second-batch scope is pinned to the reviewed 434-entry inventory. Manual inspection required.
"""
import argparse, ast, collections, hashlib, json, os, re, stat, subprocess, sys, tempfile, threading, time, uuid
from pathlib import Path, PurePosixPath
from datetime import datetime
ROOT=Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
BASE='1a3b0cbf565bf395baebed9e46801494ce290881'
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
 return isinstance(rel,str) and bool(rel) and all(re.fullmatch(r'[A-Za-z0-9_ .@+()\-]+',p) and p not in ('.','..') and p.rstrip(' .')==p and not p.lower().startswith('.git') and not re.fullmatch(r'(?i)(?:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?',p) for p in rel.split('/'))
def safe_dir(p):
 s=p.lstat();need(stat.S_ISDIR(s.st_mode) and not stat.S_ISLNK(s.st_mode) and not(getattr(s,'st_file_attributes',0)&0x400),'Unsafe directory')
def safe_file(root,rel):
 need(path_ok(rel),'Unsafe path');safe_dir(root);p=root
 for part in rel.split('/')[:-1]:p=p/part;safe_dir(p)
 p=p/rel.split('/')[-1];s=p.lstat();need(stat.S_ISREG(s.st_mode) and not stat.S_ISLNK(s.st_mode) and not(getattr(s,'st_file_attributes',0)&0x400),'Unsafe file');return p
def read_exact(root,row):
 p=safe_file(root,row['path']);need(0<=row['bytes']<=2*1024*1024 and p.stat().st_size==row['bytes'],'Source size mismatch');b=p.read_bytes();need(len(b)==row['bytes'] and sha(b)==row['sha256'],'Source digest mismatch');return b
def eligible(x):
 p=x['path'];return x['result']=='TEXT_CANDIDATE_NOT_APPROVED' and x['category'] in ('DOCUMENT_REVIEW','OTHER_REVIEW') and not x['flags'] and p.startswith(('Development/Patches/','Development/Review/','Testing/Evidence/','Testing/Reports/')) and PurePosixPath(p).suffix.lower() in SUFFIXES and path_ok(p)
def scan(b,suffix):
 try:s=b.decode('utf-8-sig')
 except UnicodeError:return ['ENCODING']
 if '\0' in s:return ['NUL']
 f=[k for k,p in SCAN.items() if p.search(s)]
 if suffix=='.json':
  try:json.loads(s)
  except (ValueError,RecursionError):f.append('JSON_SYNTAX')
 return sorted(f)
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
 row={'path':'Development/Patches/a.json','category':'OTHER_REVIEW','result':'TEXT_CANDIDATE_NOT_APPROVED','flags':[],'sha256':sha(b'{"a":1}'),'bytes':7}
 out={'ELIGIBLE':eligible(row),'PRIVATE_REJECT':not eligible(dict(row,path='docs/local-private/a.json')),'HOOK_REJECT':not eligible(dict(row,path='frontend/.husky/_/a.json')),'FLAG_REJECT':not eligible(dict(row,flags=['LOCAL_PATH'])),'TRAVERSAL_REJECT':not path_ok('../a.py'),'WINDOWS_DEVICE_REJECT':not path_ok('x/CON.py'),'DUPLICATE_GROUP':len(group([row,dict(row,path='Development/Patches/b.json')]))==1,'CLEAN':scan(b'{"a":1}','.json')==[],'SECRET_REJECT':'KNOWN_TOKEN' in scan(('x="ghp_'+'a'*32+'"').encode(),'.py'),'SYNTAX_REJECT':'JSON_SYNTAX' in scan(b'{', '.json'),'NUL_REJECT':scan(b'a\0b','.py')==['NUL']}
 with tempfile.TemporaryDirectory() as td:
  p=Path(td);(p/'Development'/'Patches').mkdir(parents=True);(p/row['path']).write_bytes(b'{"a":1}');out['EXACT_READ']=read_exact(p,row)==b'{"a":1}'
  try:read_exact(p,dict(row,sha256='0'*64));out['HASH_REJECT']=False
  except RuntimeError:out['HASH_REJECT']=True
 out['PERSONAL_ID_REJECT']='PERSONAL_ID_FIELD' in scan(b'{"user_id":"synthetic-identifier"}', '.json')
 out['TEST_REPORT_ELIGIBLE']=eligible(dict(row,path='Testing/Reports/run/report.md',category='DOCUMENT_REVIEW'))
 need(all(out.values()),'Self-test failed');return out

def main():
 a=argparse.ArgumentParser();a.add_argument('--self-test',action='store_true');opt=a.parse_args();checks=selftest()
 if opt.self_test:print(json.dumps(checks));return 0
 root=ROOT;safe_dir(root);safe_dir(root/'Testing');safe_dir(root/'Testing'/'Runs');ev=root/'Testing'/'Runs'/('Main_Archive_Batch02_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);ev.mkdir();start=time.monotonic();stop=threading.Event();stage=['Starting'];report={'STATUS':'FAIL','SELF_TEST':checks,'EVIDENCE_PATH':str(ev),'REMOTE_PUSH':'NO','RELEASE_GATE':'V1_NO_GO'}
 def progress(p,s):stage[0]=s;print(f'[{"#"*(p//5):<20}] {p}% | {s} | {time.monotonic()-start:.1f}s',flush=True)
 def heartbeat():
  while not stop.wait(5):print(f'Working | {stage[0]} | {time.monotonic()-start:.1f}s',flush=True)
 t=threading.Thread(target=heartbeat,daemon=True);t.start()
 def save(name,obj): (ev/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf-8')
 try:
  progress(5,'Checking pinned manifest and main')
  raw=safe_file(root,f'Testing/Runs/{REVIEW}/ARCHIVE_CONTENT_REVIEW.json').read_bytes();need(sha(raw)==MANIFEST_SHA,'Manifest hash differs from reviewed upload');rows=json.loads(raw.decode('utf-8-sig'));need(len(rows)==434 and len({x['path'].casefold() for x in rows})==434,'Manifest entry count');groups=group(rows);need(sum(map(len,groups.values()))==25 and len(groups)==25,'Selection count differs')
  need(Path(git(root,'rev-parse','--show-toplevel').decode().strip()).resolve()==root.resolve(),'Wrong Git root');remote(root);head=git(root,'rev-parse','HEAD');status=git(root,'status','--porcelain=v1','-z','--untracked-files=no');need(not status,'Tracked local changes: stop')
  prefix='archive/development/2026-11-27_batch02';need(not git(root,'ls-tree','-r','--name-only',BASE,'--',prefix),'Archive destination already exists')
  progress(15,'Preparing inert historical document copies');preview=ev/'PREVIEW';preview.mkdir();approved={};held=[];local_map=[]
  for n,(h,items) in enumerate(sorted(groups.items()),1):
   try:
    for x in items:b=read_exact(root,x)
    x=items[0];suffix=PurePosixPath(x['path']).suffix.lower();f=scan(b,suffix)
    if f:held.append({'sha256':h,'paths':[z['path'] for z in items],'reason':f});continue
    dest=f'{prefix}/documents/{h[:16]}/{PurePosixPath(x["path"]).name}.txt';need(path_ok(dest),'Unsafe destination');need(dest not in approved,'Destination collision')
    q=preview/dest;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b);approved[dest]=h;local_map.append({'archive_path':dest,'sha256':h,'bytes':len(b),'original_paths':[z['path'] for z in items]})
   except (OSError,RuntimeError) as e:held.append({'sha256':h,'paths':[z['path'] for z in items],'reason':['INPUT_OR_PATH_CHECK_FAILED']})
   finally:
    if n%5==0 or n==len(groups):progress(15+int(55*n/len(groups)),f'Historical document {n}/{len(groups)}')
  save('LOCAL_REVIEW_MAP.json',local_map);save('HELD.json',held)
  # Index contains only relative names of included source entries, never flagged entries.
  idx=preview/prefix/'INDEX.json';idx.parent.mkdir(parents=True,exist_ok=True);idx.write_text(json.dumps({'base':BASE,'scope':'Historical documents and evidence copies; not release approval','files':local_map},indent=2,ensure_ascii=False),encoding='utf-8');approved[f'{prefix}/INDEX.json']=sha(idx.read_bytes())
  rd=preview/prefix/'README.md';rd.write_text('# Historical development document archive — batch 02\n\nThese are historical documents and evidence copies, not current release approval. The `.txt` suffix is intentional. Historical reports are not independent confirmation of present behavior. The index maps retained contents to original relative locations. Automated screening is not a guarantee of secret absence. V1 release remains NO-GO.\n',encoding='utf-8');approved[f'{prefix}/README.md']=sha(rd.read_bytes())
  save('PREVIEW_SHA256.json',approved);report.update(CANDIDATE_ENTRIES=25,UNIQUE_CANDIDATES=25,PREVIEW_DOCUMENT_FILES=len(local_map),HELD_UNIQUE=len(held),PREVIEW_PATH=str(preview),MANIFEST_SHA256=MANIFEST_SHA,REVIEW_SCOPE='AUTOMATED_TRIAGE_AND_EXACT_COPY; HUMAN_CONTENT_REVIEW_REQUIRED')
  progress(75,'Awaiting optional manual archive approval');print('Preview folder:',preview,flush=True);print('Inspect actual document text and INDEX.json, including test evidence for personal data. Excluded files remain local. If you approve every preview file and confirm no external auto-deploy, type PUBLISH REVIEWED DOCUMENTS; otherwise press Enter to keep preview only.',flush=True)
  if input().strip()!='PUBLISH REVIEWED DOCUMENTS':report['STATUS']='PREVIEW_READY_NOT_PUBLISHED';return 0
  need(local_map,'No document files approved');remote(root);need(git(root,'rev-parse','HEAD')==head and git(root,'status','--porcelain=v1','-z','--untracked-files=no')==status,'Local tracked state changed')
  progress(82,'Verifying approved preview bytes and preparing isolated Git index')
  # No checkout, no staging in the user's index. Raw blobs bypass line-ending filters.
  index=ev/'archive.index';need(not index.exists(),'Index already exists');git(root,'read-tree',BASE,index=index)
  for dest,h in approved.items():
   b=safe_file(preview,dest).read_bytes();need(sha(b)==h,'Preview changed after preparation');oid=git(root,'hash-object','-w','--stdin',data=b).decode().strip();git(root,'update-index','--add','--cacheinfo',f'100644,{oid},{dest}',index=index)
  tree=git(root,'write-tree',index=index).decode().strip();commit=git(root,'-c','commit.gpgsign=false','commit-tree',tree,'-p',BASE,'-m','archive: preserve reviewed historical documents batch 02').decode().strip();need(diff_exact(root,commit,approved),'Unexpected commit path changes')
  for dest,h in approved.items():need(sha(git(root,'cat-file','blob',f'{commit}:{dest}'))==h,'Git blob differs')
  report.update(ARCHIVE_COMMIT=commit,ARCHIVE_TREE=tree,ADDED_FILES=len(approved),MODIFIED_FILES=0,DELETED_FILES=0)
  remote(root);progress(95,'Publishing exact archive commit without force');report['REMOTE_PUSH']='ATTEMPTED_VERIFY_REQUIRED';git(root,'push','origin',f'{commit}:refs/heads/main');actual=git(root,'ls-remote','--refs','origin','refs/heads/main').decode().strip();need(actual==commit+'\trefs/heads/main','Remote verification failed');report['REMOTE_PUSH']='VERIFIED';need(git(root,'rev-parse','HEAD')==head and git(root,'status','--porcelain=v1','-z','--untracked-files=no')==status,'Local tracked state changed');report['STATUS']='ARCHIVE_BATCH02_PUBLISHED';report['LOCAL_TRACKED_UNCHANGED']=True
 except Exception as e:report['ERROR_TYPE']=type(e).__name__;report['ERROR']=str(e) if isinstance(e,RuntimeError) else 'Stopped; inspect local evidence. Do not blindly rerun after a push attempt.'
 finally:
  stop.set();t.join(1);progress(100,'Archive preparation finished');report['ELAPSED_SECONDS']=round(time.monotonic()-start,2);report['EXIT_CODE']=int(report['STATUS']=='FAIL');save('FINAL_REPORT.json',report);print('===== MAIN ARCHIVE BATCH02 FINAL REPORT =====');print(json.dumps(report,indent=2,ensure_ascii=False));print('===== END FINAL REPORT =====')
 return report['EXIT_CODE']
if __name__=='__main__':sys.exit(main())
