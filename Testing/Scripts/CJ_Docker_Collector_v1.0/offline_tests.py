"""All data are generated fixtures. No live transport, no Docker invocation."""
import copy, hashlib, json, pathlib, sys, unittest
HERE=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'CJ_Network_Validator_v1.0'))
sys.path.insert(0,str(HERE))
import collector as c
import network_validator as v

def fixture():
    records={}; keys=[]; names={}
    for i in range(9):
        k='net'+str(i); ident=str(i)*64;keys.append(k);names[ident]=k
        records[k]={'type':'NETWORK_ID','status':'REFERENCE_CURRENT_RECHECK_REQUIRED','value':ident,'object':k}
    records['old']={'type':'NETWORK_ID','status':'REFERENCE_CURRENT_RECHECK_REQUIRED','value':'a'*64,'object':'bridge'}
    records['new']={'type':'NETWORK_ID','status':'OBSERVED_UNAPPROVED','value':'b'*64,'object':'bridge'};names['b'*64]='bridge'
    reg={'version':'1.46','records':records,'network_baseline':{'status':'BLOCKED_PENDING_HISTORICAL_CONFIG_REVIEW','active_keys':['old']+keys,'precheck_20261201':{'d1':{'removed_key':'old','observed_added_key':'new','approved':False}}}}
    def pin(key,typ,val,**extra): records[key]={'type':typ,'status':'REFERENCE_CURRENT_RECHECK_REQUIRED','value':val,**extra}
    imagekeys=['MYSQL_IMAGE']+['image'+str(i) for i in range(4)];images=['sha256:'+format(i+100,'064x') for i in range(5)]
    for k,x in zip(imagekeys,images):pin(k,'IMAGE_ID',x)
    reg['diagnostic_image_inventory']={'keys':imagekeys}
    vol='synthetic-volume';pin('R1_SOURCE_VOLUME','VOLUME_NAME',vol);pin('R1_DATA_DIRECTORY','CONTAINER_PATH','/var/lib/mysql')
    reference={}; cs=[format(i+1000,'064x') for i in range(17)]
    for i,x in enumerate(cs):
        state={'Status':'exited','Running':False,'ExitCode':20 if i==1 else 0,'OOMKilled':False,'StartedAt':'2026-01-01T00:00:00Z','FinishedAt':'2026-01-01T00:01:00Z'}
        reference[x]={'Image':images[0 if i<3 else i%5],'State':state}
        if i<3:pin(['R1_SOURCE_CONTAINER','R1_FAILED_FIXTURE_CONTAINER','R1_D4_DEPENDENCY_HELPER'][i],'CONTAINER_ID',x,latest_observation={'state':'exited','exit_code':state['ExitCode'],'oom_killed':False,'started_at':state['StartedAt'],'finished_at':state['FinishedAt']})
    responses=[]
    def row(args,stdout): responses.append({'argv':args,'stdout':stdout,'stderr':'','exit_code':0,'timed_out':False})
    def j(x):return json.dumps(x)
    row(['container','ls','-aq','--no-trunc'],'\n'.join(cs));row(['image','ls','-aq','--no-trunc'],'\n'.join(images+[images[0]]));row(['volume','ls','-q'],vol)
    row(['network','ls','-q','--no-trunc'],'\n'.join(names));row(['network','ls','--no-trunc','--format','{{.ID}}|{{.Name}}'],'\n'.join(x+'|'+n for x,n in names.items()))
    for x,n in sorted(names.items()):row(['network','inspect',x],j([{'Id':x,'Name':n,'Created':'synthetic','Driver':'bridge','Scope':'local','Internal':False,'Containers':{},'Options':{'com.docker.network.bridge.default_bridge':'true'} if n=='bridge' else {},'IPAM':{'Config':[]},'Labels':{}}]))
    for x in sorted(cs):row(['container','inspect','--format',c.CONTAINER_FORMAT,x],j({'Id':x,**reference[x],'Mounts':[{'Type':'volume','Name':vol,'Destination':'/var/lib/mysql','RW':True}] if x==cs[0] else []}))
    row(['volume','inspect','--format',c.VOLUME_FORMAT,vol],j({'Name':vol,'Driver':'local','Scope':'local','CreatedAt':'synthetic'}))
    return reg,reference,responses+copy.deepcopy(responses)

