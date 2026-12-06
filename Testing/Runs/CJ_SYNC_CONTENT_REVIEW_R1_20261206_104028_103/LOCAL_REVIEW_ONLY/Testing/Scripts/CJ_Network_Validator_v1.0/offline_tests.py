"""Synthetic-only test runner. No Docker, network, DB or production reads."""
import copy
import hashlib
import json
import pathlib
import sys
import unittest
import network_validator as v

# Fixed, synthetic IDs. Nothing from real Docker or the production registry.
def fixture():
    names = ['protected-%d' % i for i in range(9)]
    old, new = 'a'*64, 'b'*64
    records = { 'old': {'type':'NETWORK_ID','status':'REFERENCE_CURRENT_RECHECK_REQUIRED','value':old,'object':'bridge'},
                'new': {'type':'NETWORK_ID','status':'OBSERVED_UNAPPROVED','value':new,'object':'bridge'}}
    for i, name in enumerate(names):
        records[name] = {'type':'NETWORK_ID','status':'REFERENCE_CURRENT_RECHECK_REQUIRED','value':str(i)*64,'object':name}
    reg = {'records':records,'network_baseline':{'status':'BLOCKED_PENDING_HISTORICAL_CONFIG_REVIEW','active_keys':['old']+names,
           'precheck_20261201':{'d1':{'removed_key':'old','observed_added_key':'new','approved':False}}}}
    mapping = [(str(i)*64,n) for i,n in enumerate(names)] + [(new,'bridge')]
    snapshot = {'ids':[i for i,n in mapping],'named':[{'id':i,'name':n} for i,n in mapping],
                'inspect':[{'Id':i,'Name':n,'Created':'synthetic','Driver':'bridge','Scope':'local','Internal':False,
                            'Containers':{},'Options':{'com.docker.network.bridge.default_bridge':'true'} if n=='bridge' else {},
                            'IPAM':{'Config':[]},'Labels':{}} for i,n in mapping]}
    return reg,snapshot,copy.deepcopy(snapshot)

