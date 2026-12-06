"""CJ-DOCKER-COLLECTOR 1.0 PREP: replay-only. No live transport exists.
All commands below are inert argv specifications consumed by fixture replay.
Historical rows must be provided by a separately reviewed, hash-pinned adapter.
"""
import re
import hashlib
import network_validator as v

VERSION='1.0'
STATE_FIELDS=('Status','Running','ExitCode','OOMKilled','StartedAt','FinishedAt')
CONTAINER_FORMAT='{"Id":{{json .Id}},"Image":{{json .Image}},"State":{"Status":{{json .State.Status}},"Running":{{json .State.Running}},"ExitCode":{{json .State.ExitCode}},"OOMKilled":{{json .State.OOMKilled}},"StartedAt":{{json .State.StartedAt}},"FinishedAt":{{json .State.FinishedAt}}},"Mounts":{{json .Mounts}}}'
VOLUME_FORMAT='{"Name":{{json .Name}},"Driver":{{json .Driver}},"Scope":{{json .Scope}},"CreatedAt":{{json .CreatedAt}}}'
NAME=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]*\Z')
IMAGE=re.compile(r'sha256:[0-9a-f]{64}\Z')

def need(x, code): v.need(x,code)
def sha(b): return hashlib.sha256(b).hexdigest()
def pin(reg,key,typ):
    r=reg['records'][key]
    need(r['type']==typ and r['status']=='REFERENCE_CURRENT_RECHECK_REQUIRED','PIN_CONTRACT:'+key)
    x=r['value']
    need(isinstance(x,str) and bool(x),'PIN_VALUE:'+key)
    if typ in ('CONTAINER_ID','REPORT_SHA256'): need(v.id_ok(x),'PIN_FORMAT:'+key)
    if typ=='IMAGE_ID': need(IMAGE.fullmatch(x) is not None,'PIN_FORMAT:'+key)
    if typ=='VOLUME_NAME': need(NAME.fullmatch(x) is not None,'PIN_FORMAT:'+key)
    return x

def state_check(s):
    need(type(s) is dict and set(s)==set(STATE_FIELDS),'STATE_SCHEMA')
    need(s['Status']=='exited' and s['Running'] is False,'CONTAINER_NOT_EXITED')
    need(type(s['ExitCode']) is int and s['OOMKilled'] is False,'STATE_VALUE')
    for k in ('StartedAt','FinishedAt'): need(type(s[k]) is str and bool(s[k]),'STATE_TIMESTAMP_MISSING')

def contract(reg,reference):
    # reference is a NORMALIZED synthetic fixture here, not a parser of historical report.
    expected,_,bridge=v.registry_contract(reg)
    need(reg['version']=='1.46','REGISTRY_VERSION')
    source=pin(reg,'R1_SOURCE_CONTAINER','CONTAINER_ID')
    failed=pin(reg,'R1_FAILED_FIXTURE_CONTAINER','CONTAINER_ID')
    helper=pin(reg,'R1_D4_DEPENDENCY_HELPER','CONTAINER_ID')
    need(len({source,failed,helper})==3,'DUPLICATE_CONTAINER_PIN')
    volume=pin(reg,'R1_SOURCE_VOLUME','VOLUME_NAME')
    data=pin(reg,'R1_DATA_DIRECTORY','CONTAINER_PATH');need(data=='/var/lib/mysql','DATA_DIRECTORY')
    mysql=pin(reg,'MYSQL_IMAGE','IMAGE_ID')
    keys=reg['diagnostic_image_inventory']['keys'];need(type(keys) is list and len(keys)==len(set(keys))==5,'IMAGE_KEY_SET')
    images={pin(reg,k,'IMAGE_ID') for k in keys};need(len(images)==5 and mysql in images,'IMAGE_SET')
    need(type(reference) is dict and len(reference)==17 and all(v.id_ok(x) for x in reference),'HISTORICAL_17_REQUIRED')
    need({source,failed,helper}<=set(reference),'HISTORICAL_PIN_MISSING')
    for ident,row in reference.items():
        need(type(row) is dict and set(row)=={'Image','State'},'REFERENCE_SCHEMA')
        need(row['Image'] in images,'REFERENCE_IMAGE');state_check(row['State'])
    need(reference[source]['Image']==mysql,'SOURCE_REFERENCE_IMAGE')
    for k,ident in [('R1_SOURCE_CONTAINER',source),('R1_FAILED_FIXTURE_CONTAINER',failed),('R1_D4_DEPENDENCY_HELPER',helper)]:
        obs=reg['records'][k]['latest_observation']; s=reference[ident]['State']
        need(obs['state']==s['Status'] and obs['exit_code']==s['ExitCode'] and obs['oom_killed'] is s['OOMKilled'],'REGISTERED_STATE_MISMATCH')
        for old,new in [('started_at','StartedAt'),('finished_at','FinishedAt')]:
            if old in obs: need(obs[old]==s[new],'REGISTERED_TIMESTAMP_MISMATCH')
    return expected,bridge,source,volume,data,images

