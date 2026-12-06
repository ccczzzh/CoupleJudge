import unittest, json, copy
from projection import *

class ProjectionTests(unittest.TestCase):
    def reject(self, mutate, code):
        x=fixture();mutate(x)
        with self.assertRaisesRegex(Blocked,'^'+code+'$'): project(canonical(x))
        r=public_report(canonical(x));self.assertEqual(r['status'],'BLOCKED');self.assertFalse(r['baseline_approved'])
    def test_valid(self):
        p=project(canonical(fixture()));self.assertEqual(len(p['containers']),17);self.assertEqual(len(p['images']),5);self.assertEqual(len(p['volumes']),1);self.assertEqual(len(p['networks']),10)
        r=public_report(canonical(fixture()));self.assertEqual(r['status'],'SYNTHETIC_REVIEW_REQUIRED');self.assertEqual(r['historical_semantics_resolved'],0);self.assertEqual(len(r['unverified_gates']),6);self.assertFalse(r['execution_authorized'])
    def test_order(self):
        a=fixture();b=fixture()
        for k in ('container_ids','image_ids','network_ids','containers','networks'):b[k].reverse()
        self.assertEqual(canonical(project(canonical(a))),canonical(project(canonical(b))))
    def test_old_exit_review(self):
        a=fixture();a['containers'][3]['State']['ExitCode']=7;self.assertEqual(public_report(canonical(a))['old_state_review_count'],1)
    def test_old_oom_review(self):
        a=fixture();a['containers'][3]['State']['OOMKilled']=True;self.assertEqual(public_report(canonical(a))['old_state_review_count'],1)
    def test_raw_not_echoed(self):
        a=fixture();raw=canonical(a);r=canonical(public_report(raw));self.assertNotIn(VOL.encode(),r);self.assertNotIn(IDS[0].encode(),r);self.assertNotIn(DATA.encode(),r);self.assertNotIn(SCRIPT.encode(),r)
    def test_script_not_retained(self):
        self.assertNotIn(b'DependencyScript":',canonical(project(canonical(fixture()))));self.assertIn(SCRIPT_HASH.encode(),canonical(project(canonical(fixture()))))
    def test_sensitive_error(self):
        a=fixture();a['containers'][0]['Config']['Env']=['TOKEN=synthetic-secret'];r=canonical(public_report(canonical(a)));self.assertNotIn(b'synthetic-secret',r);self.assertNotIn(b'Env',r);self.assertIn(b'PROJECTION_REJECTED',r)
    def test_duplicate_key(self):
        with self.assertRaisesRegex(Blocked,'DUPLICATE_JSON_KEY'):project(b'{"scope":1,"scope":2}')
    def test_bad_utf8(self):
        with self.assertRaisesRegex(Blocked,'MALFORMED_PROJECTION'):project(b'\xff')
    def test_depth(self):
        with self.assertRaisesRegex(Blocked,'JSON_DEPTH_LIMIT'):project(b'['*17+b']'*17)
    def test_size(self):
        with self.assertRaisesRegex(Blocked,'PROJECTION_BYTE_LIMIT'):project(b' '* (MAX_BYTES+1))
    def test_float(self):
        with self.assertRaisesRegex(Blocked,'NONINTEGER_NUMBER'):project(b'1.2')
    def test_nan(self):
        with self.assertRaisesRegex(Blocked,'NONINTEGER_NUMBER'):project(b'NaN')
    def test_large_integer(self):
        with self.assertRaisesRegex(Blocked,'INTEGER_LIMIT'):project(b'12345678901')
    def test_history_tags(self):
        a={'scope':SCOPE,'observation':'fixture-observation-A','fields':{'state':'running','running':False,'exit_code':0,'oom_killed':None,'started_at':{'tag':'UNKNOWN'},'mount_types':[],'host_port':'','mysql_tmpfs':{}}};r=historical_tags(canonical(a));self.assertEqual([r[k]['representation'] for k in ('state','running','exit_code','oom_killed','started_at','mount_types','host_port','mysql_tmpfs','network_count')],['OBSERVED_UNMAPPED']*3+['NULL','UNKNOWN','EMPTY_LIST','EMPTY_STRING','EMPTY_OBJECT','MISSING']);self.assertTrue(all(x['semantic_status']=='UNKNOWN_HISTORICAL' for x in r.values()))
    def test_history_raw_local_types(self):
        a={'scope':SCOPE,'observation':'fixture-observation-A','fields':{'state':'running','running':False,'exit_code':0,'host_port':''}}
        local=historical_observation(canonical(a));self.assertIs(local['running']['raw_local_only'],False);self.assertIs(type(local['exit_code']['raw_local_only']),int);self.assertEqual(local['host_port']['value_type'],'str');self.assertNotIn('raw_local_only',local['network_count']);self.assertNotIn('raw_local_only',historical_tags(canonical(a))['state'])
    def test_history_separate(self):
        a={'scope':SCOPE,'observation':'fixture-observation-A','fields':{'state':'running'}};b={'scope':SCOPE,'observation':'fixture-observation-B','fields':{'running':True}};x=historical_tags(canonical(a));y=historical_tags(canonical(b));self.assertEqual(x['running']['representation'],'MISSING');self.assertEqual(y['state']['representation'],'MISSING');self.assertNotEqual(x['state']['observation'],y['state']['observation'])
    def test_history_secret(self):
        a={'scope':SCOPE,'observation':'fixture-observation-A','fields':{'host_port':'TOKEN=synthetic-secret'}};self.assertNotIn(b'synthetic-secret',canonical(historical_tags(canonical(a))))
    def test_history_unexpected(self):
        a={'scope':SCOPE,'observation':'fixture-observation-A','fields':{'Env':'synthetic-secret'}}
        with self.assertRaisesRegex(Blocked,'HISTORY_FIELDS'):historical_tags(canonical(a))
    def test_history_provenance(self):
        with self.assertRaisesRegex(Blocked,'HISTORY_PROVENANCE'):historical_tags(canonical({'scope':SCOPE,'observation':'secret','fields':{}}))
    def test_history_bad_shape(self):
        with self.assertRaisesRegex(Blocked,'HISTORY_VALUE_SHAPE'):historical_tags(canonical({'scope':SCOPE,'observation':'fixture-observation-A','fields':{'host_port':{'unknown':True}}}))

