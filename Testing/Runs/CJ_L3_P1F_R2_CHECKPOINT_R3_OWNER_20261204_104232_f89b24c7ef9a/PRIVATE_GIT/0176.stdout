"""P1-C synthetic normalized projection contract. No Docker CLI, file I/O or live adapter.
Only this exact invented inventory is accepted. Public summary contains no raw values.
Local normalized projection is not a publishable report or operational baseline.
"""
import json, re, hashlib
from datetime import datetime
from copy import deepcopy
from transport import Blocked, need, _check_json_depth, GATES

VERSION='1.1-L3-P1C-R1'
MAX_BYTES=131072
SCOPE='SYNTHETIC_NORMALIZED_FIXTURE_ONLY'
CONFIG_LISTS=('binds','devices','device_requests','volumes_from','port_bindings','published_ports','cap_add','cap_drop','security_opt')
CONFIG_STRINGS=('network_mode','pid_mode','ipc_mode','restart_policy','healthcheck','user','entrypoint')
STATE_KEYS={'Status','Running','ExitCode','OOMKilled','StartedAt','FinishedAt'}
CONFIG_KEYS=set(CONFIG_LISTS+CONFIG_STRINGS+('privileged','read_only_root','tmpfs'))
HISTORY_FIELDS=('state','running','exit_code','oom_killed','started_at','finished_at','mount_types','host_port','network_count','mysql_tmpfs')

def ident(s): return hashlib.sha256(('CJ-P1C-SYNTHETIC:'+s).encode('ascii')).hexdigest()
IDS=tuple(ident('container'+str(i)) for i in range(17))
IMAGES=tuple('sha256:'+ident('image'+str(i)) for i in range(5))
NETWORKS=tuple(ident('network'+str(i)) for i in range(10))
NAMES=('source','failed','dependency')+tuple('fixture'+str(i) for i in range(3,17))
NET_NAMES=('bridge','host','none','fixture-internal')+tuple('fixture-net'+str(i) for i in range(4,10))
VOL='fixture-volume'
DATA='/var/lib/mysql'
START='2026-01-01T00:00:00.000000001Z'
FINISH='2026-01-01T00:01:00.000000002Z'
SCRIPT='printf synthetic-only\\n'
SCRIPT_HASH=hashlib.sha256(SCRIPT.encode()).hexdigest()

def canonical(v): return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def exact(a,b): return canonical(a)==canonical(b)
def pairs(items):
    d={}
    for k,v in items:
        need(k not in d,'DUPLICATE_JSON_KEY');d[k]=v
    return d

def bounded_int(s):
    need(len(s)<=10,'INTEGER_LIMIT');return int(s)
def invalid_number(_): raise Blocked('NONINTEGER_NUMBER')
def decode(raw):
    need(type(raw) is bytes and 0<len(raw)<=MAX_BYTES,'PROJECTION_BYTE_LIMIT')
    try:
        text=raw.decode('utf-8','strict');_check_json_depth(text)
        return json.loads(text,object_pairs_hook=pairs,parse_int=bounded_int,parse_float=invalid_number,parse_constant=invalid_number)
    except Blocked: raise
    except (ValueError,UnicodeError,RecursionError,OverflowError): raise Blocked('MALFORMED_PROJECTION') from None

def shape(v,keys,code): need(type(v) is dict and set(v)==set(keys),code)
def string(v): return type(v) is str and len(v)<=256 and all(32<=ord(c)<127 for c in v)
def timestamp(v):
    need(type(v) is str and re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,9})?Z',v) is not None,'STATE_TIMESTAMP')
    head,_,frac=v[:-1].partition('.')
    try: dt=datetime.strptime(head,'%Y-%m-%dT%H:%M:%S')
    except ValueError: raise Blocked('STATE_TIMESTAMP') from None
    need(dt.year>1,'STATE_TIMESTAMP');return dt,int(frac.ljust(9,'0') or '0')

def config(i):
    c={k:[] for k in CONFIG_LISTS};c.update(network_mode='none',pid_mode='',ipc_mode='private',restart_policy='no',healthcheck='disabled',user='0:0',entrypoint='/bin/bash',privileged=False,read_only_root=True,tmpfs={})
    if i==0: c.update(network_mode=NET_NAMES[3],read_only_root=False,user='999:999',entrypoint='/fixture-entrypoint')
    if i==2: c.update(cap_drop=['ALL'],cap_add=['CHOWN'],security_opt=['no-new-privileges'],tmpfs={DATA:'rw,nosuid,nodev,size=64m'})
    return c

