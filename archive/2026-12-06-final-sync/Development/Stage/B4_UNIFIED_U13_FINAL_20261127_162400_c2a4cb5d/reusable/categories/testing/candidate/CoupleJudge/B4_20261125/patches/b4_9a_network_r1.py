"""B4.9A real loopback TCP boundary diagnostic; no source changes or release authorization."""
import base64, hashlib, json, os, sys, shutil, subprocess, traceback, importlib.util
from pathlib import Path
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4
from concurrent.futures import ThreadPoolExecutor

def need(ok,msg):
    if not ok: raise RuntimeError('STOP: '+msg)
def say(s): print(s,flush=True)
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def manifest(p): return {f.relative_to(p).as_posix():digest(f) for f in p.rglob('*') if f.is_file()}
def load(p):
    spec=importlib.util.spec_from_file_location('cj_'+p.stem,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def free_port():
    import socket
    with socket.socket() as s:
        s.bind(('127.0.0.1',0));return s.getsockname()[1]


def start_server(b,run,site,vendor,name,url=None):
    port=free_port();log=run/(name+'.log')
    env=dict(os.environ);env.pop('COUPLEJUDGE_DATABASE_URL',None)
    if url:env['COUPLEJUDGE_DATABASE_URL']=url
    code='import sys;sys.path[:0]='+repr([str(b),str(site),str(vendor)])+';from app.supervised_entry import main;raise SystemExit(main())'
    with log.open('wb') as f:
        proc=subprocess.Popen([sys.executable,'-I','-B','-u','-c',code,'--candidate-loopback','--port',str(port)],cwd=run,env=env,stdout=f,stderr=subprocess.STDOUT)
    return proc,port,log


def ready(proc,port,log):
    import time,re,httpx
    deadline=time.monotonic()+25
    while time.monotonic()<deadline and proc.poll() is None:
        try:
            r=httpx.get(f'http://127.0.0.1:{port}/health',timeout=.5,trust_env=False)
            match=re.search(r'^SUPERVISED_WORKER_PID: (\d+)$',log.read_text(errors='replace'),re.M)
            if r.status_code==200 and r.json().get('phase')=='B4.8B-supervised' and match:return int(match.group(1))
        except (httpx.HTTPError,ValueError):pass
        time.sleep(.1)
    raise RuntimeError('STOP: supervised health not ready; inspect '+log.name)


def stop_parent(proc):
    if proc.poll() is None:proc.kill()
    proc.wait(timeout=10)


def death_check(pid):
    # Obtain the process handle before killing the parent; no PID-reuse ambiguity on Windows.
    if os.name=='nt':
        import ctypes
        from ctypes import wintypes
        k=ctypes.WinDLL('kernel32',use_last_error=True)
        k.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD];k.OpenProcess.restype=wintypes.HANDLE
        k.WaitForSingleObject.argtypes=[wintypes.HANDLE,wintypes.DWORD];k.WaitForSingleObject.restype=wintypes.DWORD
        k.CloseHandle.argtypes=[wintypes.HANDLE];k.CloseHandle.restype=wintypes.BOOL
        h=k.OpenProcess(0x00100000,False,pid);need(bool(h),'cannot open owned worker handle')
        def wait():
            try:return k.WaitForSingleObject(h,10000)==0
            finally:k.CloseHandle(h)
        return wait
    import time
    path=Path('/proc')/str(pid)/'stat'
    need(path.is_file(),'owned worker missing before parent stop')
    def wait():
        end=time.monotonic()+10
        while time.monotonic()<end:
            try:
                if path.read_text().rsplit(')',1)[1].split()[0]=='Z':return True
            except FileNotFoundError:return True
            time.sleep(.1)
        return False
    return wait



def read_to_eof(sock, limit=1024*1024):
    data=bytearray()
    while True:
        chunk=sock.recv(8192)
        if not chunk:return bytes(data)
        data.extend(chunk)
        need(len(data)<=limit,'synthetic response exceeds limit')


