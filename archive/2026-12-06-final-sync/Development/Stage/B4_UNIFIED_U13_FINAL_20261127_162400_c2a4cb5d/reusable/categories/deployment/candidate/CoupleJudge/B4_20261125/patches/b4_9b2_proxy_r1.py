"""B4.9B2 isolated Nginx proxy fixture gate. Not release authorization."""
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

CONFIG = '# CoupleJudge candidate: internal HTTP hop only, behind trusted TLS termination.\n# Do not publish backend port or this HTTP listener to the public Internet.\nworker_processes 1;\nerror_log stderr crit;\npid /tmp/cj-nginx.pid;\nevents { worker_connections 256; }\nhttp {\n    access_log off;\n    server_tokens off;\n    gzip off;\n    client_body_temp_path /tmp/cj-client;\n    proxy_temp_path /tmp/cj-proxy;\n    fastcgi_temp_path /tmp/cj-fastcgi;\n    uwsgi_temp_path /tmp/cj-uwsgi;\n    scgi_temp_path /tmp/cj-scgi;\n    server {\n        listen 8080;\n        server_name _;\n        client_max_body_size 64k;\n        # Strip conflicting upstream cache policy; enforce even on local errors.\n        add_header Cache-Control "private, no-store, max-age=0" always;\n        add_header Pragma "no-cache" always;\n        add_header Expires "0" always;\n        add_header Surrogate-Control "no-store" always;\n        add_header X-Accel-Buffering "no" always;\n        location / {\n            proxy_pass http://couplejudge-backend:8000;\n            proxy_http_version 1.1;\n            proxy_set_header Connection "";\n            proxy_set_header Host $host;\n            proxy_set_header X-Forwarded-For "";\n            proxy_set_header X-Forwarded-Host "";\n            proxy_set_header X-Forwarded-Proto "";\n            proxy_set_header Forwarded "";\n            proxy_set_header X-Real-IP "";\n            proxy_cache off;\n            proxy_store off;\n            proxy_buffering off;\n            proxy_request_buffering off;\n            proxy_max_temp_file_size 0;\n            proxy_ignore_headers X-Accel-Buffering X-Accel-Redirect;\n            proxy_hide_header Cache-Control;\n            proxy_hide_header Pragma;\n            proxy_hide_header Expires;\n            proxy_hide_header Surrogate-Control;\n            proxy_hide_header X-Accel-Buffering;\n            proxy_intercept_errors off;\n            proxy_next_upstream off;\n            proxy_connect_timeout 3s;\n            proxy_read_timeout 20s;\n            proxy_send_timeout 20s;\n        }\n    }\n}\n'

# Same policy, only the synthetic upstream address is substituted. The extra
# server is a test fixture; it is never included in the deployment template.
FIXTURE = '''
    server {
        listen 127.0.0.1:18080;
        server_name fixture;
        location = /private {
            alias /fixture/private.json;
            default_type application/json;
            add_header Cache-Control "public, max-age=600" always;
            add_header X-Accel-Buffering "yes" always;
            add_header X-Accel-Redirect "/unexpected" always;
            add_header Pragma "cache" always;
        }
        location = /echo {
            default_type text/plain;
            return 200 "$request_method|$http_authorization|$http_idempotency_key|$http_x_forwarded_for";
        }
        location = /missing { return 404 "synthetic denial"; }
        location = /failure { return 503 "synthetic unavailable"; }
        location / { return 418 "unexpected internal redirect"; }
    }
'''


def docker(*args):
    p=subprocess.run(['docker',*map(str,args)],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=60)
    need(p.returncode==0,'Docker command failed: '+args[0]+' '+p.stderr[:500].replace('\n',' '))
    return p.stdout.strip()


def check_headers(r):
    for k,v in {'cache-control':'private, no-store, max-age=0','pragma':'no-cache','expires':'0','surrogate-control':'no-store','x-accel-buffering':'no'}.items():
        need(r.headers.get_list(k)==[v],'proxy header mismatch: '+k)
    need('x-accel-redirect' not in r.headers,'internal redirect header leaked')


def check_fixture(c,fixture):
    # Mutate only the synthetic fixture, not a real database or private data.
    def publish(n):
        p=fixture/'private.json';tmp=fixture/'private.next';tmp.write_text(json.dumps({'synthetic':n}));os.replace(tmp,p)
    publish(1)
    r=c.get('/private',headers={'Authorization':'Bearer synthetic-a'});need(r.status_code==200 and r.json()=={'synthetic':1},'first proxy payload');check_headers(r)
    publish(2)
    for auth in ('Bearer synthetic-a','Bearer synthetic-b'):
        r=c.get('/private',headers={'Authorization':auth});need(r.status_code==200 and r.json()=={'synthetic':2},'cached or redirected response');check_headers(r)
    say('PASS: NGINX_FRESH_RESPONSE_NO_CACHE_OR_INTERNAL_REDIRECT')
    r=c.post('/echo',content=b'{}',headers={'Authorization':'Bearer synthetic','Idempotency-Key':'synthetic-key','X-Forwarded-For':'203.0.113.9','Content-Type':'application/json'})
    need(r.status_code==200 and r.text=='POST|Bearer synthetic|synthetic-key|','auth/idempotency forwarding or spoofed forward header');check_headers(r)
    for path,status in (('/missing',404),('/failure',503)):
        r=c.get(path);need(r.status_code==status,'proxy error status');check_headers(r)
    r=c.post('/echo',content=b'x'*65537);need(r.status_code==413,'request limit');check_headers(r)
    say('PASS: NGINX_AUTH_IDEMPOTENCY_AND_ERROR_CACHE_POLICY')


