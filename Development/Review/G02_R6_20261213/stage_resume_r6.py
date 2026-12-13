"""G02 resume from existing dedicated network; NEVER releases MySQL FIFO.
R6: reuse exact running R5 main and pinned post-start network snapshot.
No main creation or start; one remaining helper slot only.
Default is read-only; --execute requires scoped approval and reviewed main.
No network creation, cleanup, rule installation, SQL or product source edits.
"""
import argparse
import copy
import hashlib
import base64
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import time
import uuid
from datetime import datetime, timezone

ROOT = Path(r'E:\Code\Unity Hub\Code\CoupleJudge\Testing\Runs\G02_20261213_NETNS')
BRIDGE_OLD = '24e8a9b5eab4658d9450d86e72d7f76330a36914489c8285a028b23e7ef36973'
BRIDGE = 'a5f8b47ad57b62a5003a0b70bf79ef63be608313899384257c2831621e0868bf'
NET = 'a16f1513e6afda797f263e55882e8a7d982936d93df90c9fdd24b00be67e2f8c'
NONCE = 'ccc34a7a34ea4de18a6e36cce8cbc052'
HEAD = '37bdfe4634e8944b3a49af6b7ea14a83594a882a'
OLD_MAIN = '755bd1ee9bd0ae4a930507dd14093860a78fdc57'
R4_MAIN = 'd6a0cf793a2c670c572e2fd226dc6a79aa28899f'
PR_NUMBER = 111
PRIOR_MAIN = '4da98951eddc3d74f0f78f1b1976ff2c05b28142'
R4_RUN = 'resume-c4e890dd9469403b97d7c55568446a53'
R4_SOURCE = 'f48cc6c5002ac9cc0681cb24b32536f157fcb00f5b4568b5e5a993b144cc62c1'
EXISTING_MAIN = '5638e6ef9c0e9b0448a95b2c0b20b4a509c7295b192cf8359ccb6f0f95dc9651'
CONTINUATION_MARKER = 'resume-execution-after-start.json'
R5_RUN = 'resume-753312439ace453c84ccfdfa8f449479'
R5_SOURCE = 'a9ce050ae3e5a8a0587c89e89d0d3d03902e879dc609b8647afef9728579697c'
R5_HASHES = {
 'after-main-start.json':'1821a49dd744941e3b12aa76169efb0992763692e51898be718f95a0d58e9ac0',
 'before-resume-bridge.json':'bc439e1f8401d33af7129ff18875a2eaa057d22ad608f6600bc18ef13fcac693',
 'before-resume.json':'70e4a658230430506678bdb1bd6e3e850cae10e66ea19253ac53d239257e3fd6',
 'command-intent-ec10258f075b49349bbe5bed2eb3adce.json':'65f11c2e6cdb81a5c1213534e9e791e49dd0e20b15c7ebc7f3dc392ba973e165',
 'failure.json':'02a6b640d8c63ef2676bd5f6782be941c82fe932c6c7da046dba423d84e7139b',
 'main.json':'f24504eb94cb39fb05face6688a3106aaabc22f470a427e4915aa051cbbf2157',
 'stage_resume.py':R5_SOURCE}
MARKER_HASHES = {
 'resume-execution.json':'8b7c7b2fe545794962c5367fb501f462bbcd59b2043885af7b76badb21b632e0',
 'resume-execution-r2.json':'d59a822f67c704726a1f36a402313028c922c23b61ad0a0e4649ff9ba15712b7',
 'resume-execution-after-main.json':'e11692af76163a611b86af477e9c612f67598ea9ea4ae63ac0d178b3434dea32'}
DIAGNOSTIC_RUN = 'diagnostic-r5-9fe98fb7f68c460b94f45464434e55db'
DIAGNOSTIC_HASH = 'f7f39c177cef55457bb671e390a4bb18cae291bbf336f54d6696a2d6fb7003c5'
R5_BRIDGE = '13255c6a2a045bae7290d485ba244398e25f29b26488eb3dcce8f784dcabcd61'
MAIN_STATE = ['running','2026-12-13T15:15:15.09505492Z','0001-01-01T00:00:00Z','no','0']
MAIN_PORT = {'3306/tcp':[{'HostIp':'127.0.0.1','HostPort':'11987'}]}
R4_HASHES = {
 'after-main-create-bridge.json':'8865dc6371a112fe29ae095f80de1eef92706224b92534874903548bd8653648',
 'after-main-create.json':'f81627a855e5b5491b0f7f8fa74264313dace3d3435c27ce22964d72995f2a2a',
 'before-resume-bridge.json':'af036e03da4dfa6b2250b4d593e0dc274b6acc16dae881fb2526452bc0d495c9',
 'before-resume.json':'f52763778b31d05941b66440ad7501828ee43b1d91f58ef5865e2be6afb4a31d',
 'command-intent-40fa1a9814e0438c9f90564dc4600867.json':'1ac3814b9f02784732c78eb04db137f3eaf23bf833550fd9ae67986a343c52d8',
 'failure.json':'1fa1f52a18ebb141df34530279cab0b5465911ef920c37f228c5a799e68600bc',
 'main.json':'f24504eb94cb39fb05face6688a3106aaabc22f470a427e4915aa051cbbf2157',
 'stage_resume.py':R4_SOURCE}

