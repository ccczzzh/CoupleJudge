import unittest, json
from copy import deepcopy
import projection as p
import endpoint_compare as d
from transport import Blocked

class EndpointTests(unittest.TestCase):
    def setUp(self): self.a=p.fixture();self.b=p.fixture()
    def raw(self,x): return p.canonical(x)
    def cmp(self,*hist): return d.compare(self.raw(self.a),self.raw(self.b),*hist)
    def rejected(self,code):
        r=self.cmp();self.assertEqual(r['status'],'BLOCKED');self.assertEqual(r['error'],code);self.assertFalse(r['baseline_approved'])
    def hist(self,side,fields):return self.raw({'scope':p.SCOPE,'observation':'fixture-observation-'+side,'fields':fields})
    def test_equal(self): self.assertEqual(self.cmp()['status'],'SYNTHETIC_ENDPOINT_MATCH_REVIEW_REQUIRED')
    def test_counts(self): self.assertEqual([self.cmp()[x] for x in ('containers','images','volumes','networks')],[17,5,1,10])
    def test_no_approval(self):
        r=self.cmp();self.assertFalse(r['baseline_approved']);self.assertFalse(r['execution_authorized']);self.assertEqual(r['release'],'V1_NO_GO');self.assertEqual(r['live_capture'],'NOT_EXECUTED')
    def test_no_continuity_claim(self):self.assertEqual(self.cmp()['intervening_activity'],'NOT_VERIFIED')
    def test_no_capture_claim(self):self.assertEqual(self.cmp()['capture_independence'],'NOT_VERIFIED')
    def test_inventory_order(self):
        for k in ('container_ids','image_ids','network_ids','containers','networks'): self.b[k].reverse()
        self.assertEqual(self.cmp()['endpoint_comparison'],'MATCH')
    def test_json_whitespace(self):self.assertEqual(d.compare(self.raw(self.a),json.dumps(self.b,indent=2).encode())['endpoint_comparison'],'MATCH')
    def test_same_bytes_not_capture(self):
        raw=self.raw(self.a);self.assertEqual(d.compare(raw,raw)['capture_independence'],'NOT_VERIFIED')
    def test_first_bad_json(self):self.assertEqual(d.compare(b'{',self.raw(self.b))['error'],'FIRST_PROJECTION_REJECTED')
    def test_second_bad_json(self):self.assertEqual(d.compare(self.raw(self.a),b'{')['error'],'SECOND_PROJECTION_REJECTED')
    def test_both_invalid(self):self.assertEqual(d.compare(b'{',b'{')['error'],'FIRST_PROJECTION_REJECTED')
    def test_duplicate_key(self):self.assertEqual(d.compare(self.raw(self.a),b'{"scope":1,"scope":2}')['error'],'SECOND_PROJECTION_REJECTED')
    def test_oversize(self):self.assertEqual(d.compare(self.raw(self.a),b' '*131073)['error'],'SECOND_PROJECTION_REJECTED')
    def test_endpoint(self):self.b['endpoint']='synthetic-endpoint-B';self.rejected('SECOND_PROJECTION_REJECTED')
    def test_context(self):self.b['context']='other';self.rejected('SECOND_PROJECTION_REJECTED')
    def test_missing_id(self):self.b['container_ids'].pop();self.rejected('SECOND_PROJECTION_REJECTED')
    def test_extra_id(self):self.b['container_ids'].append('0'*64);self.rejected('SECOND_PROJECTION_REJECTED')
    def test_duplicate_id(self):self.b['containers'][4]['Id']=self.b['containers'][3]['Id'];self.rejected('SECOND_PROJECTION_REJECTED')
    def test_wrong_name(self):self.b['containers'][3]['Name']='other';self.rejected('SECOND_PROJECTION_REJECTED')
    def test_wrong_image(self):self.b['containers'][3]['Image']=p.IMAGES[4];self.rejected('SECOND_PROJECTION_REJECTED')
    def test_image_set(self):self.b['image_ids'][0]='sha256:'+'0'*64;self.rejected('SECOND_PROJECTION_REJECTED')
    def test_missing_state(self):del self.b['containers'][3]['State']['FinishedAt'];self.rejected('SECOND_PROJECTION_REJECTED')
    def test_old_running(self):self.b['containers'][3]['State']['Running']=True;self.rejected('SECOND_PROJECTION_REJECTED')
    def test_old_paused(self):self.b['containers'][3]['State']['Status']='paused';self.rejected('SECOND_PROJECTION_REJECTED')
    def test_old_exit_drift(self):self.b['containers'][3]['State']['ExitCode']=1;self.rejected('STATE_DRIFT')
    def test_old_oom_drift(self):self.b['containers'][3]['State']['OOMKilled']=True;self.rejected('STATE_DRIFT')
    def test_old_start_drift(self):self.b['containers'][3]['State']['StartedAt']='2026-01-01T00:00:00.000000002Z';self.rejected('STATE_DRIFT')
    def test_old_finish_drift(self):self.b['containers'][3]['State']['FinishedAt']='2026-01-01T00:01:00.000000003Z';self.rejected('STATE_DRIFT')
    def test_equal_oom_review(self):
        for x in (self.a,self.b):x['containers'][3]['State']['OOMKilled']=True
        self.assertEqual(self.cmp()['old_state_review_count'],1);self.assertEqual(self.cmp()['endpoint_comparison'],'MATCH')
    def test_equal_nonzero_exit_review(self):
        for x in (self.a,self.b):x['containers'][3]['State']['ExitCode']=7
        self.assertEqual(self.cmp()['old_state_review_count'],1)
    def test_protected_source_state(self):self.b['containers'][0]['State']['ExitCode']=1;self.rejected('SECOND_PROJECTION_REJECTED')
    def test_protected_failed_state(self):self.b['containers'][1]['State']['ExitCode']=0;self.rejected('SECOND_PROJECTION_REJECTED')
    def test_protected_helper_state(self):self.b['containers'][2]['State']['OOMKilled']=True;self.rejected('SECOND_PROJECTION_REJECTED')
    def test_source_mount(self):self.b['containers'][0]['Mounts'][0]['RW']=False;self.rejected('SECOND_PROJECTION_REJECTED')
    def test_unexpected_consumer(self):self.b['containers'][3]['Mounts']=deepcopy(self.b['containers'][0]['Mounts']);self.rejected('SECOND_PROJECTION_REJECTED')
    def test_helper_config(self):self.b['containers'][2]['Config']['cap_add']=[];self.rejected('SECOND_PROJECTION_REJECTED')
    def test_helper_script(self):self.b['containers'][2]['DependencyScript']='SECRET_MARKER';self.rejected('SECOND_PROJECTION_REJECTED')
    def test_volume_metadata(self):self.b['volumes'][0]['Driver']='other';self.rejected('SECOND_PROJECTION_REJECTED')
    def test_network_id(self):self.b['networks'][0]['Id']='0'*64;self.rejected('SECOND_PROJECTION_REJECTED')
    def test_network_members(self):self.b['networks'][0]['Members']=['secret'];self.rejected('SECOND_PROJECTION_REJECTED')
    def test_network_options(self):self.b['networks'][0]['Options']['fixture']='changed';self.rejected('SECOND_PROJECTION_REJECTED')
    def test_network_ipam(self):self.b['networks'][0]['IPAM']['Driver']='other';self.rejected('SECOND_PROJECTION_REJECTED')
    def test_network_default_bridge(self):self.b['networks'][0]['DefaultBridge']=False;self.rejected('SECOND_PROJECTION_REJECTED')
    def test_secret_output(self):
        self.b['containers'][3]['Config']['Env']=['SECRET_MARKER'];r=self.cmp();self.assertEqual(r['status'],'BLOCKED');self.assertNotIn('SECRET_MARKER',json.dumps(r));self.assertNotIn(p.IDS[3],json.dumps(r))
    def test_success_no_raw(self):
        s=json.dumps(self.cmp());self.assertNotIn(p.IDS[0],s);self.assertNotIn(p.DATA,s);self.assertNotIn(p.SCRIPT_HASH,s);self.assertNotIn(p.SCRIPT,s)
    def test_history_absent(self):self.assertEqual(self.cmp()['history']['historical_comparison'],'NOT_SUPPLIED')
    def test_history_one(self):self.assertEqual(self.cmp(self.hist('A',{}),None)['error'],'HISTORY_PAIR_REQUIRED')
    def test_history_equal_unknown(self):
        r=self.cmp(self.hist('A',{'state':'running'}),self.hist('B',{'state':'running'}));self.assertEqual(r['history']['historical_comparison'],'UNKNOWN_HISTORICAL');self.assertEqual(r['historical_semantics_resolved'],0);self.assertEqual(r['history']['unknown_fields'],20)
    def test_history_tags(self):
        r=self.cmp(self.hist('A',{'state':None,'running':{'tag':'UNKNOWN'},'mount_types':[],'host_port':'','mysql_tmpfs':{}}),self.hist('B',{}));c=r['history']['representation_counts'];self.assertEqual([c[k] for k in ('NULL','UNKNOWN','EMPTY_LIST','EMPTY_STRING','EMPTY_OBJECT','MISSING')],[1,1,1,1,1,15])
    def test_history_order(self):self.assertEqual(self.cmp(self.hist('B',{}),self.hist('A',{}))['error'],'HISTORY_PROVENANCE_ORDER')
    def test_history_same_provenance(self):self.assertEqual(self.cmp(self.hist('A',{}),self.hist('A',{}))['error'],'HISTORY_PROVENANCE_ORDER')
    def test_history_malformed(self):self.assertEqual(self.cmp(b'{',self.hist('B',{}))['error'],'HISTORY_REJECTED')
    def test_history_no_raw(self):
        r=self.cmp(self.hist('A',{'state':'SECRET_MARKER'}),self.hist('B',{}));self.assertNotIn('SECRET_MARKER',json.dumps(r));self.assertEqual(r['history']['historical_comparison'],'UNKNOWN_HISTORICAL')
    def test_synthetic_temporal_review(self):self.assertEqual(self.cmp()['synthetic_known_state_review']['counts'],{'MATCH':1,'DIFFERENCE_REVIEW':1})
    def test_historical_gates(self):self.assertEqual(self.cmp()['unverified_gates'],list(d.GATES))

