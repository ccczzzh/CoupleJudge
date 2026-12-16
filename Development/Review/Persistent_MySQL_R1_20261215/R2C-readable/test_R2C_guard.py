"""R2C offline delta. Run from a Git repository containing the pinned PR123 head.
Reads pinned Git objects and the local validator. No launcher, service or database calls.
"""
import ast
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import Mock, patch
import zipfile

source=Path(__file__).with_name('CJ_Persistent_MySQL_Create_R2C.py')
spec=importlib.util.spec_from_file_location('r2c',source)
c=importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)

def git(*args):
    return subprocess.check_output(['git','--no-optional-locks',*args],timeout=30).decode('utf-8').strip()

def fake_inventory():
    return dict(volumes=['test-vol'],images=['sha256:'+str(n)*64 for n in range(5)],
                networks=[c.OLD_BRIDGE+'|bridge']+[f'{i:064x}|test-{i}' for i in range(11)])

class Guard(unittest.TestCase):
    def setUp(self):
        self.v=c.validator()
        self.raw=fake_inventory()
        self.want=c.expected_resources(self.raw)
        self.obj=dict(Id=c.BRIDGE,Name='bridge',Driver='bridge',Scope='local',Internal=False,
                      Containers={},Created='test-a',IPAM={'Config':[]},
                      Options={'com.docker.network.bridge.default_bridge':'true'})
        self.config=self.v['digest']({k:v for k,v in self.obj.items() if k not in ('Created','Id')})
        self.r=Mock(r={},lists=Mock(return_value=self.want),docker=Mock(return_value=json.dumps(self.obj)))

    def check(self,frozen=None):
        # The historical inspect JSON is unavailable. Pin the synthetic fixture only in this test.
        with patch.object(c,'BRIDGE_CONFIG',self.config):
            return c.guard(self.r,self.v,self.want,'fixture',frozen)

    def test_pinned_evidence_and_method(self):
        reg=json.loads(git('show',c.DOC_HEAD+':docs/BASELINE_REGISTRY.json'))
        self.assertEqual(reg['version'],c.REGISTRY_VERSION)
        for key,pin in [('REMOVED',c.OLD_BRIDGE),('OBSERVED',c.BRIDGE),('BRIDGE_CONFIG',c.BRIDGE_CONFIG),
                        ('HISTORIC_CONFIG',c.HISTORIC_CONFIG),('PRIOR',c.PRIOR_HASH)]:
            self.assertEqual(reg['records']['CJ_MYSQL_R2B_'+key]['value'],pin)
        self.assertEqual(reg['records']['CJ_NET_VALIDATOR_V1_CORE']['value'],c.VALIDATOR_SHA)
        self.assertEqual((self.v['VERSION'],self.v['METHOD']),('1.0','CJ-NET-CANON-1'))
        with patch.object(c,'VALIDATOR_SHA','0'*64),self.assertRaises(c.Hold):
            c.validator()
        with self.assertRaisesRegex(c.Hold,'configuration mismatch'):
            c.guard(self.r,self.v,self.want,'real digest refuses fixture')

    def test_only_one_pair_substituted_and_frozen(self):
        old=set(self.raw['networks'])
        self.assertEqual(old-self.want[1],{c.OLD_BRIDGE+'|bridge'})
        self.assertEqual(self.want[1]-old,{c.BRIDGE+'|bridge'})
        frozen=self.check()
        self.r.docker.assert_called_once_with('network','inspect',c.BRIDGE,'--format','{{json .}}')
        self.assertEqual(self.r.lists.call_count,2)
        self.assertEqual(frozen,self.v['digest'](self.obj))
        self.assertEqual(self.check(frozen),frozen)
        self.r.docker.return_value=json.dumps(dict(self.obj,Created='test-b'))
        with self.assertRaisesRegex(c.Hold,'changed during'):
            self.check(frozen)

    def test_prior_and_live_negative_cases(self):
        rows=self.raw['networks']
        for invalid in [rows[:-1],rows+[rows[0]],rows[1:]+[c.BRIDGE+'|bridge'],
                        rows[:-1]+['a'*64+'|bridge'],rows[:-1]+[c.BRIDGE+'|other']]:
            with self.assertRaises(c.Hold):
                c.expected_resources(dict(self.raw,networks=invalid))
        v,n,i=self.want
        for wrong in [set(rows),n|{rows[0]},n|{'d'*64+'|bridge'},n-{c.BRIDGE+'|bridge'},
                      n-{c.BRIDGE+'|bridge'}|{'e'*64+'|bridge'},n|{'d'*64+'|unknown'}]+[
                          n-{x}|{x+'-changed'} for x in rows[1:]]:
            self.r.lists.return_value=(v,wrong,i)
            with self.assertRaisesRegex(c.Hold,'networks'):
                self.check()
        self.r.docker.assert_not_called()

    def test_delta_redaction_and_second_read(self):
        v,n,i=self.want
        self.r.lists.side_effect=[self.want,(v|{'PRIVATE_FIXTURE'},n-{'0'*64+'|test-0'},i-{'sha256:'+'1'*64})]
        with self.assertRaisesRegex(c.Hold,'volumes,networks,images'):
            self.check()
        delta=self.r.r['resource_delta']
        self.assertEqual(delta['volumes']['added_sha256'],[hashlib.sha256(b'PRIVATE_FIXTURE').hexdigest()])
        self.assertEqual(delta['networks']['actual_count'],11)
        self.assertEqual(delta['images']['actual_count'],4)
        self.assertNotIn('PRIVATE_FIXTURE',json.dumps(self.r.r))
        self.assertNotIn('Options',json.dumps(self.r.r))

    def test_validator_rejects_attributes_projection_and_invalid_json(self):
        for change in [dict(Id=c.OLD_BRIDGE),dict(Name='other'),dict(Driver='host'),dict(Scope='global'),
                       dict(Internal=True),dict(Internal=0),dict(Containers={'x':{}}),dict(Containers=None),
                       dict(Options={}),dict(IPAM={'drift':1}),dict(Unexpected=True),dict(Created='')]:
            self.r.docker.return_value=json.dumps(dict(self.obj,**change))
            with self.assertRaises(c.Hold):
                self.check()
        for malformed in ['{"x":0,"x":1}','{"x":0.1}','null','{','{}']:
            self.r.docker.return_value=malformed
            with self.assertRaises(c.Hold):
                self.check()

    def test_rows_before_set_conversion(self):
        r=c.Runner({})
        row=c.BRIDGE+'|bridge'
        for volumes,rows in [('v\nv',row),('v',row+'\n'+row),('v',row+'\n'+c.BRIDGE+'|x')]:
            r.docker=Mock(side_effect=[volumes,rows])
            with self.assertRaises(c.Hold):
                r.lists()

    def test_actual_recheck_body_and_stage_order(self):
        # Exercise the nested guard alone. Never invoke run(), consume_once or Docker.
        tree=ast.parse(source.read_bytes())
        body=next(node for node in tree.body if getattr(node,'name','')=='run')
        check=next(node for node in ast.walk(body) if getattr(node,'name','')=='recheck' and isinstance(node,ast.FunctionDef))
        calls=sorted((x.lineno,x.args[0].value) for x in ast.walk(body)
                     if isinstance(x,ast.Call) and getattr(x.func,'id','')=='recheck')
        self.assertEqual([x[1] for x in calls],['before-consumption','before-create','after-network',
                                               'after-volume','before-start','final'])
        v,n,i=self.want
        network='f'*64
        new=n|{network+'|'+c.NET}
        self.r.historic_config.return_value=c.HISTORIC_CONFIG
        ns=dict(vars(c),r=self.r,val=self.v,prior={},old_config=c.HISTORIC_CONFIG,report=self.r.r,
                old_net=n,old_vol=v,old_img=i,frozen=self.check(),guard=c.guard)
        exec(compile(ast.Module(body=[check],type_ignores=[]),'<guard only>','exec'),ns)
        with patch.object(c,'BRIDGE_CONFIG',self.config):
            for args,seen in [((),self.want),((network,),(v,new,i)),
                              ((network,True),(v|{c.VOL},new,i)),((network,True,'cid'),(v|{c.VOL},new,i))]:
                self.r.lists.return_value=seen
                ns['recheck']('test',*args)
                self.r.lists.return_value=(seen[0],seen[1]|{'a'*64+'|extra'},i)
                with self.assertRaises(c.Hold):
                    ns['recheck']('test',*args)
            self.r.historic.assert_called_with({},'cid')
            self.r.historic_config.return_value='0'*64
            with self.assertRaisesRegex(c.Hold,'Historical configuration'):
                ns['recheck']('final',network,True,'cid')