class Tests(unittest.TestCase):
    evidence=[]
    def setUp(self):self.reg,self.ref,self.rows=fixture();self.replay=None
    def run_candidate(self):
        self.replay=c.Replay(self.rows);return c.collect_synthetic(self.reg,self.ref,self.replay)
    def reject(self,code):
        with self.assertRaisesRegex(v.Invalid,code):self.run_candidate()
    def modify(self,index,fn):
        obj=json.loads(self.rows[index]['stdout']);fn(obj);self.rows[index]['stdout']=json.dumps(obj)
    def tearDown(self):self.evidence.append({'test':self._testMethodName,'command_audit':self.replay.audit if self.replay else []})
    def test_01_valid(self):
        r=self.run_candidate();self.assertEqual((r['container_count'],r['image_count'],r['volume_count'],r['networks']['network_count']),(17,5,1,10));self.assertFalse(r['baseline_approved']);self.assertEqual(r['live_capture'],'NOT_IMPLEMENTED');self.assertEqual(len(r['audit']),66)
    def test_02_timeout(self):self.rows[0]['timed_out']=True;self.reject('COMMAND_TIMEOUT')
    def test_03_exit(self):self.rows[0]['exit_code']=1;self.reject('COMMAND_EXIT_NONZERO')
    def test_04_stderr(self):self.rows[0]['stderr']='synthetic warning';self.reject('COMMAND_STDERR_REVIEW')
    def test_05_argv(self):self.rows[0]['argv']=['start','synthetic'];self.reject('REPLAY_ARGV_MISMATCH')
    def test_06_truncated(self):self.rows.pop();self.reject('REPLAY_MISSING_RESPONSE')
    def test_07_extra(self):self.rows.append(self.rows[0]);self.reject('REPLAY_UNUSED_RESPONSE')
    def test_08_missing_reference(self):self.ref.pop(next(iter(self.ref)));self.reject('HISTORICAL_17_REQUIRED')
    def test_09_container_identity(self):self.rows[0]['stdout']=self.rows[0]['stdout'].replace(next(iter(self.ref)),'c'*64);self.reject('CONTAINER_ID_SET_MISMATCH')
    def test_10_image_identity(self):self.rows[1]['stdout']+='\nsha256:'+'f'*64;self.reject('IMAGE_ID_SET_MISMATCH')
    def test_11_volume(self):self.rows[2]['stdout']='other';self.reject('VOLUME_SET_MISMATCH')
    def test_12_network(self):self.rows[3]['stdout']=self.rows[3]['stdout'].replace('b'*64,'c'*64);self.reject('NETWORK_ID_SET_MISMATCH')
    def test_13_named(self):self.rows[4]['stdout']=self.rows[4]['stdout'].replace('|net0','|other');self.reject('NETWORK_NAME_MISMATCH')
    def test_14_member(self):self.modify(5,lambda o:o[0].update(Containers={'synthetic':{}}));self.reject('NONEMPTY_OR_UNKNOWN_MEMBERS')
    def test_15_running(self):self.modify(15,lambda o:o['State'].update(Running=True));self.reject('CONTAINER_NOT_EXITED')
    def test_16_timestamp(self):self.modify(15,lambda o:o['State'].update(FinishedAt='changed'));self.reject('HISTORICAL_CONTAINER_ROW_MISMATCH')
    def test_17_mount(self):self.modify(15,lambda o:o.update(Mounts=[]));self.reject('SOURCE_MOUNT_MISMATCH')
    def test_18_mount_array(self):self.modify(16,lambda o:o.update(Mounts={}));self.reject('MOUNT_SCHEMA')
    def test_19_other_consumer(self):self.modify(16,lambda o:o.update(Mounts=[{'Type':'volume','Name':'synthetic-volume','Destination':'/tmp','RW':False}]));self.reject('UNEXPECTED_SOURCE_VOLUME_CONSUMER')
    def test_20_volume_metadata(self):self.modify(32,lambda o:o.update(Driver='other'));self.reject('VOLUME_METADATA')
    def test_21_second_network_delta(self):self.modify(38,lambda o:o[0]['Labels'].update(change='yes'));self.reject('SNAPSHOT_METADATA_CHANGED')
    def test_22_second_mount_delta(self):self.modify(48,lambda o:o['Mounts'][0].update(RW=False));self.reject('RESOURCE_METADATA_CHANGED')
    def test_23_duplicate_json(self):self.rows[15]['stdout']='{"Id":"x","Id":"y"}';self.reject('DUPLICATE_JSON_KEY')
    def test_24_registry_type(self):self.reg['records']['MYSQL_IMAGE']['type']='SCRIPT_SHA256';self.reject('PIN_CONTRACT')
    def test_25_unapproved_bridge(self):self.reg['records']['new']['status']='APPROVED';self.reject('BAD_PIN')
    def test_26_registered_state(self):self.reg['records']['R1_SOURCE_CONTAINER']['latest_observation']['exit_code']=10;self.reject('REGISTERED_STATE_MISMATCH')
    def test_27_duplicate_id(self):self.rows[0]['stdout']+='\n'+next(iter(self.ref));self.reject('DUPLICATE_ID')
    def test_28_missing_state(self):self.modify(15,lambda o:o['State'].pop('StartedAt'));self.reject('STATE_SCHEMA')
    def test_29_second_volume_delta(self):self.modify(65,lambda o:o.update(CreatedAt='changed'));self.reject('RESOURCE_METADATA_CHANGED')
    def test_30_gate(self):self.reg['network_baseline']['status']='APPROVED';self.reject('WRONG_GATE')

if __name__=='__main__':
    out=pathlib.Path(sys.argv[1]);out.mkdir(exist_ok=False)
    reg,ref,rows=fixture();(out/'SYNTHETIC_INPUT.json').write_text(json.dumps({'registry':reg,'reference':ref,'responses':rows},indent=2)+'\n',encoding='utf-8')
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    (out/'CASE_AUDIT.json').write_text(json.dumps(Tests.evidence,indent=2)+'\n',encoding='utf-8')
    report={'tests':r.testsRun,'passed':r.testsRun-len(r.errors)-len(r.failures)-len(r.skipped),'failures':len(r.failures),'errors':len(r.errors),'skipped':len(r.skipped),'overall':'PASS_SCOPED_SYNTHETIC' if r.wasSuccessful() and r.testsRun==30 else 'FAIL','docker_commands_executed':'NO','live_capture':'NOT_IMPLEMENTED','historical_config_hash_match':'NOT_TESTED','baseline_approved':'NO'}
    (out/'RESULTS.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');sys.exit(0 if report['overall']=='PASS_SCOPED_SYNTHETIC' else 1)
