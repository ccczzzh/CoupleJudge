"""CJ-DOCKER-LAYERED-1.0, V1.1 D4-A: pure L1/L2 adapter, no runtime transport."""
import hashlib
import json
import re
from collections import Counter

VERSION = '1.1-D4A'
FIELDS = ('Status', 'Running', 'ExitCode', 'OOMKilled', 'StartedAt', 'FinishedAt')
ROW_KEYS = {'id','name','image','state','listed_state','mount_types','mysql_tmpfs','configured_ports','runtime_ports','network_count'}
ADDED = ('R1_SOURCE_CONTAINER','R1_FAILED_FIXTURE_CONTAINER','R1_D4_DEPENDENCY_HELPER')

class Invalid(ValueError):
    pass

def need(ok, code):
    if not ok:
        raise Invalid(code)

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def hex64(x):
    return type(x) is str and re.fullmatch(r'[0-9a-f]{64}', x) is not None

def image_id(x):
    return type(x) is str and x.startswith('sha256:') and hex64(x[7:])

def name(x):
    need(type(x) is str and re.fullmatch(r'/?[A-Za-z0-9][A-Za-z0-9_.-]*',x) is not None,'NAME_FORMAT')
    return x.removeprefix('/')

def parse(raw):
    def unique(pairs):
        d = {}
        for k,v in pairs:
            need(k not in d,'DUPLICATE_JSON_KEY')
            d[k] = v
        return d
    def invalid_constant(_):
        raise Invalid('NONFINITE_JSON')
    return json.loads(raw.decode('utf-8-sig'),object_pairs_hook=unique,parse_constant=invalid_constant)

def pin(reg,key,kind):
    x=reg['records'][key]
    need(x['type']==kind and x['status']=='REFERENCE_CURRENT_RECHECK_REQUIRED','PIN_CONTRACT:'+key)
    v=x['value']
    need(hex64(v) if kind in ('CONTAINER_ID','REPORT_SHA256') else image_id(v),'PIN_VALUE:'+key)
    return x

def known(value,source,field,observation):
    return {'kind':'OBSERVED','value':value,'source':source,'field':field,'observation':observation}

def unknown(reason):
    return {'kind':'UNKNOWN','reason':reason}

def state_unknown():
    return {k:unknown('NOT_RECORDED_IN_THIS_OBSERVATION') for k in FIELDS}

def adapt(raw, reg, reviewed_version):
    """Inputs must be independently pinned; output is historical reference only."""
    need(reg['registry_id']=='CJ-BASELINE-001' and reg['version']==reviewed_version,'REGISTRY_REVISION')
    policy=reg['docker_collector_v1_1']
    need(policy['contract']=='CJ-DOCKER-LAYERED-1.0' and policy['version']=='1.1' and policy['operational_baseline_approved'] is False,'POLICY_CONTRACT')
    src=pin(reg,'R1_1_INSPECT_FIELDS_REPORT','REPORT_SHA256')
    need(digest(raw)==src['value'],'REPORT_HASH')
    doc=parse(raw)
    need(type(doc) is dict and type(doc.get('FIELD_ERRORS')) is list and doc['FIELD_ERRORS']==[],'HISTORICAL_ERRORS')
    rows=doc.get('CONTAINERS')
    need(type(rows) is list and len(rows)==14,'HISTORICAL_COUNT')
    keys=reg['diagnostic_image_inventory']['keys']
    need(type(keys) is list and len(keys)==5 and len(set(keys))==5 and 'MYSQL_IMAGE' in keys,'IMAGE_KEYS')
    images={pin(reg,k,'IMAGE_ID')['value'] for k in keys}
    need(len(images)==5,'IMAGE_SET')
    source={'key':'R1_1_INSPECT_FIELDS_REPORT','sha256':src['value'],'path':src['object']}
    obs='2026-11-28 R1.1 INSPECT FIELDS'
    identities={}; states={}
    for row in rows:
        need(type(row) is dict and set(row)==ROW_KEYS,'HISTORICAL_ROW_SCHEMA')
        ident=row['id']
        need(hex64(ident) and ident not in identities,'HISTORICAL_ID')
        need(image_id(row['image']) and row['image'] in images,'HISTORICAL_IMAGE')
        need(type(row['state']) is str and row['state'] in ('running','exited'),'HISTORICAL_STATUS')
        need(row['listed_state']==row['state'],'HISTORICAL_STATE_CONFLICT')
        need(type(row['mount_types']) is str and type(row['network_count']) is str and type(row['mysql_tmpfs']) is bool and type(row['configured_ports']) is list and type(row['runtime_ports']) is list,'HISTORICAL_ATTRIBUTE_TYPE')
        identities[ident]={'id':known(ident,source,'id',obs),'name':known(name(row['name']),source,'name',obs),'image':known(row['image'],source,'image',obs),'attributes':{k:known(row[k],source,k,obs) for k in ('mount_types','mysql_tmpfs','configured_ports','runtime_ports','network_count')}}
        states[ident]=state_unknown()
        states[ident]['Status']=known(row['state'],source,'state',obs)
        states[ident]['listed_state']=known(row['listed_state'],source,'listed_state',obs)
    need(Counter(x['Status']['value'] for x in states.values())=={'running':3,'exited':11},'HISTORICAL_DISTRIBUTION')
    for key,code in zip(ADDED,(0,20,0)):
        rec=pin(reg,key,'CONTAINER_ID'); ident=rec['value']; o=rec['latest_observation']
        need(ident not in identities,'ADDED_ID_COLLISION')
        need(o['state']=='exited' and type(o['exit_code']) is int and o['exit_code']==code and o['oom_killed'] is False,'ADDED_STATE_CONFLICT')
        ref={'key':key,'registry_version':reviewed_version}
        date=o['date']; need(type(date) is str and bool(date),'OBSERVATION_DATE')
        img=unknown('NO_PER_CONTAINER_IMAGE_PIN_IN_THIS_RECORD')
        if key==ADDED[0]:
            img=known(pin(reg,'MYSQL_IMAGE','IMAGE_ID')['value'],{'key':'MYSQL_IMAGE','registry_version':reviewed_version},'value','R1 source design reference')
        identities[ident]={'id':known(ident,ref,'value',date),'name':known(name(rec['object']),ref,'object',date),'image':img,'attributes':{}}
        s=state_unknown()
        for field,old in [('Status','state'),('ExitCode','exit_code'),('OOMKilled','oom_killed'),('StartedAt','started_at'),('FinishedAt','finished_at')]:
            if old in o:
                val=o[old]
                if field.endswith('At'):
                    need(type(val) is str and re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z',val) is not None,'TIMESTAMP_FORMAT')
                s[field]=known(val,ref,'latest_observation.'+old,date)
        if key!=ADDED[1]:
            need(all(s[f]['kind']=='OBSERVED' for f in ('StartedAt','FinishedAt')),'PINNED_TIMESTAMP_MISSING')
        states[ident]=s
    need(len(identities)==17 and len({x['name']['value'] for x in identities.values()})==17,'IDENTITY_SET')
    return {'version':VERSION,'contract':policy['contract'],'L1':identities,'L2':states,'image_ids':sorted(images),'L3':'NOT_IMPLEMENTED','L4':'NOT_APPROVED','historical_hash_equivalence':'NOT_TESTED','operational_baseline_approved':False,'execution_authorized':False}

def coverage(model):
    return {k:sum(row[k]['kind']=='OBSERVED' for row in model['L2'].values()) for k in FIELDS}