def docker_proxy(run,report):
    import httpx,time
    need(docker('info','--format','{{.OSType}}')=='linux','Docker Linux engine required')
    image=docker('image','inspect','nginx:stable-alpine','--format','{{.Id}}')
    need(image.startswith('sha256:') and len(image)==71,'unexpected Nginx image identity')
    need(not any(n.startswith(('btwn-b3-','btwn-b4-')) for n in docker('ps','-a','--format','{{.Names}}').splitlines()),'existing B3/B4 test container')
    fixture=run/'synthetic_fixture';fixture.mkdir();(fixture/'private.json').write_text('{"synthetic":0}')
    conf=run/'nginx.test.conf';test=CONFIG.replace('couplejudge-backend:8000','127.0.0.1:18080');need(test!=CONFIG and test.count('127.0.0.1:18080')==1,'upstream substitution')
    conf.write_text(test[:test.rfind('}')]+FIXTURE+'}\n',encoding='utf-8')
    nonce=uuid4().hex;name='btwn-b4-nginx-'+nonce[:12];label='btwn.b4.proxy='+nonce
    cid=None
    try:
        cid=docker('create','--pull','never','--name',name,'--label',label,'--publish','127.0.0.1::8080','--mount',f'type=bind,source={conf},target=/etc/nginx/nginx.conf,readonly','--mount',f'type=bind,source={fixture},target=/fixture,readonly','--entrypoint','nginx',image,'-g','daemon off;')
        need(len(cid)==64,'container id')
        (run/'owned_proxy_container.json').write_text(json.dumps({'id':cid,'name':name,'label':label,'image':image},indent=2))
        docker('start',cid)
        # Inspect actual running process configuration; keep evidence on E.
        config=docker('exec',cid,'nginx','-T')
        (run/'nginx_effective_config.txt').write_text(config,encoding='utf-8')
        for line in ('proxy_buffering off;','proxy_request_buffering off;','proxy_cache off;','proxy_store off;','proxy_next_upstream off;','proxy_max_temp_file_size 0;','proxy_ignore_headers X-Accel-Buffering X-Accel-Redirect;'):
            need(line in config,'missing effective directive: '+line)
        address=docker('port',cid,'8080/tcp');need(address.startswith('127.0.0.1:') and '\n' not in address,'proxy must be loopback only')
        port=int(address.rsplit(':',1)[1]);deadline=time.monotonic()+15
        with httpx.Client(base_url=f'http://127.0.0.1:{port}',trust_env=False,timeout=5) as c:
            while True:
                try:
                    if c.get('/missing').status_code==404:break
                except httpx.HTTPError:pass
                need(time.monotonic()<deadline,'proxy not ready');time.sleep(.1)
            say('PASS: NGINX_EFFECTIVE_NO_CACHE_NO_BUFFER_NO_RETRY_CONFIG')
            check_fixture(c,fixture)
        report['nginx_image_id']=image;report['nginx_fixture_tested']=True
    finally:
        if cid:
            info=json.loads(docker('inspect',cid))[0]
            need(info['Id']==cid and info['Name']=='/'+name and info['Config']['Labels'].get('btwn.b4.proxy')==nonce and info['Image']==image,'ownership check failed; do not remove')
            docker('rm','-f',cid)
            need(cid not in docker('ps','-a','--no-trunc','--format','{{.ID}}').splitlines(),'owned proxy still present')
            report['container_removed']=True
        else:
            need(name not in docker('ps','-a','--format','{{.Names}}').splitlines(),'possible orphan proxy; inspect ownership before cleanup')
    say('PASS: OWNED_PROXY_CONTAINER_REMOVED')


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
    diagnostic=root/'Development/Stage/B4_9A_NETWORK_R1_20261125_222351_b05adeed'
    evidence=root/'Testing/Runs/B4_9A_NETWORK_R1_20261125_222351_b05adeed'
    gate=json.loads((evidence/'b4_9a_result.json').read_text());need(all(gate.get(k) is True for k in ('local_relay_selftest_passed','mysql_network_diagnostic_completed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('strict_client_receipt_cutoff_verified') is False and gate.get('release_status')=='V1_NO_GO','9A diagnostic evidence')
    need(digest(evidence/'b4_9a_network_r1.py')=='2f650ed73076274dd8d7490fe3d2f67d342cf71b0f0b8b12f8c91cede695edaa','9A runner hash')
    diag=json.loads((evidence/'network_boundary.json').read_text());need(diag.get('pre_unlink_response_delivered_after_unlink') is True and diag.get('fresh_request_post_unlink_denied') is True,'9A boundary evidence')
    b0=diagnostic/'backend';need(manifest(b0)==original==json.loads((diagnostic/'candidate_manifest.json').read_text()),'9A exact baseline mismatch')
    say('PASS: B4_9A_DIAGNOSTIC_AND_EXACT_CANDIDATE_VERIFIED')
    source=root/'Development/Stage/B4_9B1_CACHE_R1_20261125_222649_0605b471'
    evidence=root/'Testing/Runs/B4_9B1_CACHE_R1_20261125_222649_0605b471'
    gate=json.loads((evidence/'b4_9b1_result.json').read_text());need(all(gate.get(k) is True for k in ('local_cache_policy_passed','mysql_tcp_cache_policy_passed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('production_migration_applied') is False and gate.get('release_status')=='V1_NO_GO','9B1 gate')
    prev=evidence/'b4_9b1_cache_r1.py';need(digest(prev)=='091a8a05695a90069f20013f5e68444f3a029baa79290b23e0a6e009cdeb81c3','9B1 script hash');cache=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in cache.PATCH.items()})
    b0=source/'backend';original=manifest(b0);need(original==expected==json.loads((source/'candidate_manifest.json').read_text()),'9B1 exact backend mismatch')
    say('PASS: B4_9B1_EXACT_CANDIDATE_AND_PREVIOUS_GATE_VERIFIED')
    sys.path[:0]=[str(site),str(vendor)]
    def git(*a):return subprocess.check_output(['git','-C',str(root),*a],text=True,timeout=30).strip()
    need(Path(git('rev-parse','--show-toplevel')).resolve()==root,'Git root mismatch');exclude=Path(git('rev-parse','--path-format=absolute','--git-path','info/exclude'))
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8];target=root/'Development/Stage'/('B4_9B2_PROXY_R1_'+stamp);run=root/'Testing/Runs'/('B4_9B2_PROXY_R1_'+stamp)
    for p in (target,run):
        rel=p.relative_to(root).as_posix()
        need(not git('ls-files','--',rel),'unexpected tracked candidate path')
        with exclude.open('a',encoding='ascii') as f:f.write('\n/'+rel+'/\n')
        need(subprocess.run(['git','-C',str(root),'check-ignore','--no-index','-q','--',rel+'/probe']).returncode==0,'Git exclusion');p.mkdir(parents=True,exist_ok=False)
    say('CANDIDATE_DIRECTORY: '+str(target));say('TEST_DIRECTORY: '+str(run));shutil.copy2(__file__,run/'b4_9b2_proxy_r1.py')
    b=target/'backend';shutil.copytree(b0,b);need(manifest(b)==original,'backend copy mismatch')
    (target/'candidate_manifest.json').write_text(json.dumps(original,indent=2))
    deploy=target/'deployment';deploy.mkdir();(deploy/'nginx.conf').write_bytes(CONFIG.encode('utf-8'))
    (target/'deployment_manifest.json').write_text(json.dumps(manifest(deploy),indent=2))
    (target/'status.txt').write_text('B4.9B2 internal HTTP proxy candidate only; requires actual deployment TLS/network integration.\nV1_NO_GO\n')
    say('PASS: B4_9B2_PROXY_CANDIDATE_BUILT_BACKEND_UNCHANGED')
    report=dict(nginx_fixture_tested=False,container_removed=False,source_unchanged=False,candidate_unchanged=False,proxy_deployment_verified=False,production_proxy_installed=False,production_migration_applied=False,client_stale_response_protection_verified=False,external_network_tested=False,release_status='V1_NO_GO')
    try:docker_proxy(run,report)
    finally:
        report['source_unchanged']=manifest(b0)==original
        report['candidate_unchanged']=manifest(b)==original and (deploy/'nginx.conf').read_bytes()==CONFIG.encode('utf-8')
        (run/'b4_9b2_result.json').write_text(json.dumps(report,indent=2));say(json.dumps(report,indent=2))
    need(all(report[k] for k in ('nginx_fixture_tested','container_removed','source_unchanged','candidate_unchanged')),'B4.9B2 fixture gate incomplete')
    say('PASS: B4_9B2_NGINX_FIXTURE_GATE');say('G02_S2_P0_OPEN');say('V1_NO_GO')
if __name__=='__main__':
    try:main()
    except Exception as exc:
        for f in traceback.extract_tb(exc.__traceback__):print(f'TRACE_LOCATION: {Path(f.filename).name}:{f.lineno} in {f.name}',file=sys.stderr)
        print(str(exc) if isinstance(exc,RuntimeError) and str(exc).startswith('STOP:') else 'STOP: '+type(exc).__name__,file=sys.stderr);sys.exit(2)
