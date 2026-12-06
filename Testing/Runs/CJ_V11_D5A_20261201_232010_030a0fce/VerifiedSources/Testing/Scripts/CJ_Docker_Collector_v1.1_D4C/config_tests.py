"""Combined 45 prior regression cases plus new selected configuration tests."""
import copy
import hashlib
import json
import pathlib
import sys
import unittest
import comparator_tests as t
import config_review as c
import historical_adapter as a

def fixture():
    raw,reg,s=t.fixture();rec=reg['records'];src,failed,helper=[rec[k]['value'] for k in a.ADDED]
    rec['NETWORK_R1_INTERNAL']=copy.deepcopy(rec['N1'])
    script='synthetic inert fixture text'
    rec['R1_D4_DEPENDENCY_PROBE_SCRIPT']=dict(type='SCRIPT_SHA256',status='REFERENCE_CURRENT_RECHECK_REQUIRED',value=hashlib.sha256(script.encode()).hexdigest())
    def row():
        return {**{k:[] for k in c.LISTS},**{k:'' for k in c.STRINGS},'privileged':False,'read_only_root':False,'tmpfs':{}}
    cfg={i:row() for i in s['container_ids']};cfg[src]['network_mode']=rec['N1']['object']
    cfg[helper].update(network_mode='none',read_only_root=True,restart_policy='no',healthcheck='disabled',user='0:0',entrypoint='/bin/bash',cap_drop=['ALL'],security_opt=['no-new-privileges'],tmpfs={'/var/lib/mysql':'synthetic-options'})
    return raw,reg,dict(metadata=s,volume_names=['synthetic-volume'],configuration=cfg,dependency_script=script)

class Cases(unittest.TestCase):
    def setUp(self):
        self.raw,self.reg,self.s=fixture();self.src,self.failed,self.helper=[self.reg['records'][k]['value'] for k in a.ADDED]
    def evaluate(self,after=None):return c.evaluate(self.raw,self.reg,'SYNTHETIC',self.s,copy.deepcopy(self.s) if after is None else after)
    def bad(self,code):
        with self.assertRaisesRegex(ValueError,code):self.evaluate()
    def test_positive(self):
        r=self.evaluate();self.assertEqual(r['selected_checks'],'PASS_SCOPED');self.assertEqual(r['status'],'CANDIDATE_REVIEW_REQUIRED');self.assertEqual(set(r['unverified_gates']),set(c.PENDING));self.assertFalse(r['baseline_approved']);self.assertFalse(r['execution_authorized'])
    def test_extra_volume(self):self.s['volume_names'].append('extra');self.bad('VOLUME_INVENTORY')
    def test_missing_volume(self):self.s['volume_names']=[];self.bad('VOLUME_INVENTORY')
    def test_config_missing(self):del self.s['configuration'][self.src];self.bad('CONFIG_ID_SET')
    def test_extra_field(self):self.s['configuration'][self.src]['unreviewed']='x';self.bad('CONFIG_SCHEMA')
    def test_bad_list(self):self.s['configuration'][self.src]['binds']=None;self.bad('CONFIG_LIST')
    def test_bad_bool(self):self.s['configuration'][self.src]['privileged']=0;self.bad('CONFIG_BOOL')
    def test_host_privileged(self):self.s['configuration'][self.src]['privileged']=True;self.bad('HOST_NAMESPACE')
    def test_host_pid(self):self.s['configuration'][self.helper]['pid_mode']='host';self.bad('HOST_NAMESPACE')
    def test_source_bind(self):self.s['configuration'][self.src]['binds']=['synthetic'];self.bad('HOST_RESOURCE')
    def test_helper_device(self):self.s['configuration'][self.helper]['devices']=['synthetic'];self.bad('HOST_RESOURCE')
    def test_failed_port(self):self.s['configuration'][self.failed]['published_ports']=['synthetic'];self.bad('HOST_RESOURCE')
    def test_source_tmpfs(self):self.s['configuration'][self.src]['tmpfs']={'/var/lib/mysql':'synthetic'};self.bad('SOURCE_CONFIG')
    def test_source_network(self):self.s['configuration'][self.src]['network_mode']='host';self.bad('SOURCE_CONFIG')
    def test_helper_network(self):self.s['configuration'][self.helper]['network_mode']='bridge';self.bad('DEPENDENCY_POLICY')
    def test_helper_readonly(self):self.s['configuration'][self.helper]['read_only_root']=False;self.bad('DEPENDENCY_POLICY')
    def test_helper_restart(self):self.s['configuration'][self.helper]['restart_policy']='always';self.bad('DEPENDENCY_POLICY')
    def test_helper_health(self):self.s['configuration'][self.helper]['healthcheck']='enabled';self.bad('DEPENDENCY_POLICY')
    def test_helper_user(self):self.s['configuration'][self.helper]['user']='1000';self.bad('DEPENDENCY_POLICY')
    def test_helper_capdrop(self):self.s['configuration'][self.helper]['cap_drop']=[];self.bad('DEPENDENCY_SECURITY')
    def test_helper_security(self):self.s['configuration'][self.helper]['security_opt']=[];self.bad('DEPENDENCY_SECURITY')
    def test_helper_tmpfs(self):self.s['configuration'][self.helper]['tmpfs']={};self.bad('DEPENDENCY_TMPFS_PATH')
    def test_script_hash(self):self.s['dependency_script']='changed';self.bad('DEPENDENCY_SCRIPT_HASH')
    def test_timestamp_order(self):self.s['metadata']['containers'][0]['State']['StartedAt']='2026-11-30T12:00:00Z';self.bad('TIMESTAMP_ORDER')
    def test_nanoseconds(self):
        row=self.s['metadata']['containers'][0]['State'];row['StartedAt']='2026-11-30T10:00:00.000000002Z';row['FinishedAt']='2026-11-30T10:00:00.000000001Z';self.bad('TIMESTAMP_ORDER')
    def test_config_drift(self):
        after=copy.deepcopy(self.s);after['configuration'][self.helper]['cap_add']=['SYNTHETIC']
        with self.assertRaisesRegex(ValueError,'CONFIG_ENDPOINT_DRIFT'):self.evaluate(after)
    def test_unknown_capadd_stays_pending(self):
        self.s['configuration'][self.helper]['cap_add']=['SYNTHETIC'];self.assertIn('HELPER_CAPADD_TMPFS_CMD_ARGV_PROVENANCE',self.evaluate()['unverified_gates'])

if __name__=='__main__':
    out=pathlib.Path(sys.argv[1]);out.mkdir(exist_ok=False)
    raw,reg,s=fixture();(out/'SYNTHETIC_INPUT.json').write_text(json.dumps(dict(report=json.loads(raw),registry=reg,snapshot=s),indent=2)+'\n',encoding='utf-8')
    suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(t.t.Cases),unittest.defaultTestLoader.loadTestsFromTestCase(t.Cases),unittest.defaultTestLoader.loadTestsFromTestCase(Cases)])
    res=unittest.TextTestRunner(verbosity=2).run(suite)
    r=dict(tests=res.testsRun,passed=res.testsRun-len(res.failures)-len(res.errors)-len(res.skipped),failures=len(res.failures),errors=len(res.errors),skipped=len(res.skipped),overall='PASS_SCOPED_SYNTHETIC' if res.wasSuccessful() else 'FAIL',scope='NORMALIZED_SELECTED_CONFIG_ONLY',unverified_gates=list(c.PENDING),baseline_approved=False)
    (out/'RESULTS.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');sys.exit(0 if res.wasSuccessful() else 1)
