"""B4.9B1 outer HTTP no-store policy candidate and frontend inventory. Not release authorization."""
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

PATCH = {'app/main.py': 'IiIiQjQuNUIgcmVzdHJpY3RlZCBmdWxsIGFwcGxpY2F0aW9uIGNhbmRpZGF0ZS4gTk9UIGEgcmVsZWFzZSBlbnRyeXBvaW50LiIiIgpmcm9tIGZhc3RhcGkgaW1wb3J0IEZhc3RBUEkKZnJvbSBhcHAuc2VydmljZXMuZzAxX3NlbmRfc3VwZXJ2aXNvcl9jYW5kaWRhdGUgaW1wb3J0IGluc3RhbGxlZApmcm9tIGZhc3RhcGkucmVzcG9uc2VzIGltcG9ydCBKU09OUmVzcG9uc2UKZnJvbSBhcHAuZGF0YWJhc2UgaW1wb3J0IF9zZXNzaW9uX2ZhY3RvcnkKZnJvbSBhcHAuc2VydmljZXMuZzAxX3VubGlua19ib3VuZGFyeV9jYW5kaWRhdGUgaW1wb3J0IFVubGlua0JvdW5kYXJ5LCB1bmxpbmtfcm91dGUKZnJvbSBhcHAuc2VydmljZXMuZzAxX2FjY291bnRfaW52aXRlX2JvdW5kYXJ5X2NhbmRpZGF0ZSBpbXBvcnQgQWNjb3VudEludml0ZUJvdW5kYXJ5LCBhY2NvdW50X3JvdXRlCmZyb20gYXBwLnNlcnZpY2VzLmcwMV9idXNpbmVzc193cml0ZV9zYWZlX3NlbmRfY2FuZGlkYXRlIGltcG9ydCBCdXNpbmVzc1dyaXRlU2FmZVNlbmQsIHdyaXRlX3JvdXRlCmZyb20gYXBwLnNlcnZpY2VzLmcwMV9wcml2YXRlX2dldF9yZWdpc3RyeV9jYW5kaWRhdGUgaW1wb3J0IHJvdXRlX2Zvcgpmcm9tIGFwcC5zZXJ2aWNlcy5nMDFfY291cGxlX21lX3NhZmVfc2VuZF9jYW5kaWRhdGUgaW1wb3J0IENvdXBsZU1lU2FmZVNlbmRDYW5kaWRhdGUKZnJvbSBhcHAuYXBpLmF1dGggaW1wb3J0IHJvdXRlciBhcyBhdXRoX3JvdXRlcgpmcm9tIGFwcC5hcGkuY291cGxlcyBpbXBvcnQgcm91dGVyIGFzIGNvdXBsZXNfcm91dGVyCmZyb20gYXBwLmFwaS5kZWNpc2lvbnMgaW1wb3J0IHJvdXRlciBhcyBkZWNpc2lvbnNfcm91dGVyCmZyb20gYXBwLmFwaS5vdXRjb21lcyBpbXBvcnQgcm91dGVyIGFzIG91dGNvbWVzX3JvdXRlcgpmcm9tIGFwcC5hcGkub3V0Y29tZV9yZXZpZXdzIGltcG9ydCByb3V0ZXIgYXMgb3V0Y29tZV9yZXZpZXdzX3JvdXRlcgpmcm9tIGFwcC5hcGkub3V0Y29tZV9yZXZpc2lvbnMgaW1wb3J0IHJvdXRlciBhcyBvdXRjb21lX3JldmlzaW9uc19yb3V0ZXIKZnJvbSBhcHAuYXBpLmxvdmVfYmFuayBpbXBvcnQgcm91dGVyIGFzIGxvdmVfYmFua19yb3V0ZXIKZnJvbSBhcHAuYXBpLnJlY29tbWVuZGF0aW9ucyBpbXBvcnQgcm91dGVyIGFzIHJlY29tbWVuZGF0aW9uc19yb3V0ZXIKZnJvbSBhcHAuYXBpLmRlY2lzaW9uX2NvbnN0cmFpbnRzIGltcG9ydCByb3V0ZXIgYXMgY29uc3RyYWludF9yb3V0ZXIKZnJvbSBhcHAuYXBpLmRlY2lzaW9uX2ludml0YXRpb25zIGltcG9ydCByb3V0ZXIgYXMgaW52aXRhdGlvbl9yb3V0ZXIKZnJvbSBhcHAuYXBpLmcwMV91bmxpbmtfY2FuZGlkYXRlIGltcG9ydCByb3V0ZXIgYXMgdW5saW5rX3JvdXRlcgoKY2xhc3MgUmVzdHJpY3RlZFNhZmVTZW5kQm91bmRhcnk6CiAgICBkZWYgX19pbml0X18oc2VsZiwgYXBwKToKICAgICAgICBzZWxmLmFwcCA9IGFwcAogICAgICAgIHNlbGYudW5saW5rX2d1YXJkID0gVW5saW5rQm91bmRhcnkobGFtYmRhOiBfc2Vzc2lvbl9mYWN0b3J5KCkoKSkKICAgICAgICBzZWxmLmFjY291bnRfZ3VhcmQgPSBBY2NvdW50SW52aXRlQm91bmRhcnkobGFtYmRhOiBfc2Vzc2lvbl9mYWN0b3J5KCkoKSkKICAgICAgICBzZWxmLndyaXRlX2d1YXJkID0gQnVzaW5lc3NXcml0ZVNhZmVTZW5kKGxhbWJkYTogX3Nlc3Npb25fZmFjdG9yeSgpKCkpCiAgICAgICAgc2VsZi5ndWFyZCA9IENvdXBsZU1lU2FmZVNlbmRDYW5kaWRhdGUobGFtYmRhOiBfc2Vzc2lvbl9mYWN0b3J5KCkoKSwgc2VuZF93aW5kb3dfc2Vjb25kcz04KQoKICAgIGFzeW5jIGRlZiBfX2NhbGxfXyhzZWxmLCBzY29wZSwgcmVjZWl2ZSwgc2VuZCk6CiAgICAgICAga2luZCA9IHNjb3BlLmdldCgndHlwZScpCiAgICAgICAgaWYgbm90IGluc3RhbGxlZCgpOgogICAgICAgICAgICBpZiBraW5kID09ICdsaWZlc3Bhbic6CiAgICAgICAgICAgICAgICBldmVudCA9IGF3YWl0IHJlY2VpdmUoKQogICAgICAgICAgICAgICAgaWYgZXZlbnRbJ3R5cGUnXSA9PSAnbGlmZXNwYW4uc3RhcnR1cCc6CiAgICAgICAgICAgICAgICAgICAgcmV0dXJuIGF3YWl0IHNlbmQoeyd0eXBlJzonbGlmZXNwYW4uc3RhcnR1cC5mYWlsZWQnLCdtZXNzYWdlJzonU3VwZXJ2aXNvciByZXF1aXJlZCd9KQogICAgICAgICAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdTdXBlcnZpc29yIHJlcXVpcmVkJykKICAgICAgICAgICAgaWYga2luZCA9PSAnaHR0cCc6CiAgICAgICAgICAgICAgICByZXR1cm4gYXdhaXQgSlNPTlJlc3BvbnNlKHsnZGV0YWlsJzonVW5hdmFpbGFibGUnfSxzdGF0dXNfY29kZT01MDMsaGVhZGVycz17J0NhY2hlLUNvbnRyb2wnOiduby1zdG9yZSd9KShzY29wZSxyZWNlaXZlLHNlbmQpCiAgICAgICAgICAgIGlmIGtpbmQgPT0gJ3dlYnNvY2tldCc6CiAgICAgICAgICAgICAgICByZXR1cm4gYXdhaXQgc2VuZCh7J3R5cGUnOid3ZWJzb2NrZXQuY2xvc2UnLCdjb2RlJzoxMDA4fSkKICAgICAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdTdXBlcnZpc29yIHJlcXVpcmVkJykKICAgICAgICBpZiBraW5kID09ICdsaWZlc3Bhbic6CiAgICAgICAgICAgIHJldHVybiBhd2FpdCBzZWxmLmFwcChzY29wZSwgcmVjZWl2ZSwgc2VuZCkKICAgICAgICBpZiBraW5kID09ICd3ZWJzb2NrZXQnOgogICAgICAgICAgICByZXR1cm4gYXdhaXQgc2VuZCh7J3R5cGUnOid3ZWJzb2NrZXQuY2xvc2UnLCdjb2RlJzoxMDA4fSkKICAgICAgICBpZiBraW5kICE9ICdodHRwJzoKICAgICAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKCdVbnN1cHBvcnRlZCBzY29wZScpCiAgICAgICAgcGF0aCA9IHNjb3BlLmdldCgncGF0aCcpCiAgICAgICAgcmF3ID0gc2NvcGUuZ2V0KCdyYXdfcGF0aCcpCiAgICAgICAgZXhhY3QgPSBub3Qgc2NvcGUuZ2V0KCdyb290X3BhdGgnKSBhbmQgc2NvcGUuZ2V0KCdtZXRob2QnKSA9PSAnR0VUJwogICAgICAgIGlmIHVubGlua19yb3V0ZShzY29wZSkgaXMgbm90IE5vbmU6CiAgICAgICAgICAgIHJldHVybiBhd2FpdCBzZWxmLnVubGlua19ndWFyZChzY29wZSwgcmVjZWl2ZSwgc2VuZCkKICAgICAgICBpZiBhY2NvdW50X3JvdXRlKHNjb3BlKSBpcyBub3QgTm9uZToKICAgICAgICAgICAgcmV0dXJuIGF3YWl0IHNlbGYuYWNjb3VudF9ndWFyZChzY29wZSwgcmVjZWl2ZSwgc2VuZCkKICAgICAgICBpZiB3cml0ZV9yb3V0ZShzY29wZSkgaXMgbm90IE5vbmU6CiAgICAgICAgICAgIHJldHVybiBhd2FpdCBzZWxmLndyaXRlX2d1YXJkKHNjb3BlLCByZWNlaXZlLCBzZW5kKQogICAgICAgIGlmIHJvdXRlX2ZvcihzY29wZSkgaXMgbm90IE5vbmU6CiAgICAgICAgICAgIHJldHVybiBhd2FpdCBzZWxmLmd1YXJkKHNjb3BlLCByZWNlaXZlLCBzZW5kKQogICAgICAgIGlmIGV4YWN0IGFuZCBwYXRoID09ICcvaGVhbHRoJyBhbmQgcmF3IGluIChOb25lLGInL2hlYWx0aCcpOgogICAgICAgICAgICByZXR1cm4gYXdhaXQgc2VsZi5hcHAoc2NvcGUsIHJlY2VpdmUsIHNlbmQpCiAgICAgICAgcmV0dXJuIGF3YWl0IEpTT05SZXNwb25zZSh7J2RldGFpbCc6J1VuYXZhaWxhYmxlJ30sc3RhdHVzX2NvZGU9NDA0LGhlYWRlcnM9eydDYWNoZS1Db250cm9sJzonbm8tc3RvcmUnfSkoc2NvcGUscmVjZWl2ZSxzZW5kKQoKY2xhc3MgTm9TdG9yZUZhc3RBUEkoRmFzdEFQSSk6CiAgICAiIiJPdXRlcm1vc3QgSFRUUCBwb2xpY3ksIGluY2x1ZGluZyBTdGFybGV0dGUtZ2VuZXJhdGVkIGVycm9yIHJlc3BvbnNlcy4KCiAgICBEbyBub3QgbW9kaWZ5IHJlc3BvbnNlIGJvZGllcywgYXdhaXQgb3JkZXJpbmcsIG9yIHRoZSBTYWZlIFNlbmQgbG9jayBzY29wZS4KICAgIFByb3h5IGhpbnRzIGFyZSBhZHZpc29yeSwgbm90IHByb29mIG9mIHByb3h5IGNvbmZpZ3VyYXRpb24uCiAgICAiIiIKICAgIGFzeW5jIGRlZiBfX2NhbGxfXyhzZWxmLCBzY29wZSwgcmVjZWl2ZSwgc2VuZCk6CiAgICAgICAgaWYgc2NvcGUuZ2V0KCd0eXBlJykgIT0gJ2h0dHAnOgogICAgICAgICAgICByZXR1cm4gYXdhaXQgc3VwZXIoKS5fX2NhbGxfXyhzY29wZSwgcmVjZWl2ZSwgc2VuZCkKICAgICAgICBhc3luYyBkZWYgcG9saWN5X3NlbmQobWVzc2FnZSk6CiAgICAgICAgICAgIGlmIG1lc3NhZ2UuZ2V0KCd0eXBlJykgPT0gJ2h0dHAucmVzcG9uc2Uuc3RhcnQnOgogICAgICAgICAgICAgICAgbWVzc2FnZSA9IGRpY3QobWVzc2FnZSkKICAgICAgICAgICAgICAgIHBvbGljeSA9IHtiJ2NhY2hlLWNvbnRyb2wnOiBiJ3ByaXZhdGUsIG5vLXN0b3JlLCBtYXgtYWdlPTAnLAogICAgICAgICAgICAgICAgICAgICAgICAgIGIncHJhZ21hJzogYiduby1jYWNoZScsIGInZXhwaXJlcyc6IGInMCcsCiAgICAgICAgICAgICAgICAgICAgICAgICAgYidzdXJyb2dhdGUtY29udHJvbCc6IGInbm8tc3RvcmUnLCBiJ3gtYWNjZWwtYnVmZmVyaW5nJzogYidubyd9CiAgICAgICAgICAgICAgICBtZXNzYWdlWydoZWFkZXJzJ10gPSBbKGssdikgZm9yIGssdiBpbiBtZXNzYWdlLmdldCgnaGVhZGVycycsIFtdKQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGlmIGsubG93ZXIoKSBub3QgaW4gcG9saWN5XSArIGxpc3QocG9saWN5Lml0ZW1zKCkpCiAgICAgICAgICAgIHJldHVybiBhd2FpdCBzZW5kKG1lc3NhZ2UpCiAgICAgICAgcmV0dXJuIGF3YWl0IHN1cGVyKCkuX19jYWxsX18oc2NvcGUsIHJlY2VpdmUsIHBvbGljeV9zZW5kKQoKYXBwID0gTm9TdG9yZUZhc3RBUEkodGl0bGU9J0NvdXBsZUp1ZGdlIHJlc3RyaWN0ZWQgQjQuNUIgY2FuZGlkYXRlJyxkb2NzX3VybD1Ob25lLHJlZG9jX3VybD1Ob25lLG9wZW5hcGlfdXJsPU5vbmUpCmZvciByb3V0ZXIgaW4gKGF1dGhfcm91dGVyLGNvdXBsZXNfcm91dGVyLGRlY2lzaW9uc19yb3V0ZXIsb3V0Y29tZXNfcm91dGVyLG91dGNvbWVfcmV2aWV3c19yb3V0ZXIsb3V0Y29tZV9yZXZpc2lvbnNfcm91dGVyLGxvdmVfYmFua19yb3V0ZXIscmVjb21tZW5kYXRpb25zX3JvdXRlcixjb25zdHJhaW50X3JvdXRlcixpbnZpdGF0aW9uX3JvdXRlcix1bmxpbmtfcm91dGVyKToKICAgIGFwcC5pbmNsdWRlX3JvdXRlcihyb3V0ZXIscHJlZml4PScvYXBpL3YxJykKCkBhcHAuZ2V0KCcvaGVhbHRoJykKZGVmIGhlYWx0aCgpOgogICAgcmV0dXJuIHsnc3RhdHVzJzonb2snLCdwaGFzZSc6J0I0LjhCLXN1cGVydmlzZWQnLCdyZWxlYXNlX3JlYWR5JzpGYWxzZX0KCiMgTmV2ZXIgcm91dGUgYSBwcml2YXRlIHJlcXVlc3QgdGhyb3VnaCB0aGUgcmVndWxhciBGYXN0QVBJIHNlcmlhbGl6ZXIuCmFwcC5hZGRfbWlkZGxld2FyZShSZXN0cmljdGVkU2FmZVNlbmRCb3VuZGFyeSkK'}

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