class Replay:
    """Strict ordered replay; never executes a command, even with malicious fixture input."""
    def __init__(self, responses): self.responses=iter(responses);self.audit=[]
    def query(self,*argv):
        args=list(argv)
        record={'argv':args,'exit_code':None,'timed_out':False,'stdout_sha256':None,'stderr_present':None}
        self.audit.append(record)
        try: row=next(self.responses)
        except StopIteration: raise v.Invalid('REPLAY_MISSING_RESPONSE')
        need(row['argv']==args,'REPLAY_ARGV_MISMATCH')
        need(type(row['stdout']) is str and type(row['stderr']) is str,'REPLAY_OUTPUT_TYPE')
        record.update(exit_code=row['exit_code'],timed_out=row['timed_out'],stdout_sha256=sha(row['stdout'].encode('utf-8')),stderr_present=bool(row['stderr']))
        need(type(row['timed_out']) is bool and not row['timed_out'],'COMMAND_TIMEOUT')
        need(type(row['exit_code']) is int and row['exit_code']==0,'COMMAND_EXIT_NONZERO')
        need(not row['stderr'],'COMMAND_STDERR_REVIEW')
        return row['stdout']
    def finish(self):
        need(next(self.responses,None) is None,'REPLAY_UNUSED_RESPONSE')

def lines(s):
    items=s.splitlines();need(all(x and x.strip()==x for x in items),'LIST_FORMAT')
    return items

def snapshot(replay,reg,reference):
    expected,bridge,source,volume,data,images=contract(reg,reference)
    cids=lines(replay.query('container','ls','-aq','--no-trunc'));need(v.ids(cids)==set(reference),'CONTAINER_ID_SET_MISMATCH')
    im=lines(replay.query('image','ls','-aq','--no-trunc'));need(all(IMAGE.fullmatch(x) for x in im) and set(im)==images,'IMAGE_ID_SET_MISMATCH')
    vols=lines(replay.query('volume','ls','-q'));need(vols==[volume],'VOLUME_SET_MISMATCH')
    nets=lines(replay.query('network','ls','-q','--no-trunc'));need(v.ids(nets)==set(expected),'NETWORK_ID_SET_MISMATCH')
    named=[]
    for line in lines(replay.query('network','ls','--no-trunc','--format','{{.ID}}|{{.Name}}')):
        fields=line.split('|');need(len(fields)==2 and NAME.fullmatch(fields[1]),'NAMED_LIST_FORMAT');named.append({'id':fields[0],'name':fields[1]})
    network={'ids':nets,'named':named,'inspect':[]}
    for ident in sorted(nets):
        obj=v.parse(replay.query('network','inspect',ident));need(type(obj) is list and len(obj)==1,'NETWORK_INSPECT_SHAPE');need(obj[0]['Id']==ident,'NETWORK_INSPECT_ID');network['inspect'].append(obj[0])
    v.validate_snapshot(network,expected,bridge)
    rows={}
    for ident in sorted(cids):
        obj=v.parse(replay.query('container','inspect','--format',CONTAINER_FORMAT,ident));need(type(obj) is dict and obj['Id']==ident,'CONTAINER_INSPECT_ID')
        state_check(obj['State']);need({'Image':obj['Image'],'State':obj['State']}==reference[ident],'HISTORICAL_CONTAINER_ROW_MISMATCH')
        mounts=obj['Mounts'];need(type(mounts) is list and all(type(m) is dict for m in mounts),'MOUNT_SCHEMA')
        for m in mounts: need(type(m.get('Type')) is str and type(m.get('Destination')) is str and type(m.get('RW')) is bool,'MOUNT_FIELDS')
        consumers=[m for m in mounts if m['Type']=='volume' and m.get('Name')==volume]
        if ident==source:
            need(len(consumers)==1 and consumers[0]['Destination']==data,'SOURCE_MOUNT_MISMATCH')
        else: need(not consumers,'UNEXPECTED_SOURCE_VOLUME_CONSUMER')
        # Keep only safe mount attributes and hash full raw mount data for endpoint comparison.
        rows[ident]={'Image':obj['Image'],'State':obj['State'],'mount_sha256':v.digest(mounts)}
    vol=v.parse(replay.query('volume','inspect','--format',VOLUME_FORMAT,volume));need(type(vol) is dict and vol['Name']==volume and vol['Driver']=='local' and vol['Scope']=='local' and type(vol['CreatedAt']) is str and bool(vol['CreatedAt']),'VOLUME_METADATA')
    return {'network':network,'containers':rows,'images':sorted(images),'volume':vol}

def collect_synthetic(reg,reference,responses):
    r=responses if isinstance(responses,Replay) else Replay(responses)
    try:
        a=snapshot(r,reg,reference);b=snapshot(r,reg,reference);r.finish()
        net=v.evaluate(reg,a['network'],b['network'])
        need({k:a[k] for k in ('containers','images','volume')}=={k:b[k] for k in ('containers','images','volume')},'RESOURCE_METADATA_CHANGED')
        return {'status':'SYNTHETIC_CANDIDATE_ONLY','networks':net,'container_count':len(a['containers']),'image_count':len(a['images']),'volume_count':1,'historical_reference_scope':'SYNTHETIC_NORMALIZED_ROWS_ONLY','live_capture':'NOT_IMPLEMENTED','baseline_approved':False,'execution_authorized':False,'audit':r.audit}
    except Exception:
        # Retain command evidence in caller on failure, without including raw stderr/stdout.
        raise
