"""R2B targeted binding/transport checks; reuse unaffected R2 offline evidence.
No live GitHub, Docker, WSL, MySQL, Windows or PowerShell calls in these tests.
"""
import ast, copy, base64, io, json, tempfile, unittest, zipfile
from pathlib import Path, PureWindowsPath
from unittest.mock import patch
from types import SimpleNamespace
from contextlib import redirect_stdout
import CJ_Persistent_MySQL_Create_R2B as m

class Checks:
    @staticmethod
    def sql(): return '\t'.join(['8.0.46',m.SCHEMA,'READ-COMMITTED','READ-COMMITTED','STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION','1','1','utf8mb4','utf8mb4_0900_bin','utf8mb4','utf8mb4_0900_bin','0','0'])

    @staticmethod
    def prior(): return {'status':'INVENTORY_COLLECTED_NOT_RUNTIME_ACCEPTANCE','expected_main':m.PRIOR_MAIN,'endpoint':m.ENDPOINT,'historical_missing':[],'new_container_ids':[],'containers':[{'id':str(i),'state':'exited','started_at':'date','restart_policy':'no','restart_count':'0'} for i in range(20)]}

    @staticmethod
    def path(): return PureWindowsPath(r'E:\Code\Unity Hub\Code\CoupleJudge\Backups\.env.test\root-password')

    def mount(self):
        return {'Name':'/'+m.DB,'Image':'pin','State':{'Status':'running'},'HostConfig':{'RestartPolicy':{'Name':'no'},'AutoRemove':False,'Privileged':False,'NetworkMode':m.NET,'SecurityOpt':['no-new-privileges'],'Memory':m.MEMORY,'NanoCpus':m.NANO_CPUS},'Config':{'Entrypoint':['/bin/bash'],'Cmd':['-c',m.ENTRYPOINT,'cj-entry',*m.MYSQL_ARGS],'Labels':{'com.couplejudge.epoch':m.EPOCH},'Env':['MYSQL_ROOT_PASSWORD_FILE='+m.SECRET_TARGET,'MYSQL_DATABASE='+m.SCHEMA,'MYSQL_ROOT_HOST=localhost']},'Mounts':[{'Destination':'/var/lib/mysql','Type':'volume','Name':m.VOL,'RW':True,'Driver':'local'},{'Destination':m.SECRET_TARGET,'Type':'bind','Source':'/run/desktop/mnt/host/e/Code/Unity Hub/Code/CoupleJudge/Backups/.env.test/root-password','RW':False}],'NetworkSettings':{'Networks':{m.NET:{'NetworkID':'net-id'}}}}