def setter(path,value):
    def f(x):
        for k in path[:-1]:x=x[k]
        x[path[-1]]=value
    return f

def remove(path):
    def f(x):
        for k in path[:-1]:x=x[k]
        del x[path[-1]]
    return f
# Named deterministic negative cases. No data-dependent skips or dynamically selected live inputs.
CASES={
'wrong_scope':(setter(['scope'],'LIVE'),'SYNTHETIC_CONTEXT_ENDPOINT'),
'wrong_context':(setter(['context'],'default'),'SYNTHETIC_CONTEXT_ENDPOINT'),
'wrong_endpoint':(setter(['endpoint'],'synthetic-endpoint-B'),'SYNTHETIC_CONTEXT_ENDPOINT'),
'extra_top':(setter(['Env'],['secret']),'SNAPSHOT_SCHEMA'),
'missing_top':(remove(['volume_names']),'SNAPSHOT_SCHEMA'),
'missing_container':(lambda x:x['container_ids'].pop(),'INVENTORY_MISMATCH'),
'duplicate_container':(setter(['container_ids',1],IDS[0]),'INVENTORY_MISMATCH'),
'wrong_image_set':(setter(['image_ids',1],'sha256:'+'f'*64),'INVENTORY_MISMATCH'),
'wrong_volume_set':(setter(['volume_names',0],'other'),'INVENTORY_MISMATCH'),
'bridge_drift':(setter(['network_ids',0],'f'*64),'INVENTORY_MISMATCH'),
'extra_container':(lambda x:x['containers'].append(container(0)),'CONTAINER_COUNT'),
'duplicate_row':(setter(['containers',1],container(0)),'CONTAINER_ID_MISMATCH'),
'short_id':(setter(['containers',0,'Id'],'abcd'),'CONTAINER_ID_MISMATCH'),
'wrong_name':(setter(['containers',0,'Name'],'other'),'CONTAINER_IDENTITY_MISMATCH'),
'wrong_image':(setter(['containers',0,'Image'],IMAGES[1]),'CONTAINER_IDENTITY_MISMATCH'),
'missing_state':(remove(['containers',0,'State','Running']),'STATE_SCHEMA'),
'extra_state':(setter(['containers',0,'State','Secret'],'test'),'STATE_SCHEMA'),
'running':(setter(['containers',3,'State','Running'],True),'STATE_NOT_EXITED'),
'running_int':(setter(['containers',3,'State','Running'],0),'STATE_NOT_EXITED'),
'paused':(setter(['containers',3,'State','Status'],'paused'),'STATE_NOT_EXITED'),
'exit_bool':(setter(['containers',3,'State','ExitCode'],True),'STATE_TYPES'),
'oom_int':(setter(['containers',3,'State','OOMKilled'],0),'STATE_TYPES'),
'exit_negative':(setter(['containers',3,'State','ExitCode'],-1),'STATE_TYPES'),
'exit_high':(setter(['containers',3,'State','ExitCode'],256),'STATE_TYPES'),
'bad_time':(setter(['containers',3,'State','StartedAt'],'2026-02-30T00:00:00Z'),'STATE_TIMESTAMP'),
'zero_time':(setter(['containers',3,'State','StartedAt'],'0001-01-01T00:00:00Z'),'STATE_TIMESTAMP'),
'reverse_time':(setter(['containers',3,'State','StartedAt'],'2026-01-02T00:00:00Z'),'STATE_TIME_ORDER'),
'protected_exit':(setter(['containers',1,'State','ExitCode'],0),'PROTECTED_STATE_MISMATCH'),
'protected_oom':(setter(['containers',2,'State','OOMKilled'],True),'PROTECTED_STATE_MISMATCH'),
'protected_time':(setter(['containers',0,'State','StartedAt'],'2026-01-01T00:00:00Z'),'PROTECTED_STATE_MISMATCH'),
'config_missing':(remove(['containers',2,'Config','tmpfs']),'CONFIG_SCHEMA'),
'config_env':(setter(['containers',2,'Config','Env'],['SECRET=x']),'CONFIG_SCHEMA'),
'config_bool_int':(setter(['containers',2,'Config','privileged'],0),'CONFIG_BOOL'),
'config_list_null':(setter(['containers',2,'Config','binds'],None),'CONFIG_LIST'),
'config_duplicate_cap':(setter(['containers',2,'Config','cap_add'],['CHOWN','CHOWN']),'CONFIG_LIST'),
'config_string_control':(setter(['containers',2,'Config','user'],'0:0\n'),'CONFIG_STRING'),
'config_tmpfs_invalid':(setter(['containers',2,'Config','tmpfs'],{'relative':'rw'}),'TMPFS_SCHEMA'),
'host_pid':(setter(['containers',2,'Config','pid_mode'],'host'),'HOST_NAMESPACE'),
'host_ipc':(setter(['containers',2,'Config','ipc_mode'],'host'),'HOST_NAMESPACE'),
'host_net':(setter(['containers',2,'Config','network_mode'],'host'),'HOST_NAMESPACE'),
'privileged':(setter(['containers',1,'Config','privileged'],True),'HOST_NAMESPACE'),
'host_bind':(setter(['containers',0,'Config','binds'],['/var/run/docker.sock']),'HOST_RESOURCE'),
'devices':(setter(['containers',2,'Config','devices'],['fixture-device']),'HOST_RESOURCE'),
'ports':(setter(['containers',1,'Config','published_ports'],['1234']),'HOST_RESOURCE'),
'helper_cap':(setter(['containers',2,'Config','cap_add'],['SYS_ADMIN']),'SYNTHETIC_CONFIG_MISMATCH'),
'helper_drop':(setter(['containers',2,'Config','cap_drop'],[]),'SYNTHETIC_CONFIG_MISMATCH'),
'helper_tmpfs':(setter(['containers',2,'Config','tmpfs'],{DATA:'rw'}),'SYNTHETIC_CONFIG_MISMATCH'),
'source_tmpfs':(setter(['containers',0,'Config','tmpfs'],{DATA:'rw'}),'SYNTHETIC_CONFIG_MISMATCH'),
'helper_restart':(setter(['containers',2,'Config','restart_policy'],'always'),'SYNTHETIC_CONFIG_MISMATCH'),
'helper_health':(setter(['containers',2,'Config','healthcheck'],'enabled'),'SYNTHETIC_CONFIG_MISMATCH'),
'helper_readonly':(setter(['containers',2,'Config','read_only_root'],False),'SYNTHETIC_CONFIG_MISMATCH'),
'helper_user':(setter(['containers',2,'Config','user'],'1000'),'SYNTHETIC_CONFIG_MISMATCH'),
'helper_security':(setter(['containers',2,'Config','security_opt'],[]),'SYNTHETIC_CONFIG_MISMATCH'),
'source_mount_missing':(setter(['containers',0,'Mounts'],[]),'MOUNT_POLICY_MISMATCH'),
'source_mount_ro':(setter(['containers',0,'Mounts',0,'RW'],False),'MOUNT_POLICY_MISMATCH'),
'source_mount_type':(setter(['containers',0,'Mounts',0,'Type'],'bind'),'MOUNT_POLICY_MISMATCH'),
'unexpected_consumer':(setter(['containers',4,'Mounts'],container(0)['Mounts']),'MOUNT_POLICY_MISMATCH'),
'failed_consumer':(setter(['containers',1,'Mounts'],container(0)['Mounts']),'MOUNT_POLICY_MISMATCH'),
'helper_script':(setter(['containers',2,'DependencyScript'],'secret'),'DEPENDENCY_SCRIPT_MISMATCH'),
'helper_surrogate':(setter(['containers',2,'DependencyScript'],'\ud800'),'DEPENDENCY_SCRIPT_MISMATCH'),
'source_script':(setter(['containers',0,'DependencyScript'],'secret'),'UNEXPECTED_SCRIPT'),
'volume_driver':(setter(['volumes',0,'Driver'],'other'),'VOLUME_METADATA_MISMATCH'),
'network_duplicate':(setter(['networks',1],network(0)),'NETWORK_ID_MISMATCH'),
'network_members':(setter(['networks',0,'Members'],[IDS[0]]),'NETWORK_METADATA_MISMATCH'),
'network_default':(setter(['networks',0,'DefaultBridge'],False),'NETWORK_METADATA_MISMATCH'),
'network_options':(setter(['networks',0,'Options'],{'token':'secret'}),'NETWORK_METADATA_MISMATCH'),
'network_ipam':(setter(['networks',0,'IPAM'],{}),'NETWORK_METADATA_MISMATCH'),
'network_driver':(setter(['networks',0,'Driver'],'host'),'NETWORK_METADATA_MISMATCH'),
}
for name,(mut,code) in CASES.items():
    def test(self,mut=mut,code=code): self.reject(mut,code)
    setattr(ProjectionTests,'test_negative_'+name,test)