# Defense-in-depth unit tests for internal comparator on already normalized structures.
# Mutated local projections are synthetic negative inputs, not accepted C endpoints.
class InternalTests(unittest.TestCase):
    def check(self,key,modify,code):
        a=p.project(p.canonical(p.fixture()));b=deepcopy(a);modify(b)
        with self.assertRaisesRegex(Blocked,'^'+code+'$'):d.compare_normalized(a,b)
    def test_config(self):self.check('config',lambda b:b['containers'][0]['Config'].update(privileged=True),'CONFIG_DRIFT')
    def test_mount(self):self.check('mount',lambda b:b['containers'][0]['Mounts'].append({}),'MOUNT_DRIFT')
    def test_script(self):self.check('script',lambda b:b['containers'][0].update(DependencyScriptSHA256='0'*64),'SCRIPT_DRIFT')
    def test_identity(self):self.check('id',lambda b:b['containers'][0].update(Name='changed'),'CONTAINER_IDENTITY_DRIFT')
    def test_network(self):self.check('network',lambda b:b['networks'][0].update(Internal=not b['networks'][0]['Internal']),'NETWORK_DRIFT')
    def test_volume(self):self.check('volume',lambda b:b['volumes'][0].update(Driver='changed'),'VOLUME_DRIFT')
    def test_image(self):self.check('image',lambda b:b['images'].pop(),'IMAGE_DRIFT')
    def test_extra(self):self.check('extra',lambda b:b.update(extra='changed'),'NORMALIZED_PROJECTION_DRIFT')
    def test_count(self):self.check('count',lambda b:b['containers'].pop(),'CONTAINER_SET_DRIFT')
    def test_context(self):self.check('context',lambda b:b.update(context='changed'),'CONTEXT_DRIFT')
