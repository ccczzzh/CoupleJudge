from pathlib import Path
import hashlib, json, re, subprocess, zipfile

root = Path.cwd()
repo = root / 'Development/R33Candidate'
out = Path(__file__).resolve().parent
runs = root / 'Testing/Runs'
d = runs / 'pr75-delivery-fba4cd9c4a2d474b'
s = runs / 'pr75-isolated-fba4cd9c4a2d474b'
b = s / 'build-a'
head = '0aba977789a7cc1e876374dd772050cd325e9daa'
prev = '9943a79c5e7f6e3d5eff962f7c5f081ff751d872'
main = '807d6df69375632bccd2276227f101aa5903aeff'
folder = 'Development/Review/B53_F06_R33/'
def git(*args, cwd=repo):
    return subprocess.check_output(['git','--no-replace-objects','--no-optional-locks','-c','safe.directory='+cwd.as_posix(),'-C',str(cwd),*args])
def ref(expr,cwd=repo):
    return git('rev-parse',expr,cwd=cwd).decode().strip()
def sha(data):
    return hashlib.sha256(data).hexdigest().upper()
def obj(path):
    return json.loads(path.read_bytes())
def check(ok, msg):
    if not ok:
        raise ValueError(msg)
r = obj(s/'results.json')
st = obj(b/'statement.json')
i = obj(d/'inputs.json')
check(ref('HEAD') == head == r['head'] == r['expectedHead'] == i['candidate'] == st['Candidate'], 'HEAD')
check(ref('HEAD^') == prev == i['previous'] and ref('HEAD^{tree}') == i['candidateTree'] == st['Tree'], 'parent/tree')
check(ref(main+'^{tree}',root) == i['governanceTree'] and i['governance']==main,'governance')
check(git('branch','--show-current').strip()==b'ai/windows/b53-f06-r33' and not git('status','--porcelain','-uall'),'workspace')
check(git('diff','--full-index','--binary',prev,head)==(d/'increment.patch').read_bytes(),'patch')
changed=obj(d/'changed-sources.json')
check(git('diff','--name-only',prev,head).decode().splitlines()==[x['path'] for x in changed],'paths')
for item in changed+[dict(path=folder+x['file'],**{k:x[k] for k in ['blob','sha256']}) for x in r['sources']]:
    p=item['path']
    data=git('cat-file','blob',head+':'+p)
    check(ref(head+':'+p)==item['blob'] and sha(data)==item['sha256'] and data==(repo/p).read_bytes(),p)
gov=obj(d/'governance-fingerprints.json')
for x in gov:
    p=x['path']
    data=git('cat-file','blob',main+':'+p,cwd=root)
    check(data==(d/'governance'/p).read_bytes() and sha(data)==x['sha256'] and ref(main+':'+p,root)==x['blob'],p)
for x in obj(d/'evidence-sha256.json'):
    p=Path(x['path']).resolve()
    check((p.is_relative_to(d) or p.is_relative_to(s)) and sha(p.read_bytes())==x['sha256'],p.name)
check(sha((s/'results.json').read_bytes())=='858FBE2B9D7789A9E305552CEBC52D9E75F01FADB5957EC4A9728444BF9135EE','result hash')
check(r['compile']==obj(s/'compile.json') and r['compile']['success'] and r['exit']==0,'compile/exit')
check([x['id'] for x in r['results']]==[1,2,3,4,15,16,18,19,20,23,28,29],'case IDs')
for x in r['results']:
    check(x['status']=='PASS' and f"{x['id']} {x['name']} PASS" in (d/'stdout.txt').read_text(),x['name'])
for name in ['exit.txt','stdout.txt','stderr.txt']:
    check((d/name).read_bytes()==(s/name).read_bytes(),name)
check((s/'exit.txt').read_bytes()==b'0' and not (s/'stderr.txt').stat().st_size,'raw exit/stderr')
check(st['Target']=='win-x64' and st['Sdk']=='10.0.401' and st['Runtime']=='10.0.12','toolchain')
check(sha((b/'toolchain.json').read_bytes())==st['Toolchain'] and sha((b/'Start-VerifiedIssuer.ps1').read_bytes())==st['Launcher'],'toolchain/launcher bytes')
for n,h in obj(b/'inputs.json').items():
    check(sha((b/'src'/n).read_bytes())==h==sha(git('cat-file','blob',head+':'+folder+n)),n)
check(set(st['Images'])=={'issuer.exe','observer.exe','controller.exe'},'role set')
for n,h in st['Images'].items():
    check(sha((b/Path(n).stem/n).read_bytes())==h,n)
reports=list(s.glob('*/native-report.json'))
check(len(reports)==1,'report count')
report=obj(reports[0])
check(report['r33_evidence_sha256']==sha((reports[0].parent/'fixture.json').read_bytes()) and report['scope']=='B53/F06/R33/native-only' and report['business_acceptance']=='NOT_EXECUTED' and report['full_integration']=='BLOCKED','report')
ret=obj(d/'return.json')
check(ret['head']==head and ret['runnerExit']==0 and ret['tests']==12 and ret['windowsNativeValidation']=='NOT_EXECUTED','return')
package=out/'PR75-0aba977-increment.zip'
entries={}
def add(p, name, redact=False):
    data=p.read_bytes()
    if redact:
        t=data.decode('utf-8-sig')
        for prefix,marker in [(str(root),'<PROJECT>'),('C:\\Program Files','<PROGRAM_FILES>'),('D:\\Program Files','<GIT_PROGRAM_FILES>')]:
            for spelling in [prefix.replace('\\','\\\\'),prefix,prefix.replace('\\','/')]:
                t=t.replace(spelling,marker)
        data=t.encode()
    entries[name]=data
for n in ['inputs.json','exit.txt','stdout.txt','stderr.txt','changed-sources.json','governance-fingerprints.json','evidence-sha256.json','return.json','runner-source.ps1','increment.patch']:
    add(d/n,'delivery/'+n,n in {'inputs.json','stdout.txt','evidence-sha256.json','return.json','runner-source.ps1'})
for n in ['results.json','compile.json','exit.txt','stdout.txt','stderr.txt']:
    add(s/n,'isolated/'+n,n=='stdout.txt')
for n in ['inputs.json','statement.json','toolchain.json']:
    add(b/n,'build/'+n)
for p in s.glob('*/*'):
    if p.is_file() and re.fullmatch('[0-9a-f]{32}',p.parent.name):
        check(p.suffix in {'.consumed','.issued','.verified'} or p.name in {'native-report.json','fixture.json','release.json','release.sig','signed-approval.json','synthetic-public.spki'},'unexpected fixture')
        add(p,'isolated/'+p.relative_to(s).as_posix())
entries['SHA256SUMS.txt']=''.join(sha(v)+'  '+k+'\n' for k,v in entries.items()).encode()
with zipfile.ZipFile(package,'x',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for k,v in entries.items():
        z.writestr(k,v)
with zipfile.ZipFile(package) as z:
    check(z.testzip() is None and all(z.read(k)==v for k,v in entries.items()),'zip readback')
print(json.dumps(dict(files=len(entries),size=package.stat().st_size,archive=sha(package.read_bytes()),patch=sha((d/'increment.patch').read_bytes()),governance=len(gov),originalHashes=len(obj(d/'evidence-sha256.json')),buildInputs=len(obj(b/'inputs.json')),changed=len(changed),sources=len(r['sources']),images=st['Images'])))