def parse_response(raw):
    head,sep,body=raw.partition(b'\r\n\r\n')
    need(bool(sep),'malformed HTTP response')
    lines=head.split(b'\r\n');status=int(lines[0].split()[1])
    headers={k.strip().lower():v.strip() for k,v in (line.split(b':',1) for line in lines[1:])}
    need(b'transfer-encoding' not in headers,'unexpected transfer encoding')
    need(int(headers.get(b'content-length',b'-1'))==len(body),'incomplete HTTP body')
    return status,headers,json.loads(body)


def buffered_delivery(port, request, before_release, validate):
    """Real local TCP upstream/downstream with one deliberately buffering hop.
    Never use against anything other than the owned test server. No payload log.
    """
    import socket, threading, select, time
    need(request.endswith(b'\r\n\r\n') and b'Connection: close\r\n' in request,'test requires close-delimited request')
    held=threading.Event();release=threading.Event();state={}
    with socket.socket() as listener:
        listener.bind(('127.0.0.1',0));listener.listen(1);listener.settimeout(15)
        downstream_port=listener.getsockname()[1]
        def relay():
            with listener.accept()[0] as down:
                down.settimeout(15);header=bytearray()
                while not header.endswith(b'\r\n\r\n'):
                    chunk=down.recv(4096);need(bool(chunk),'client disconnected');header.extend(chunk)
                    need(len(header)<=16384,'request too large')
                need(bytes(header)==request,'unexpected request')
                with socket.create_connection(('127.0.0.1',port),timeout=10) as up:
                    up.sendall(header);raw=read_to_eof(up)
                state['status'],state['headers'],state['body']=parse_response(raw)
                state['upstream_complete']=time.monotonic();held.set()
                need(release.wait(30),'relay release not received')
                state['relay_send']=time.monotonic();down.sendall(raw)
        with ThreadPoolExecutor(max_workers=1) as executor:
            future=executor.submit(relay)
            try:
                with socket.create_connection(('127.0.0.1',downstream_port),timeout=10) as client:
                    client.sendall(request)
                    need(held.wait(15),'relay did not receive complete upstream response')
                    validate(state['status'],state['headers'],state['body'])
                    need(not select.select([client],[],[],0)[0],'client received data before gate')
                    before_release()
                    state['after_action']=time.monotonic()
                    need(not select.select([client],[],[],0)[0],'client received bytes before relay release')
                    release.set();received=read_to_eof(client);state['client_complete']=time.monotonic()
                    status,headers,body=parse_response(received);validate(status,headers,body)
                    need(body==state['body'],'relayed body changed')
                    need(state['upstream_complete']<=state['after_action']<=state['relay_send']<=state['client_complete'],'event order')
                future.result(timeout=15)
            finally:release.set()
    return {k:state[k] for k in ('upstream_complete','after_action','relay_send','client_complete')}


def local_relay_selftest():
    from http.server import BaseHTTPRequestHandler,HTTPServer
    import threading
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            body=b'{"synthetic":true}'
            self.send_response(200);self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
        def log_message(self,*a):pass
    with HTTPServer(('127.0.0.1',0),Handler) as server:
        server.timeout=15
        t=threading.Thread(target=server.handle_request,daemon=True);t.start()
        def validate(status,headers,body):need(status==200 and body=={'synthetic':True},'relay selftest body')
        buffered_delivery(server.server_port,b'GET / HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n',lambda:None,validate)
        t.join(15);need(not t.is_alive(),'local relay server remains')
    say('PASS: LOCAL_TCP_BUFFER_RELAY_SELFTEST')


