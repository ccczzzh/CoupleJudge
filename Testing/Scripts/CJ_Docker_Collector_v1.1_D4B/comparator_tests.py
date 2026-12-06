"""Synthetic fixtures only. Original D4-A fixtures reused without modification."""
import copy,json,pathlib,sys,unittest
import adapter_tests as t
import compare as c
import historical_adapter as a
import network_validator as n

def fixture():
    d,r=t.fixture();raw=t.pack(d,r);m=a.adapt(raw,r,'SYNTHETIC');rec=r['records']
    def pin(kind,v,obj,status='REFERENCE_CURRENT_RECHECK_REQUIRED'):return dict(type=kind,value=v,object=obj,status=status)
    rec['R1_SOURCE_VOLUME']=pin('VOLUME_NAME','synthetic-volume','volume')
    rec['R1_DATA_DIRECTORY']=pin('CONTAINER_PATH','/var/lib/mysql','path')
    keys=['OLD']+['N'+str(i) for i in range(1,10)];rec['OLD']=pin('NETWORK_ID',format(200,'064x'),'bridge')
    rec['NEW']=pin('NETWORK_ID',format(210,'064x'),'bridge','OBSERVED_UNAPPROVED')
    for i in range(1,10):rec['N'+str(i)]=pin('NETWORK_ID',format(200+i,'064x'),'synthetic-net-'+str(i))
    r['network_baseline']={'status':'BLOCKED_PENDING_HISTORICAL_CONFIG_REVIEW','active_keys':keys,'precheck_20261201':{'d1':{'removed_key':'OLD','observed_added_key':'NEW','approved':False}}}
    expected,_,bridge=n.registry_contract(r)
    net={'ids':list(expected),'named':[dict(id=i,name=k) for i,k in expected.items()],'inspect':[dict(Id=i,Name=k,Created='2026-11-30T10:00:00Z',Driver='bridge',Scope='local',Internal=False,Containers={},Options={'com.docker.network.bridge.default_bridge':'true'} if i==bridge else {},IPAM={}) for i,k in expected.items()]}
    rows=[]
    for i,old in m['L1'].items():
        st={k:v['value'] if v['kind']=='OBSERVED' else {'Running':False,'ExitCode':0,'OOMKilled':False,'StartedAt':'2026-11-30T10:00:00Z','FinishedAt':'2026-11-30T11:00:00Z'}[k] for k,v in m['L2'][i].items() if k in a.FIELDS};st['Status']='exited'
        rows.append(dict(Id=i,Name=old['name']['value'],Image=old['image'].get('value',m['image_ids'][0]),State=st,Mounts=[dict(Type='volume',Name='synthetic-volume',Destination='/var/lib/mysql',RW=True)] if i==rec[a.ADDED[0]]['value'] else []))
    s=dict(context='desktop-linux',container_ids=list(m['L1']),containers=rows,image_ids=m['image_ids'],volume=dict(Name='synthetic-volume',Driver='local',Scope='local',CreatedAt='2026-11-30T10:00:00Z'),network=net)
    return raw,r,s

