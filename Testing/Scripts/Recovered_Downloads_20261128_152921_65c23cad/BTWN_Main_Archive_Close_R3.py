"""BTWN historical archive closure. No original files uploaded or removed.
Optional summary-only commit on exact approved main. No local checkout.
"""
import argparse, collections, hashlib, json, os, re, stat, subprocess, sys, tempfile, threading, time, uuid
from pathlib import Path
from datetime import datetime
ROOT=Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
OLD='1dc533f86e8a5fd5a0bb6ab7ef500b8ad3227e77'
B4='2629a28217bb3ff14bc64809ac3908a7afe1f718'
COMMITS=[B4,'1a3b0cbf565bf395baebed9e46801494ce290881','5838d275da1bb94042958bdd6844c45ec17bbbdd','87af030a99241259e98172ee3911217614e70f91','1634c3b9b22d44704ca1c85f98a2a7f498cba8f5']
BASE=COMMITS[-1]
REVIEW='Testing/Runs/Main_Archive_Review_20261127_181218_81cf5441/ARCHIVE_CONTENT_REVIEW.json'
INV='Testing/Runs/Main_Sync_Review_20261127_180723_2e4d4b65/'
MAN='fe28f71cfa5b48f5940d764906c0b1bb0d82ff3ce44d8c9b40eafd043c1feac4'
ALLOWED={'https://github.com/ccczzzh/couplejudge','https://github.com/ccczzzh/couplejudge.git','git@github.com:ccczzzh/couplejudge','git@github.com:ccczzzh/couplejudge.git','ssh://git@github.com/ccczzzh/couplejudge','ssh://git@github.com/ccczzzh/couplejudge.git'}
DEST='archive/development/ARCHIVE_STATUS_2026-11-27.md'
def need(x,msg):
 if not x:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def safe(p,dir=False):
 s=p.lstat();need((stat.S_ISDIR(s.st_mode) if dir else stat.S_ISREG(s.st_mode)) and not stat.S_ISLNK(s.st_mode) and not(getattr(s,'st_file_attributes',0)&0x400),'Unsafe filesystem object');return p
def path_ok(p):
 return isinstance(p,str) and bool(p) and all(x and x not in ('.','..') and x.rstrip(' .')==x and not any(c in x for c in '\\:\x00<>"|?*') and x.casefold()!='.git' and not re.fullmatch(r'(?i)(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?',x) for x in p.split('/'))
def safe_file(root,rel):
 need(path_ok(rel),'Unsafe relative path');p=safe(root,True)
 for part in rel.split('/')[:-1]:p=safe(p/part,True)
 return safe(p/rel.split('/')[-1])
def read_exact(root,row):
 p=safe_file(root,row['path']);need(p.stat().st_size==row['bytes'] and row['bytes']<=8*1024*1024,'Original size changed');b=p.read_bytes();need(len(b)==row['bytes'] and sha(b)==row['sha256'],'Original SHA changed');return b
def git(root,*args,index=None,data=None):
 env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')};env.update(GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0')
 if index is not None:env['GIT_INDEX_FILE']=str(index)
 r=subprocess.run(['git','-c','core.longpaths=true','-c','core.fsmonitor=false',*args],cwd=root,env=env,input=data,capture_output=True,timeout=180)
 need(r.returncode==0,'Git failed: '+args[0]);return r.stdout
def txt(root,*a):return git(root,*a).decode('utf-8').strip()
def local_snapshot(root):
 # No checkout, staging or index mutation. Diff content is hashed, never logged.
 return {'head':txt(root,'rev-parse','HEAD'),
         'branch':txt(root,'branch','--show-current') or '(detached)',
         'status_sha256':sha(git(root,'status','--porcelain=v1','-z','--untracked-files=no')),
         'staged_diff_sha256':sha(git(root,'diff','--cached','--binary','--no-ext-diff','--no-textconv','--no-renames','HEAD','--')),
         'unstaged_diff_sha256':sha(git(root,'diff','--binary','--no-ext-diff','--no-textconv','--no-renames','--'))}
def require_unchanged(root,before):
 need(local_snapshot(root)==before,'Local tracked state changed during reconciliation')
def remote(root,expected):
 for a in [('remote','get-url','--all','origin'),('remote','get-url','--push','--all','origin')]:
  u=txt(root,*a).splitlines();need(len(u)==1 and u[0].lower() in ALLOWED,'Wrong remote')
 need(txt(root,'ls-remote','--refs','origin','refs/heads/main')==expected+'\trefs/heads/main','Remote main changed')