def assert_headers(headers):
    for key,value in {'cache-control':'private, no-store, max-age=0','pragma':'no-cache','expires':'0','surrogate-control':'no-store','x-accel-buffering':'no'}.items():
        need(headers.get_list(key)==[value], 'cache header mismatch: '+key)


def local_policy(b,run,site,vendor):
    import asyncio,httpx
    from app.main import NoStoreFastAPI,app
    from fastapi.responses import JSONResponse
    probe=NoStoreFastAPI()
    @probe.get('/ok')
    def ok():return JSONResponse({'synthetic':True},headers={'Cache-Control':'public, max-age=999','Expires':'tomorrow','X-Test':'retained'})
    @probe.get('/error')
    def error():raise RuntimeError('synthetic')
    async def check():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=probe,raise_app_exceptions=False),base_url='http://test') as c:
            r=await c.get('/ok');need(r.status_code==200 and r.json()=={'synthetic':True} and r.headers['x-test']=='retained','success/body regression');assert_headers(r.headers)
            r=await c.get('/error');need(r.status_code==500,'error response');assert_headers(r.headers)
            r=await c.get('/missing');need(r.status_code==404,'missing response');assert_headers(r.headers)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test') as c:
            r=await c.get('/api/v1/couples/me');need(r.status_code==503,'unsupervised request not denied');assert_headers(r.headers)
    asyncio.run(check());say('PASS: LOCAL_OUTERMOST_CACHE_POLICY_SUCCESS_ERROR_AND_DENIAL')
    proc,port,log=start_server(b,run,site,vendor,'cache_local')
    check=None
    try:
        pid=ready(proc,port,log);check=death_check(pid)
        with httpx.Client(base_url=f'http://127.0.0.1:{port}',trust_env=False,timeout=10) as c:
            for path,status in (('/health',200),('/api/v1/couples/me',401),('/api/v1/nonexistent',404)):
                r=c.get(path);need(r.status_code==status,'TCP status: '+path);assert_headers(r.headers)
        say('PASS: LOCAL_SUPERVISED_TCP_CACHE_POLICY')
    finally:
        stop_parent(proc)
        if check is not None:need(check(),'owned worker did not exit')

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
        assert_headers(first.headers)
        say('PASS: MYSQL_TCP_AUTHORIZED_PRIVATE_RESPONSE_NO_STORE')
        with httpx.Client(base_url=url,trust_env=False,timeout=12) as c:
            r=c.get(path);need(r.status_code==401,'anonymous private response');assert_headers(r.headers)
            r=c.get('/api/v1/nonexistent');need(r.status_code==404,'missing response');assert_headers(r.headers)
        with factory() as db:
            with mysql_unlink_write_scope(db,uid(2)):
                result=safety_exit(db,actor=uid(2),idempotency_key=uuid4().hex,confirm=True);need(result.status=='unlinked','unlink result')
        r=fresh();need(r.status_code==404 and str(cid) not in r.text,'post-unlink response leaked');assert_headers(r.headers)
        say('PASS: MYSQL_TCP_POST_UNLINK_DENIAL_NO_STORE')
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
    diagnostic=root/'Development/Stage/B4_9A_NETWORK_R1_20261125_222351_b05adeed'
    evidence=root/'Testing/Runs/B4_9A_NETWORK_R1_20261125_222351_b05adeed'
    gate=json.loads((evidence/'b4_9a_result.json').read_text());need(all(gate.get(k) is True for k in ('local_relay_selftest_passed','mysql_network_diagnostic_completed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('strict_client_receipt_cutoff_verified') is False and gate.get('release_status')=='V1_NO_GO','9A diagnostic evidence')
    need(digest(evidence/'b4_9a_network_r1.py')=='2f650ed73076274dd8d7490fe3d2f67d342cf71b0f0b8b12f8c91cede695edaa','9A runner hash')
    diag=json.loads((evidence/'network_boundary.json').read_text());need(diag.get('pre_unlink_response_delivered_after_unlink') is True and diag.get('fresh_request_post_unlink_denied') is True,'9A boundary evidence')
    b0=diagnostic/'backend';need(manifest(b0)==original==json.loads((diagnostic/'candidate_manifest.json').read_text()),'9A exact baseline mismatch')
    say('PASS: B4_9A_DIAGNOSTIC_AND_EXACT_CANDIDATE_VERIFIED')
    sys.path[:0]=[str(site),str(vendor)]
    import sqlalchemy as sa
    owner=load(r2/'run_mysql.py');need(owner.cmd('info','--format','{{.OSType}}').stdout.strip()=='linux','Docker Linux engine');need(owner.cmd('image','inspect',owner.IMAGE,'--format','{{.Id}}').stdout.strip()==owner.IMAGE,'Docker image mismatch');need(not any(n.startswith(('btwn-b3-','btwn-b4-')) for n in owner.cmd('ps','-a','--format','{{.Names}}').stdout.splitlines()),'existing containers')
    def git(*a):return subprocess.check_output(['git','-C',str(root),*a],text=True,timeout=30).strip()
    need(Path(git('rev-parse','--show-toplevel')).resolve()==root,'Git root mismatch');exclude=Path(git('rev-parse','--path-format=absolute','--git-path','info/exclude'))
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8];target=root/'Development/Stage'/('B4_9B1_CACHE_R1_'+stamp);run=root/'Testing/Runs'/('B4_9B1_CACHE_R1_'+stamp)
    for p in (target,run):
        rel=p.relative_to(root).as_posix()
        with exclude.open('a',encoding='ascii') as f:f.write('\n/'+rel+'/\n')
        need(subprocess.run(['git','-C',str(root),'check-ignore','--no-index','-q','--',rel+'/probe']).returncode==0,'Git exclusion');p.mkdir(parents=True,exist_ok=False)
    say('CANDIDATE_DIRECTORY: '+str(target));say('TEST_DIRECTORY: '+str(run));shutil.copy2(__file__,run/'b4_9b1_cache_r1.py')
    b=target/'backend';shutil.copytree(b0,b)
    for k,v in PATCH.items():(b/k).write_bytes(base64.b64decode(v))
    built=manifest(b)
    need(built=={**original,**{k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in PATCH.items()}},'unexpected patch changes')
    (target/'candidate_manifest.json').write_text(json.dumps(built,indent=2));(target/'status.txt').write_text('B4.9B1 no-store candidate; not release-ready.\nV1_NO_GO\n');say('PASS: B4_9B1_CACHE_CANDIDATE_BUILT')
    sys.path.insert(0,str(b))
    # Inventory tracked code paths only; do not read secrets or export data.
    tracked=git('ls-files').splitlines()
    names=[x for x in tracked if (x.lower().endswith(('.js','.ts','.tsx','.jsx','.wxml','.wxss','.vue')) or any(t in x.lower() for t in ('nginx','caddy','traefik','docker-compose','compose.yaml','compose.yml'))) and not any(t in x.lower() for t in ('node_modules/','package-lock','/vendor/','.env','secret'))]
    (run/'client_proxy_inventory.json').write_text(json.dumps(names,indent=2))
    say('===== TRACKED CLIENT / PROXY SOURCE INVENTORY =====')
    for n in names:say(n)
    say('INVENTORY_COUNT: '+str(len(names)))
    report=dict(local_cache_policy_passed=False,mysql_tcp_cache_policy_passed=False,container_removed=False,source_unchanged=False,candidate_unchanged=False,production_migration_applied=False,proxy_configuration_verified=False,client_stale_response_protection_verified=False,strict_client_receipt_cutoff_verified=False,external_network_tested=False,release_status='V1_NO_GO')
    try:
        local_policy(b,run,site,vendor);report['local_cache_policy_passed']=True
        owner.test=lambda engine,backend,new:mysql_network(engine,b,f02.migrate,run,site,vendor)
        sys.argv=[str(r2/'run_mysql.py'),str(r2),str(site),str(vendor),str(run)];owner.main()
        report['mysql_tcp_cache_policy_passed']=json.loads((run/'result.json').read_text()).get('mysql_synthetic_passed') is True
    finally:
        if (run/'result.json').is_file():report['container_removed']=json.loads((run/'result.json').read_text()).get('container_removed') is True
        report['source_unchanged']=manifest(b0)==original and manifest(cli/'backend')==original_cli and manifest(r2/'backend')==baseline
        report['candidate_unchanged']=manifest(b)==built
        (run/'b4_9b1_result.json').write_text(json.dumps(report,indent=2));say(json.dumps(report,indent=2))
    need(all(report[k] for k in ('local_cache_policy_passed','mysql_tcp_cache_policy_passed','container_removed','source_unchanged','candidate_unchanged')),'B4.9B1 cache gate incomplete');say('PASS: B4_9B1_ORIGIN_CACHE_POLICY_GATE');say('G02_S2_P0_OPEN');say('V1_NO_GO')
if __name__=='__main__':
    try:main()
    except Exception as exc:
        for f in traceback.extract_tb(exc.__traceback__):print(f'TRACE_LOCATION: {Path(f.filename).name}:{f.lineno} in {f.name}',file=sys.stderr)
        print(str(exc) if isinstance(exc,RuntimeError) and str(exc).startswith('STOP:') else 'STOP: '+type(exc).__name__,file=sys.stderr);sys.exit(2)