class Binding(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Only merge metadata is synthetic. Use actual PR123 tree, blobs and LL text.
        cls.merge='a'*40
        cls.local={('rev-parse',cls.merge+'^{tree}'):git('rev-parse',c.DOC_HEAD+'^{tree}')}
        for path in c.DOC_BLOBS:
            cls.local['rev-parse',cls.merge+':'+path]=git('rev-parse',c.DOC_HEAD+':'+path)
        cls.lesson=('show',cls.merge+':docs/LESSONS_LEARNED.md')
        cls.local[cls.lesson]=git('show',c.DOC_HEAD+':docs/LESSONS_LEARNED.md')
        cls.pr=dict(number=123,merged=True,merge_commit_sha=cls.merge,head=dict(sha=c.DOC_HEAD),base=dict(ref='main'))
        cls.graph=dict(sha=cls.merge,tree=dict(sha=c.DOC_TREE),parents=[dict(sha=x) for x in (c.BASE_MAIN,c.DOC_HEAD)])

    def verify(self,p=None,g=None,local=None):
        api={'pulls/123':p or self.pr,'git/commits/'+self.merge:g or self.graph}
        c.verify_transition(api.__getitem__,lambda *args:(local or self.local)[args],self.merge)

    def test_real_document_candidate(self):
        self.assertEqual(git('show','-s','--format=%P',c.DOC_HEAD),c.BASE_MAIN)
        self.assertEqual(set(git('diff','--name-only',c.BASE_MAIN,c.DOC_HEAD).splitlines()),set(c.DOC_BLOBS))
        self.assertEqual(len(c.DOC_BLOBS),5)
        self.assertEqual(self.local[self.lesson].splitlines()[4],'**Version:** 4.33')
        self.assertNotEqual(c.PRIOR_MAIN,c.BASE_MAIN)
        self.verify()

    def test_header_and_every_local_pin(self):
        for key in self.local:
            if key!=self.lesson:
                with self.assertRaises(c.Hold):
                    self.verify(local={**self.local,key:'0'*40})
        for header in ['**Version:** 4.33  ','**Version:** 4.32','**Version:** 4.330',
                       '**Version:** 4.33\n**Version:** 4.33','']:
            with self.assertRaises(c.Hold):
                self.verify(local={**self.local,self.lesson:'title\n'+header+'\nend'})

    def test_graph_rejects_drift(self):
        for diff in [dict(number=121),dict(merged=False),dict(merge_commit_sha=c.BASE_MAIN),
                     dict(head={'sha':c.BASE_MAIN}),dict(base={'ref':'other'})]:
            with self.assertRaises(c.Hold):
                self.verify(p=dict(self.pr,**diff))
        parents=self.graph['parents']
        for diff in [dict(sha=c.DOC_HEAD),dict(tree={'sha':'0'*40}),dict(parents=parents[::-1]),
                     dict(parents=parents[:1]),dict(parents=parents+parents[:1]),
                     dict(parents=[{'sha':c.PRIOR_MAIN},parents[1]])]:
            with self.assertRaises(c.Hold):
                self.verify(g=dict(self.graph,**diff))

    def test_new_review_and_retired_grant(self):
        rid=c.REVIEW_FLOOR+1
        fixed=c.pins('b'*40,'c'*64,'d'*64,'image',self.merge)
        for pin in (self.merge,c.DOC_HEAD,c.BRIDGE,c.BRIDGE_CONFIG):
            self.assertIn(pin,fixed)
        row=dict(id=rid,created_at='2026-12-16T00:00:00Z',updated_at='2026-12-16T00:00:00Z',
                 user={'id':123},author_association='MEMBER',
                 issue_url='https://api.github.com/repos/ccczzzh/CoupleJudge/issues/111',
                 body='PASS_SCOPED CJ_PERSISTENT_MYSQL_R2C '+fixed)
        api=lambda path:row
        prefix=c.review_prefix(api,rid,fixed)[2]
        self.assertTrue(prefix.startswith('AUTHORIZE_CJ_PERSISTENT_MYSQL_R2C '+fixed))
        with self.assertRaises(c.Hold):
            c.review_prefix(api,rid,fixed.replace(self.merge,c.BASE_MAIN))
        row['body']=row['body'].replace('R2C','R2B')
        with self.assertRaises(c.Hold):
            c.review_prefix(api,rid,fixed)
        with self.assertRaises(c.Hold):
            c.authorize(api,7779797859,7780264485,fixed,0)

    def test_archive_parent_and_member(self):
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,'w') as z:
            z.writestr(c.RUNNER_NAME,source.read_bytes())
        data=stream.getvalue()
        candidate='f'*40
        graph=dict(sha=candidate,parents=[{'sha':c.CANDIDATE_PARENT}])
        api={'git/commits/'+candidate:graph,'contents/'+c.ARCHIVE_PATH+'?ref='+candidate:
             dict(type='file',encoding='base64',size=len(data),content=c.base64.b64encode(data).decode())}
        args=(api.__getitem__,candidate,c.digest_bytes(data),c.sha(source))
        c.verify_candidate(*args)
        with self.assertRaises(c.Hold):
            c.verify_candidate(*args[:-1],'0'*64)
        graph['parents']=[{'sha':c.DOC_HEAD}]
        with self.assertRaises(c.Hold):
            c.verify_candidate(*args)

    def test_preserved_r2b_code(self):
        prior=git('show',c.CANDIDATE_PARENT+':Development/Review/Persistent_MySQL_R1_20261215/R2B-readable/CJ_Persistent_MySQL_Create_R2B.py')+'\n'
        self.assertEqual(c.digest_bytes(prior.encode()),'a7dac8788b31755eedcc1ef73b1bea6ac7b72dbe3682949bc913b93243eceafa')
        current=source.read_text(encoding='utf-8')
        for start,end in [('SQL =','class Hold'),('def check_prior','def digest_bytes'),
                          ('def authorize','def verify_transition'),('def consume_once','    def lists'),
                          ('        secret_dir.parent.mkdir','        r.historic(prior); need(r.historic_config'),
                          ('        cid=r.docker',"        recheck('before-start"),
                          ("        report['phase']='START_NEW_CONTAINER'","        n=json.loads(r.docker('network','inspect',nid")]:
            if start.startswith('        cid='):
                self.assertIn(current[current.index(start):current.index(end)],prior)
            else:
                self.assertIn(prior[prior.index(start):prior.index(end,prior.index(start))],current)

if __name__=='__main__':
    unittest.main(verbosity=2)