class Tests(unittest.TestCase):
    def setUp(self): self.r,self.a,self.b = fixture()
    def reject(self, code):
        with self.assertRaisesRegex(v.Invalid, code): v.evaluate(self.r,self.a,self.b)
    def test_01_known_sha256(self): self.assertEqual(v.digest({}), '44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a')
    def test_02_order(self): self.assertEqual(v.canonical({'b':1,'a':2}),b'{"a":2,"b":1}')
    def test_03_array_order(self): self.assertNotEqual(v.digest([1,2]),v.digest([2,1]))
    def test_04_types(self): self.assertNotEqual(v.digest(True),v.digest(1)); self.assertNotEqual(v.digest(None),v.digest('null'))
    def test_05_unicode(self): self.assertEqual(v.canonical({'x':'\u00e9'}),b'{"x":"\\u00e9"}')
    def test_06_duplicate_json_key(self):
        with self.assertRaisesRegex(v.Invalid,'DUPLICATE_JSON_KEY'): v.parse('{"a":1,"a":2}')
    def test_07_float(self):
        with self.assertRaisesRegex(v.Invalid,'UNSUPPORTED_NONINTEGER_NUMBER'): v.parse('1.5')
    def test_08_nan(self):
        with self.assertRaisesRegex(v.Invalid,'UNSUPPORTED_NONINTEGER_NUMBER'): v.parse('NaN')
    def test_09_valid_candidate(self):
        result=v.evaluate(self.r,self.a,self.b); self.assertEqual(result['network_count'],10); self.assertFalse(result['baseline_approved']); self.assertFalse(result['execution_authorized']); self.assertEqual(result['historical_config_hash_match'],'NOT_TESTED')
    def test_10_reordered_lists(self):
        self.b['ids'].reverse(); self.b['named'].reverse(); self.b['inspect'].reverse(); self.test_09_valid_candidate()
    def test_11_missing_protected(self): self.a['ids'].pop(0); self.reject('NETWORK_ID_SET_MISMATCH')
    def test_12_duplicate_id(self): self.a['ids'].append(self.a['ids'][0]); self.reject('DUPLICATE_ID')
    def test_13_old_bridge(self): self.a['ids'][-1]='a'*64; self.reject('NETWORK_ID_SET_MISMATCH')
    def test_14_unexpected_bridge(self): self.a['ids'][-1]='c'*64; self.reject('NETWORK_ID_SET_MISMATCH')
    def test_15_named_mismatch(self): self.a['named'][0]['name']='different'; self.reject('NETWORK_NAME_MISMATCH')
    def test_16_dual_list_mismatch(self): self.a['named'].pop(); self.reject('DUAL_LIST_MISMATCH')
    def test_17_inspect_mismatch(self): self.a['inspect'].pop(); self.reject('INSPECT_ID_SET_MISMATCH')
    def test_18_nonempty(self): self.a['inspect'][0]['Containers']={'test':{}}; self.reject('NONEMPTY_OR_UNKNOWN_MEMBERS')
    def test_19_null_members(self): self.a['inspect'][0]['Containers']=None; self.reject('NONEMPTY_OR_UNKNOWN_MEMBERS')
    def test_20_bridge_flag(self): self.a['inspect'][-1]['Options']={}; self.reject('DEFAULT_BRIDGE_FLAG')
    def test_21_bridge_scope(self): self.a['inspect'][-1]['Scope']='global'; self.reject('DEFAULT_BRIDGE_ATTRIBUTES')
    def test_22_bridge_internal(self): self.a['inspect'][-1]['Internal']=True; self.reject('DEFAULT_BRIDGE_ATTRIBUTES')
    def test_23_config_delta(self): self.b['inspect'][-1]['IPAM']['Config']=[{'Subnet':'192.0.2.0/24'}]; self.reject('SNAPSHOT_METADATA_CHANGED')
    def test_24_protected_delta(self): self.b['inspect'][0]['Labels']['change']='yes'; self.reject('SNAPSHOT_METADATA_CHANGED')
    def test_25_unapproved_status(self): self.r['records']['new']['status']='APPROVED'; self.reject('BAD_PIN')
    def test_26_bad_gate(self): self.r['network_baseline']['status']='APPROVED'; self.reject('WRONG_GATE')
    def test_27_bad_id(self): self.a['ids'][0]='short'; self.reject('BAD_ID_LIST')
    def test_28_missing_config(self): self.a['inspect'][0]['IPAM']=None; self.reject('MISSING_CONFIG')
    def test_29_duplicate_protected_pin(self): self.r['records']['protected-1']['value']='0'*64; self.reject('DUPLICATE_PROTECTED_PIN')
    def test_30_provenance_projection(self):
        obj=self.a['inspect'][-1]; a=v.digest({k:x for k,x in obj.items() if k not in ('Id','Created')}); obj['Created']='other'; obj['Id']='c'*64
        self.assertEqual(a,v.digest({k:x for k,x in obj.items() if k not in ('Id','Created')}))

if __name__=='__main__':
    # Explicit unique output directory; refuse overwrite. Runner never touches Docker.
    if len(sys.argv)!=2: raise SystemExit('Usage: offline_tests.py NEW_RUN_DIRECTORY')
    out=pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=False)
    sources={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [pathlib.Path(__file__),pathlib.Path(v.__file__)]}
    reg,before,after=fixture()
    (out/'SYNTHETIC_INPUT.json').write_text(json.dumps({'registry':reg,'before':before,'after':after},indent=2),encoding='utf-8')
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Tests)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    report={'stage':'CJ_NET_VALIDATOR_V1_OFFLINE','method':v.METHOD,'version':v.VERSION,'python':sys.version.split()[0], 'source_sha256':sources,'tests':result.testsRun,'passed':result.testsRun-len(result.failures)-len(result.errors)-len(result.skipped),'failures':len(result.failures),'errors':len(result.errors),'skipped':len(result.skipped),'docker_commands':False,'database_writes':False,'historical_config_hash_match':'NOT_TESTED','baseline_approved':False,'overall':'PASS_SCOPED_SYNTHETIC' if result.wasSuccessful() else 'FAIL'}
    p=out/'RESULTS.json'; p.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print('\n========== FINAL REPORT =========='); print(json.dumps(report,indent=2)); print('Report path:',p); print('Report SHA256:',hashlib.sha256(p.read_bytes()).hexdigest()); print('V1 release: NO_GO'); print('==================================')
    raise SystemExit(0 if result.wasSuccessful() else 1)