def tree_entries(root,commit,prefix=None):
 args=['ls-tree','-r','-z',commit]
 if prefix:args+=['--',prefix]
 out={}
 for line in git(root,*args).split(b'\0'):
  if not line:continue
  meta,p=line.split(b'\t',1);mode,kind,oid=meta.decode().split();p=p.decode('utf-8');need(p not in out,'Duplicate tree path');out[p]=(mode,kind,oid)
 return out
def blob_id(b):return hashlib.sha1(('blob %d\0'%len(b)).encode()+b).hexdigest()
def map_add(mapping,rows,paths,h,mode,refs):
 need(isinstance(paths,list) and paths and len(set(paths))==len(paths),'Invalid original paths')
 for p in paths:
  need(p in rows and rows[p]['sha256']==h and p not in mapping,'Unexpected or duplicate mapping')
  mapping[p]={'status':mode,'references':refs}
def verify_index(root,n,rows,mapping):
 commit=COMMITS[n];parent=COMMITS[n-1];prefix=f'archive/development/2026-11-27_batch{n:02}'
 need(txt(root,'show','-s','--format=%P',commit)==parent,'Archive parent mismatch')
 idx=json.loads(git(root,'cat-file','blob',commit+':'+prefix+'/INDEX.json'));need(idx['base']==parent,'Index parent mismatch')
 entries=tree_entries(root,commit,prefix);expected={prefix+'/INDEX.json',prefix+'/README.md'};by_path={}
 for f in idx['files']:
  p=f['archive_path'];need(path_ok(p) and p.startswith(prefix+'/') and p not in expected and p.endswith('.txt'),'Archive path invalid');expected.add(p)
  need(entries[p][0:2]==('100644','blob'),'Archive file mode wrong');b=git(root,'cat-file','blob',commit+':'+p);need(len(b)==f['bytes'] and sha(b)==f['sha256'],'Archive bytes mismatch');by_path[p]=f['sha256']
  # Check the same object still exists at main, not just in the historical commit.
  need(MAIN_TREE.get(p)==entries[p],'Archive changed since publication')
  if n<=3:
   h=f.get('original_sha256',f['sha256']);mode='EXACT_ARCHIVE' if h==f['sha256'] else 'REDACTED_REFERENCE'
   if n==3:need((mode=='REDACTED_REFERENCE')==bool(f['redactions']),'Redaction metadata mismatch')
   map_add(mapping,rows,f['original_paths'],h,mode,[p])
 need(set(entries)==expected,'Unexpected archive tree contents')
 for p in expected:need(MAIN_TREE.get(p)==entries[p],'Archive index/README changed')
 raw=git(root,'diff-tree','--no-commit-id','--name-status','--no-renames','-r','-z',parent,commit).split(b'\0');need(raw[-1]==b'','Diff malformed');raw=raw[:-1];need(len(raw)==2*len(expected) and all(raw[i]==b'A' for i in range(0,len(raw),2)) and {raw[i].decode() for i in range(1,len(raw),2)}==expected,'Archive commit touched other files')
 if n==4:
  for pkg in idx['packages']:
   refs=[];h=pkg['original_sha256'];need(pkg['members'],'Empty package reference')
   for m in pkg['members']:
    p=m['archive_path'];need(by_path.get(p)==m['sha256'],'Package member hash mismatch');refs.append(p)
   scope=pkg['scope'];need(scope in ('EXACT_DIFF_TEXT','ZIP_TEXT_MEMBERS_ONLY_NOT_ORIGINAL_PACKAGE'),'Unexpected package scope')
   if scope=='EXACT_DIFF_TEXT':need(len(pkg['members'])==1 and pkg['members'][0]['sha256']==h,'Diff not exact');mode='EXACT_ARCHIVE'
   else:mode='PARTIAL_ZIP_REFERENCE'
   map_add(mapping,rows,pkg['original_paths'],h,mode,sorted(set(refs)))
 return len(idx['files'])
EXPECTED_DISPOSITIONS={'EXACT_EXISTING_GIT':65,'EXACT_ARCHIVE':197,'REDACTED_REFERENCE':21,'PARTIAL_ZIP_REFERENCE':12,'LOCAL_ONLY_NOT_PUBLISHED':139}
def validate_dispositions(counts):
 need(dict(counts)==EXPECTED_DISPOSITIONS and sum(counts.values())==434,'Disposition counts differ; inspect DISPOSITION_DIAGNOSTIC.json')