def container(i):
    return {'Id':IDS[i],'Name':NAMES[i],'Image':IMAGES[i%5],
            'State':{'Status':'exited','Running':False,'ExitCode':20 if i==1 else 0,'OOMKilled':False,'StartedAt':START,'FinishedAt':FINISH},
            'Mounts':[{'Type':'volume','Name':VOL,'Destination':DATA,'RW':True}] if i==0 else [],
            'Config':config(i),'DependencyScript':SCRIPT if i==2 else None}

def network(i):
    return {'Id':NETWORKS[i],'Name':NET_NAMES[i],'Driver':'host' if i==1 else 'null' if i==2 else 'bridge','Scope':'local','Internal':i==3,'DefaultBridge':i==0,'Members':[], 'Options':{'fixture':'fixed'} if i==0 else {},'IPAM':{'Driver':'default','Config':[]}}

def fixture():
    return {'scope':SCOPE,'context':'desktop-linux','endpoint':'synthetic-endpoint-A','container_ids':list(IDS),'image_ids':list(IMAGES),'volume_names':[VOL], 'network_ids':list(NETWORKS),'containers':[container(i) for i in range(17)],'volumes':[{'Name':VOL,'Driver':'local','Scope':'local','CreatedAt':START}], 'networks':[network(i) for i in range(10)]}

def inventory(v,expected,code):
    need(type(v) is list and len(v)==len(expected) and all(type(x) is str for x in v) and len(set(v))==len(v) and set(v)==set(expected),code)

def state(v,i):
    shape(v,STATE_KEYS,'STATE_SCHEMA');need(type(v['Status']) is str and v['Status']=='exited' and v['Running'] is False,'STATE_NOT_EXITED')
    need(type(v['ExitCode']) is int and 0<=v['ExitCode']<=255 and type(v['OOMKilled']) is bool,'STATE_TYPES')
    need(timestamp(v['StartedAt'])<=timestamp(v['FinishedAt']),'STATE_TIME_ORDER')
    if i<3: need(exact(v,container(i)['State']),'PROTECTED_STATE_MISMATCH')
    return v['OOMKilled'] or v['ExitCode']!=0 if i>=3 else False

def checked_config(v,i):
    shape(v,CONFIG_KEYS,'CONFIG_SCHEMA')
    for k in CONFIG_LISTS:
        x=v[k];need(type(x) is list and len(x)<=16 and all(string(s) for s in x) and len(set(x))==len(x),'CONFIG_LIST')
    need(all(string(v[k]) for k in CONFIG_STRINGS),'CONFIG_STRING')
    need(type(v['privileged']) is bool and type(v['read_only_root']) is bool,'CONFIG_BOOL')
    need(type(v['tmpfs']) is dict and len(v['tmpfs'])<=8 and all(string(k) and k.startswith('/') and string(x) for k,x in v['tmpfs'].items()),'TMPFS_SCHEMA')
    need(not v['privileged'] and v['pid_mode']!='host' and v['ipc_mode']!='host' and v['network_mode']!='host','HOST_NAMESPACE')
    need(all(v[k]==[] for k in CONFIG_LISTS[:6]),'HOST_RESOURCE')
    # Exact invented policy, NOT a recovered historical configuration.
    need(exact(v,config(i)),'SYNTHETIC_CONFIG_MISMATCH')