FAILED_RUN = 'resume-413b0ab8d7b940dda88a0bd4fae5211a'
FAILED_SOURCE = '55e2d1328f54a9c3d01c3da2cf35b5626f409b79bb292b1695b519d40504b03b'
OBSERVED = '9958bb363f0771f3373f77361fc8d978019b35c727712ddfe388f648565bdee6'
POLICY = 'G02_ONE_OPERATION_CONFIG_EQUIVALENT_BRIDGE'
# Explicit subset of Docker's ordinary default capabilities; no NET_ADMIN/NET_RAW.
MAIN_CAPS = {'CHOWN':0,'DAC_OVERRIDE':1,'FOWNER':3,'FSETID':4,'KILL':5,'SETGID':6,'SETUID':7,'SETPCAP':8,'NET_BIND_SERVICE':10,'SYS_CHROOT':18,'MKNOD':27,'AUDIT_WRITE':29,'SETFCAP':31}
MAIN_MASK = sum(1 << bit for bit in MAIN_CAPS.values())
HELPER_CPUS = '0.5'
REGISTRY_KEY = 'CJ_G02_RESUME6_CANDIDATE_SOURCE'
OWNER_LOGIN = 'ccczzzh'
OWNER_ID = 28344912
OWNER_SCOPE = 'REUSE_RUNNING_MAIN_'+EXISTING_MAIN+'_ONE_HELPER_NO_MAIN_CREATE_OR_START_NO_MYSQL_RELEASE'
REPO = 'ccczzzh/CoupleJudge'
FAIL_HASHES = {'before-resume.json':'6f9db0788f0ce0c7b36c57fe857822294416e6abf8e297b9bc0d93434f375b96', 'failure.json':'9b403118db6104354eb5e46563a4eb4541934b5d802e128da4ea64f7581f3679', 'stage_resume.py':FAILED_SOURCE}
IMAGE = 'sha256:7dcddc01f13bab2f15cde676d44d01f61fc9f99fe7785e86196dfc07d358ae2b'
HASHES = {
 'stage.py':'fdd9b456e6fe2f7d8d9ae1adb8082a2a1aaedf242427a6ca231eda8091735b68',
 'offline.py':'ab9567d4ddaf011e42a851184f3127a35db4eded1ab5aef3c0a9238d5b33d56b',
 'offline.tar':'d3fc83435594d911b71a9aa9d4aca5a709cf89c22c98ccd48b7f35735775fccf',
 'intent.json':'7bf0da350c880afe2c37c9cf0a82e9027a323e47f813e9371f49cfa6ec4c90bd',
 'network.json':'6165426c504bfe2b54d8745815886607be86f83c7dce8ec8aa84f7ed57e58d30',
 'before.json':'c26df7cf60076646de334c7c103ee6c20d8f9385b07749896dddd16bccc7c977',
 'after-network-guard.json':'b35f63c6289cdfbe7ffe8f5b96ff708ec14773d2edb8e617307c378d1c0b00e7',
 'tools.json':'8b949f219d168a95ee15d58b27d578ab27e67b58f7a949a37e72d97f2232f4f6',
 'gate-result.json':'24593ed74dba14fb56640caa207f5c08eb70cd7d4ddefe19435560363fb55c11'}
PREPARE_HASH = '0fb3b4528cc30863e9f4ef493b54ca1531ada41664a906840cf2ac3b605d62ff'


def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def without(d, *keys):
    return {k:v for k,v in d.items() if k not in keys}


def historical_transition(before, after):
    a, b = copy.deepcopy(before), copy.deepcopy(after)
    old = a['networks'].pop(BRIDGE_OLD)
    new = b['networks'].pop(BRIDGE)
    require(old['Id']==BRIDGE_OLD and new['Id']==BRIDGE and old['Name']==new['Name']=='bridge', 'bridge identity')
    require(not old['Containers'] and not new['Containers'], 'bridge active endpoints')
    require(without(old,'Id','Created')==without(new,'Id','Created'), 'bridge configuration drift')
    require(a==b, 'historical resources drifted at prior stop')


def default_bridge(snapshot):
    matches=[(k,n) for k,n in snapshot['networks'].items() if n.get('Name')=='bridge']
    require(len(matches)==1,'default bridge identity ambiguous')
    k,n=matches[0]
    require(re.fullmatch('[a-f0-9]{64}',k) and n.get('Id')==k and n.get('Driver')=='bridge' and n.get('Scope')=='local' and n.get('Internal') is False and n.get('Options',{}).get('com.docker.network.bridge.default_bridge')=='true' and 'Containers' in n and not n['Containers'] and isinstance(n.get('Created'),str) and bool(n['Created']), 'default bridge identity/configuration guard')
    return k,n


def compare(now, reference, dedicated, cids=(), members=()):
    x=copy.deepcopy(now); ref=copy.deepcopy(reference)
    n=x['networks'].pop(NET,None)
    require(n is not None, 'dedicated network absent')
    require(without(n,'Containers')==without(dedicated,'Containers'), 'dedicated network configuration drift')
    require('Containers' in n and set((n['Containers'] or {}).keys())==set(members), 'unexpected dedicated network membership')
    for cid in cids:
        require(x['containers'].pop(cid,None) is not None, 'owned container absent')
    old_id,old=default_bridge(ref); new_id,new=default_bridge(x)
    require(without(old,'Id','Created')==without(new,'Id','Created'),'default bridge non-identity configuration drift')
    if old_id==new_id:
        require(old==new,'same bridge ID with changed metadata')
    else:
        require(old_id not in x['networks'] and new_id not in ref['networks'] and old['Created']!=new['Created'],'invalid bridge identity transition')
    del x['networks'][new_id]; del ref['networks'][old_id]
    require(x==ref, 'protected resource drift outside default bridge identity')
    return {'Id':new_id,'Created':new['Created']}


