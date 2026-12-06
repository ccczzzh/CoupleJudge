"""D4-B candidate metadata comparison, offline fixtures only. No live transport."""
import datetime
import re
import historical_adapter as a
import network_validator as n

VERSION='1.1-D4B'
# Configuration evidence not yet recovered; no interface to set this to PASS.
CONFIG_GATES=('SOURCE_FULL_CONFIG','DEPENDENCY_HELPER_FULL_CONFIG','FAILED_HELPER_FULL_CONFIG','HISTORICAL_ATTRIBUTE_MAPPING')

def need(ok,code):
    if not ok: raise a.Invalid(code)

def timestamp(x):
    if type(x) is not str or not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,9})?Z',x):return False
    try:datetime.datetime.strptime(x[:19],'%Y-%m-%dT%H:%M:%S')
    except ValueError:return False
    return True

def state(s):
    need(type(s) is dict and set(s)==set(a.FIELDS),'STATE_SCHEMA')
    need(s['Status']=='exited' and s['Running'] is False,'NOT_STOPPED')
    need(type(s['ExitCode']) is int and type(s['OOMKilled']) is bool,'STATE_TYPES')
    need(all(timestamp(s[k]) for k in ('StartedAt','FinishedAt')),'STATE_TIMESTAMP')

def value_comparison(old,new):
    if old['kind']=='UNKNOWN':return 'UNKNOWN_HISTORICAL'
    need(old['kind']=='OBSERVED','PROVENANCE_KIND')
    return 'MATCH' if type(old['value']) is type(new) and old['value']==new else 'DIFFERENCE_REVIEW'

def snapshot(s,model,reg):
    need(type(s) is dict and set(s)=={'context','container_ids','containers','image_ids','volume','network'},'SNAPSHOT_SCHEMA')
    need(s['context']=='desktop-linux','CONTEXT')
    need(n.ids(s['container_ids'])==set(model['L1']),'CONTAINER_SET')
    rows=s['containers'];need(type(rows) is list and all(type(x) is dict for x in rows),'ROW_LIST')
    need(n.ids([x['Id'] for x in rows])==set(model['L1']),'INSPECT_SET')
    images=s['image_ids'];need(type(images) is list and all(a.image_id(i) for i in images) and len(images)==len(set(images))==5 and set(images)==set(model['image_ids']),'IMAGE_SET')
    records=reg['records'];source=records[a.ADDED[0]]['value'];failed=records[a.ADDED[1]]['value'];helper=records[a.ADDED[2]]['value']
    volpin=records['R1_SOURCE_VOLUME'];datapin=records['R1_DATA_DIRECTORY']
    for r,t in [(volpin,'VOLUME_NAME'),(datapin,'CONTAINER_PATH')]:need(r['type']==t and r['status']=='REFERENCE_CURRENT_RECHECK_REQUIRED','MOUNT_PIN')
    volume=volpin['value'];dest=datapin['value'];need(type(volume) is str and bool(volume) and dest=='/var/lib/mysql','MOUNT_PIN_VALUE')
    v=s['volume'];need(type(v) is dict and set(v)=={'Name','Driver','Scope','CreatedAt'} and v['Name']==volume and v['Driver']=='local' and v['Scope']=='local' and type(v['CreatedAt']) is str and bool(v['CreatedAt']),'VOLUME_METADATA')
    result={};reviews={}
    for row in rows:
        need(set(row)=={'Id','Name','Image','State','Mounts'},'ROW_SCHEMA')
        ident=row['Id'];old=model['L1'][ident];history=model['L2'][ident];st=row['State'];state(st)
        need(a.name(row['Name'])==old['name']['value'],'NAME_MISMATCH')
        need(a.image_id(row['Image']) and row['Image'] in images,'IMAGE_VALUE')
        im=value_comparison(old['image'],row['Image']);need(im!='DIFFERENCE_REVIEW','HISTORICAL_IMAGE_MISMATCH')
        checks={k:value_comparison(history[k],st[k]) for k in a.FIELDS}
        if ident in (source,failed,helper):need('DIFFERENCE_REVIEW' not in checks.values(),'PINNED_STATE_MISMATCH')
        mounts=row['Mounts'];need(type(mounts) is list and all(type(m) is dict for m in mounts),'MOUNT_SCHEMA')
        for m in mounts:
            need(type(m.get('Type')) is str and type(m.get('Destination')) is str and type(m.get('RW')) is bool,'MOUNT_FIELDS')
            if m['Type']=='volume':need(type(m.get('Name')) is str and bool(m['Name']),'VOLUME_MOUNT_NAME')
        consumers=[m for m in mounts if m['Type']=='volume' and m['Name']==volume]
        if ident==source:
            need(len(mounts)==1 and len(consumers)==1 and consumers[0]['Destination']==dest and consumers[0]['RW'] is True,'SOURCE_MOUNT')
        else:need(not consumers,'UNEXPECTED_CONSUMER')
        if ident==helper:need(mounts==[],'HELPER_MOUNT')
        result[ident]={'Name':a.name(row['Name']),'Image':row['Image'],'State':st,'mount_sha256':n.digest(mounts)}
        reviews[ident]={'image':im,'state':checks,'exit_or_oom_review':ident not in (source,failed,helper) and (st['ExitCode']!=0 or st['OOMKilled'])}
    return {'containers':result,'images':sorted(images),'volume':v},reviews

def compare(raw,reg,reviewed_version,before,after):
    """Candidate-only comparison of pre-existing in-memory metadata, never authorization."""
    model=a.adapt(raw,reg,reviewed_version)
    first,r1=snapshot(before,model,reg);second,r2=snapshot(after,model,reg)
    need(n.canonical(first)==n.canonical(second) and r1==r2,'ENDPOINT_DRIFT')
    networks=n.evaluate(reg,before['network'],after['network'])
    return {'version':VERSION,'status':'CANDIDATE_REVIEW_REQUIRED','scope':'METADATA_COMPARATOR_ONLY','container_count':len(first['containers']),'image_count':len(first['images']),'network_count':networks['network_count'],'volume_count':1,'endpoint_match':True,'historical_comparisons':r1,'network_evidence':networks,'unverified_gates':list(CONFIG_GATES),'historical_hash_equivalence':'NOT_TESTED','live_capture':'NOT_IMPLEMENTED','execution_authorized':False,'baseline_approved':False}
