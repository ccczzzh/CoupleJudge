"""R1-derived parameterized diagnostic reference, not independently tested.
Caller owns firewall scoping/cleanup and protects private key. No sensitive data.
Usage: python tls_probe.py IP PORT PHONE_A PHONE_B CERT KEY CA
"""
import sys, ssl, time, threading, urllib.request, urllib.error
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import ipaddress
ip, port, a, b, cert, key, ca = sys.argv[1:]
if len({ip,a,b}) != 3 or any(ipaddress.ip_address(x).version != 4 for x in (ip,a,b)):
    raise ValueError("Distinct IPv4 addresses required")
allowed={a,b}
seen=set()
lock=threading.Lock()
context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
context.minimum_version=ssl.TLSVersion.TLSv1_2
context.load_cert_chain(cert,key)
class Server(ThreadingHTTPServer):
    daemon_threads=True
    def get_request(self):
        sock,address=super().get_request()
        try:
            if address[0] not in allowed|{ip}:
                raise OSError("Unauthorized source")
            sock.settimeout(3)
            return context.wrap_socket(sock,server_side=True),address
        except BaseException:
            sock.close()
            raise
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_GET(self):
        remote=self.client_address[0]
        phone=remote in allowed and self.path=="/health"
        local=remote==ip and self.path=="/local-check"
        if not (phone or local):
            self.send_error(403)
            return
        body=b"BTWN HTTPS TEST PASS"
        self.send_response(200)
        self.send_header("Content-Type","text/plain")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        self.wfile.flush()
        if phone:
            with lock:
                seen.add(remote)
                print("PASS: PHONE_"+("A" if remote==a else "B")+"_HTTPS_CONNECTED",flush=True)
server=Server((ip,int(port)),Handler)
worker=threading.Thread(target=server.serve_forever,daemon=True)
worker.start()
complete=False
try:
    url=f"https://{ip}:{port}"
    def opener(ctx):
        return urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPSHandler(context=ctx))
    trusted=ssl.create_default_context(cafile=ca)
    with opener(trusted).open(url+"/local-check",timeout=5) as r:
        if r.read()!=b"BTWN HTTPS TEST PASS":
            raise RuntimeError("Unexpected health response")
    print("PASS: LOCAL_VERIFIED_HTTPS",flush=True)
    try:
        opener(ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)).open(url+"/local-check",timeout=5)
    except urllib.error.URLError as e:
        if not isinstance(e.reason,ssl.SSLCertVerificationError): raise
    else: raise RuntimeError("Empty trust store accepted certificate")
    print("PASS: UNTRUSTED_CERTIFICATE_REJECTED",flush=True)
    print("READY: "+url+"/health",flush=True)
    deadline=time.monotonic()+600
    while time.monotonic()<deadline:
        with lock:
            complete=seen==allowed
        if complete: break
        time.sleep(.2)
    with lock: complete=seen==allowed
finally:
    server.shutdown()
    server.server_close()
    worker.join(timeout=5)
sys.exit(0 if complete else 1)