def failed_attempt(root,ref):
    d=root/FAILED_RUN
    require({p.name for p in d.iterdir()}==set(FAIL_HASHES),'failed evidence file set changed')
    for name,value in FAIL_HASHES.items():
        require(sha(d/name)==value,'failed evidence hash mismatch: '+name)
    f=read(d/'failure.json')
    require(f.get('status')=='FAIL_STOPPED' and f.get('reason')=='protected resource drift (including default bridge)' and 'main' in f and f['main'] is None and 'helper' in f and f['helper'] is None and f.get('mysql_gate')=='NOT_RELEASED','prior attempt not proven stopped before creation')
    marker=read(root/'resume-execution.json')
    require(all(marker.get(k)==v for k,v in dict(bridge=BRIDGE,network=NET,head=HEAD,reviewed_main=PRIOR_MAIN,source_sha256=FAILED_SOURCE).items()),'prior execution marker mismatch')
    require({p.name for p in root.glob('resume-*') if p.is_dir()}=={FAILED_RUN,R4_RUN,R5_RUN},'unexpected resume evidence; no retry')
    snap=read(d/'before-resume.json'); dedicated=snap['networks'].get(NET)
    require(dedicated is not None,'dedicated network missing in failure evidence')
    require(compare(snap,ref,dedicated)['Id']==OBSERVED,'failed snapshot identity mismatch')
    return dedicated


def git(r2,*args):
    p=subprocess.run(['git','--no-optional-locks','-C',str(r2),*args],capture_output=True,text=True,timeout=45,env=dict(os.environ,GIT_TERMINAL_PROMPT='0'))
    require(p.returncode==0,'git '+args[0]+' failed')
    return p.stdout.strip()


def verify_payload(root):
    manifest=read(root/'tools.json')['files']
    require(len(manifest)==13,'tool count mismatch')
    seen=set()
    with tarfile.open(root/'offline.tar','r:') as t:
        for item in t:
            require(item.isfile() and item.name.startswith('g02tool/'),'unsafe tool archive member')
            name=item.name[len('g02tool/'):]
            require(re.fullmatch(r'[A-Za-z0-9_.+-]+',name) and name in manifest and name not in seen,'unexpected tool archive member')
            data=t.extractfile(item).read()
            m=manifest[name]
            require(len(data)==m['size'] and hashlib.sha256(data).hexdigest()==m['sha256'],'tool member hash mismatch')
            seen.add(name)
    require(seen==set(manifest) and {'nft','ld-linux-x86-64.so.2'}<=seen,'tool archive incomplete')


def docker(*args, data=None, env=None):
    # Reuse the pinned stage.py command and prepare.py inventory projection,
    # without importing executable local dependencies.
    try:
        p=subprocess.run(['docker','--context','desktop-linux',*args],input=data,capture_output=True,env=env,timeout=90)
    except subprocess.TimeoutExpired:
        raise RuntimeError('Docker command failed: '+args[0]+' exit=TIMEOUT') from None
    require(p.returncode==0,'Docker command failed: '+args[0]+' exit='+str(p.returncode))
    return p.stdout.decode().strip()


def inventory():
    c=docker('ps','-aq','--no-trunc').splitlines()
    states=docker('container','inspect','--format','{{.Id}} {{.State.Status}} {{.State.StartedAt}} {{.State.FinishedAt}} {{.HostConfig.RestartPolicy.Name}} {{.RestartCount}}',*c).splitlines()
    ns=docker('network','ls','-q','--no-trunc').splitlines()
    nets=json.loads(docker('network','inspect',*ns))
    require(len(c)==len(set(c))==len(states) and {line.split()[0] for line in states}==set(c),'container inventory incomplete')
    require(len(ns)==len(set(ns))==len(nets) and {n['Id'] for n in nets}==set(ns),'network inventory incomplete')
    return dict(containers={line.split()[0]:line.split()[1:] for line in states},networks={n['Id']:n for n in nets},images=sorted(docker('image','ls','-aq','--no-trunc').splitlines()),volumes=sorted(docker('volume','ls','-q').splitlines()))


def gh_json(endpoint):
    # Read-only GET; no token values or response errors are printed.
    try:
        p=subprocess.run(['gh','api','--hostname','github.com','--method','GET',endpoint],capture_output=True,text=True,timeout=45)
    except (OSError,subprocess.TimeoutExpired):
        raise RuntimeError('GitHub read-only API unavailable') from None
    require(p.returncode==0,'GitHub read-only API failed')
    return json.loads(p.stdout)


def owner_confirmation_text(candidate, source_hash, review):
    # The Owner posts this exact attestation directly on PR111 after the
    # independent PASS. Shared GitHub login does not authenticate AI sessions.
    return '\n'.join((
        'G02_OWNER_CONFIRMATION_V1',
        'PR='+str(PR_NUMBER), 'BASE='+OLD_MAIN, 'HEAD='+candidate,
        'SOURCE_SHA256='+source_hash, 'REVIEW_ID='+str(review['id']),
        'REVIEWER_LOGIN='+review['user']['login'],
        'REVIEWER_ID='+str(review['user']['id']),
        'REVIEW_BODY_SHA256='+hashlib.sha256(review['body'].encode('utf-8')).hexdigest(),
        'INDEPENDENT_SESSION=CONFIRMED',
        'NO_CANDIDATE_SOURCE_DEVELOPMENT_OR_MODIFICATION=CONFIRMED',
        'ACTUAL_DIFF_SOURCE_EVIDENCE_REVIEW=CONFIRMED',
        'MERGE=APPROVED', 'EXECUTION_POLICY='+POLICY,
        'EXECUTION_SCOPE='+OWNER_SCOPE))