def mysql_network(engine,b,migrate,run,site,vendor):
    import httpx,time
    from sqlalchemy.orm import sessionmaker
    from app.models import User,AuthSession
    from app.services.couple_linking import create_couple_invite,accept_couple_invite
    from app.services.g01_mysql_f02_stage_v1 import mysql_f02_single_user_scope,mysql_f02_accept_scope
    from app.services.g01_mysql_unlink_scope_stage_v1 import mysql_unlink_write_scope
    from app.services.couple_unlink import safety_exit
    need(engine.url.host=='127.0.0.1' and engine.url.database=='btwn_b4_synthetic','not owned test DB')
    migrate(engine,b)
    factory=sessionmaker(bind=engine,autoflush=False,expire_on_commit=False)
    uid=lambda i:UUID(int=i)
    token=uuid4().hex+uuid4().hex[:11];now=datetime.now(timezone.utc).replace(tzinfo=None)
    with factory.begin() as db:
        for i in (1,2):db.add(User(user_id=uid(i),user_name='synthetic',wechat_openid='b49-'+str(i),role='user',is_couple_linked=False,long_distance=False))
        db.flush();db.add(AuthSession(user_id=uid(1),token_hash=hashlib.sha256(token.encode()).hexdigest(),created_at=now,expires_at=now+timedelta(hours=1)))
    with factory() as db:
        with mysql_f02_single_user_scope(db,uid(1),'create'):code=create_couple_invite(db,inviter_user_id=uid(1),ttl_minutes=30)
    with factory() as db:
        with mysql_f02_accept_scope(db,uid(1),uid(2)):cid=accept_couple_invite(db,code=code,acceptor_user_id=uid(2)).couple_id
    proc,port,log=start_server(b,run,site,vendor,'mysql_network',engine.url.render_as_string(hide_password=False))
    check=None
    try:
        pid=ready(proc,port,log);check=death_check(pid)
        path='/api/v1/couples/me';headers={'Authorization':'Bearer '+token}
        url=f'http://127.0.0.1:{port}'
        def fresh():
            with httpx.Client(base_url=url,trust_env=False,timeout=12) as c:return c.get(path,headers=headers)
        first=fresh();need(first.status_code==200 and first.json().get('couple_id')==str(cid),'private TCP response')
        need(first.headers.get('Cache-Control')=='no-store','no-store missing')
        say('PASS: MYSQL_REAL_TCP_PRIVATE_GET_BEFORE_UNLINK')
        commit={}
        def unlink_then_fresh():
            with factory() as db:
                with mysql_unlink_write_scope(db,uid(2)):
                    result=safety_exit(db,actor=uid(2),idempotency_key=uuid4().hex,confirm=True);need(result.status=='unlinked','unlink result')
            commit['observed_after_commit']=time.monotonic()
            r=fresh();need(r.status_code==404 and str(cid) not in r.text,'fresh post-unlink response leaked')
            say('PASS: MYSQL_FRESH_TCP_POST_UNLINK_404_WHILE_RELAY_HELD')
        def validate(status,headers,body):
            need(status==200 and headers.get(b'cache-control')==b'no-store' and body.get('couple_id')==str(cid),'expected authorized pre-unlink response')
        request=(f'GET {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nAuthorization: Bearer {token}\r\nConnection: close\r\n\r\n').encode('ascii')
        times=buffered_delivery(port,request,unlink_then_fresh,validate)
        need(times['upstream_complete']<=commit['observed_after_commit']<=times['relay_send'],'commit ordering')
        evidence={**times,**commit,'fresh_request_post_unlink_denied':True,'pre_unlink_response_delivered_after_unlink':True,'strict_client_receipt_cutoff_verified':False,'proxy_model':'controlled localhost TCP buffering relay, not production proxy','release_status':'V1_NO_GO'}
        (run/'network_boundary.json').write_text(json.dumps(evidence,indent=2))
        say('OBSERVED: PRE_UNLINK_BUFFERED_TCP_RESPONSE_DELIVERED_AFTER_UNLINK')
        say('LIMITATION: STRICT_CLIENT_RECEIPT_CUTOFF_NOT_VERIFIED')
    finally:
        stop_parent(proc)
        if check is not None:need(check(),'owned worker did not exit')

