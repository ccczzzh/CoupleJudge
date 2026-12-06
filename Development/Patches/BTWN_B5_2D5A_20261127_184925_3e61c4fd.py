"""B5.2D5A: add exactly five private Serve mounts after explicit local approval.
Never enable Funnel, alter ACLs, replace containers, or access credentials.
"""
import copy, hashlib, http.client, json, os, re, shutil, ssl, subprocess, sys, threading, time
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4
D2='B5_2D2_20261127_173947_7f6493c9'; D3='B5_2D3_20261127_174353_6887baa4'; D4='B5_2D4_20261127_174650_a21ea649'; B4='B4_UNIFIED_U9B3B_R2_20261127_134741_f5595212'
MAN='8c0b8482ee670f745c0bda3000db3089c6429e61f6240170869f7716ec9b751b'; FP='bb1132b5da355b6ab029c62512c159345b43347f126fd091f33b5e052d088165'
MOUNTS=('/health','/api/v1/auth/wechat/login','/api/v1/auth/logout','/api/v1/couples','/api/v1/decisions')
POLICY={'cache-control':'private, no-store, max-age=0','pragma':'no-cache','expires':'0','surrogate-control':'no-store','x-accel-buffering':'no'}
APPROVAL='ENABLE B5 PRIVATE 8444'
def need(x,msg):
    if not x: raise RuntimeError(msg)
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def save(p,x):
    with p.open('x',encoding='utf-8') as f:json.dump(x,f,indent=2,sort_keys=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def fingerprint(m):return hashlib.sha256(json.dumps(m,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def safe_origin(v):
    u=urlsplit(v);need(u.scheme=='https' and u.hostname and re.fullmatch(r'[a-z0-9.-]+\.ts\.net',u.hostname) and u.netloc==u.hostname+':8444' and u.port==8444 and not u.path and not u.query and not u.fragment,'Invalid frozen B5 origin');return u.hostname

def routes(port,local,paths=MOUNTS):return {p:{'Proxy':f'http://127.0.0.1:{local}'+p} for p in paths}
def baseline_ok(o,host):
    return (o.get('TCP') or {}).get('8443')=={'HTTPS':True} and (o.get('Web') or {}).get(host+':8443',{}).get('Handlers')==routes(8443,7140) and not any(v for k,v in (o.get('AllowFunnel') or {}).items() if k.endswith(':8443')) and '8444' not in (o.get('TCP') or {}) and not any(k.endswith(':8444') for section in ('Web','AllowFunnel') for k in (o.get(section) or {}))
def expected_after(before,host,paths):
    o=copy.deepcopy(before);o.setdefault('TCP',{})['8444']={'HTTPS':True};o.setdefault('Web',{})[host+':8444']={'Handlers':routes(8444,7141,paths)};return o

def normalize(o):
    # Empty omitted maps are equivalent; false Funnel entries have no enabled access.
    o=copy.deepcopy(o)
    for k in ('TCP','Web','AllowFunnel'):
        if k=='AllowFunnel':o[k]={a:b for a,b in (o.get(k) or {}).items() if b is not False}
        if not o.get(k):o.pop(k,None)
    return o

def matches(before,after,host,paths):return normalize(after)==normalize(expected_after(before,host,paths))
def cached(headers):return all([v for k,v in headers if k.lower()==name]==[val] for name,val in POLICY.items())
def check_health(s,b,h):
    if s!=200 or not cached(h):return False
    try:v=json.loads(b);return v.get('status')=='ok' and v.get('phase')=='B4.8B-supervised' and v.get('release_ready') is False
    except (ValueError,AttributeError):return False

def selftest():
    host='test.example.ts.net';o={'TCP':{'8443':{'HTTPS':True}},'Web':{host+':8443':{'Handlers':routes(8443,7140)}},'AllowFunnel':{}}
    a=expected_after(o,host,MOUNTS);b=copy.deepcopy(a);b['AllowFunnel'][host+':8444']=True;c=copy.deepcopy(a);c['Web'][host+':8443']['Handlers'].pop('/health');d=copy.deepcopy(a);d['Web'][host+':8444']['Handlers']['/health']={'Proxy':'http://127.0.0.1:7140/health'};e=copy.deepcopy(a);e['Web'][host+':8444']['Handlers']['/']={'Proxy':'http://127.0.0.1:7141'}
    h=list(POLICY.items());body=b'{"status":"ok","phase":"B4.8B-supervised","release_ready":false}'
    checks={'BASELINE':baseline_ok(o,host),'EXISTING_PORT_REJECTED':not baseline_ok(a,host),'FIVE_ROUTES':matches(o,a,host,MOUNTS),'FUNNEL_REJECTED':not matches(o,b,host,MOUNTS),'B4_MUTATION_REJECTED':not matches(o,c,host,MOUNTS),'WRONG_PROXY_REJECTED':not matches(o,d,host,MOUNTS),'ROOT_MOUNT_REJECTED':not matches(o,e,host,MOUNTS),'HEALTH':check_health(200,body,h),'CACHE_REJECTED':not check_health(200,body,[]),'ORIGIN':safe_origin('https://'+host+':8444')==host}
    for k,v in [('PUBLIC_ORIGIN','https://example.com:8444'),('WRONG_PORT','https://'+host+':8443'),('USERINFO','https://user@'+host+':8444')]:
        try:safe_origin(v);checks[k]=False
        except (RuntimeError,ValueError):checks[k]=True
    need(all(checks.values()),'Self-test failed');return checks

def main():
    root=Path.cwd().resolve();runs=root/'Testing/Runs';run=runs/('B5_2D5A_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8]);run.mkdir(parents=True,exist_ok=False)
    r={'STATUS':'FAIL','B5_2D5A_GATE':'FAIL','USER_APPROVAL':'NOT_GIVEN','ROUTE_COMMANDS_ATTEMPTED':0,'ROUTES_VERIFIED':0};state=[0,'Starting'];stop=threading.Event();lock=threading.Lock();start=time.monotonic();before=None;oldstate=None;host=None
    def progress(p,s):
        with lock:
            state[:]=[p,s];n=p*30//100;print(f"[{'#'*n}{'-'*(30-n)}] {p}% | {s} | {time.monotonic()-start:.1f}s",flush=True)
    def pulse():
        while not stop.wait(5):progress(*state)
    threading.Thread(target=pulse,daemon=True).start()
    def cmd(*args,timeout=30):
        p=subprocess.run(list(map(str,args)),capture_output=True,encoding='utf-8',errors='replace',timeout=timeout);need(p.returncode==0,'Command failed: '+Path(str(args[0])).name+' '+str(args[1])+' exit='+str(p.returncode));return p.stdout.strip()
    def serve():return json.loads(cmd(ts,'serve','status','--json'))
    def container_state():
        result={}
        for key,folder,port,label in [('B4',B4,7140,'btwn.u9.nonce'),('B5',D2,7141,'btwn.b5.nonce')]:
            o=load(runs/folder/'OWNERSHIP.json');need(o['label']==label,'Wrong ownership label')
            for role in ('db','api','proxy'):
                item=o['containers'][role];need(re.fullmatch('[0-9a-f]{64}',item['id']) is not None,'Bad container ID');d=json.loads(cmd('docker','inspect',item['id']))[0];need(d['Id']==item['id'] and d['Image']==item['image'] and d['Name']=='/'+item['name'] and d['Config']['Labels'].get(label)==o['nonce'] and d['State']['Running'],'Container identity mismatch '+key+'/'+role)
                want={'8080/tcp':[{'HostIp':'127.0.0.1','HostPort':str(port)}]} if role=='proxy' else {};need((d['HostConfig'].get('PortBindings') or {})==want,'Port binding mismatch '+key+'/'+role)
                if role=='proxy':need(d['NetworkSettings']['Ports'].get('8080/tcp')==want['8080/tcp'],'Actual proxy binding mismatch')
                else:need(not any((d['NetworkSettings'].get('Ports') or {}).values()),'Unexpected published port')
                result[key+'/'+role]={'id':d['Id'],'start':d['State']['StartedAt'],'restart':d['RestartCount'],'networks':sorted(d['NetworkSettings']['Networks']),'ports':want}
        return result
    def request(remote,port,path,method='GET',body=None):
        if remote:
            ctx=ssl.create_default_context();ctx.minimum_version=ssl.TLSVersion.TLSv1_2;c=http.client.HTTPSConnection(host,port,timeout=12,context=ctx)
        else:c=http.client.HTTPConnection('127.0.0.1',port,timeout=8)
        try:
            c.request(method,path,body=body,headers={'Content-Type':'application/json'} if body is not None else {});a=c.getresponse();b=a.read(65537);need(len(b)<=65536,'Unexpected response size');return a.status,b,a.getheaders()
        finally:c.close()
    try:
        progress(5,'Checking private route predicates');r['SELF_TEST']=selftest()
        progress(15,'Checking D3/D4 evidence and frozen payload');g=load(runs/D4/'B5_BUILD_GATE.json');p=load(runs/D3/'B5_2D3_GATE.json');q=load(runs/D3/'RESULTS.json');need(g.get('status')=='PASS' and g.get('fingerprint')==FP and g.get('source_manifest_sha256')==MAN and g.get('stack_run')==D2 and g.get('protocol_run')==D3 and g.get('planned_https_port')==8444 and g.get('release_gate')=='V1_NO_GO','D4 gate mismatch');need(p.get('status')=='PASS' and p.get('stack_run')==D2 and q.get('CHECKS_PASSED')==q.get('CHECKS_EXECUTED')==105,'D3 gate mismatch');host=safe_origin(g['planned_https_origin']);frozen=runs/D4/'frozen_weapp';need(Path(g['frozen_path']).resolve()==frozen.resolve(),'Frozen path mismatch');m=load(runs/D4/'DIST_SHA256.json');need(len(m)==56 and fingerprint(m)==FP,'Frozen manifest mismatch');actual={}
        for f in frozen.rglob('*'):
            need(not f.is_symlink() and not (getattr(f.lstat(),'st_file_attributes',0)&0x400),'Unexpected reparse point')
            if f.is_file():actual[f.relative_to(frozen).as_posix()]=sha(f)
        need(actual==m,'Frozen payload differs');r['FROZEN_PAYLOAD']='56/56 PASS'
        progress(25,'Checking local Docker ownership and B4/B5 health');need(not any(os.getenv(k) for k in ('DOCKER_HOST','DOCKER_CONTEXT')),'Ambient Docker override');ctx=cmd('docker','context','show');need(cmd('docker','context','inspect',ctx,'--format','{{.Endpoints.docker.Host}}').lower().startswith('npipe:'),'Not local Windows Docker');oldstate=container_state();r['CONTAINER_OWNERSHIP']='PASS';need(check_health(*request(False,7140,'/health')) and check_health(*request(False,7141,'/health')),'Local health mismatch')
        progress(35,'Checking current Serve configuration and free B5 listener');ts=shutil.which('tailscale') or str(Path(os.environ.get('ProgramFiles',r'C:\Program Files'))/'Tailscale/tailscale.exe');st=json.loads(cmd(ts,'status','--json'));need(st.get('BackendState')=='Running' and st.get('Self',{}).get('DNSName','').rstrip('.').lower()==host,'Tailscale node differs from frozen origin');before=serve();need(baseline_ok(before,host),'B4 Serve mismatch or 8444 already configured; no automatic replacement');r['B4_ROUTE_BASELINE']='PASS';r['B5_8444_FREE']='PASS';save(run/'SERVE_BEFORE.json',before)
        progress(40,'Awaiting explicit private-port approval');print('Confirm Tailnet Machines, Users and Access Controls permit ONLY intended testers to this node TCP 8444. Do not enable Funnel. Type exactly: '+APPROVAL,flush=True)
        if input().strip()!=APPROVAL:
            r['STATUS']='NOT_APPROVED';raise RuntimeError('No route change authorized')
        r['USER_APPROVAL']='PRIVATE_8444_USER_CONFIRMED';need(serve()==before,'Serve changed during review');need(container_state()==oldstate,'Containers changed during review')
        for i,path in enumerate(MOUNTS,1):
            progress(40+i*7,f'Adding approved private mounts {i}/5');r['ROUTE_COMMANDS_ATTEMPTED']+=1;cmd(ts,'serve','--bg','--https=8444','--set-path',path,'http://127.0.0.1:7141'+path,timeout=40);current=serve();need(matches(before,current,host,MOUNTS[:i]),'Unexpected Serve configuration; preserve evidence and stop');r['ROUTES_VERIFIED']=i;save(run/f'SERVE_AFTER_{i}.json',current)
        progress(80,'Verifying TLS and local-versus-HTTPS response contracts');checks={}
        cases=[('HEALTH','GET','/health',None,200),('ME','GET','/api/v1/couples/me',None,401),('DECISIONS','GET','/api/v1/decisions',None,401),('PENDING','GET','/api/v1/couples/unlink/requests/pending',None,401),('LOGOUT','POST','/api/v1/auth/logout',None,401),('LOGIN_INVALID','POST','/api/v1/auth/wechat/login',b'{}',422)]
        for name,method,path,body,status in cases:
            a=request(False,7141,path,method,body);b=request(True,8444,path,method,body);checks[name]={'local':a[0],'https':b[0],'body_equal':a[1]==b[1],'cache':cached(a[2]) and cached(b[2])};need(a[0]==b[0]==status and a[1]==b[1] and checks[name]['cache'],'TLS contract mismatch '+name)
        r['HTTP_CHECKS']=checks;closed={p:request(True,8444,p)[0] for p in ('/','/docs','/openapi.json','/api/v1/unknown')};r['UNOPENED_ROUTES']=closed;need(all(v==404 for v in closed.values()),'Unexpected route exposed');need(check_health(*request(True,8443,'/health')),'B4 HTTPS health changed');r['TLS_VALIDATION']='PASS';r['PUBLIC_FUNNEL_8444']=False
        progress(95,'Checking exact route and container preservation');need(matches(before,serve(),host,MOUNTS),'Serve changed after testing');need(container_state()==oldstate,'Container state changed');r['B4_ROUTE_UNCHANGED']='PASS';r['B4_B5_CONTAINERS_UNCHANGED']='PASS';save(run/'B5_PRIVATE_HTTPS_GATE.json',{'status':'PASS','fingerprint':FP,'stack_run':D2,'port':8444,'mounts':list(MOUNTS),'public_funnel':False,'access_policy':'USER_CONFIRMED_NOT_INDEPENDENTLY_AUDITED','wechat_credentials_injected':False,'release_gate':'V1_NO_GO'});r.update(STATUS='PASS',B5_2D5A_GATE='PASS')
    except Exception as e:
        r.update(FAILED_STAGE=state[1],ERROR_TYPE=type(e).__name__,ERROR=str(e) if isinstance(e,RuntimeError) else 'Local command, TLS or file exception; inspect scoped evidence')
    finally:
        if before is not None:
            try:
                current=serve();save(run/'SERVE_FINAL.json',current);r['FINAL_8444_MOUNT_COUNT']=len((current.get('Web') or {}).get(host+':8444',{}).get('Handlers',{}));r['FINAL_8444_FUNNEL']=any(bool(v) for k,v in (current.get('AllowFunnel') or {}).items() if k.endswith(':8444'));r['FINAL_B4_ROUTE_MATCH']=(current.get('Web') or {}).get(host+':8443')==(before.get('Web') or {}).get(host+':8443') and (current.get('TCP') or {}).get('8443')==(before.get('TCP') or {}).get('8443') and not any(bool(v) for k,v in (current.get('AllowFunnel') or {}).items() if k.endswith(':8443'))
            except Exception:r['FINAL_SERVE_STATUS']='UNVERIFIED'
        stop.set();r.update(WECHAT_CREDENTIALS_INJECTED='NO',REAL_WECHAT_LOGIN='NO',DATABASE_DIRECT_ACCESS='NO',BUSINESS_WRITES='NO',CONTAINER_CHANGES_BY_SCRIPT='NO',ACL_CHANGES_BY_SCRIPT='NO',GIT_STAGE_COMMIT_PUSH='NO',RECOVERY='PRESERVE_EVIDENCE; DO_NOT_RERUN_OR_RESET_SERVE_BLINDLY',RELEASE_GATE='V1_NO_GO',ELAPSED_SECONDS=round(time.monotonic()-start,2),EVIDENCE_PATH=str(run),EXIT_CODE=0 if r['STATUS']=='PASS' else 1);save(run/'RESULTS.json',r);report='===== B5.2D5A FINAL REPORT =====\n'+'\n'.join(k+': '+json.dumps(v,ensure_ascii=True) for k,v in r.items())+'\n===== END FINAL REPORT =====';(run/'FINAL_REPORT.txt').write_text(report,encoding='utf-8');progress(100,'Private HTTPS stage finished');print(report,flush=True)
    return r['EXIT_CODE']
if __name__=='__main__':
    if '--self-test' in sys.argv: print(json.dumps(selftest(),indent=2))
    else: raise SystemExit(main())