def validate_owner_confirmation(pr, candidate, source_hash, review, confirmation, confirmation_id):
    # Verify an immutable-in-scope, explicitly selected top-level PR comment.
    # This is procedural Owner attestation, not cryptographic session identity.
    owner=pr['base']['repo']['owner']
    require(owner['login']==OWNER_LOGIN and owner['id']==OWNER_ID,
            'repository Owner identity mismatch')
    author=confirmation['user']; reviewer=review['user']
    require(type(confirmation_id) is int and confirmation_id>0 and confirmation['id']==confirmation_id
            and confirmation['issue_url']=='https://api.github.com/repos/'+REPO+'/issues/'+str(PR_NUMBER)
            and author['login']==OWNER_LOGIN and author['id']==OWNER_ID
            and confirmation['author_association']=='OWNER', 'Owner confirmation identity/PR mismatch')
    require(isinstance(reviewer['login'],str) and bool(reviewer['login'])
            and type(reviewer['id']) is int and reviewer['id']>0, 'reviewer account identity missing')
    require(confirmation['body'].strip()==owner_confirmation_text(candidate,source_hash,review),
            'Owner confirmation does not bind exact review/source/candidate/scope')
    def utc(value):
        t=datetime.fromisoformat(value.replace('Z','+00:00'))
        require(t.tzinfo is not None,'authorization timestamp missing timezone')
        return t
    require(confirmation['created_at']==confirmation['updated_at']
            and utc(review['submitted_at'])<=utc(confirmation['created_at'])<=utc(pr['merged_at']),
            'Owner confirmation edited or outside review-to-merge window')


def validate_review_binding(pr, merge, record, reviewed_main, source_hash, review, review_id, confirmation, confirmation_id):
    candidate=pr['head']['sha']
    require(pr['number']==PR_NUMBER and pr['state']=='closed' and pr['merged'] is True and pr['merge_commit_sha']==reviewed_main and pr['base']['ref']=='main' and pr['base']['repo']['full_name']==REPO and pr['head']['repo']['full_name']==REPO,'PR111 exact merge binding missing')
    require(merge['sha']==reviewed_main and [p['sha'] for p in merge['parents']]==[OLD_MAIN,candidate],'PR111 merge parents mismatch')
    require(record['type']=='SCRIPT_SHA256' and record['value']==source_hash and record['object']=='stage_resume_r6.py','merged registry source identity mismatch')
    body=review['body']
    require(review['id']==review_id and review['commit_id']==candidate and review['state'] in ('COMMENTED','APPROVED') and body.startswith('PASS_SCOPED') and source_hash in body and candidate in body,'independent review not bound to exact source/candidate')
    validate_owner_confirmation(pr,candidate,source_hash,review,confirmation,confirmation_id)


def verify_reviewed_main(r2, reviewed_main, review_id, confirmation_id):
    require(reviewed_main and re.fullmatch('[a-f0-9]{40}',reviewed_main) and reviewed_main!=OLD_MAIN,'reviewed canonical synchronization commit required')
    require(type(review_id) is int and review_id>0,'exact independent review ID required')
    require(type(confirmation_id) is int and confirmation_id>0,'exact Owner confirmation comment ID required')
    remote=git(r2,'ls-remote','https://github.com/'+REPO+'.git','refs/heads/main')
    require(remote.split()==[reviewed_main,'refs/heads/main'],'reviewed main no longer current')
    pr=gh_json('repos/'+REPO+'/pulls/'+str(PR_NUMBER))
    merge=gh_json('repos/'+REPO+'/commits/'+reviewed_main)
    blob=gh_json('repos/'+REPO+'/contents/docs/BASELINE_REGISTRY.json?ref='+reviewed_main)
    # Large registry: contents API may omit inline content; use Git blob by exact SHA.
    if not blob.get('content'):
        blob=gh_json('repos/'+REPO+'/git/blobs/'+blob['sha'])
    require(blob['encoding']=='base64','registry encoding mismatch')
    reg=json.loads(base64.b64decode(blob['content']))
    review=gh_json('repos/'+REPO+'/pulls/'+str(PR_NUMBER)+'/reviews/'+str(review_id))
    confirmation=gh_json('repos/'+REPO+'/issues/comments/'+str(confirmation_id))
    validate_review_binding(pr,merge,reg['records'][REGISTRY_KEY],reviewed_main,sha(Path(__file__)),review,review_id,confirmation,confirmation_id)


def configured_caps(values, expected):
    # Docker 29.10.1 returns canonical CAP_* names. Accept only the two
    # exact documented representations, not aliases, case folding or duplicates.
    require(isinstance(values,list) and all(isinstance(v,str) for v in values), 'capability list invalid')
    normalized=[v[4:] if v.startswith('CAP_') else v for v in values]
    require(len(normalized)==len(set(normalized)) and set(normalized)==set(expected), 'configured capability allowlist mismatch')


def r4_checkpoint(root,ref,dedicated):
    d=root/R4_RUN
    require({p.name for p in d.iterdir()}==set(R4_HASHES),'R4 evidence file set changed')
    for name,value in R4_HASHES.items():
        require(sha(d/name)==value,'R4 evidence hash mismatch: '+name)
    f=read(d/'failure.json')
    require(f==dict(status='FAIL_STOPPED',reason='main identity/capability guard',main=EXISTING_MAIN,helper=None,mysql_gate='NOT_RELEASED',docker_outcome='RECHECK_REQUIRED_NO_RETRY'),'R4 failure mismatch')
    require(read(d/'main.json')==EXISTING_MAIN,'R4 saved main mismatch')
    intent=read(d/'command-intent-40fa1a9814e0438c9f90564dc4600867.json')
    require(intent.get('action')=='create' and intent.get('target_role')=='main','R4 command intent mismatch')
    marker=read(root/'resume-execution-r2.json')
    require(all(marker.get(k)==v for k,v in dict(policy=POLICY,network=NET,head=HEAD,reviewed_main=R4_MAIN,review_id=6320367942,owner_confirmation_id=7674402534,source_sha256=R4_SOURCE,evidence_dir=R4_RUN).items()),'R4 execution marker mismatch')
    before=read(d/'before-resume.json'); after=read(d/'after-main-create.json')
    a=compare(before,ref,dedicated); b=compare(after,ref,dedicated,[EXISTING_MAIN])
    require(read(d/'before-resume-bridge.json')=={'stage':'before-resume',**a} and read(d/'after-main-create-bridge.json')=={'stage':'after-main-create',**b},'R4 bridge evidence mismatch')
    state=after['containers'][EXISTING_MAIN]
    require(state==['created','0001-01-01T00:00:00Z','0001-01-01T00:00:00Z','no','0'],'R4 main not proven never started')
    return state,b


