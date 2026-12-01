"""Deterministic synthetic L1/L2 fixtures; no Docker or Git calls."""
import copy
import json
import pathlib
import sys
import unittest
import historical_adapter as a

def fixture():
    images=['sha256:'+format(i,'064x') for i in range(100,105)]
    rows=[dict(id=format(i,'064x'),name='synthetic-'+str(i),image=images[i%5],state='running' if i<=3 else 'exited',listed_state='running' if i<=3 else 'exited',mount_types='',mysql_tmpfs=False,configured_ports=[],runtime_ports=[],network_count='0') for i in range(1,15)]
    doc={'CONTAINERS':rows,'FIELD_ERRORS':[]}
    def rec(kind,value,**extra):
        return dict(type=kind,value=value,status='REFERENCE_CURRENT_RECHECK_REQUIRED',**extra)
    keys=['MYSQL_IMAGE','I2','I3','I4','I5']
    records={k:rec('IMAGE_ID',v) for k,v in zip(keys,images)}
    for i,(k,code) in enumerate(zip(a.ADDED,(0,20,0)),15):
        o=dict(date='2026-11-30',state='exited',exit_code=code,oom_killed=False)
        if code!=20:o.update(started_at='2026-11-30T10:00:00Z',finished_at='2026-11-30T11:00:00Z')
        records[k]=rec('CONTAINER_ID',format(i,'064x'),object='synthetic-'+str(i),latest_observation=o)
    reg=dict(registry_id='CJ-BASELINE-001',version='SYNTHETIC',docker_collector_v1_1=dict(contract='CJ-DOCKER-LAYERED-1.0',version='1.1',operational_baseline_approved=False),diagnostic_image_inventory=dict(keys=keys),records=records)
    records['R1_1_INSPECT_FIELDS_REPORT']=rec('REPORT_SHA256','0'*64,object='synthetic.json')
    return doc,reg

def pack(doc,reg):
    raw=json.dumps(doc,sort_keys=True).encode()
    reg['records']['R1_1_INSPECT_FIELDS_REPORT']['value']=a.digest(raw)
    return raw

class Cases(unittest.TestCase):
    def setUp(self):self.d,self.r=fixture()
    def run_adapter(self):return a.adapt(pack(self.d,self.r),self.r,'SYNTHETIC')
    def bad(self,code):
        with self.assertRaisesRegex(a.Invalid,code):self.run_adapter()
    def test_positive(self):
        m=self.run_adapter();self.assertEqual(len(m['L1']),17);self.assertEqual(a.coverage(m),dict(Status=17,Running=0,ExitCode=3,OOMKilled=3,StartedAt=2,FinishedAt=2));self.assertFalse(m['execution_authorized']);self.assertFalse(m['operational_baseline_approved'])
    def test_unknown(self):
        m=self.run_adapter();s=m['L2'][format(1,'064x')];self.assertEqual(s['Status']['value'],'running');self.assertEqual(s['ExitCode']['kind'],'UNKNOWN');self.assertNotIn('value',s['ExitCode'])
    def test_duplicate(self):self.d['CONTAINERS'][1]['id']=self.d['CONTAINERS'][0]['id'];self.bad('HISTORICAL_ID')
    def test_short(self):self.d['CONTAINERS'][0]['id']='abc';self.bad('HISTORICAL_ID')
    def test_missing_row(self):self.d['CONTAINERS'].pop();self.bad('HISTORICAL_COUNT')
    def test_extra_row(self):self.d['CONTAINERS'].append(copy.deepcopy(self.d['CONTAINERS'][0]));self.bad('HISTORICAL_COUNT')
    def test_bad_image(self):self.d['CONTAINERS'][0]['image']='sha256:'+'f'*64;self.bad('HISTORICAL_IMAGE')
    def test_bad_state(self):self.d['CONTAINERS'][0]['state']={};self.bad('HISTORICAL_STATUS')
    def test_conflict(self):self.d['CONTAINERS'][0]['listed_state']='exited';self.bad('HISTORICAL_STATE_CONFLICT')
    def test_distribution(self):self.d['CONTAINERS'][0].update(state='exited',listed_state='exited');self.bad('HISTORICAL_DISTRIBUTION')
    def test_missing_field(self):del self.d['CONTAINERS'][0]['name'];self.bad('HISTORICAL_ROW_SCHEMA')
    def test_array_type(self):self.d['CONTAINERS'][0]['configured_ports']={};self.bad('HISTORICAL_ATTRIBUTE_TYPE')
    def test_field_errors(self):self.d['FIELD_ERRORS']=['synthetic'];self.bad('HISTORICAL_ERRORS')
    def test_name_collision(self):self.d['CONTAINERS'][0]['name']=self.d['CONTAINERS'][1]['name'];self.bad('IDENTITY_SET')
    def test_added_collision(self):self.r['records'][a.ADDED[0]]['value']=self.d['CONTAINERS'][0]['id'];self.bad('ADDED_ID_COLLISION')
    def test_added_exit(self):self.r['records'][a.ADDED[1]]['latest_observation']['exit_code']=0;self.bad('ADDED_STATE_CONFLICT')
    def test_added_bool_code(self):self.r['records'][a.ADDED[0]]['latest_observation']['exit_code']=False;self.bad('ADDED_STATE_CONFLICT')
    def test_missing_pin_time(self):del self.r['records'][a.ADDED[0]]['latest_observation']['started_at'];self.bad('PINNED_TIMESTAMP_MISSING')
    def test_pin_status(self):self.r['records'][a.ADDED[0]]['status']='HISTORICAL_REFERENCE';self.bad('PIN_CONTRACT')
    def test_registry(self):self.r['version']='OTHER';self.bad('REGISTRY_REVISION')
    def test_no_promotion(self):self.r['docker_collector_v1_1']['operational_baseline_approved']=True;self.bad('POLICY_CONTRACT')
    def test_hash(self):
        raw=pack(self.d,self.r)
        with self.assertRaisesRegex(a.Invalid,'REPORT_HASH'):a.adapt(raw+b' ',self.r,'SYNTHETIC')
    def test_duplicate_json(self):
        with self.assertRaisesRegex(a.Invalid,'DUPLICATE_JSON_KEY'):a.parse(b'{"a":1,"a":2}')
    def test_nonfinite(self):
        with self.assertRaisesRegex(a.Invalid,'NONFINITE_JSON'):a.parse(b'{"a":NaN}')

if __name__=='__main__':
    out=pathlib.Path(sys.argv[1]);out.mkdir(exist_ok=False,parents=True)
    doc,reg=fixture();pack(doc,reg)
    (out/'SYNTHETIC_INPUT.json').write_text(json.dumps({'doc':doc,'registry':reg},indent=2)+'\n',encoding='utf-8')
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Cases)
    res=unittest.TextTestRunner(verbosity=2).run(suite)
    report=dict(tests=res.testsRun,passed=res.testsRun-len(res.failures)-len(res.errors)-len(res.skipped),failures=len(res.failures),errors=len(res.errors),skipped=len(res.skipped),overall='PASS_SCOPED_SYNTHETIC' if res.wasSuccessful() else 'FAIL',scope='L1_L2_ONLY',docker_commands='NO',baseline_approved=False)
    (out/'RESULTS.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    sys.exit(0 if res.wasSuccessful() else 1)
