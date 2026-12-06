"""Local-only, preview-first CoupleJudge Downloads archival tool. Python 3.11+.
Never executes downloaded files, changes Git, or reads a database.
"""
import argparse, hashlib, json, os, re, shutil, stat, sys, tempfile, time, uuid
from pathlib import Path
from datetime import datetime

ROOT = Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
NAME = re.compile(r'(?i)(?:couple[ _-]?judge|\bbtwn\b|^btwn[_-]|(?:^|[_ -])b[45](?:[_.-]|\d)|^u(?:1[0-3]|9)[_-]|^p8[_-]?f6|^f5c2|^g0[1-5][_-])')
SECRET = re.compile(r'(?i)(?:^\.env(?:\.|$)|credential|secret|token|password|private[._ -]?key|^id_rsa|^id_ed25519|^project\.private\.config|\.pem$|\.pfx$|\.p12$|\.key$|^\.git$|^node_modules$)')
TEXT = {'.txt','.md','.py','.ps1','.bat','.cmd','.js','.cjs','.ts','.tsx','.json','.log','.yaml','.yml','.sql','.toml','.ini'}
CODE = {'.py','.ps1','.bat','.cmd','.js','.cjs','.ts','.tsx','.sql','.sh','.pyw','.cs','.html','.css','.scss'}
ARCHIVE = {'.zip','.7z','.rar','.tar','.gz','.whl'}
DOC = {'.md','.pdf','.docx','.doc','.xlsx','.csv','.pptx','.txt'}
MEDIA = {'.png','.jpg','.jpeg','.webp','.gif','.mp4','.mov','.svg'}
KNOWN_EXT = TEXT | CODE | ARCHIVE | DOC | MEDIA | {'.exe','.msi','.apk','.json','.log'}
MAX_READ = 2*1024*1024

def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def unsafe(p):
    try:
        s=p.lstat(); return stat.S_ISLNK(s.st_mode) or bool(getattr(s,'st_file_attributes',0)&0x400)
    except OSError:return True

def safe_dir(base, rel):
    p=base
    for part in Path(rel).parts:
        if part in ('..','.') or Path(part).is_absolute():raise RuntimeError('Unsafe directory')
        p=p/part
        if not p.exists():p.mkdir()
        if unsafe(p) or not p.is_dir():raise RuntimeError('Unsafe directory: '+str(p))
    return p

def classify(p, relative):
    if any(SECRET.search(x) for x in relative.parts):return None,'sensitive name; review manually'
    ext=p.suffix.lower(); name=p.name.lower()
    if ext not in KNOWN_EXT:return None,'unsupported type'
    named=bool(NAME.search(str(relative)))
    body=''
    if ext in TEXT and p.stat().st_size<=MAX_READ:
        try:
            raw=p.read_bytes(); body=raw.decode('utf-8-sig') if not raw.startswith((b'\xff\xfe',b'\xfe\xff')) else raw.decode('utf-16')
        except UnicodeError:pass
    # Generic pasted reports must contain both a project witness and a report marker.
    witness=bool(re.search(r'(?i)(?:CoupleJudge|BTWN|G02_S2_P0_OPEN|F5C2_READ_TIMING_RISK_OPEN)',body))
    report=bool(re.search(r'(?i)(?:FINAL REPORT|B5_\d[A-Z0-9_]*_GATE|B4_UNIFIED|RELEASE_GATE)',body))
    if not named and not (witness and (report or (ext in CODE and re.search(r'(?i)(?:Testing[/\\]+Runs|Development[/\\]+Patches|couplejudge_auth_session)',body)))):
        return None,'no reliable project marker'
    if ext in CODE or name.endswith(('.py.txt','.ps1.txt','.bat.txt','.cmd.txt','.cjs.txt','.js.txt','.ts.txt')):
        return 'Development/Patches/Downloads_Archive','code'
    if ext in ARCHIVE or ext in {'.exe','.msi','.apk'}:
        return 'Development/Review/Downloads_Archive','package (not executed or extracted)'
    if ext=='.log' or report or re.search(r'(?i)(?:final_report|results|sha256|manifest|evidence|audit|test_report)',name):
        return 'Testing/Runs/Downloads_Archive','evidence'
    if ext in MEDIA:return 'Testing/Downloads_Archive/Media','media'
    if ext in DOC:return 'Development/Downloads_Archive/Documents','document'
    return 'Development/Downloads_Archive/Other','other project file'

def move_verified(src,dst,expected):
    # Exclusive creation avoids overwriting a concurrent or pre-existing file.
    if unsafe(src) or not src.is_file() or digest(src)!=expected:raise RuntimeError('Source changed or unsafe')
    created=False;verified=False
    try:
        with src.open('rb') as f,dst.open('xb') as g:
            created=True;shutil.copyfileobj(f,g,1024*1024);g.flush();os.fsync(g.fileno())
        if digest(dst)!=expected or digest(src)!=expected:raise RuntimeError('Hash mismatch; original retained')
        verified=True
        shutil.copystat(src,dst)
        if unsafe(src) or digest(src)!=expected:raise RuntimeError('Source changed; original retained')
        src.unlink()
    except Exception:
        # Keep verified copies on deletion failure; never remove an unknown destination.
        if created and not verified:
            try:dst.unlink()
            except OSError:pass
        raise