def active_network(before, after):
    # One exact observed transition. Do not discard Status in general or for
    # another network. No later IPAM accounting or endpoint drift is accepted.
    require(without(before,'Containers','Status')==without(after,'Containers','Status'), 'dedicated static config changed')
    require(before['Containers']=={} and set(after['Containers'])=={EXISTING_MAIN},'dedicated membership transition mismatch')
    def status(used,available):
        return {'IPAM':{'Subnets':{'172.26.0.0/16':{'IPsInUse':used,'DynamicIPsAvailable':available}}}}
    require(before['Status']==status(3,65533) and after['Status']==status(4,65532),'dedicated IPAM accounting transition mismatch')
    return after


def compare_running(now, ref, active, cids):
    result=compare(now,ref,active,cids,[EXISTING_MAIN])
    require(now['networks'][NET]==active,'pinned active network endpoint or status drift')
    require(now['containers'][EXISTING_MAIN]==MAIN_STATE,'running main lifecycle drift')
    return result


def r5_checkpoint(root,ref,dedicated,created_state):
    d=root/R5_RUN
    require({p.name for p in d.iterdir()}==set(R5_HASHES),'R5 evidence file set changed')
    for name,value in R5_HASHES.items():
        require(sha(d/name)==value,'R5 evidence hash mismatch: '+name)
    for name,value in MARKER_HASHES.items():
        require(sha(root/name)==value,'historical marker hash mismatch: '+name)
    require(sha(root/DIAGNOSTIC_RUN/'report.json')==DIAGNOSTIC_HASH,'R5 diagnostic report hash mismatch')
    f=read(d/'failure.json')
    require(f==dict(status='FAIL_STOPPED',reason='dedicated network configuration drift',main=EXISTING_MAIN,helper=None,mysql_gate='NOT_RELEASED',docker_outcome='RECHECK_REQUIRED_NO_RETRY'),'R5 failure mismatch')
    require(read(d/'main.json')==EXISTING_MAIN,'R5 saved main mismatch')
    intent=read(d/'command-intent-ec10258f075b49349bbe5bed2eb3adce.json')
    require(intent==dict(action='start',target_role=EXISTING_MAIN,utc='2026-12-13T15:15:15.031491+00:00'),'R5 command intent mismatch')
    marker=read(root/'resume-execution-after-main.json')
    require(all(marker.get(k)==v for k,v in dict(reused_main=EXISTING_MAIN,policy=POLICY,network=NET,head=HEAD,reviewed_main=OLD_MAIN,review_id=6320528761,owner_confirmation_id=7674777167,source_sha256=R5_SOURCE,evidence_dir=R5_RUN).items()),'R5 execution marker mismatch')
    before=read(d/'before-resume.json'); after=read(d/'after-main-start.json')
    a=compare(before,ref,dedicated,[EXISTING_MAIN]); require(a['Id']==R5_BRIDGE,'R5 bridge identity mismatch')
    require(read(d/'before-resume-bridge.json')=={'stage':'before-resume',**a},'R5 bridge evidence mismatch')
    require(before['networks'][NET]==dedicated and before['containers'][EXISTING_MAIN]==created_state,'R5 prestart snapshot mismatch')
    active=active_network(before['networks'][NET],after['networks'][NET])
    b=compare_running(after,ref,active,[EXISTING_MAIN])
    require(a==b,'R5 bridge changed during start')
    # Compare full saved before/after snapshots: only main state and the
    # already validated dedicated network transition may differ.
    expected=copy.deepcopy(before); expected['containers'][EXISTING_MAIN]=MAIN_STATE; expected['networks'][NET]=active
    require(expected==after,'unexpected R5 start resource delta')
    return active,b


def verify_existing_command(d):
    gate='set -eu; umask 077; rm -f /dev/shm/g02-start; mkfifo /dev/shm/g02-start; IFS= read -r permit </dev/shm/g02-start; rm -f /dev/shm/g02-start; test "$permit" = "$1"; shift; exec /usr/local/bin/docker-entrypoint.sh "$@"'
    cfg=d['Config']
    require(cfg['Entrypoint']==['/bin/bash'] and cfg['Cmd']==['-c',gate,'g02',NONCE,'mysqld','--character-set-server=utf8mb4','--collation-server=utf8mb4_0900_bin','--skip-log-bin','--mysqlx=0'],'existing main gated command mismatch')
    env=dict(v.split('=',1) for v in cfg['Env'] if '=' in v)
    require(env.get('MYSQL_DATABASE')=='btwn_b4_synthetic' and env.get('MYSQL_USER')=='btwn_b4_test' and all(re.fullmatch('[a-f0-9]{48}',env.get(k,'')) for k in ('MYSQL_PASSWORD','MYSQL_ROOT_PASSWORD')),'existing main synthetic environment mismatch')