def summary(counts):
 return ('# Historical development archive status — 2026-11-27\n\n'
 'Scope: fixed 434-entry local inventory; not a full disk backup. Four append-only archive batches contain 361 reference files and eight index/readme files.\n\n'
 '| Disposition | Original entries |\n|---|---:|\n'+''.join(f'| {k} | {v} |\n' for k,v in sorted(counts.items()))+
 '\nExact archive and existing Git content are byte-equivalent. Redacted and ZIP-member references are not complete original backups. Local-only records, credentials, databases, runtime evidence and excluded directories are not published. The detailed reconciliation index remains local.\n\n'
 'B4 scoped acceptance is complete. B5.2D3 passed 105/105 synthetic-session real loopback checks; B5.2D4 built 56 frozen WeChat files with TypeScript no-emit pass. B5.2D5 and real-device acceptance remain pending. G02-S2 and F5C2 remain open. V1_NO_GO. This summary does not modify business code or authorize deployment.\n').encode()
def selftest():
 checks={};rows={'a.py':{'sha256':'h'},'b.py':{'sha256':'j'}};m={};map_add(m,rows,['a.py'],'h','EXACT_ARCHIVE',['ref']);checks['MAP']=m['a.py']['references']==['ref']
 for label,p,h in [('DUPLICATE','a.py','h'),('UNKNOWN','c.py','h'),('WRONG_HASH','b.py','h')]:
  try:map_add(m,rows,[p],h,'EXACT_ARCHIVE',[]);checks[label]=False
  except RuntimeError:checks[label]=True
 checks.update(PATH=path_ok('a/b.txt'),TRAVERSAL=not path_ok('../a'),DEVICE=not path_ok('a/CON.txt'),ABSOLUTE=not path_ok('C:/a'),BLOB=blob_id(b'')=='e69de29bb2d1d6434b8b29ae775ad8c2e48c5391',SUMMARY=b'V1_NO_GO' in summary({'EXACT_ARCHIVE':1}),REDACTION_DISTINCT=sha(b'raw')!=sha(b'redacted'))
 with tempfile.TemporaryDirectory() as d:
  p=Path(d);(p/'a.py').write_bytes(b'a');checks['EXACT_READ']=read_exact(p,{'path':'a.py','bytes':1,'sha256':sha(b'a')})==b'a'
  try:read_exact(p,{'path':'a.py','bytes':1,'sha256':sha(b'b')});checks['CHANGED_REJECT']=False
  except RuntimeError:checks['CHANGED_REJECT']=True
 with tempfile.TemporaryDirectory() as d:
  p=Path(d);git(p,'init','-q');git(p,'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','--allow-empty','-qm','baseline');(p/'a.txt').write_bytes(b'a');git(p,'add','a.txt');git(p,'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','tracked');clean=local_snapshot(p);checks['CLEAN_STATE']=clean['status_sha256']==sha(b'');git(p,'switch','-qc','another-branch');branch=local_snapshot(p);checks['BRANCH_CHANGE_DETECTED']=branch!=clean;git(p,'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','--allow-empty','-qm','new head');checks['NEW_HEAD_ACCEPTED']=local_snapshot(p)['head']!=branch['head'];(p/'a.txt').write_bytes(b'b');dirty=local_snapshot(p);require_unchanged(p,dirty);checks['DIRTY_STATE_ACCEPTED']=dirty['status_sha256']!=sha(b'');(p/'a.txt').write_bytes(b'c');checks['SAME_STATUS_EDIT_DETECTED']=local_snapshot(p)['status_sha256']==dirty['status_sha256'] and local_snapshot(p)['unstaged_diff_sha256']!=dirty['unstaged_diff_sha256'];git(p,'add','a.txt');staged=local_snapshot(p);checks['STAGED_CHANGE_DETECTED']=staged['staged_diff_sha256']!=dirty['staged_diff_sha256'];require_unchanged(p,staged);checks['STAGED_STATE_ACCEPTED']=True
 # Remote INDEX counts independently inspected at the pinned commits:
 # B1 exact 144, B2 exact 24, B3 exact 27/redacted 21,
 # B4 exact diff 2/partial ZIP 12 (original paths, not package groups).
 fixture=collections.Counter({'EXACT_EXISTING_GIT':65,'EXACT_ARCHIVE':144+24+27+2,'REDACTED_REFERENCE':21,'PARTIAL_ZIP_REFERENCE':12,'LOCAL_ONLY_NOT_PUBLISHED':139})
 validate_dispositions(fixture);checks['PINNED_INDEX_DISPOSITIONS']=True
 wrong=fixture.copy();wrong['PARTIAL_ZIP_REFERENCE']-=1;wrong['LOCAL_ONLY_NOT_PUBLISHED']+=1
 try:validate_dispositions(wrong);checks['OLD_COUNT_REJECTED']=False
 except RuntimeError:checks['OLD_COUNT_REJECTED']=True
 wrong=fixture.copy();wrong['EXACT_ARCHIVE']-=1;wrong['REDACTED_REFERENCE']+=1
 try:validate_dispositions(wrong);checks['EXACT_REDACTED_SWAP_REJECTED']=False
 except RuntimeError:checks['EXACT_REDACTED_SWAP_REJECTED']=True
 wrong=fixture.copy();wrong['UNEXPECTED']=0
 try:validate_dispositions(wrong);checks['UNEXPECTED_CLASS_REJECTED']=False
 except RuntimeError:checks['UNEXPECTED_CLASS_REJECTED']=True
 need(all(checks.values()),'Self-test failed');return checks
