"""D4-C: pure checks of normalized synthetic metadata; no transport or promotion."""
import re
import hashlib
import compare as b
import historical_adapter as a
import network_validator as n

VERSION = '1.1-D4C'
LISTS = ('binds','devices','device_requests','volumes_from','port_bindings','published_ports','cap_add','cap_drop','security_opt')
STRINGS = ('network_mode','pid_mode','ipc_mode','restart_policy','healthcheck','user','entrypoint')
KEYS = set(LISTS + STRINGS + ('privileged','read_only_root','tmpfs'))
PENDING = ('SOURCE_FULL_CONFIG','DEPENDENCY_HELPER_FULL_CONFIG','FAILED_HELPER_FULL_CONFIG','HISTORICAL_ATTRIBUTE_MAPPING','NORMALIZED_PROJECTION_TRANSPORT','HELPER_CAPADD_TMPFS_CMD_ARGV_PROVENANCE')

def need(ok, code):
    if not ok: raise a.Invalid(code)

def time_key(value):
    need(b.timestamp(value),'TIMESTAMP_FORMAT')
    head, _, fraction = value[:-1].partition('.')
    need(head != '0001-01-01T00:00:00','UNSTARTED_TIMESTAMP')
    return head, int(fraction.ljust(9,'0')) if fraction else 0

def configuration(row):
    need(type(row) is dict and set(row)==KEYS,'CONFIG_SCHEMA')
    need(all(type(row[k]) is list and all(type(x) is str for x in row[k]) and len(set(row[k]))==len(row[k]) for k in LISTS),'CONFIG_LIST')
    need(all(type(row[k]) is str for k in STRINGS),'CONFIG_STRING')
    need(type(row['privileged']) is bool and type(row['read_only_root']) is bool,'CONFIG_BOOL')
    need(type(row['tmpfs']) is dict and all(type(k) is str and k.startswith('/') and type(v) is str for k,v in row['tmpfs'].items()),'TMPFS_SCHEMA')

def no_host(row):
    need(not row['privileged'] and row['pid_mode']!='host' and row['ipc_mode']!='host','HOST_NAMESPACE')
    need(all(row[k]==[] for k in LISTS[:6]),'HOST_RESOURCE')

def evaluate(raw,reg,version,before,after):
    """Compare supplied, normalized observations; no raw Docker invocation."""
    def split(s):
        need(type(s) is dict and set(s)=={'metadata','volume_names','configuration','dependency_script'},'EXTENDED_SCHEMA')
        return s['metadata']
    first=split(before); second=split(after)
    result=b.compare(raw,reg,version,first,second)
    refs=reg['records']; source,failed,helper=(a.pin(reg,k,'CONTAINER_ID')['value'] for k in a.ADDED)
    vp=refs['R1_SOURCE_VOLUME']; dp=refs['R1_DATA_DIRECTORY']; np=refs['NETWORK_R1_INTERNAL']; hp=refs['R1_D4_DEPENDENCY_PROBE_SCRIPT']
    for p,t in ((vp,'VOLUME_NAME'),(dp,'CONTAINER_PATH'),(np,'NETWORK_ID'),(hp,'SCRIPT_SHA256')):
        need(p['type']==t and p['status']=='REFERENCE_CURRENT_RECHECK_REQUIRED','CONFIG_PIN')
    need(a.hex64(np['value']) and a.hex64(hp['value']) and type(np['object']) is str and bool(np['object']),'CONFIG_PIN_VALUE')
    expected,_,_=n.registry_contract(reg)
    need(expected.get(np['value'])==np['object'],'SOURCE_NETWORK_PIN')
    def endpoint(s):
        meta=s['metadata']; names=s['volume_names']; configs=s['configuration']
        need(type(names) is list and names==[vp['value']],'VOLUME_INVENTORY')
        need(type(configs) is dict and set(configs)==set(meta['container_ids']),'CONFIG_ID_SET')
        for row in meta['containers']:
            st=row['State'];need(time_key(st['StartedAt'])<=time_key(st['FinishedAt']),'TIMESTAMP_ORDER')
        for row in configs.values():configuration(row)
        src=configs[source]; dep=configs[helper]; bad=configs[failed]
        no_host(src);no_host(dep);no_host(bad)
        need(src['network_mode']==np['object'] and dp['value'] not in src['tmpfs'],'SOURCE_CONFIG')
        # Only known policy predicates; exact historical capability/options not assumed.
        need(dep['network_mode']=='none' and dep['read_only_root'] is True and dep['restart_policy']=='no' and dep['healthcheck']=='disabled' and dep['user']=='0:0' and dep['entrypoint']=='/bin/bash','DEPENDENCY_POLICY')
        need(dep['cap_drop']==['ALL'] and 'no-new-privileges' in dep['security_opt'],'DEPENDENCY_SECURITY')
        need(set(dep['tmpfs'])=={dp['value']} and bool(dep['tmpfs'][dp['value']]),'DEPENDENCY_TMPFS_PATH')
        script=s['dependency_script'];need(type(script) is str,'DEPENDENCY_SCRIPT_TYPE')
        h=hashlib.sha256(script.encode('utf-8')).hexdigest();need(h==hp['value'],'DEPENDENCY_SCRIPT_HASH')
        return {'configuration_sha256':{k:n.digest(v) for k,v in configs.items()},'volume_names':names,'dependency_script_sha256':h}
    x=endpoint(before);y=endpoint(after);need(n.canonical(x)==n.canonical(y),'CONFIG_ENDPOINT_DRIFT')
    return {'version':VERSION,'status':'CANDIDATE_REVIEW_REQUIRED','scope':'NORMALIZED_SELECTED_CONFIG_ONLY','selected_checks':'PASS_SCOPED','metadata':result,'configuration_evidence':x,'unverified_gates':list(PENDING),'baseline_approved':False,'execution_authorized':False,'live_capture':'NOT_IMPLEMENTED','historical_hash_equivalence':'NOT_TESTED'}