def check_caps(actual, mask):
    require(actual=={'CapEff:':mask,'CapBnd:':mask},'runtime capability allowlist mismatch')


def helper_limits(h):
    require(h['Memory']==96*1024**2 and h['NanoCpus']==500000000 and h['PidsLimit']==24,'helper resource limits')


def preflight(root, r2, old):
    require(sys.flags.optimize==0,'optimized Python not allowed')
    for name,digest in HASHES.items():
        require(sha(root/name)==digest,'hash mismatch: '+name)
    require(sha(old/'prepare.py')==PREPARE_HASH,'prepare hash mismatch')
    verify_payload(root)
    require(git(r2,'rev-parse','HEAD')==HEAD and not git(r2,'status','--porcelain'),'R2 identity/status mismatch')
    intent=read(root/'intent.json')
    name='btwn-b4-'+NONCE[:14]; net='btwn-g02-'+NONCE[:14]+'-net'
    require(all(intent.get(k)==v for k,v in dict(nonce=NONCE,name=name,net=net,helper=name+'-netsetup').items()),'intent mismatch')
    require(read(root/'network.json')==NET,'saved network mismatch')
    require(not any((root/n).exists() for n in ('main.json','helper.json','binding.json')),'prior container creation evidence exists; do not retry')
    before=read(root/'before.json'); ref=read(root/'after-network-guard.json')
    historical_transition(before,ref)
    require(len(ref['containers'])==18 and len(ref['networks'])==11 and IMAGE in ref['images'],'prior inventory shape mismatch')
    p=subprocess.run(['docker','context','inspect','desktop-linux','--format','{{.Endpoints.docker.Host}}'],capture_output=True,text=True,timeout=30)
    require(p.returncode==0 and p.stdout.strip()=='npipe:////./pipe/dockerDesktopLinuxEngine','Docker context mismatch')
    require(docker('version','--format','{{.Server.Version}}')=='29.10.1','engine version changed')
    expected_d=failed_attempt(root,ref)
    now=inventory(); d=now['networks'].get(NET)
    require(d is not None and d['Id']==NET and d['Name']==net and d['Driver']=='bridge' and d['Scope']=='local' and not d['Internal'] and not d['EnableIPv6'] and set(d['Containers'])=={EXISTING_MAIN} and d['Labels'].get('btwn.b4.nonce')==NONCE and d['Options'].get('com.docker.network.bridge.enable_icc')=='false','dedicated network guard')
    state,previous=r4_checkpoint(root,ref,expected_d)
    active,last=r5_checkpoint(root,ref,expected_d,state)
    observed=compare_running(now,ref,active,[EXISTING_MAIN])
    if observed['Id']==last['Id']:
        require(observed==last,'existing bridge metadata drift')
    return ref,active,name,net,observed