MAIN_TREE={}
def main():
 global MAIN_TREE
 a=argparse.ArgumentParser();a.add_argument('--self-test',action='store_true');opt=a.parse_args();checks=selftest()
 if opt.self_test:print(json.dumps(checks));return 0
 root=ROOT;safe(root,True);safe(root/'Testing',True);safe(root/'Testing'/'Runs',True);ev=root/'Testing'/'Runs'/('Main_Archive_Close_R3_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);ev.mkdir();start=time.monotonic();stop=threading.Event();stage=['Starting'];r={'STATUS':'FAIL','SELF_TEST':checks,'EVIDENCE_PATH':str(ev),'REMOTE_PUSH':'NO','LOCAL_CHECKOUT':'NO','RELEASE_GATE':'V1_NO_GO'}
 def progress(p,s):stage[0]=s;print(f'[{"#"*(p//5):<20}] {p}% | {s} | {time.monotonic()-start:.1f}s',flush=True)
 def beat():
  while not stop.wait(5):print(f'Working | {stage[0]} | {time.monotonic()-start:.1f}s',flush=True)
 t=threading.Thread(target=beat,daemon=True);t.start()
 def save(n,x):(ev/n).write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
 try:
  progress(5,'Validating exact original inventory and main');raw=safe_file(root,REVIEW).read_bytes();need(sha(raw)==MAN,'Manifest hash mismatch');items=json.loads(raw.decode('utf-8-sig'));rows={x['path']:x for x in items};need(len(items)==len(rows)==434,'Inventory count mismatch');remote(root,BASE);need(Path(txt(root,'rev-parse','--show-toplevel')).resolve()==root.resolve(),'Wrong repository');before=local_snapshot(root);r.update(LOCAL_HEAD=before['head'],LOCAL_BRANCH=before['branch'],LOCAL_TRACKED_CLEAN=before['status_sha256']==sha(b''),LOCAL_SNAPSHOT=before);save('LOCAL_STATE_BEFORE.json',before)
  MAIN_TREE=tree_entries(root,BASE);b4tree=tree_entries(root,B4);blobmap=collections.defaultdict(list)
  for p,(mode,kind,oid) in b4tree.items():
   if kind=='blob':blobmap[oid].append(p)
  mapping={};counts_by_batch=[]
  for n in range(1,5):
   progress(10+n*10,f'Verifying published archive batch {n} Git bytes and mapping');counts_by_batch.append(verify_index(root,n,rows,mapping))
  need(counts_by_batch==[125,24,43,169],'Published reference counts mismatch')
  progress(55,'Rehashing 434 original files and checking exact B4 duplicates');out=[];counts=collections.Counter()
  for i,x in enumerate(items,1):
   p=x['path'];b=read_exact(root,x);v=mapping.get(p)
   if x['result']=='DUPLICATE_TRACKED_B4':
    need(v is None,'Unexpected duplicate archive overlap');refs=blobmap.get(blob_id(b));need(refs,'B4 duplicate not verified');need(all(MAIN_TREE.get(q)==b4tree[q] for q in refs),'B4 reference changed');v={'status':'EXACT_EXISTING_GIT','references':refs}
   if v is None:v={'status':'LOCAL_ONLY_NOT_PUBLISHED','references':[]}
   counts[v['status']]+=1;out.append({'path':p,'sha256':x['sha256'],'bytes':x['bytes'],**v})
   if i%25==0 or i==434:progress(55+int(23*i/434),f'Original file {i}/434')
  r.update(DISPOSITIONS=dict(counts),EXPECTED_DISPOSITIONS=EXPECTED_DISPOSITIONS,ORIGINAL_HASHES='434/434 PASS',REFERENCES_VERIFIED=sum(counts_by_batch))
  save('DISPOSITION_DIAGNOSTIC.json',{'actual':dict(counts),'expected':EXPECTED_DISPOSITIONS,'total':sum(counts.values()),'differences':{k:counts.get(k,0)-EXPECTED_DISPOSITIONS.get(k,0) for k in sorted(set(counts)|set(EXPECTED_DISPOSITIONS))}})
  validate_dispositions(counts)
  inv=json.loads(safe_file(root,INV+'LOCAL_FILE_REVIEW.json').read_text(encoding='utf-8'));skip=json.loads(safe_file(root,INV+'SKIPPED_SUBTREES.json').read_text(encoding='utf-8'));extra=[x for x in inv if x['path'] not in rows];need(len(extra)==20 and len(skip)==146,'Original exclusions mismatch')
  save('LOCAL_RECONCILIATION_434.json',out);save('LOCAL_EXCLUSIONS.json',{'outside_review_entries':extra,'skipped_subtrees':skip,'scope':'metadata only; not rehashed or content reviewed'});body=summary(counts);(ev/'SUMMARY_PREVIEW.md').write_bytes(body)
  r.update(DISPOSITIONS=dict(counts),EXACT_ORIGINAL_ENTRIES=counts['EXACT_EXISTING_GIT']+counts['EXACT_ARCHIVE'],REFERENCES_VERIFIED=sum(counts_by_batch),ORIGINAL_HASHES='434/434 PASS',OUTSIDE_REVIEW_ENTRIES=len(extra),SKIPPED_SUBTREES=len(skip),LOCAL_INDEX='LOCAL_RECONCILIATION_434.json',LOCAL_ONLY_ORIGINALS_PRESERVED=True)
  require_unchanged(root,before);progress(82,'Awaiting optional summary-only publication');print('Summary preview:',ev/'SUMMARY_PREVIEW.md',flush=True);print(json.dumps(dict(counts),indent=2),flush=True);print('Type PUBLISH ARCHIVE STATUS ONLY to publish only this aggregate Markdown summary, otherwise Enter. No local checkout or B5 source publication.',flush=True)
  if input().strip()!='PUBLISH ARCHIVE STATUS ONLY':require_unchanged(root,before);r['LOCAL_TRACKED_UNCHANGED']=True;r['STATUS']='RECONCILIATION_COMPLETE_LOCAL';return 0
  remote(root,BASE);require_unchanged(root,before);need(DEST not in MAIN_TREE,'Summary already exists');need((ev/'SUMMARY_PREVIEW.md').read_bytes()==body,'Summary changed');progress(90,'Creating summary-only commit with isolated index');index=ev/'summary.index';git(root,'read-tree',BASE,index=index);oid=git(root,'hash-object','-w','--stdin',data=body).decode().strip();git(root,'update-index','--add','--cacheinfo',f'100644,{oid},{DEST}',index=index);tree=git(root,'write-tree',index=index).decode().strip();commit=git(root,'-c','commit.gpgsign=false','commit-tree',tree,'-p',BASE,'-m','docs: record historical archive reconciliation and release gate').decode().strip();need(git(root,'diff-tree','--no-commit-id','--name-status','-r','-z',BASE,commit)==b'A\0'+DEST.encode()+b'\0','Unexpected commit changes');need(git(root,'cat-file','blob',commit+':'+DEST)==body,'Summary blob mismatch');r.update(SUMMARY_COMMIT=commit,SUMMARY_TREE=tree);remote(root,BASE);r['REMOTE_PUSH']='ATTEMPTED_VERIFY_REQUIRED';progress(95,'Publishing exact summary without force');git(root,'push','origin',commit+':refs/heads/main');remote(root,commit);r['REMOTE_PUSH']='VERIFIED';require_unchanged(root,before);r['LOCAL_TRACKED_UNCHANGED']=True;r['STATUS']='ARCHIVE_RECONCILIATION_PUBLISHED'
 except Exception as e:r['ERROR_TYPE']=type(e).__name__;r['ERROR']=str(e) if isinstance(e,RuntimeError) else 'Stopped; check local evidence; do not blindly retry after push attempt.'
 finally:
  stop.set();t.join(1);progress(100,'Archive reconciliation finished');r['ELAPSED_SECONDS']=round(time.monotonic()-start,2);r['EXIT_CODE']=int(r['STATUS']=='FAIL');save('FINAL_REPORT.json',r);print('===== MAIN ARCHIVE CLOSE R3 FINAL REPORT =====');print(json.dumps(r,indent=2,ensure_ascii=False));print('===== END FINAL REPORT =====')
 return r['EXIT_CODE']
if __name__=='__main__':sys.exit(main())