def project(raw):
    """Validate one invented endpoint. Return LOCAL-ONLY normalized object; never log it."""
    s=decode(raw);shape(s,fixture().keys(),'SNAPSHOT_SCHEMA')
    need(s['scope']==SCOPE and s['context']=='desktop-linux' and s['endpoint']=='synthetic-endpoint-A','SYNTHETIC_CONTEXT_ENDPOINT')
    for k,expected in [('container_ids',IDS),('image_ids',IMAGES),('volume_names',(VOL,)),('network_ids',NETWORKS)]: inventory(s[k],expected,'INVENTORY_MISMATCH')
    need(type(s['containers']) is list and len(s['containers'])==17,'CONTAINER_COUNT')
    seen=set();review=0;local=[]
    for row in s['containers']:
        shape(row,container(0).keys(),'CONTAINER_SCHEMA');cid=row['Id'];need(type(cid) is str and cid in IDS and cid not in seen,'CONTAINER_ID_MISMATCH');seen.add(cid);i=IDS.index(cid)
        need(row['Name']==NAMES[i] and row['Image']==IMAGES[i%5],'CONTAINER_IDENTITY_MISMATCH')
        review+=int(state(row['State'],i));checked_config(row['Config'],i)
        need(exact(row['Mounts'],container(i)['Mounts']),'MOUNT_POLICY_MISMATCH')
        if i==2:
            script=row['DependencyScript'];need(string(script) and hashlib.sha256(script.encode('utf-8')).hexdigest()==SCRIPT_HASH,'DEPENDENCY_SCRIPT_MISMATCH')
        else: need(row['DependencyScript'] is None,'UNEXPECTED_SCRIPT')
        # No raw script in local projection; compare only reviewed synthetic digest.
        local.append({k:deepcopy(v) for k,v in row.items() if k!='DependencyScript'}|{'DependencyScriptSHA256':SCRIPT_HASH if i==2 else None})
    need(seen==set(IDS),'CONTAINER_SET_MISMATCH')
    need(exact(s['volumes'],fixture()['volumes']),'VOLUME_METADATA_MISMATCH')
    need(type(s['networks']) is list and len(s['networks'])==10,'NETWORK_COUNT');seen=set()
    for row in s['networks']:
        shape(row,network(0).keys(),'NETWORK_SCHEMA');nid=row['Id'];need(type(nid) is str and nid in NETWORKS and nid not in seen,'NETWORK_ID_MISMATCH');seen.add(nid)
        need(exact(row,network(NETWORKS.index(nid))),'NETWORK_METADATA_MISMATCH')
    # Deterministic ordering, never discarding duplicates; endpoint comparison not implemented.
    return {'scope':SCOPE,'context':'desktop-linux','endpoint':'synthetic-endpoint-A','containers':sorted(local,key=lambda r:r['Id']), 'images':sorted(s['image_ids']),'volumes':deepcopy(s['volumes']),'networks':sorted(deepcopy(s['networks']),key=lambda r:r['Id']),'old_state_review_count':review}

def public_report(raw):
    """Fixed output schema; no IDs, paths, raw data, raw error text, or data digests."""
    try:
        v=project(raw)
        return {'version':VERSION,'scope':SCOPE,'status':'SYNTHETIC_REVIEW_REQUIRED','containers':len(v['containers']),'images':len(v['images']),'volumes':len(v['volumes']),'networks':len(v['networks']),'old_state_review_count':v['old_state_review_count'],'historical_semantics_resolved':0,'unverified_gates':list(GATES),'baseline_approved':False,'execution_authorized':False,'live_capture':'NOT_EXECUTED','release':'V1_NO_GO'}
    except (Blocked,ValueError,UnicodeError,TypeError,OverflowError):
        return {'version':VERSION,'scope':SCOPE,'status':'BLOCKED','error':'PROJECTION_REJECTED','historical_semantics_resolved':0,'unverified_gates':list(GATES),'baseline_approved':False,'execution_authorized':False,'live_capture':'NOT_EXECUTED','release':'V1_NO_GO'}

def historical_observation(raw):
    """LOCAL ONLY: preserve raw typed representation and separate observation; never publish."""
    s=decode(raw);shape(s,{'scope','observation','fields'},'HISTORY_SCHEMA');need(s['scope']==SCOPE and s['observation'] in ('fixture-observation-A','fixture-observation-B'),'HISTORY_PROVENANCE')
    fields=s['fields'];need(type(fields) is dict and set(fields)<=set(HISTORY_FIELDS),'HISTORY_FIELDS')
    out={}
    for k in HISTORY_FIELDS:
        if k not in fields: tag='MISSING'
        else:
            v=fields[k]
            if v is None: tag='NULL'
            elif type(v) is dict and v=={'tag':'UNKNOWN'}: tag='UNKNOWN'
            elif type(v) is str and v=='': tag='EMPTY_STRING'
            elif type(v) is list and v==[]: tag='EMPTY_LIST'
            elif type(v) is dict and v=={}: tag='EMPTY_OBJECT'
            else:
                need(type(v) in (str,bool,int) or (type(v) is list and len(v)<=32 and all(string(x) for x in v)),'HISTORY_VALUE_SHAPE')
                tag='OBSERVED_UNMAPPED'
        out[k]={'representation':tag,'semantic_status':'UNKNOWN_HISTORICAL','observation':s['observation'],'value_type':type(fields[k]).__name__ if k in fields else 'ABSENT'}
        if k in fields: out[k]['raw_local_only']=deepcopy(fields[k])
    return out

def historical_tags(raw):
    return {k:{a:b for a,b in v.items() if a!='raw_local_only'} for k,v in historical_observation(raw).items()}