def execute(ref, dedicated, name, net, root, reviewed_main, observed, review_id, confirmation_id):
    # Prepare evidence before the shared retry marker; no Docker mutation yet.
    marker=root/CONTINUATION_MARKER  # new exact checkpoint, both historical markers required
    out=root/('resume-'+uuid.uuid4().hex)
    out.mkdir()
    def save(n,o):
        with (out/n).open('x',encoding='utf-8') as f:
            json.dump(o,f,indent=2)
            f.flush(); os.fsync(f.fileno())
    states={}
    transitions=[{'stage':'preflight',**observed}]
    def snap(tag,cids=(),members=(),expected_states=()):
        now=inventory(); save(tag+'.json',now)
        require(tuple(members)==(EXISTING_MAIN,),'running dedicated membership expectation mismatch')
        current=compare_running(now,ref,dedicated,cids)
        previous=transitions[-1]
        if current['Id']==previous['Id']:
            require(current['Created']==previous['Created'],'same bridge ID with changed creation time')
        else:
            require(all(v['Id']!=current['Id'] for v in transitions),'previous bridge identity reappeared')
        transitions.append({'stage':tag,**current})
        save(tag+'-bridge.json',transitions[-1])
        require(len(cids)==len(expected_states),'owned state expectation missing')
        for cid,wanted in zip(cids,expected_states):
            state=now['containers'][cid]
            require(len(state)==5 and state[0]==wanted and state[-2:]==['no','0'],'owned lifecycle drift')
            if cid in states and states[cid][0]==wanted:
                require(state==states[cid],'owned lifecycle timestamps changed')
            states[cid]=state

    # Record an intent before every side-effecting Docker call; a missing ID on
    # interruption is not proof that a daemon-side operation did not occur.
    def run(*a,**kw):
        if a[0] in ('create','start','cp'):
            save('command-intent-'+uuid.uuid4().hex+'.json',{'action':a[0],'target_role':('helper' if (a[0]=='create' and name+'-netsetup' in a) else 'main' if a[0]=='create' else a[-1]),'utc':datetime.now(timezone.utc).isoformat()})
        return docker(*a,**kw)
    def inspect(cid): return json.loads(run('inspect',cid))[0]
    def safe_mounts(d, size):
        h=d['HostConfig']
        require(not h['Privileged'] and not h['AutoRemove'] and not h.get('Binds') and not h.get('Mounts') and not h.get('Devices') and h['RestartPolicy']['Name']=='no' and h['Tmpfs']=={'/var/lib/mysql':'rw,size='+size} and all(m['Type']=='tmpfs' and m['Destination']=='/var/lib/mysql' for m in d['Mounts']),'mount/privilege guard')
        require('no-new-privileges' in ' '.join(h.get('SecurityOpt') or []),'no-new-privileges missing')
    def wait_fifo(cid,path):
        for _ in range(15):
            try:
                if run('exec',cid,'bash','-c','test -p '+path+' && cat /proc/1/comm')=='bash': return
            except RuntimeError: pass
            time.sleep(1)
        raise RuntimeError('waiting entrypoint not verified')
    def caps(cid):
        v=run('exec',cid,'bash','-c','grep -E "^(CapEff|CapBnd):" /proc/1/status')
        return {k:int(x,16) for k,x in (line.split() for line in v.splitlines())}
    cid=EXISTING_MAIN; hid=None
    print('EVIDENCE_DIR='+str(out),flush=True)
    try:
        with (out/'stage_resume.py').open('xb') as f:
            f.write(Path(__file__).read_bytes()); f.flush(); os.fsync(f.fileno())
        with marker.open('x',encoding='utf-8') as f:
            json.dump(dict(reused_main=EXISTING_MAIN,policy=POLICY,bridge_at_preflight=observed,network=NET,head=HEAD,reviewed_main=reviewed_main,review_id=review_id,owner_confirmation_id=confirmation_id,source_sha256=sha(Path(__file__)),evidence_dir=out.name,utc=datetime.now(timezone.utc).isoformat()),f)
            f.flush(); os.fsync(f.fileno())
        snap('before-resume',[cid],[cid],['running'])
        save('main.json',cid); print('REUSED_MAIN_ID='+cid,flush=True)
        d=inspect(cid); h=d['HostConfig']; safe_mounts(d,'1024m')
        require(d['Id']==cid and d['Name']=='/'+name and d['Image']==IMAGE and d['State']['Status']=='running' and d['State']['Running'] is True and d['State']['StartedAt']==MAIN_STATE[1] and d['State']['FinishedAt']==MAIN_STATE[2] and d['RestartCount']==0 and d['Config']['Labels']['btwn.b4.nonce']==NONCE and h['CapDrop']==['ALL'],'main identity/capability guard')
        configured_caps(h['CapAdd'],MAIN_CAPS)
        verify_existing_command(d)
        require(h['Memory']==1536*1024**2 and h['NanoCpus']==2000000000 and h['PidsLimit']==256,'main resource limits')
        require(h['NetworkMode'] in (NET,net) and set(d['NetworkSettings']['Networks'])=={net} and h['PortBindings']=={'3306/tcp':[{'HostIp':'127.0.0.1','HostPort':''}]},'main network guard')
        # Main was already started by R5. Never start or recreate it.
        ports={k:v for k,v in d['NetworkSettings']['Ports'].items() if v}
        require(ports==MAIN_PORT,'actual loopback binding changed')
        require(d['State']['Running'] and d['RestartCount']==0 and set(d['NetworkSettings']['Networks'])=={net},'main running identity')
        save('binding.json',ports); wait_fifo(cid,'/dev/shm/g02-start')
        c=caps(cid); check_caps(c,MAIN_MASK)
        save('main-runtime-caps.json',c)
        snap('before-helper-create',[cid],[cid],['running'])
        helper='set -eu; umask 077; mkfifo /dev/shm/g02-finish; read -r done </dev/shm/g02-finish; test "$done" = finish'
        hid=run('create','--pull=never','--name',name+'-netsetup','--label','btwn.g02.setup='+NONCE,'--network','container:'+cid,'--cap-drop','ALL','--cap-add','NET_ADMIN','--security-opt','no-new-privileges=true','--tmpfs','/var/lib/mysql:rw,size=1m','--memory','96m','--cpus',HELPER_CPUS,'--pids-limit','24','--restart=no','--entrypoint','/bin/bash',IMAGE,'-c',helper)
        save('helper.json',hid); print('HELPER_ID='+hid,flush=True)
        require(re.fullmatch('[a-f0-9]{64}',hid),'bad helper ID')
        snap('after-helper-create',[cid,hid],[cid],['running','created']); d=inspect(hid); h=d['HostConfig']; safe_mounts(d,'1m')
        require(d['Id']==hid and d['Name']=='/'+name+'-netsetup' and d['Image']==IMAGE and d['State']['Status']=='created' and d['Config']['Labels']['btwn.g02.setup']==NONCE and h['NetworkMode']=='container:'+cid and h['CapDrop']==['ALL'] and not h['PortBindings'],'helper guard'); configured_caps(h['CapAdd'],{'NET_ADMIN'}); helper_limits(h)
        run('cp','-',hid+':/',data=(root/'offline.tar').read_bytes()); snap('after-tool-copy',[cid,hid],[cid],['running','created'])
        run('start',hid); snap('after-helper-start',[cid,hid],[cid],['running','running']); wait_fifo(hid,'/dev/shm/g02-finish')
        require(inspect(hid)['State']['Running'] and inspect(hid)['RestartCount']==0,'helper running guard')
        hc=caps(hid); check_caps(hc,1<<12)
        mn=run('exec',cid,'readlink','/proc/1/ns/net'); hn=run('exec',hid,'readlink','/proc/1/ns/net')
        require(re.fullmatch(r'net:\[\d+\]',mn) and mn==hn,'namespace identity mismatch')
        wait_fifo(cid,'/dev/shm/g02-start'); check_caps(caps(cid),MAIN_MASK)
        require({k:v for k,v in inspect(cid)['NetworkSettings']['Ports'].items() if v}==MAIN_PORT,'final loopback binding drift')
        snap('final',[cid,hid],[cid],['running','running'])
        save('result.json',dict(status='GATED_CONTAINERS_READY',main=cid,helper=hid,ports=ports,namespace=mn,main_caps=c,helper_caps=hc,bridge_observations=transitions,mysql_gate='NOT_RELEASED',rules='NOT_EXECUTED'))
        print('STAGE_RESULT=GATED_CONTAINERS_READY')
    except BaseException as e:
        # Covers catchable Ctrl+C / SystemExit; hard kill or disk failure may
        # still prevent evidence persistence. Never infer no side effects.
        reason=type(e).__name__ if isinstance(e,(KeyboardInterrupt,SystemExit)) else str(e)
        try:
            save('failure.json',dict(status='FAIL_STOPPED',reason=reason,main=cid,helper=hid,mysql_gate='NOT_RELEASED',docker_outcome='RECHECK_REQUIRED_NO_RETRY'))
        except BaseException:
            print('FAILURE_RECORD=NOT_CONFIRMED; preserve marker and evidence; no retry',flush=True)
        raise