def main():
    root,site,vendor=[Path(x).resolve(strict=True) for x in sys.argv[1:4]]
    need(not any(os.getenv(k) for k in ('DATABASE_URL','COUPLEJUDGE_DATABASE_URL','SQLALCHEMY_DATABASE_URL','COUPLEJUDGE_MIGRATION_SQLITE_PATH','CJ_B4_CLI_URL','CJ_B4_CLI_RUN','CJ_B4_CLI_NONCE')),'ambient database configuration')
    source=root/'Development/Stage/B4_4B1_WRITE_R1_20261125_214448_9e73ab2a'
    prior=root/'Testing/Runs/B4_4B1_WRITE_R1_20261125_214448_9e73ab2a'
    gate=json.loads((prior/'b4_4b1_result.json').read_text());need(all(gate.get(k) is True for k in ('sqlite_write_passed','mysql_write_passed','source_unchanged','candidate_unchanged','container_removed')) and gate.get('production_migration_applied') is False,'previous write gate')
    prevfile=prior/'b4_4b1_write_r1.py';need(digest(prevfile)=='30d75fc9a9c99cf4793ad7ae2300de559a8dd6b3e1765d37a1828d56a6a26564','previous write runner hash');priorpatch=load(prevfile)
    cli=root/'Development/Stage/B4_3C2B_CLI_R1_20261125_213717_bb32f156'
    r2=root/'Development/Stage/B4_3B2_MYSQL_R2_20261125_212034_29f10f01'
    prev=root/'Testing/Runs/B4_4A_F02_R1_20261125_214059_ea106452'
    evidence=json.loads((prev/'b4_4a_result.json').read_text(encoding='utf-8-sig'));need(all(evidence.get(k) is True for k in ('sqlite_f02_passed','mysql_f02_passed','container_removed','source_unchanged','candidate_unchanged')) and evidence.get('production_migration_applied') is False,'prior F02 gate')
    f02file=prev/'b4_4a_f02_r1.py';need(digest(f02file)=='dc941bf8b9b620706c4c1f90a4c61e88334163d6bb6f65a862242bbf850c68a6','F02 runner hash');f02=load(f02file)
    for name,h in f02.OWNER_HASHES.items():need(digest(r2/name)==h,'R2 component mismatch: '+name)
    baseline={**json.loads((r2/'baseline.json').read_text()),**json.loads((r2/'changes.json').read_text())}
    need(len(baseline)==62 and manifest(r2/'backend')==baseline,'R2 baseline mismatch')
    original_cli=manifest(cli/'backend');need(original_cli==json.loads((cli/'cli_manifest.json').read_text()),'CLI manifest mismatch');need(all(original_cli.get(k)==v for k,v in baseline.items()),'CLI baseline mismatch')
    for k,v in f02.EXTRA_HASHES.items():need(original_cli.get(k)==v,'CLI addition mismatch: '+k)
    need(set(original_cli)==set(baseline)|set(f02.EXTRA_HASHES)|set(f02.CONFIG_HASHES),'unexpected CLI files')
    def blob(data):return hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()
    for k,v in f02.CONFIG_HASHES.items():
        data=(cli/'backend'/k).read_bytes();need(blob(data)==v or blob(data.replace(b'\r\n',b'\n'))==v,'CLI config mismatch: '+k)
    expected={**original_cli,**{k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in f02.PATCH.items()}}
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in priorpatch.PATCH.items()})
    last=root/'Development/Stage/B4_4B2A_HTTP_R1_20261125_214711_ddafd2b4'
    evidence=root/'Testing/Runs/B4_4B2A_HTTP_R1_20261125_214711_ddafd2b4'
    gate=json.loads((evidence/'b4_4b2a_result.json').read_text());need(all(gate.get(k) is True for k in ('sqlite_http_passed','mysql_http_passed','source_unchanged','candidate_unchanged','container_removed')) and gate.get('production_migration_applied') is False,'previous HTTP gate')
    prev=evidence/'b4_4b2a_http_r1.py';need(digest(prev)=='43a3af934b7087ca5267a7af7ea50a2f67ec94a0d529f0938c01ea29984bffff','previous HTTP patch hash');b2a=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in b2a.PATCH.items()})
    last=root/'Development/Stage/B4_4B2B_TERMINAL_R1_20261125_214942_4064e3d0'
    evidence=root/'Testing/Runs/B4_4B2B_TERMINAL_R1_20261125_214942_4064e3d0'
    gate=json.loads((evidence/'b4_4b2b_result.json').read_text());need(all(gate.get(k) is True for k in ('sqlite_http_passed','mysql_http_passed','source_unchanged','candidate_unchanged','container_removed','terminal_http_tested')) and gate.get('production_migration_applied') is False,'previous terminal gate')
    prev=evidence/'b4_4b2b_terminal_r1.py';need(digest(prev)=='eb534444133a319b30beb6ab2d03ebf8fd756bde29ce1250a945ccbd02100e73','previous terminal patch hash');terminal=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in terminal.PATCH.items()})
    last=root/'Development/Stage/B4_5A_SAFE_SEND_R1_20261125_215329_2de4f0b5'
    evidence=root/'Testing/Runs/B4_5A_SAFE_SEND_R1_20261125_215329_2de4f0b5'
    gate=json.loads((evidence/'b4_5a_result.json').read_text());need(all(gate.get(k) is True for k in ('sqlite_negative_and_bridge_passed','mysql_safe_send_passed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('production_safe_send_installed') is False,'previous safe send gate')
    prev=evidence/'b4_5a_safe_send_r1.py';need(digest(prev)=='cd53b669573bb200f2217d4ce36c0bfc829e3d489d7a44327d4cdec95ed4aa04','previous safe send patch hash');safe=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in safe.PATCH.items()})
    last=root/'Development/Stage/B4_5B_MAIN_R1_20261125_215643_12766559'
    evidence=root/'Testing/Runs/B4_5B_MAIN_R1_20261125_215643_12766559'
    gate=json.loads((evidence/'b4_5b_result.json').read_text());need(all(gate.get(k) is True for k in ('restricted_main_tested','mysql_safe_send_passed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('production_safe_send_installed') is False,'previous restricted main gate')
    prev=evidence/'b4_5b_main_r1.py';need(digest(prev)=='ac458929054a60df1a01419631c77575ec02b5517b6d7aab288e86e9d1dc6d19','previous restricted main patch hash');mainpatch=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in mainpatch.PATCH.items()})
    last=root/'Development/Stage/B4_6A_PRIVATE_GET_R1_20261125_220017_26b44551'
    evidence=root/'Testing/Runs/B4_6A_PRIVATE_GET_R1_20261125_220017_26b44551'
    gate=json.loads((evidence/'b4_6a_result.json').read_text());need(all(gate.get(k) is True for k in ('private_gets_tested','restricted_main_tested','mysql_safe_send_passed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('production_safe_send_installed') is False,'6A previous gate')
    prev=evidence/'b4_6a_private_get_r1.py';need(digest(prev)=='6dbc50e89deccee11e5f6992802d4d1e1083845edd9e6177a56570d9e2a5b050','6A runner hash');priorget=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in priorget.PATCH.items()})
    last=root/'Development/Stage/B4_6B1_PENDING_R1_20261125_220255_f2712e98'
    evidence=root/'Testing/Runs/B4_6B1_PENDING_R1_20261125_220255_f2712e98'
    gate=json.loads((evidence/'b4_6b1_result.json').read_text());need(all(gate.get(k) is True for k in ('pending_get_tested','private_gets_tested','restricted_main_tested','mysql_safe_send_passed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('production_safe_send_installed') is False,'6B1 previous gate')
    prev=evidence/'b4_6b1_pending_r1.py';need(digest(prev)=='786ced395d1e01ec06e55da3a36feaa3e12d8b1d53fcaf1f1f513eabe0d4904a','6B1 runner hash');pending=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in pending.PATCH.items()})
    last=root/'Development/Stage/B4_6B2_WRITE_SEND_R1_20261125_220628_7d7b7330'
    evidence=root/'Testing/Runs/B4_6B2_WRITE_SEND_R1_20261125_220628_7d7b7330'
    gate=json.loads((evidence/'b4_6b2_result.json').read_text());need(all(gate.get(k) is True for k in ('sqlite_write_boundary_passed','mysql_write_send_passed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('production_safe_send_installed') is False,'6B2 previous gate')
    prev=evidence/'b4_6b2_write_send_r1.py';need(digest(prev)=='4e0f8b7a2ecf7e6159bd43becd129290cb269128dc104453277b2de4cfa432f6','6B2 runner hash');write_send=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in write_send.PATCH.items()})
    last=root/'Development/Stage/B4_6C1_ACCOUNT_INVITE_R1_20261125_220918_f6cf59fd'
    evidence=root/'Testing/Runs/B4_6C1_ACCOUNT_INVITE_R1_20261125_220918_f6cf59fd'
    gate=json.loads((evidence/'b4_6c1_result.json').read_text());need(all(gate.get(k) is True for k in ('sqlite_account_boundary_passed','mysql_account_invite_passed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('production_safe_send_installed') is False,'6C1 previous gate')
    prev=evidence/'b4_6c1_account_invite_r1.py';need(digest(prev)=='8c5e53b4ff8baecf06858a77fd10f0416a040ee75934c6f2fe1e1f9910d3f5c9','6C1 runner hash');account=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in account.PATCH.items()})
    last=root/'Development/Stage/B4_6C2_UNLINK_R1_20261125_221211_61dea108'
    evidence=root/'Testing/Runs/B4_6C2_UNLINK_R1_20261125_221211_61dea108'
    gate=json.loads((evidence/'b4_6c2_result.json').read_text());need(all(gate.get(k) is True for k in ('sqlite_unlink_boundary_passed','mysql_unlink_boundary_passed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('production_safe_send_installed') is False and gate.get('production_migration_applied') is False,'6C2 previous gate')
    prev=evidence/'b4_6c2_unlink_r1.py';need(digest(prev)=='f069aba13edbfcd2cf88008e8b8425e103cd7f4e50601848d9c9f87a0a75f793','6C2 runner hash');unlink=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in unlink.PATCH.items()})
    source=last
    b6=source/'backend';need(manifest(b6)==expected==json.loads((source/'candidate_manifest.json').read_text()),'6C2 exact baseline mismatch')
    source=root/'Development/Stage/B4_7_REGRESSION_R1_20261125_221536_097243d2'
    evidence=root/'Testing/Runs/B4_7_REGRESSION_R1_20261125_221536_097243d2'
    gate=json.loads((evidence/'b4_7_result.json').read_text());need(all(gate.get(k) is True for k in ('full_app_tested','all_30_routes_tested','concurrent_terminal_replay_tested','mysql_full_main_regression_passed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('production_migration_applied') is False and gate.get('release_status')=='V1_NO_GO','B4.7 gate')
    need(digest(evidence/'b4_7_regression_r1.py')=='6c1d5eb3f5f74a73b3e4501edbfbc6afc5d495c770b939f6ca393b4f58cdbe21','B4.7 runner hash')
    b0=source/'backend';original=manifest(b0);need(original==expected==json.loads((source/'candidate_manifest.json').read_text()),'B4.7 exact baseline mismatch')
    source=root/'Development/Stage/B4_8A_SUPERVISOR_R1_20261125_221841_f9960a9d'
    evidence=root/'Testing/Runs/B4_8A_SUPERVISOR_R1_20261125_221841_f9960a9d'
    gate=json.loads((evidence/'b4_8a_result.json').read_text());need(all(gate.get(k) is True for k in ('local_supervisor_passed','mysql_noncooperative_supervisor_passed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('production_supervisor_installed') is False and gate.get('release_status')=='V1_NO_GO','B4.8A gate')
    prev=evidence/'b4_8a_supervisor_r1.py';need(digest(prev)=='1dd96c2474bb58d93f69eaffdfad214fd96d0fd9e2ad24780fa1d5c05019088d','8A runner hash');a8=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in a8.PATCH.items()})
    b0=source/'backend';original=manifest(b0);need(original==expected==json.loads((source/'candidate_manifest.json').read_text()),'8A exact baseline mismatch')
    source=root/'Development/Stage/B4_8B_ENTRY_R1_20261125_222134_547a22c3'
    evidence=root/'Testing/Runs/B4_8B_ENTRY_R1_20261125_222134_547a22c3'
    gate=json.loads((evidence/'b4_8b_result.json').read_text());need(all(gate.get(k) is True for k in ('local_entry_passed','mysql_supervised_uvicorn_passed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('production_supervisor_installed') is False and gate.get('release_status')=='V1_NO_GO','B4.8B gate')
    prev=evidence/'b4_8b_entry_r1.py';need(digest(prev)=='6a0f5747f5e3625d7ba87ef0c1f741aa90cf847de30f7aff9299789433c303a1','8B runner hash');b8=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in b8.PATCH.items()})
    b0=source/'backend';original=manifest(b0);need(original==expected==json.loads((source/'candidate_manifest.json').read_text()),'8B exact baseline mismatch')
    say('PASS: B4_8B_EXACT_CANDIDATE_AND_PREVIOUS_GATE_VERIFIED')
    sys.path[:0]=[str(site),str(vendor)]
    import sqlalchemy as sa
    owner=load(r2/'run_mysql.py');need(owner.cmd('info','--format','{{.OSType}}').stdout.strip()=='linux','Docker Linux engine');need(owner.cmd('image','inspect',owner.IMAGE,'--format','{{.Id}}').stdout.strip()==owner.IMAGE,'Docker image mismatch');need(not any(n.startswith(('btwn-b3-','btwn-b4-')) for n in owner.cmd('ps','-a','--format','{{.Names}}').stdout.splitlines()),'existing containers')
    def git(*a):return subprocess.check_output(['git','-C',str(root),*a],text=True,timeout=30).strip()
    need(Path(git('rev-parse','--show-toplevel')).resolve()==root,'Git root mismatch');exclude=Path(git('rev-parse','--path-format=absolute','--git-path','info/exclude'))
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8];target=root/'Development/Stage'/('B4_9A_NETWORK_R1_'+stamp);run=root/'Testing/Runs'/('B4_9A_NETWORK_R1_'+stamp)
    for p in (target,run):
        rel=p.relative_to(root).as_posix()
        with exclude.open('a',encoding='ascii') as f:f.write('\n/'+rel+'/\n')
        need(subprocess.run(['git','-C',str(root),'check-ignore','--no-index','-q','--',rel+'/probe']).returncode==0,'Git exclusion');p.mkdir(parents=True,exist_ok=False)
    say('CANDIDATE_DIRECTORY: '+str(target));say('TEST_DIRECTORY: '+str(run));shutil.copy2(__file__,run/'b4_9a_network_r1.py')
    b=target/'backend';shutil.copytree(b0,b);built=manifest(b)
    need(built==original,'unexpected patch changes')
    (target/'candidate_manifest.json').write_text(json.dumps(built,indent=2));(target/'status.txt').write_text('B4.9A exact diagnostic copy; not release-ready.\nV1_NO_GO\n');say('PASS: B4_9A_EXACT_COPY_BUILT')
    sys.path.insert(0,str(b))
    report=dict(local_relay_selftest_passed=False,mysql_network_diagnostic_completed=False,container_removed=False,source_unchanged=False,candidate_unchanged=False,production_migration_applied=False,production_supervisor_installed=False,docker_image_built=False,external_network_tested=False,strict_client_receipt_cutoff_verified=False,release_status='V1_NO_GO')
    try:
        local_relay_selftest();report['local_relay_selftest_passed']=True
        owner.test=lambda engine,backend,new:mysql_network(engine,b,f02.migrate,run,site,vendor)
        sys.argv=[str(r2/'run_mysql.py'),str(r2),str(site),str(vendor),str(run)];owner.main()
        report['mysql_network_diagnostic_completed']=json.loads((run/'result.json').read_text()).get('mysql_synthetic_passed') is True and (run/'network_boundary.json').is_file()
    finally:
        if (run/'result.json').is_file():report['container_removed']=json.loads((run/'result.json').read_text()).get('container_removed') is True
        report['source_unchanged']=manifest(b0)==original and manifest(cli/'backend')==original_cli and manifest(r2/'backend')==baseline
        report['candidate_unchanged']=manifest(b)==built
        (run/'b4_9a_result.json').write_text(json.dumps(report,indent=2));say(json.dumps(report,indent=2))
    need(all(report[k] for k in ('local_relay_selftest_passed','mysql_network_diagnostic_completed','container_removed','source_unchanged','candidate_unchanged')),'B4.9A diagnostic incomplete');say('PASS: B4_9A_DIAGNOSTIC_COMPLETED_NOT_SECURITY_GATE');say('G02_S2_P0_OPEN');say('V1_NO_GO')
if __name__=='__main__':
    try:main()
    except Exception as exc:
        for f in traceback.extract_tb(exc.__traceback__):print(f'TRACE_LOCATION: {Path(f.filename).name}:{f.lineno} in {f.name}',file=sys.stderr)
        print(str(exc) if isinstance(exc,RuntimeError) and str(exc).startswith('STOP:') else 'STOP: '+type(exc).__name__,file=sys.stderr);sys.exit(2)