class Cases(unittest.TestCase):
    def setUp(self):self.raw,self.reg,self.s=fixture()
    def run_compare(self,after=None):return c.compare(self.raw,self.reg,'SYNTHETIC',self.s,copy.deepcopy(self.s) if after is None else after)
    def bad(self,code):
        with self.assertRaisesRegex(ValueError,code):self.run_compare()
    def test_positive(self):
        x=self.run_compare();self.assertEqual(x['container_count'],17);self.assertEqual(x['network_count'],10);self.assertEqual(x['status'],'CANDIDATE_REVIEW_REQUIRED');self.assertFalse(x['baseline_approved']);self.assertEqual(len(x['unverified_gates']),4)
    def test_unknown_and_transition(self):
        x=self.run_compare()['historical_comparisons'][format(1,'064x')];self.assertEqual(x['state']['ExitCode'],'UNKNOWN_HISTORICAL');self.assertEqual(x['state']['Status'],'DIFFERENCE_REVIEW')
    def test_context(self):self.s['context']='other';self.bad('CONTEXT')
    def test_id(self):self.s['container_ids'].pop();self.bad('CONTAINER_SET')
    def test_duplicate(self):self.s['container_ids'][1]=self.s['container_ids'][0];self.bad('DUPLICATE_ID')
    def test_name(self):self.s['containers'][0]['Name']='other';self.bad('NAME_MISMATCH')
    def test_image(self):self.s['containers'][0]['Image']=self.s['image_ids'][2];self.bad('HISTORICAL_IMAGE_MISMATCH')
    def test_missing_state(self):del self.s['containers'][0]['State']['ExitCode'];self.bad('STATE_SCHEMA')
    def test_running(self):self.s['containers'][0]['State']['Running']=True;self.bad('NOT_STOPPED')
    def test_bool_exit(self):self.s['containers'][0]['State']['ExitCode']=False;self.bad('STATE_TYPES')
    def test_timestamp(self):self.s['containers'][0]['State']['StartedAt']='2026-02-30T10:00:00Z';self.bad('STATE_TIMESTAMP')
    def test_source_exit(self):self.s['containers'][14]['State']['ExitCode']=1;self.bad('PINNED_STATE_MISMATCH')
    def test_helper_time(self):self.s['containers'][16]['State']['FinishedAt']='2026-11-30T12:00:00Z';self.bad('PINNED_STATE_MISMATCH')
    def test_source_mount(self):self.s['containers'][14]['Mounts'][0]['RW']=False;self.bad('SOURCE_MOUNT')
    def test_consumer(self):self.s['containers'][0]['Mounts']=copy.deepcopy(self.s['containers'][14]['Mounts']);self.bad('UNEXPECTED_CONSUMER')
    def test_helper_mount(self):self.s['containers'][16]['Mounts']=[dict(Type='bind',Destination='/test',RW=False)];self.bad('HELPER_MOUNT')
    def test_volume(self):self.s['volume']['Name']='other';self.bad('VOLUME_METADATA')
    def test_network(self):self.s['network']['ids'].pop();self.bad('NETWORK_ID_SET_MISMATCH')
    def test_endpoint(self):
        after=copy.deepcopy(self.s);after['containers'][0]['State']['ExitCode']=2
        with self.assertRaisesRegex(ValueError,'ENDPOINT_DRIFT'):self.run_compare(after)
    def test_network_endpoint(self):
        after=copy.deepcopy(self.s);after['network']['inspect'][0]['Options']['synthetic']='changed'
        with self.assertRaisesRegex(ValueError,'SNAPSHOT_METADATA_CHANGED'):self.run_compare(after)
    def test_oom_review(self):self.s['containers'][0]['State']['OOMKilled']=True;self.assertTrue(self.run_compare()['historical_comparisons'][format(1,'064x')]['exit_or_oom_review'])

if __name__=='__main__':
    out=pathlib.Path(sys.argv[1]);out.mkdir(exist_ok=False)
    raw,reg,s=fixture();(out/'SYNTHETIC_INPUT.json').write_text(json.dumps(dict(report=json.loads(raw),registry=reg,snapshot=s),indent=2)+'\n',encoding='utf-8')
    suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(t.Cases),unittest.defaultTestLoader.loadTestsFromTestCase(Cases)])
    res=unittest.TextTestRunner(verbosity=2).run(suite)
    report=dict(tests=res.testsRun,passed=res.testsRun-len(res.failures)-len(res.errors)-len(res.skipped),failures=len(res.failures),errors=len(res.errors),skipped=len(res.skipped),overall='PASS_SCOPED_SYNTHETIC' if res.wasSuccessful() else 'FAIL',scope='L1_L2_REGRESSION_AND_L3_METADATA_ONLY',unverified_gates=list(c.CONFIG_GATES),baseline_approved=False)
    (out/'RESULTS.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');sys.exit(0 if res.wasSuccessful() else 1)