def self_test():
    count=0
    def reject(fn):
        nonlocal count
        try: fn()
        except (RuntimeError,KeyError): count+=1; return
        raise AssertionError('guard unexpectedly accepted')
    def accept(fn):
        nonlocal count
        fn(); count+=1
    old={'Id':BRIDGE_OLD,'Name':'bridge','Created':'a','Containers':{},'Driver':'bridge','Scope':'local','Internal':False,'Options':{'com.docker.network.bridge.default_bridge':'true'},'IPAM':{'Config':[{'Subnet':'172.17.0.0/16'}]}}
    a={'containers':{'x':['exited']},'images':['i'],'volumes':['v'],'networks':{BRIDGE_OLD:old,'other':{'Name':'other'}}}
    b=copy.deepcopy(a); n=b['networks'].pop(BRIDGE_OLD); n.update(Id=BRIDGE,Created='b'); b['networks'][BRIDGE]=n
    accept(lambda:historical_transition(a,b))
    x=copy.deepcopy(b); x['networks'][BRIDGE]['Options']['x']=2; reject(lambda:historical_transition(a,x))
    x=copy.deepcopy(b); x['containers']['x']=['running']; reject(lambda:historical_transition(a,x))
    dedicated={'Id':NET,'Containers':{},'Options':{'icc':'false'}}; x=copy.deepcopy(b); x['networks'][NET]=dedicated
    accept(lambda:compare(x,b,dedicated))
    y=copy.deepcopy(x); n=y['networks'].pop(BRIDGE); n.update(Id=OBSERVED,Created='c'); y['networks'][OBSERVED]=n
    accept(lambda:compare(y,b,dedicated))
    z=copy.deepcopy(y); n=z['networks'].pop(OBSERVED); n.update(Id='f'*64,Created='d'); z['networks']['f'*64]=n
    accept(lambda:compare(z,b,dedicated))
    for key,value in [('Options',{}),('IPAM',{}),('Containers',{'bad':{}}),('EnableIPv6',True),('Created','b')]:
        z=copy.deepcopy(y); z['networks'][OBSERVED][key]=value; reject(lambda:compare(z,b,dedicated))
    z=copy.deepcopy(x); z['networks'][BRIDGE]['Created']='new'; reject(lambda:compare(z,b,dedicated))
    z=copy.deepcopy(y); z['networks'][NET]['Containers']={'bad':{}}; reject(lambda:compare(z,b,dedicated))
    z=copy.deepcopy(y); z['networks'][NET]['Options']={'icc':'true'}; reject(lambda:compare(z,b,dedicated))
    z=copy.deepcopy(y); z['networks']['other']['Name']='changed'; reject(lambda:compare(z,b,dedicated))
    for category,value in [('containers',{'x':['running']}),('images',['j']),('volumes',['w'])]:
        z=copy.deepcopy(y); z[category]=value; reject(lambda:compare(z,b,dedicated))
    z=copy.deepcopy(y); z['networks'][BRIDGE]=b['networks'][BRIDGE]; reject(lambda:compare(z,b,dedicated))
    print(f'SELF_TEST={count}/{count} PASS (synthetic guard checks only)')


def main():
    p=argparse.ArgumentParser(); p.add_argument('--self-test',action='store_true'); p.add_argument('--execute',action='store_true'); p.add_argument('--approved-policy'); p.add_argument('--reviewed-main'); p.add_argument('--review-id',type=int); p.add_argument('--owner-confirmation-id',type=int); args=p.parse_args()
    if args.self_test: self_test(); return
    old=Path(os.environ['LOCALAPPDATA'])/'CJ-G02'/'d0627a1c9ee344b0a3749ba0cd1447a9'/'evidence'; r2=old.parent/'r2'
    if args.execute:
        require(args.approved_policy==POLICY,'explicit scoped configuration policy authorization required')
        verify_reviewed_main(r2,args.reviewed_main,args.review_id,args.owner_confirmation_id)
        require(not (ROOT/CONTINUATION_MARKER).exists(),'continuation marker exists; inspect prior attempt, do not rerun')
    ref,d,name,net,observed=preflight(ROOT,r2,old)
    print('PREFLIGHT=PASS_SCOPED')
    if args.execute: execute(ref,d,name,net,ROOT,args.reviewed_main,observed,args.review_id,args.owner_confirmation_id)
    else: print('STAGE_RESULT=READ_ONLY_COMPLETE; no Docker mutation')


if __name__=='__main__':
    try: main()
    except BaseException as e:
        # Never dump traceback or inspect environment to the conversation.
        if isinstance(e,SystemExit) and e.code==0: raise
        print('STAGE_RESULT=FAIL_STOPPED'); print('REASON='+ (type(e).__name__ if isinstance(e,(KeyboardInterrupt,SystemExit)) else str(e))); sys.exit(1)
    finally:
        print('MYSQL_GATE=NOT_RELEASED; NFT_RULES=NOT_EXECUTED; G02_ACCEPTANCE=BLOCKED')
