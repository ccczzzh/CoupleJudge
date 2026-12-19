"""P0-26 hosted MySQL delta: fabricated inputs only, no network/DB/Docker/Actions."""
import base64
import copy
import hashlib
import json
import stat
import struct
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch
import authorization as a
import transport as tr
import targets as tg
import migration_branch as mb
from contextlib import nullcontext

def h(c):return c*64
def gh(c):return c*40
def sha(c):return "sha256:"+h(c)
RID="123456789"
NOW=1760000120
GEN=tr.Generation("/run/cj-p026/private.sock",1,2,3,4)
def env():
    return {"GITHUB_REPOSITORY":a.REPO,"GITHUB_EVENT_NAME":"workflow_dispatch","GITHUB_ACTOR":a.OWNER,
            "GITHUB_TRIGGERING_ACTOR":a.OWNER,"GITHUB_REF":a.REF,"GITHUB_RUN_ATTEMPT":"1",
            "GITHUB_WORKFLOW_REF":f"{a.REPO}/{a.WORKFLOW_PATH}@{a.REF}","GITHUB_WORKFLOW_SHA":gh("1"),
            "GITHUB_SHA":gh("2"),"GITHUB_RUN_ID":RID}
def ts(epoch):return a.dt.datetime.fromtimestamp(epoch,a.dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def fixture(plan=h("9")):
    e=env();wf=b"synthetic candidate workflow bytes only"
    api_data={"/contents/"+a.WORKFLOW_PATH+"?ref="+gh("1"):
         {"type":"file","path":a.WORKFLOW_PATH,"encoding":"base64","size":len(wf),
         "sha":hashlib.sha1(b"blob "+str(len(wf)).encode()+b"\0"+wf).hexdigest(),"content":base64.b64encode(wf).decode()}}
    def api(path):return copy.deepcopy(api_data[path])
    pins=a.runtime_pins(e,api=api,business_sha=gh("3"),image_manifest=sha("4"),image_config=a.IMAGE_CONFIG,
                        helper_manifest=sha("5"),helper_config=sha("6"),dependency_lock_sha256=h("7"),plan_sha256=plan)
    endpoint="/actions/runs/"+RID
    api_data[endpoint]={"id":int(RID),"run_attempt":1,"repository":{"full_name":a.REPO},"head_repository":{"full_name":a.REPO},
      "path":a.WORKFLOW_PATH,"event":"workflow_dispatch","head_branch":"main","head_sha":gh("2"),"actor":{"id":a.OWNER_ID},
      "triggering_actor":{"id":a.OWNER_ID},"status":"in_progress","created_at":ts(NOW-100)}
    def comment(i,when,body):
        return {"id":i,"created_at":ts(when),"updated_at":ts(when),"issue_url":f"https://api.github.com/repos/{a.REPO}/issues/999",
           "author_association":"OWNER","user":{"id":a.OWNER_ID,"login":a.OWNER},"body":body}
    body="PASS_SCOPED CJ_P026_HOSTED_MYSQL INDEPENDENT_SESSION_CONFIRMED SAME_ACCOUNT_REVIEW_NO_DEVELOPMENT_ATTESTED "+a.canonical(pins).decode()
    api_data["/issues/comments/11"]=comment(11,NOW-200,body)
    environment={"id":42,"name":a.ENVIRONMENT}
    g={"grant_id":12,"payload":{"pins":pins,"run_id":RID,"run_attempt":1,"review_id":11,"review_hash":a.digest(body.encode()),
       "review_time":NOW-200,"pending_run_url":f"https://github.com/{a.REPO}/actions/runs/{RID}/workflow",
       "pending_file_url":f"https://github.com/{a.REPO}/blob/{gh('1')}/{a.WORKFLOW_PATH}",
       "pending_attestation":"OWNER_VERIFIED_WAITING_WORKFLOW_IDENTITY_PROTECTION_AND_ZERO_COST","nonce":h("8"),
       "expires":NOW+1200,"pending_evidence":{"run_id":RID,"run_attempt":1,"execution_sha":gh("2"),"observed_at":NOW-60,
       "deployments":[{"environment":environment,"reviewers":[{"type":"User","reviewer":{"id":a.OWNER_ID,"login":a.OWNER}}]}]}}}
    def resign():
        d=a.digest(a.canonical(g["payload"]))
        api_data["/issues/comments/12"]=comment(12,NOW-40,"AUTHORIZE_CJ_P026_HOSTED_MYSQL ONCE "+d)
        api_data[endpoint+"/approvals"]=[{"state":"approved","environments":[environment],
             "user":{"id":a.OWNER_ID,"login":a.OWNER},"comment":"CJ_P026_APPROVE_GRANT 12 "+d}]
    resign()
    return e,pins,api_data,g,api,resign
def authorize(f):
    e,p,d,g,api,_=f
    return a.authorize(a.canonical(g),e,observed_pins=p,review_pr=999,api=api,now=NOW,monotonic_ns=1_000_000_000)

class AuthorizationTests(unittest.TestCase):
    def test_distinct_sha_and_exact_valid_receipt(self):
        f=fixture();r=authorize(f);self.assertNotEqual(r["workflow_sha"],r["execution_sha"]);self.assertEqual(r["attempt"],1)
    def test_pin_drift(self):
        for field,val in [("source_sha",gh("4")),("image_manifest",sha("8")),("helper_config",sha("9")),("plan_sha256",h("a")),
                          ("workflow_sha",gh("9")),("execution_sha",gh("9")),("dependency_lock_sha256",h("9")),("scope","marker-only")]:
            with self.subTest(field=field):
                f=fixture();f[3]["payload"]["pins"]=dict(f[1],**{field:val});f[-1]()
                with self.assertRaises(a.Hold):authorize(f)
    def test_attempt_actor_and_workflow_pin(self):
        for k,v in [("GITHUB_RUN_ATTEMPT","2"),("GITHUB_ACTOR","other"),("GITHUB_TRIGGERING_ACTOR","other"),("GITHUB_WORKFLOW_SHA",gh("9"))]:
            with self.subTest(k=k):
                f=fixture();f[0][k]=v
                with self.assertRaises(a.Hold):authorize(f)
    def test_wrong_approval_and_time(self):
        for typ in ("approval","pending_age","prior_review","expired","old_scope","edited_receipt","wrong_blob"):
            with self.subTest(typ=typ):
                f=fixture();p=f[3]["payload"];d=f[2];endpoint="/actions/runs/"+RID
                if typ=="approval":d[endpoint+"/approvals"][0]["comment"]="wrong"
                elif typ=="pending_age":p["pending_evidence"]["observed_at"]=NOW-400;f[-1]()
                elif typ=="prior_review":p["review_id"]=12;f[-1]()
                elif typ=="expired":p["expires"]=NOW+1;f[-1]()
                elif typ=="old_scope":d["/issues/comments/12"]["body"]="AUTHORIZE_CJ_P026_HOSTED_TRANSPORT ONCE "+h("1")
                elif typ=="edited_receipt":d["/issues/comments/12"]["updated_at"]=ts(NOW-20)
                else:d["/contents/"+a.WORKFLOW_PATH+"?ref="+gh("1")]["sha"]=gh("5")
                with self.assertRaises(a.Hold):authorize(f)
    def test_duplicate_json(self):
        f=fixture()
        with self.assertRaises(a.Hold):
            a.authorize(b'{"grant_id":1,"grant_id":2}',f[0],observed_pins=f[1],review_pr=999,api=f[4],now=NOW,monotonic_ns=1)
    def test_consumption_exclusive_temp_only(self):
        r=authorize(fixture())
        with tempfile.TemporaryDirectory() as d:
            lease=a.consume_verified(r,Path(d),now=NOW,monotonic_ns=1_000_000_000)
            self.assertTrue(lease["consumed"])
            with self.assertRaises(a.Hold):a.consume_verified(r,Path(d),now=NOW,monotonic_ns=1_000_000_000)
            self.assertEqual(len(list(Path(d).iterdir())),1)

class FakeSocket:
    def __init__(self,response=b"",peer=(3,0,0),loss=False):
        self.data=bytearray(response);self.peer=peer;self.loss=loss;self.sends=[];self.closed=False
    def settimeout(self,x):assert x>0
    def connect(self,path):self.path=path
    def getsockopt(self,*_):return struct.pack("3i",*self.peer)
    def sendall(self,data):
        self.sends.append(data)
        if self.loss:raise OSError("synthetic loss")
    def recv(self,n):
        a=bytes(self.data[:min(n,7)]);del self.data[:len(a)];return a
    def close(self):self.closed=True
def st(ino=2):return NS(st_mode=stat.S_IFSOCK,st_dev=1,st_ino=ino)
def response(body):return b"HTTP/1.1 200 OK\r\nContent-Length: "+str(len(body)).encode()+b"\r\n\r\n"+body
def frame(kind,x):return bytes([kind])+b"\0"*3+len(x).to_bytes(4,"big")+x
def stream(data):return b"HTTP/1.1 200 OK\r\nContent-Type: application/vnd.docker.multiplexed-stream\r\n\r\n"+data
def make_tx(ops,sockets):
    p=tr.plan_hash(ops);calls=[]
    def conn(gen,deadline):
        s=sockets[len(calls)];calls.append((gen,deadline))
        return tr.open_peer(gen,lstat=lambda _:st(),process_start=lambda _:4,socket_factory=lambda *_:s,deadline=deadline,clock=lambda:1)
    return tr.BoundTransport(GEN,ops,{"run_id":RID,"plan_sha256":p,"attempt":1,"consumed":True,"deadline":10},conn,lambda:1),calls
GET=tr.Operation("info","GET","/info",b"",200,"observe")

class TransportTests(unittest.TestCase):
    def test_exact_request_and_response(self):
        s=FakeSocket(response(b'{}'));tx,c=make_tx([GET],[s])
        self.assertEqual(tx.step("info"),b"{}");self.assertEqual(len(s.sends),1);self.assertTrue(s.closed)
    def test_peer_generation_rejection_before_send(self):
        for typ in ("pid","uid","inode","start","replace_after_connect"):
            with self.subTest(typ=typ):
                s=FakeSocket(peer=(99,0,0) if typ=="pid" else ((3,99,0) if typ=="uid" else (3,0,0)))
                n=[0]
                def ls(_):
                    n[0]+=1
                    return st(99 if typ=="inode" or typ=="replace_after_connect" and n[0]>1 else 2)
                with self.assertRaises(a.Hold):
                    tr.open_peer(GEN,lstat=ls,process_start=lambda _:99 if typ=="start" else 4,
                                 socket_factory=lambda *_:s,deadline=10,clock=lambda:1)
                self.assertEqual(s.sends,[])
    def test_send_loss_is_terminal(self):
        s=FakeSocket(loss=True);tx,c=make_tx([GET],[s])
        with self.assertRaises(OSError):tx.step("info")
        self.assertEqual(tx.outcome,"UNKNOWN_NO_RETRY")
        with self.assertRaises(a.Hold):tx.step("info")
        self.assertEqual(len(c),1);self.assertEqual(len(s.sends),1)
    def test_framing_failure_is_terminal(self):
        for raw in (b"HTTP/1.1 500 Fail\r\n\r\n",b"HTTP/1.1 200 OK\r\nContent-Length: 10\r\n\r\nx",
                    b"HTTP/1.1 200 OK\r\nContent-Length: 1\r\nContent-Length: 1\r\n\r\nx",
                    response(b"x")+b"trailing",b"HTTP/1.1 200 OK\r\nContent-Length: 99999999\r\n\r\n"):
            with self.subTest(raw=raw[:40]):
                tx,_=make_tx([GET],[FakeSocket(raw)])
                with self.assertRaises(a.Hold):tx.step("info")
                self.assertTrue(tx.closed)
    def test_bounded_chunked(self):
        tx,_=make_tx([GET],[FakeSocket(b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n2\r\n{}\r\n0\r\n\r\n")])
        self.assertEqual(tx.step("info"),b"{}")
    def test_exec_unreachable_even_with_bound_slot_and_exact_plan(self):
        for path,method,body,status,streamed in (
                ("/containers/@S_HELPER@/exec","POST",a.canonical({"Cmd":["/review/helper"]}),201,False),
                ("/containers/@S@/exec","POST",a.canonical({"Cmd":["/review/helper"]}),201,False),
                ("/exec/@EXEC_0009@/start","POST",b'{"Detach":false,"Tty":false}',200,True),
                ("/exec/@EXEC_0009@/json","GET",b"",200,False)):
            for phase in ("observe","migrate_0009","verify"):
                with self.subTest(path=path,phase=phase):
                    op=tr.Operation("exec",method,path,body,status,phase,streamed)
                    digest=tr.plan_hash([op])
                    slots=tr.IdentitySlots(GEN,RID,digest)
                    for slot,ident in (("S",h("a")),("S_HELPER",h("b"))):
                        slots.bind(slot,ident,{"id":ident,"slot":slot,"engine":GEN,
                                  "run_id":RID,"plan_sha256":digest,"ownership_verified":True})
                    calls=[]
                    with self.assertRaises(a.Hold):
                        tr.BoundTransport(GEN,[op],{"run_id":RID,"plan_sha256":digest,"attempt":1,
                            "consumed":True,"deadline":10},lambda *_:calls.append(True),lambda:1,slots)
                    self.assertEqual(calls,[])
        tx,c=make_tx([GET],[FakeSocket()])
        with self.assertRaises(a.Hold):tx.exec_result("start","inspect",h("a"))
        self.assertTrue(tx.closed)
        self.assertEqual(c,[])
    def test_reader_stream_parser_retained_offline_only(self):
        op=tr.Operation("start","POST","/exec/"+h("a")+"/start",b"",200,"verify",True)
        raw=stream(frame(1,b"abc")+frame(2,b"err")+frame(1,b"def"))
        self.assertEqual(tr.Reader(FakeSocket(raw),10,lambda:1).response(op),(b"abcdef",b"err"))
        for bad in (stream(frame(3,b"bad")),stream(b"\x01\0\0\0"+(999999).to_bytes(4,"big"))):
            with self.assertRaises(a.Hold):tr.Reader(FakeSocket(bad),10,lambda:1).response(op)
    def test_nonzero_exec_exit_retains_evidence_and_blocks_next_operation(self):
        for code in (1,7,255):
            with self.subTest(code=code):
                sock=FakeSocket(response(b'{}'));tx,calls=make_tx([GET],[sock])
                row=a.canonical({"ID":h("a"),"Running":False,"ExitCode":code})
                with self.assertRaisesRegex(a.Hold,"nonzero Exec"):
                    tx._finish_exec(h("a"),b"partial output",b"error",row)
                self.assertEqual(tx.exec_evidence,(b"partial output",b"error",code))
                self.assertEqual(tx.outcome,"EXEC_FAILED_NO_RETRY")
                self.assertTrue(tx.closed)
                # Even the next valid observation cannot dispatch.
                with self.assertRaises(a.Hold):tx.step("info")
                # Model a future allowlisted write in an isolated fixture only.
                # Patch both allowlists so the closed-state check is independently tested.
                write=tr.Operation("write","POST","/containers/"+h("b")+"/start",b"",204,"create")
                with patch.object(tr,"_permitted_template",return_value=True), patch.object(tr,"_permitted",return_value=True):
                    pending=FakeSocket(response(b""));writer,write_calls=make_tx([write],[pending])
                    with self.assertRaisesRegex(a.Hold,"nonzero Exec"):
                        writer._finish_exec(h("a"),b"partial output",b"error",row)
                    with self.assertRaisesRegex(a.Hold,"transport closed"):
                        writer.step("write")
                    self.assertEqual(write_calls,[])
                    self.assertEqual(pending.sends,[])
                with self.assertRaises(a.Hold):
                    tx._finish_exec(h("a"),b"",b"",a.canonical({"ID":h("a"),"Running":False,"ExitCode":0}))
                self.assertEqual(tx.exec_evidence,(b"partial output",b"error",code))
                self.assertEqual(tx.outcome,"EXEC_FAILED_NO_RETRY")
                self.assertEqual(sock.sends,[])
                self.assertEqual(calls,[])
    def test_exec_exit_zero_and_invalid_status_offline_only(self):
        row={"ID":h("a"),"Running":False,"ExitCode":0}
        tx,calls=make_tx([GET],[])
        self.assertEqual(tx._finish_exec(h("a"),b"ok",b"",a.canonical(row)),(b"ok",b"",0))
        self.assertEqual(tx.outcome,"NOT_SENT")
        self.assertEqual(calls,[])
        for bad in (dict(row,ID=h("b")),dict(row,Running=True),dict(row,ExitCode=True),
                    dict(row,ExitCode=-1),dict(row,ExitCode=256),dict(row,ExitCode=None)):
            with self.subTest(row=bad):
                tx,calls=make_tx([GET],[])
                with self.assertRaises(a.Hold):
                    tx._finish_exec(h("a"),b"",b"",a.canonical(bad))
                self.assertTrue(tx.closed)
                with self.assertRaises(a.Hold):tx.step("info")
                self.assertEqual(calls,[])
    def test_exec_start_requires_http_200(self):
        for status in (201,204):
            op=tr.Operation("start","POST","/exec/"+h("a")+"/start",b"",status,"verify",True)
            raw=stream(frame(1,b"abc")).replace(b"200 OK",str(status).encode()+b" Other",1)
            with self.assertRaises(a.Hold):
                tr.Reader(FakeSocket(raw),10,lambda:1).response(op)
    def test_literal_resource_and_mutation_rejected_before_connector(self):
        for method,path,body,status,phase in (
                ("GET","/containers/"+h("a")+"/json",b"",200,"observe"),
                ("GET","/containers/json?all=1",b"",200,"observe"),
                ("GET","/volumes/cj-p026-"+RID+"-s",b"",200,"observe"),
                ("GET","/images/"+sha("a")+"/json",b"",200,"observe"),
                ("POST","/volumes/create",b'{}',201,"create"),
                ("POST","/containers/create?name=cj-p026-"+RID+"-s",b'{}',201,"create"),
                ("POST","/containers/@S@/start",b"",204,"create"),
                ("DELETE","/containers/@T@",b"",204,"cleanup"),
                ("GET","/containers/@T@/json",b"",200,"migrate_0010"),
                ("GET","/containers/@S@/json",b'{}',200,"observe")):
            with self.subTest(method=method,path=path,phase=phase):
                op=tr.Operation("blocked",method,path,body,status,phase)
                s=FakeSocket()
                with self.assertRaises(a.Hold):make_tx([op],[s])
                self.assertEqual(s.sends,[])
    def test_plan_order_and_allowlist(self):
        for op in (tr.Operation("pull","POST","/images/create",b"{}",200,"create"),
                   tr.Operation("bad","POST","/containers/create?name=cj-p026-x",a.canonical({"Image":sha("1"),"HostConfig":{"NetworkMode":"host"}}),201,"create"),
                   tr.Operation("delete","DELETE","/containers/"+h("1"),b"",204,"observe")):
            with self.subTest(op=op.name):
                with self.assertRaises(a.Hold):make_tx([op],[])
        tx,c=make_tx([GET],[])
        with self.assertRaises(a.Hold):tx.step("wrong")
        self.assertEqual(c,[])
    def test_plan_binding_and_expiry(self):
        with self.assertRaises(a.Hold):tr.BoundTransport(GEN,[GET],{"run_id":RID,"plan_sha256":h("a"),"attempt":1,"consumed":True,"deadline":9},lambda *_:None,lambda:1)
        tx,c=make_tx([GET],[]);tx.clock=lambda:11
        with self.assertRaises(a.Hold):tx.step("info")
        self.assertEqual(c,[])
    def test_grant_bound_template_and_write_once_slot(self):
        op=tr.Operation("inspect","GET","/containers/@S@/json",b"",200,"observe")
        digest=tr.plan_hash([op])
        slots=tr.IdentitySlots(GEN,RID,digest)
        s=FakeSocket(response(b'{}'));calls=[]
        def conn(g,d):
            calls.append(g)
            return tr.open_peer(g,lstat=lambda _:st(),process_start=lambda _:4,socket_factory=lambda *_:s,deadline=d,clock=lambda:1)
        lease={"run_id":RID,"plan_sha256":tr.plan_hash([op]),"attempt":1,"consumed":True,"deadline":10}
        # Separate invalid fixture; never reuse a failed transport.
        invalid=tr.BoundTransport(GEN,[op],lease,conn,lambda:1,tr.IdentitySlots(GEN,RID,digest))
        with self.assertRaises(a.Hold):invalid.step("inspect")
        self.assertEqual(calls,[])
        ident=h("a");w={"id":ident,"slot":"S","engine":GEN,"run_id":RID,"plan_sha256":digest,"ownership_verified":True}
        slots.bind("S",ident,w)
        with self.assertRaises(a.Hold):slots.bind("S",h("b"),dict(w,id=h("b")))
        with self.assertRaises(a.Hold):slots.bind("T",ident,dict(w,slot="T"))
        tx=tr.BoundTransport(GEN,[op],lease,conn,lambda:1,slots)
        self.assertEqual(tx.step("inspect"),b"{}")
        self.assertIn(("GET "+tr.API+"/containers/"+ident+"/json").encode(),s.sends[0])
    def test_slot_run_plan_and_daemon_drift_before_send(self):
        op=tr.Operation("inspect","GET","/containers/@T_HELPER@/json",b"",200,"observe")
        digest=tr.plan_hash([op])
        lease={"run_id":RID,"plan_sha256":digest,"attempt":1,"consumed":True,"deadline":10}
        slots=tr.IdentitySlots(GEN,RID,digest)
        witness={"id":h("a"),"slot":"T_HELPER","engine":GEN,"run_id":RID,
                 "plan_sha256":digest,"ownership_verified":True}
        for field,value in (("run_id","999"),("plan_sha256",h("b")),("engine",tr.Generation(GEN.path,1,9,3,4)),
                            ("slot","S_HELPER"),("ownership_verified",False)):
            with self.subTest(field=field):
                with self.assertRaises(a.Hold):slots.bind("T_HELPER",h("a"),dict(witness,**{field:value}))
        slots.bind("T_HELPER",h("a"),witness)
        s=FakeSocket(response(b'{}'));calls=[]
        def conn(*_):
            calls.append(True)
            return s
        for changed in (dict(lease,run_id="999"),dict(lease,plan_sha256=h("b"))):
            with self.assertRaises(a.Hold):tr.BoundTransport(GEN,[op],changed,conn,lambda:1,slots)
        self.assertEqual(calls,[])
        tx=tr.BoundTransport(GEN,[op],lease,conn,lambda:1,slots)
        slots.run_id="999"
        with self.assertRaises(a.Hold):tx.step("inspect")
        self.assertEqual(calls,[])
        self.assertTrue(tx.closed)
    def test_no_live_entry(self):
        for mod in (a,tr,tg,mb):
            with self.assertRaises(a.Hold):mod.activate_live()

def target(role):
    s=role=="S";return tg.Target(role,RID,h("1" if s else "2"),h("3" if s else "4"),
      "cj-p026-"+RID+"-"+role.lower(),h("5" if s else "6"),"1:11" if s else "1:22",
      "11111111-1111-1111-1111-111111111111" if s else "22222222-2222-2222-2222-222222222222",
      sha("4"),a.IMAGE_CONFIG,h("7" if s else "8"),sha("5"),sha("6"))
def obs(t):
    d={k:getattr(t,k) for k in ("container_id","generation","volume","volume_identity","namespace","server_uuid","image_manifest",
       "image_config","helper_id","helper_manifest","helper_config")}
    return dict(d,label=f"cj.p026.run={RID}:{t.role}",helper_namespace=t.namespace,network_mode="none",
      published_ports={},network_count=1,mounts=[{"type":"volume","name":t.volume,"destination":"/var/lib/mysql","rw":True}],
      helper_mounts=[{"type":"source","destination":"/cj-input","rw":False}],privileged=False,helper_privileged=False,
      helper_user=1000,helper_socket_mounted=False,restart_policy="no",helper_restart_policy="no",
      sql_positive=True,denied={x:True for x in tg.DENIES},version="8.0.46",engine="InnoDB",charset="utf8mb4",
      db_collation="utf8mb4_0900_bin",column_collation="utf8mb4_bin",sql_mode="STRICT_TRANS_TABLES",fk=1,
      isolation="READ-COMMITTED",database=tg.DB,user=tg.USER)
def targets_fixture():
    f=fixture();s,t=target("S"),target("T");p=tg.verify_pair(s,t,obs(s),obs(t),f[1],RID)
    lease=dict(authorize(f),consumed=True)
    return f,s,t,p,lease
KEY=b"synthetic-only-test-key-32-bytes!".ljust(32,b"x")[:32]
class FakeConnection:
    def __init__(self,t):
        self.engine=NS(url=NS(drivername="mysql+pymysql",host="127.0.0.1",port=3306,database=tg.DB,username=tg.USER,query={"charset":"utf8mb4"}))
        self.dialect=NS(name="mysql");self.info={};self.rollbacks=0;self.calls=0
        self.result=("8.0.46",tg.DB,"utf8mb4_0900_bin","STRICT_TRANS_TABLES",1,t.server_uuid,"READ-COMMITTED",tg.USER+"@localhost")
    def exec_driver_sql(self,sql):
        self.calls+=1;return NS(one=lambda:self.result)
    def rollback(self):self.rollbacks+=1

def inspect_fixture(t):
    label={"cj.p026.run":f"{RID}:{t.role}"}
    def container(i,image,mode,mount,user,networks):
        return {"Id":i,"Image":image,"Created":"synthetic-created-"+i[0],
                "Config":{"Labels":label,"User":user},"State":{"Running":True,"StartedAt":"synthetic-started"},
                "HostConfig":{"NetworkMode":mode,"Privileged":False,"PublishAllPorts":False,"PortBindings":{},"Binds":None,"RestartPolicy":{"Name":"no"}},
                "NetworkSettings":{"Ports":{},"Networks":networks},"Mounts":[mount]}
    db=container(t.container_id,t.image_config,"none",{"Type":"volume","Name":t.volume,"Destination":"/var/lib/mysql","RW":True},"",{"none":{}})
    helper=container(t.helper_id,t.helper_config,"container:"+t.container_id,{"Type":"volume","Name":f"cj-p026-{RID}-source","Destination":"/cj-input","RW":False},"1000",{})
    vol={"Name":t.volume,"Driver":"local","Scope":"local","Labels":label,"Options":{},"CreatedAt":"synthetic-created"}
    probe=dict(obs(t),engine_generation=h("a"))
    return dict(role=t.role,run_id=RID,daemon_generation=h("a"),db=db,helper=helper,volume=vol,
                db_image={"Id":t.image_config,"Os":"linux","Architecture":"amd64"},
                helper_image={"Id":t.helper_config,"Os":"linux","Architecture":"amd64"},probe=probe)

class TargetTests(unittest.TestCase):
    def test_inspect_projection_and_pair(self):
        f,s,t,p,l=targets_fixture()
        a1,o1=tg.project_engine_target(**inspect_fixture(s));a2,o2=tg.project_engine_target(**inspect_fixture(t))
        self.assertEqual(tg.verify_pair(a1,a2,o1,o2,f[1],RID).source.container_id,s.container_id)
    def test_inspect_projection_rejects_real_shape_drift(self):
        for kind in ("port","network","mount","helper","image","volume","probe"):
            with self.subTest(kind=kind):
                x=inspect_fixture(target("S"))
                if kind=="port":x["db"]["NetworkSettings"]["Ports"]={"3306/tcp":[{"HostIp":"127.0.0.1","HostPort":"3306"}]}
                elif kind=="network":x["db"]["HostConfig"]["NetworkMode"]="bridge"
                elif kind=="mount":x["helper"]["Mounts"][0]["RW"]=True
                elif kind=="helper":x["helper"]["HostConfig"]["NetworkMode"]="container:"+h("f")
                elif kind=="image":x["db_image"]["Architecture"]="arm64"
                elif kind=="volume":x["volume"]["Name"]="wrong"
                else:x["probe"]["engine_generation"]=h("f")
                with self.assertRaises(a.Hold):tg.project_engine_target(**x)
    def test_pair_and_proof_positive(self):
        f,s,t,p,l=targets_fixture();raw=tg.make_proof(p,s,l,gh("3"),h("b"),"0009",now=NOW,key=KEY,fence=tg.PhaseFence(p))
        proof=tg.verify_proof(raw,KEY,target=s,lease=l,source_sha=gh("3"),backend_sha256=h("b"),
                              phase="0009",namespace=s.namespace,now=NOW)
        self.assertEqual(proof["target"]["container_id"],s.container_id)
        self.assertEqual(proof["phase"],"0009")

    def test_target_session_denied_before_touching_connection(self):
        class UntouchableConnection:
            def __getattribute__(self,name):
                raise AssertionError("candidate touched connection: "+name)

        f,s,t,p,l=targets_fixture()
        fence=tg.PhaseFence(p)
        proof_s=tg.make_proof(p,s,l,gh("3"),h("b"),"0009",now=NOW,key=KEY,fence=fence)
        fence.confirm_restore(restore_witness(s,t))
        proof_t=tg.make_proof(p,t,l,gh("3"),h("b"),"0010",now=NOW,key=KEY,fence=fence)
        for target,phase,raw in ((s,"0009",proof_s),(t,"0010",proof_t)):
            with self.subTest(phase=phase):
                # Prove the supplied proof is structurally valid before exercising the SQL gate.
                self.assertEqual(tg.verify_proof(raw,KEY,target=target,lease=l,source_sha=gh("3"),
                    backend_sha256=h("b"),phase=phase,namespace=target.namespace,now=NOW)["phase"],phase)
                with self.assertRaisesRegex(a.Hold,"SQL SESSION HOLD"):
                    tg.HostedSyntheticProof().verify_and_mark(UntouchableConnection(),raw=raw,key=KEY,
                        target=target,lease=l,source_sha=gh("3"),backend_sha256=h("b"),
                        phase=phase,namespace=target.namespace,now=NOW)

    def test_scope_and_isolation_negative(self):
        f,s,t,p,l=targets_fixture()
        for key,value in [("network_mode","bridge"),("published_ports",{"3306/tcp":[]}),("helper_socket_mounted",True),
                          ("helper_namespace","3:99"),("helper_user",0),("denied",{"dns":True}),("sql_positive",False),
                          ("fk",0),("version","8.0.45"),("privileged",True),("image_config",sha("f")),("restart_policy","always")]:
            with self.subTest(key=key):
                with self.assertRaises(a.Hold):tg.verify_pair(s,t,dict(obs(s),**{key:value}),obs(t),f[1],RID)
    def test_same_resource_refused(self):
        from dataclasses import replace
        f,s,t,p,l=targets_fixture()
        for attr in ("container_id","generation","volume_identity","namespace","server_uuid","helper_id"):
            with self.subTest(attr=attr):
                bad=replace(t,**{attr:getattr(s,attr)})
                with self.assertRaises(a.Hold):tg.verify_pair(s,bad,obs(s),obs(bad),f[1],RID)
    def test_proof_tamper_wrong_target_phase_namespace_expiry(self):
        f,s,t,p,l=targets_fixture();raw=tg.make_proof(p,s,l,gh("3"),h("b"),"0009",now=NOW,key=KEY,fence=tg.PhaseFence(p))
        for kind in ("mac","target","phase","ns","expiry","sha","wrong_key"):
            with self.subTest(kind=kind):
                kwargs=dict(raw=raw,key=KEY,target=s,lease=l,source_sha=gh("3"),backend_sha256=h("b"),phase="0009",namespace=s.namespace,now=NOW)
                if kind=="mac":kwargs["raw"]=a.canonical(dict(json.loads(raw),mac=h("0")))
                elif kind=="target":kwargs["target"]=t
                elif kind=="phase":kwargs["phase"]="0010"
                elif kind=="ns":kwargs["namespace"]="3:99"
                elif kind=="expiry":kwargs["now"]=l["expires"]
                elif kind=="sha":kwargs["source_sha"]=gh("4")
                else:kwargs["key"]=b"x"*32
                with self.assertRaises(a.Hold):tg.verify_proof(**kwargs)

def restore_witness(s,t):
    return {"source_id":s.container_id,"restore_id":t.container_id,"source_uuid":s.server_uuid,"restore_uuid":t.server_uuid,
            "source_revision":"0009_g01_unlink_lifecycle","restore_revision":"0009_g01_unlink_lifecycle",
            "backup_sha256":h("a"),"restored_backup_sha256":h("a"),"source_schema_sha256":h("b"),"restore_schema_sha256":h("b"),
            "source_rows_sha256":h("c"),"restore_rows_sha256":h("c"),"source_triggers_sha256":h("d"),"restore_triggers_sha256":h("d"),
            "source_consistent":True,"restore_verified":True,"source_unchanged":True,"four_triggers_verified":True}

class PhaseFenceTests(unittest.TestCase):
    def test_0010_requires_independent_restore_and_single_issue(self):
        f,s,t,p,l=targets_fixture();fence=tg.PhaseFence(p)
        with self.assertRaises(a.Hold):tg.make_proof(p,t,l,gh("3"),h("b"),"0010",now=NOW,key=KEY,fence=fence)
        tg.make_proof(p,s,l,gh("3"),h("b"),"0009",now=NOW,key=KEY,fence=fence)
        with self.assertRaises(a.Hold):tg.make_proof(p,s,l,gh("3"),h("b"),"0009",now=NOW,key=KEY,fence=fence)
        w=restore_witness(s,t)
        for k,v in (("restore_id",s.container_id),("restore_rows_sha256",h("9")),("four_triggers_verified",False)):
            with self.subTest(k=k):
                with self.assertRaises(a.Hold):fence.confirm_restore(dict(w,**{k:v}))
        fence.confirm_restore(w)
        tg.make_proof(p,t,l,gh("3"),h("b"),"0010",now=NOW,key=KEY,fence=fence)
        with self.assertRaises(a.Hold):tg.make_proof(p,t,l,gh("3"),h("b"),"0010",now=NOW,key=KEY,fence=fence)

class MigrationBranchTests(unittest.TestCase):
    def test_direct_migration_with_caller_signed_proof_is_blocked(self):
        f,s,t,p,l=targets_fixture()
        fence=tg.PhaseFence(p)
        proof_s=tg.make_proof(p,s,l,gh("3"),h("b"),"0009",now=NOW,key=KEY,fence=fence)
        fence.confirm_restore(restore_witness(s,t))
        proof_t=tg.make_proof(p,t,l,gh("3"),h("b"),"0010",now=NOW,key=KEY,fence=fence)
        for target,phase,revision,raw in ((s,"0009",None,proof_s),
                          (t,"0010","0009_g01_unlink_lifecycle",proof_t)):
            with self.subTest(phase=phase):
                c=FakeConnection(target);calls=[]
                cx=NS(is_offline_mode=lambda:calls.append("mode"),
                      configure=lambda **kw:calls.append("configure"),
                      begin_transaction=lambda:calls.append("begin"),
                      run_migrations=lambda:calls.append("migrate"))
                with self.assertRaisesRegex(a.Hold,"MIGRATION HOLD"):
                    mb.run_hosted_branch(context=cx,connection=c,target_metadata=None,raw=raw,key=KEY,
                        target=target,lease=l,source_sha=gh("3"),backend_sha256=h("b"),phase=phase,
                        namespace=target.namespace,now=NOW,current_revision=revision,
                        proof_guard=tg.HostedSyntheticProof())
                self.assertEqual(calls,[])
                self.assertEqual(c.calls,0)
                self.assertEqual(c.rollbacks,0)
                self.assertEqual(c.info,{})
    def test_migration_denied_before_touching_any_caller_object(self):
        args=dict(context=None,connection=None,target_metadata=None,raw=None,key=None,target=None,
                  lease=None,source_sha=None,backend_sha256=None,phase=None,namespace=None,
                  now=None,current_revision=None,proof_guard=None)
        with self.assertRaisesRegex(a.Hold,"MIGRATION HOLD"):
            mb.run_hosted_branch(**args)

if __name__=="__main__":
    unittest.main(verbosity=2)