class BindingChecks(unittest.TestCase):
    def auth_fixture(self,same=True):
        r=m.REVIEW_FLOOR+1; g=r+1; issued='2026-12-15T20:05:01Z'; review_time='2026-12-15T20:05:00Z'
        now=m.timestamp(issued)+1; expires=int(now)+600
        fixed=m.pins('a'*40,'b'*64,'c'*64,'sha256:'+'d'*64)
        uid=m.OWNER_ID if same else 12345
        def row(i,t,uid,login,assoc,body):
            return dict(id=i,created_at=t,updated_at=t,issue_url=f'https://api.github.com/repos/{m.REPO}/issues/111',user=dict(id=uid,login=login),author_association=assoc,body=body)
        review=row(r,review_time,uid,'ccczzzh' if same else 'reviewer','OWNER' if same else 'COLLABORATOR','PASS_SCOPED CJ_PERSISTENT_MYSQL_R2B '+fixed+'\nScoped synthetic review.')
        ref=f"{r}:{uid}:{m.digest_bytes(review['body'].encode())}"
        attest='INDEPENDENT_SESSION_CONFIRMED'+(' SAME_ACCOUNT_REVIEW_NO_DEVELOPMENT_ATTESTED' if same else '')
        grant=row(g,issued,m.OWNER_ID,'ccczzzh','OWNER',f'AUTHORIZE_CJ_PERSISTENT_MYSQL_R2B {fixed} REVIEW={ref} {attest} OPERATOR={m.OWNER_ID} CREATE_NETWORK_VOLUME_CONTAINER_START_BOOTSTRAP_READONLY ONCE EXPIRES={expires}')
        rows={'issues/comments/'+str(r):review,'issues/comments/'+str(g):grant}
        return rows,r,g,fixed,now,expires,review,grant

    def test_authorize_positive(self):
        for same in (True,False):
            rows,r,g,fixed,now,expires,_,_=self.auth_fixture(same)
            self.assertEqual(m.authorize(rows.__getitem__,r,g,fixed,now)[0],expires)

    def test_authorize_rejects_forgery_and_drift(self):
        changes=[('review','body','HOLD'),('review','updated_at','edited'),('review','issue_url','other'),('review','id',1),('review','author_association','NONE'),('grant','body','any ordinary string'),('grant','author_association','COLLABORATOR'),('grant','user',{'id':1,'login':'other'}),('grant','created_at','2026-12-15T20:04:59Z')]
        for which,k,value in changes:
            rows,r,g,fixed,now,_,rv,gr=self.auth_fixture(); (rv if which=='review' else gr)[k]=value
            with self.subTest(which=which,k=k),self.assertRaises(m.Hold): m.authorize(rows.__getitem__,r,g,fixed,now)
        rows,r,g,fixed,now,_,rv,gr=self.auth_fixture()
        gr['body']=gr['body'].replace(' SAME_ACCOUNT_REVIEW_NO_DEVELOPMENT_ATTESTED','')
        with self.assertRaises(m.Hold): m.authorize(rows.__getitem__,r,g,fixed,now)
        rows,r,g,fixed,now,_,rv,gr=self.auth_fixture(); rv['body']+=' changed'
        with self.assertRaises(m.Hold): m.authorize(rows.__getitem__,r,g,fixed,now)
        rows,r,g,fixed,now,_,rv,gr=self.auth_fixture()
        with self.assertRaises(m.Hold): m.authorize(rows.__getitem__,r,g,fixed+' extra',now)

    def test_authorize_time_and_order(self):
        rows,r,g,fixed,now,expires,rv,gr=self.auth_fixture()
        for t in (now-2,expires,expires+1):
            with self.assertRaises(m.Hold): m.authorize(rows.__getitem__,r,g,fixed,t)
        with self.assertRaises(m.Hold): m.authorize(rows.__getitem__,g,r,fixed,now)
        gr['body']=gr['body'].rsplit('=',1)[0]+'='+str(int(now)+1900)
        with self.assertRaises(m.Hold): m.authorize(rows.__getitem__,r,g,fixed,now)

    def test_candidate_positive_and_negative(self):
        content=b'synthetic source'; buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w') as z: z.writestr(m.RUNNER_NAME,content)
        data=buf.getvalue(); commit='a'*40
        meta=dict(type='file',encoding='base64',size=len(data),content=base64.b64encode(data).decode())
        tree=dict(sha=commit,parents=[dict(sha=m.R2_COMMIT)])
        rows={'git/commits/'+commit:tree,'contents/'+m.ARCHIVE_PATH+'?ref='+commit:meta}
        a=m.digest_bytes(data); b=m.digest_bytes(content)
        m.verify_candidate(rows.__getitem__,commit,a,b)
        for bad_a,bad_b in [('0'*64,b),(a,'0'*64)]:
            with self.assertRaises(m.Hold): m.verify_candidate(rows.__getitem__,commit,bad_a,bad_b)
        tree['parents']=[dict(sha='0'*40)]
        with self.assertRaises(m.Hold): m.verify_candidate(rows.__getitem__,commit,a,b)

    @staticmethod
    def transition_rows():
        api={'pulls/121':{'number':121,'merged':True,'merge_commit_sha':m.MAIN,'head':{'sha':m.DOC_HEAD},'base':{'ref':'main'}},
             'git/commits/'+m.MAIN:{'sha':m.MAIN,'tree':{'sha':m.DOC_TREE},'parents':[{'sha':m.PRIOR_MAIN},{'sha':m.DOC_HEAD}]}}
        git={('rev-parse',m.MAIN+'^{tree}'):m.DOC_TREE,('show',m.MAIN+':docs/LESSONS_LEARNED.md'):'header\n**Version:** '+m.LESSONS_VERSION+'  \nother'}
        git.update({('rev-parse',m.MAIN+':'+k):v for k,v in m.DOC_BLOBS.items()})
        return api,git

    def test_transition_positive_and_negative(self):
        a,g=self.transition_rows(); m.verify_transition(a.__getitem__,lambda *x:g[x])
        for which in ('unmerged','merge','head','base','tree','parents','local_tree','registry','lessons','todo','version'):
            a,g=self.transition_rows(); p=a['pulls/121']; c=a['git/commits/'+m.MAIN]
            if which=='unmerged':p['merged']=False
            elif which=='merge':p['merge_commit_sha']='wrong'
            elif which=='head':p['head']['sha']='wrong'
            elif which=='base':p['base']['ref']='wrong'
            elif which=='tree':c['tree']['sha']='wrong'
            elif which=='parents':c['parents'].reverse()
            elif which=='local_tree':g[('rev-parse',m.MAIN+'^{tree}')]='wrong'
            elif which=='registry':g[('rev-parse',m.MAIN+':docs/BASELINE_REGISTRY.json')]='wrong'
            elif which=='lessons':g[('rev-parse',m.MAIN+':docs/LESSONS_LEARNED.md')]='wrong'
            elif which=='todo':g[('rev-parse',m.MAIN+':TODOLIST.md')]='wrong'
            else:g[('show',m.MAIN+':docs/LESSONS_LEARNED.md')]='**Version:** 4.31  '
            with self.subTest(which=which),self.assertRaises(m.Hold):m.verify_transition(a.__getitem__,lambda *x:g[x])

    def test_historical_preflight_pin_not_relabelled(self):
        raw=Checks.prior(); self.assertEqual(len(m.check_prior(raw)),20)
        raw['expected_main']=m.MAIN
        with self.assertRaises(m.Hold):m.check_prior(raw)

    def test_utf8_prompt_and_cp850_negative(self):
        rows,r,g,fixed,now,_,rv,gr=self.auth_fixture()
        rv['body']+='\n独立审核：已通过 — café'
        raw=json.dumps(rv,ensure_ascii=False).encode('utf-8')+b'\n'
        digest=m.digest_bytes(rv['body'].encode('utf-8'))
        wrong=m.digest_bytes(rv['body'].encode('utf-8').decode('cp850').encode('utf-8'))
        self.assertNotEqual(digest,wrong)
        report={'commands':[]}; runner=m.Runner(report)
        output=io.StringIO()
        # Real Runner.api/call/decode with synthetic raw UTF-8 subprocess bytes.
        with patch.object(m.shutil,'which',return_value='synthetic-gh.exe'),patch.object(m.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout=raw,stderr=b'')) as proc,patch.object(m.time,'time',return_value=now),patch('builtins.input',return_value=str(g)),redirect_stdout(output):
            self.assertEqual(m.prompt_grant(runner.api,r,fixed),g)
            self.assertNotIn('text',proc.call_args.kwargs);self.assertNotIn('encoding',proc.call_args.kwargs)
        grant=next(x for x in output.getvalue().splitlines() if x.startswith('AUTHORIZE_'))
        self.assertIn('REVIEW='+str(r)+':'+str(m.OWNER_ID)+':'+digest,grant)
        self.assertNotIn(wrong,grant); gr['body']=grant
        self.assertEqual(m.authorize(rows.__getitem__,r,g,fixed,now)[0],int(now)+1500)
        gr['body']=grant.replace(digest,wrong)
        with self.assertRaises(m.Hold):m.authorize(rows.__getitem__,r,g,fixed,now)
        with patch('builtins.input',return_value=''),redirect_stdout(io.StringIO()),self.assertRaises(m.Hold):m.prompt_grant(rows.__getitem__,r,fixed)
        with self.assertRaises(m.Hold):m.comment(rows.__getitem__,7749628134)

    def test_inert_run_flow(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        from contextlib import redirect_stdout
        # Only mocked Docker/gh/Git/WSL/ACL calls; temporary Linux fixture files.
        for mode in ('success','invalid_grant','cancel','wrong_transition'):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as t:
                root=Path(t); scripts=root/'Testing'/'Scripts'; scripts.mkdir(parents=True)
                runs=root/'Testing'/'Runs'; runs.mkdir(); (root/'AGENTS.md').touch()
                source=scripts/m.RUNNER_NAME; source.write_bytes(b'synthetic fixture runner bytes')
                prior_raw=Checks.prior(); prior_raw.update(volumes=['old-volume'],networks=['old-id|old-net'],images=['old-image'])
                prior=root/m.PRIOR; prior.parent.mkdir(parents=True); prior.write_text(json.dumps(prior_raw))
                pin='sha256:'+'d'*64; cid='a'*64; nid='b'*64
                commit='c'*40; buf=io.BytesIO()
                with zipfile.ZipFile(buf,'w') as z:z.writestr(m.RUNNER_NAME,source.read_bytes())
                raw=buf.getvalue(); zipsha=m.digest_bytes(raw); srcsha=m.sha(source)
                rows,rid,gid,_,now,expiry,review,grant=self.auth_fixture(); fixed=m.pins(commit,zipsha,srcsha,pin)
                review['body']='PASS_SCOPED CJ_PERSISTENT_MYSQL_R2B '+fixed+'\nFixture only.'
                ref=f"{rid}:{m.OWNER_ID}:{m.digest_bytes(review['body'].encode())}"
                grant['body']=f'AUTHORIZE_CJ_PERSISTENT_MYSQL_R2B {fixed} REVIEW={ref} INDEPENDENT_SESSION_CONFIRMED SAME_ACCOUNT_REVIEW_NO_DEVELOPMENT_ATTESTED OPERATOR={m.OWNER_ID} CREATE_NETWORK_VOLUME_CONTAINER_START_BOOTSTRAP_READONLY ONCE EXPIRES={expiry}'
                if mode=='invalid_grant':grant['body']='not a grant'
                rows.update({'git/ref/heads/main':{'object':{'sha':m.MAIN}},'git/commits/'+commit:{'sha':commit,'parents':[{'sha':m.R2_COMMIT}]},'contents/'+m.ARCHIVE_PATH+'?ref='+commit:{'type':'file','encoding':'base64','size':len(raw),'content':base64.b64encode(raw).decode()}})
                ta,tg=self.transition_rows();rows.update(ta)
                if mode=='wrong_transition':rows['pulls/121']['merged']=False
                actions=[]
                class Fake:
                    def __init__(self,report):self.report=report;self.net=False;self.vol=False;self.container=False;self.running=False
                    def api(self,path):return rows[path]
                    def git(self,*a):
                        v={('rev-parse','--show-toplevel'):str(root),('rev-parse','HEAD'):m.MAIN,('rev-parse','refs/remotes/origin/main'):m.MAIN,('branch','--show-current'):'main',('status','--porcelain=v1','--untracked-files=no'):'',('show',m.MAIN+':docs/BASELINE_REGISTRY.json'):json.dumps({'version':m.REGISTRY_VERSION,'records':{'MYSQL_IMAGE':{'value':pin,'type':'IMAGE_ID','status':'REFERENCE_CURRENT_RECHECK_REQUIRED'}}}),('remote','get-url','origin'):'https://github.com/ccczzzh/CoupleJudge.git'}
                        if a in tg:return tg[a]
                        if a[0]=='ls-files':return ''
                        if a[0]=='check-ignore':return a[-1]
                        return v[a]
                    def call(self,exe,*a,**kw):
                        if exe=='gh.exe':return 0,json.dumps({'id':m.OWNER_ID,'login':'ccczzzh'})
                        if exe=='docker.exe' and a[0]=='context':return 0,m.ENDPOINT
                        if exe=='wsl.exe':return (0,'docker-desktop') if a[0]=='--list' else (0,'Filesystem 1024-blocks Used Available Capacity Mounted on\n/dev/sde 99999999 1 99999998 1% /')
                        if exe=='docker.exe' and 'exec' in a:return 0,Checks.sql()
                        raise AssertionError('unexpected mocked call')
                    def historic(self,prior,expected_new=None):
                        assert (expected_new==cid)==self.container
                    def historic_config(self,prior):return 'drift' if mode=='historic_drift' and self.net else 'stable'
                    def lists(self):return ({'old-volume'}|({m.VOL} if self.vol else set()),{'old-id|old-net'}|({nid+'|'+m.NET} if self.net else set()),{'old-image'})
                    def acl(self,path,mode):actions.append('acl_'+mode)
                    def docker(self,*a,**kw):
                        if a[0]=='info':return m.ENGINE+'|linux|x86_64|/var/lib/docker'
                        if a[:2]==('image','inspect'):return json.dumps({'Id':pin,'Os':'linux','Architecture':'amd64','Config':{'Volumes':{'/var/lib/mysql':{}},'Entrypoint':['docker-entrypoint.sh']}})
                        if a[:2]==('network','create'):self.net=True;actions.append('network_create');return nid
                        if a[:2]==('network','inspect'):return json.dumps({'Id':nid,'Name':m.NET,'Driver':'bridge','Internal':True,'Containers':{cid:{}} if self.running else {},'Labels':{'com.couplejudge.epoch':m.EPOCH}})
                        if a[:2]==('volume','create'):
                            actions.append('volume_create')
                            if mode=='failure_after_network':raise m.Hold('synthetic volume failure')
                            self.vol=True;return m.VOL
                        if a[:2]==('volume','inspect'):return json.dumps({'Name':m.VOL,'Driver':'local','Options':None,'Labels':{'com.couplejudge.epoch':m.EPOCH}})
                        if a[0]=='create':self.container=True;actions.append('container_create');return cid
                        if a[0]=='inspect':
                            c=Checks().mount();c.update(Id=cid,Image=pin);c['State']['Status']='running' if self.running else 'created';c['NetworkSettings']['Networks'][m.NET]['NetworkID']=nid
                            c['Mounts'][1]['Source']=str(root/'Backups'/('.env.'+m.PREFIX)/'root-password');return json.dumps(c)
                        if a[0]=='start':self.running=True;actions.append('container_start');return cid
                        if a[0]=='exec':actions.append('credential_probe');return 'CREDENTIAL_ENV_KEYS_ABSENT'
                        raise AssertionError('unexpected mocked Docker command')
                args=SimpleNamespace(approved_sha256=srcsha,execute=True,review_id=rid,grant_id=None,prepare_grant=True,candidate=commit,archive_sha256=zipsha)
                with patch.multiple(m,ROOT=root,__file__=str(source),PRIOR_HASH=m.sha(prior),Runner=Fake),patch.object(m,'check_platform'),patch.object(m.shutil,'disk_usage',return_value=SimpleNamespace(free=20*1024**3)),patch.object(m.time,'time',return_value=now),patch('builtins.input',return_value='' if mode=='cancel' else str(gid)),redirect_stdout(io.StringIO()):
                    rc=m.run(args)
                report=json.loads(next(runs.glob('CJ_Persistent_MySQL_R2B_*/result.json')).read_text())
                marker=runs/('CJ_Persistent_MySQL_consumed_'+m.EPOCH)
                if mode=='success':
                    self.assertEqual(rc,0);self.assertEqual(report['status'],'BOOTSTRAP_PASS_SCOPED');self.assertTrue(marker.is_dir())
                    self.assertEqual(actions,['acl_set','acl_verify','network_create','volume_create','container_create','container_start','credential_probe'])
                else:
                    self.assertEqual(rc,1);self.assertEqual(actions,[]);self.assertFalse(marker.exists())

if __name__=='__main__': unittest.main(verbosity=2)