def selftest():
    with tempfile.TemporaryDirectory() as d:
        p=Path(d); tests={}
        for name,content,want in [('BTWN_B5_2D5A_https.py','print(1)','code'),('Pasted text.txt','CoupleJudge FINAL REPORT','evidence'),('unrelated.txt','hello',None),('BTWN_credentials.json','{}',None),('B4_U13C_SOURCE_REVIEW.zip','zip','package (not executed or extracted)'),('image.png','image',None),('BTWN_guide.md','guide','document'),('BTWN_test.py.txt','script','code')]:
            q=p/name;q.write_text(content);tests[name]=((classify(q,Path(name))[1] if classify(q,Path(name))[0] else None)==want)
        a=p/'a';b=p/'b';a.write_bytes(b'abc');h=digest(a);move_verified(a,b,h);tests['verified_move']=not a.exists() and digest(b)==h
        a.write_bytes(b'other')
        try:move_verified(a,b,digest(a));tests['no_overwrite']=False
        except FileExistsError:tests['no_overwrite']=a.exists() and digest(b)==h
        try:move_verified(a,p/'c',h);tests['changed_source']=False
        except RuntimeError:tests['changed_source']=a.exists() and not (p/'c').exists()
        assert all(tests.values()),tests
        return tests

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--downloads',type=Path,default=Path.home()/'Downloads');ap.add_argument('--self-test',action='store_true');args=ap.parse_args()
    checks=selftest()
    if args.self_test:print(json.dumps(checks,ensure_ascii=False));return 0
    root=ROOT;downloads=args.downloads.absolute()
    if not root.is_dir() or unsafe(root) or not (root/'.git').exists():raise RuntimeError('Project root or Git marker missing/unsafe')
    if not downloads.is_dir() or unsafe(downloads):raise RuntimeError('Downloads missing or unsafe')
    if root.resolve().is_relative_to(downloads.resolve()) or downloads.resolve().is_relative_to(root.resolve()):raise RuntimeError('Overlapping paths')
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]
    ev=safe_dir(root,'Testing/Runs/Downloads_Organizer_'+stamp)
    start=time.monotonic();last=start;plan=[];review=[];scanned=0;reserved=set()
    def save(name,value):
        (ev/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Scanning Downloads (including normal subfolders)...',flush=True)
    def walk_error(e):review.append({'source':str(getattr(e,'filename','unknown')),'reason':'directory scan failed'})
    for folder,dirs,files in os.walk(downloads,followlinks=False,onerror=walk_error):
        base=Path(folder)
        for sub in list(dirs):
            q=base/sub
            if unsafe(q) or SECRET.search(sub):dirs.remove(sub);review.append({'source':str(q.relative_to(downloads)),'reason':'linked or sensitive directory skipped'})
        for name in files:
            src=base/name;rel=src.relative_to(downloads);scanned+=1
            if time.monotonic()-last>=5:print(f'Scanned {scanned} files | identified {len(plan)} | {time.monotonic()-start:.1f}s',flush=True);last=time.monotonic()
            if unsafe(src) or not src.is_file():review.append({'source':str(rel),'reason':'linked or nonregular file'});continue
            if src.resolve()==Path(__file__).resolve():continue
            try:
                cat,why=classify(src,rel)
                if not cat:
                    # Generic files are not moved; list for manual review.
                    review.append({'source':str(rel),'reason':why});continue
                # A unique run subfolder preserves all downloaded versions, including duplicates.
                dest=root/cat/stamp/rel
                if str(dest).casefold() in reserved:raise RuntimeError('Destination collision')
                reserved.add(str(dest).casefold())
                plan.append({'source':str(rel),'destination':str(dest.relative_to(root)),'sha256':digest(src),'bytes':src.stat().st_size,'category':why})
            except (OSError,RuntimeError) as e:review.append({'source':str(rel),'reason':type(e).__name__})
    save('MOVE_PLAN.json',plan);save('NOT_MOVED_REVIEW.json',review)
    print(f'\nScanned: {scanned} | Identified: {len(plan)} | Not selected/review: {len(review)}',flush=True)
    for x in plan:print(f"{x['source']} -> {x['destination']}")
    print('Plan: '+str(ev/'MOVE_PLAN.json'))
    print('Unselected list: '+str(ev/'NOT_MOVED_REVIEW.json'))
    moved=[];failed=[];approved=False
    if plan:
        approved=input('\nType MOVE to archive these files; any other input cancels: ').strip()=='MOVE'
    if approved:
        for i,x in enumerate(plan,1):
            src=downloads/x['source'];dst=root/x['destination']
            try:
                if any(unsafe(p) for p in [src.parent,*[p for p in src.parents if p.is_relative_to(downloads)]]):raise RuntimeError('Unsafe source parent')
                safe_dir(root,dst.parent.relative_to(root));move_verified(src,dst,x['sha256']);moved.append(x)
            except Exception as e:failed.append({'source':x['source'],'destination':x['destination'],'error':type(e).__name__,'source_exists':src.exists(),'destination_exists':dst.exists()})
            save('MOVED.json',moved);save('FAILED.json',failed)
            print(f'[{i}/{len(plan)}] Processed | {time.monotonic()-start:.1f}s',flush=True)
    final={'STATUS':'REVIEW_REQUIRED' if failed else ('PASS' if approved or not plan else 'CANCELLED'),'SELF_TEST':checks,'SCANNED':scanned,'IDENTIFIED':len(plan),'MOVED':len(moved),'FAILED':len(failed),'NOT_SELECTED':len(review),'GIT_MODIFIED':'NO_GIT_COMMANDS','EVIDENCE_PATH':str(ev),'D5A_MOVED_TO':[str(root/x['destination']) for x in moved if Path(x['source']).name.lower().startswith('btwn_b5_2d5a_https')],'ELAPSED_SECONDS':round(time.monotonic()-start,2)}
    save('FINAL_REPORT.json',final);print('\n===== DOWNLOADS ORGANIZER FINAL REPORT =====');print(json.dumps(final,ensure_ascii=False,indent=2));print('===== END FINAL REPORT =====');return int(bool(failed))
if __name__=='__main__':
    try:sys.exit(main())
    except Exception as e:print('STOP:',str(e));sys.exit(1)
