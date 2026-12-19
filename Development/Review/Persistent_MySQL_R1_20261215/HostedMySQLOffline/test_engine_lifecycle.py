"""Incremental fixture transcript tests; all POST/DELETE responses are in-memory."""
from copy import deepcopy
import socket
import unittest
from unittest.mock import patch
import authorization as a
import engine_lifecycle as el
from controller_helper import SLOTS,PLAN
from test_controller_helper import Harness
from test_offline import GEN,RID,NOW,h

def http(status,body=None):
    raw=b"" if body is None else a.canonical(body)
    return f"HTTP/1.1 {status} Fixture\r\nContent-Length: {len(raw)}\r\n\r\n".encode()+raw

class Scenario:
    def __init__(self):
        self.h=Harness();self.rows=[];self.clock=lambda:self.h.clock
        self.env,self.pins,_,self.grant,self.api,_=self.h.f
        self.vol={r:{"Name":el.volume_name(RID,r),"Driver":"local","Scope":"local",
                    "Labels":el.volume_labels(RID,r),"Options":{},"CreatedAt":"fixture-volume-"+r} for r in ("S","T","source")}
        intents={s:el.allocation_intent(RID,s,self.h.rows[s]["Image"]) for s in SLOTS}
        self.ids={s:self.h.rows[s]["Id"] for s in SLOTS}
        def add(name,method,path,status,body=None,payload=None):
            self.rows.append((el._op(name,method,path,status,payload),http(status,body)))
        for role in ("db","helper"):
            config=self.pins["image_config" if role=="db" else "helper_config"]
            manifest=self.pins["image_manifest" if role=="db" else "helper_manifest"]
            add("image-"+role,"GET","/images/"+config+"/json",200,dict(Id=config,Os="linux",Architecture="amd64",RepoDigests=["fixture/image@"+manifest]))
        for r in ("S","T","source"):add("absent-volume-"+r,"GET","/volumes/"+self.vol[r]["Name"],404,{"message":"not found"})
        for s in SLOTS:add("absent-"+s,"GET","/containers/"+intents[s]["name"]+"/json",404,{"message":"not found"})
        for r in ("S","T","source"):
            v=self.vol[r]
            add("create-volume-"+r,"POST","/volumes/create",201,v,dict(Name=v["Name"],Driver="local",DriverOpts={},Labels=v["Labels"]))
            add("inspect-volume-"+r,"GET","/volumes/"+v["Name"],200,v)
        self.stopped={}
        for s in SLOTS:
            i=intents[s];row=self.h.rows[s];row["Config"]["Labels"]["cj.p026.lifecycle"]="offline-candidate"
            row["HostConfig"]["SecurityOpt"]=["no-new-privileges"];row["State"]["Status"]="running"
            created=deepcopy(row);created["State"]=dict(Running=False,Status="created",StartedAt="")
            stopped=deepcopy(row);stopped["State"].update(Running=False,Status="exited");self.stopped[s]=stopped
            path="/containers/"+self.ids[s]
            add("create-"+s,"POST","/containers/create?name="+i["name"],201,{"Id":self.ids[s],"Warnings":[]},
                el.container_body(i,self.ids[s[0]] if i["read_only"] else None))
            add("created-"+s,"GET",path+"/json",200,created)
            add("start-"+s,"POST",path+"/start",204)
            add("started-"+s,"GET",path+"/json",200,row)
        from transport import Operation
        for s in SLOTS:self.rows.append((Operation(s,"GET","/containers/"+self.ids[s]+"/json",b"",200,"observe"),http(200,self.h.rows[s])))
        for r in ("S","T"):add("collect-volume-"+r,"GET","/volumes/"+self.vol[r]["Name"],200,self.vol[r])
        for s in reversed(SLOTS):
            path="/containers/"+self.ids[s]
            add("cleanup-check-"+s,"GET",path+"/json",200,self.h.rows[s])
            add("stop-"+s,"POST",path+"/stop?t=10",204)
            add("stopped-"+s,"GET",path+"/json",200,self.stopped[s])
            add("delete-"+s,"DELETE",path+"?v=false&force=false",204)
            add("removed-"+s,"GET",path+"/json",404,{"message":"not found"})
    def mutate(self,name,body,status=None):
        i=next(i for i,(op,_) in enumerate(self.rows) if op.name==name)
        op,_=self.rows[i];self.rows[i]=(op,http(op.status if status is None else status,body))
    def run(self):
        self.io=el.Transcript(GEN,self.rows,self.clock,2000)
        return el.run_offline_engine(transcript=self.io,generation=GEN,pins=self.pins,env=self.env,
            probe=lambda r:self.h.details[r]["probe"],grant_bytes=a.canonical(self.grant),
            api=self.api,review_pr=999,phase_receipt=self.h.receipt,restore_receipt=self.h.restore,
            backend_bytes=b"synthetic backend",backend_sha256=a.digest(b"synthetic backend"),
            now=lambda:self.h.time,clock=self.clock)

class EngineLifecycleTests(unittest.TestCase):
    def test_full_offline_path_and_reverse_cleanup(self):
        x=Scenario()
        with patch.object(socket.socket,"connect",side_effect=AssertionError("real connect prohibited")) as launch:
            r=x.run()
        self.assertEqual(r["container_cleanup"],"SYNTHETIC_4_OF_4")
        self.assertEqual(r["volumes"],"PRESERVED_PENDING_EXCLUSIVE_OWNERSHIP")
        self.assertEqual(x.h.calls,["0009","restore","0010"])
        self.assertEqual([s for s in x.io.log if s.startswith("delete-")],["delete-"+s for s in reversed(SLOTS)])
        self.assertEqual(x.io.pos,len(x.rows));self.assertTrue(x.io.closed)
        # All actual socket constructors in this test are PR143 AF_UNIX local IPC, not Engine.
        launch.assert_not_called()
    def test_invalid_authorization_before_any_resource(self):
        x=Scenario();x.grant["payload"]["run_attempt"]=2
        with self.assertRaises(a.Hold):x.run()
        self.assertEqual(x.io.log,[]);self.assertTrue(x.io.closed)
    def test_mismatched_transcript_deadline_stops_before_resource(self):
        x=Scenario()
        original=el.Transcript
        # Exact type remains enforced; construct a shorter transcript directly.
        io=original(GEN,x.rows,x.clock,100)
        with self.assertRaises(a.Hold):
            el.run_offline_engine(transcript=io,generation=GEN,pins=x.pins,env=x.env,
                probe=lambda r:x.h.details[r]["probe"],grant_bytes=a.canonical(x.grant),api=x.api,
                review_pr=999,phase_receipt=x.h.receipt,restore_receipt=x.h.restore,
                backend_bytes=b"synthetic backend",backend_sha256=a.digest(b"synthetic backend"),
                now=lambda:x.h.time,clock=x.clock)
        self.assertEqual(io.log,[]);self.assertTrue(io.closed)
    def test_preexisting_resource_and_image_pin_stop_before_create(self):
        for name,row,status in (("absent-volume-S",{"Name":"existing"},200),
                                 ("image-db",{"Id":h("f"),"Os":"linux","Architecture":"amd64","RepoDigests":[]},200)):
            with self.subTest(name=name):
                x=Scenario();x.mutate(name,row,status)
                with self.assertRaises(a.Hold):x.run()
                self.assertFalse(any(s.startswith("create-") for s in x.io.log))
    def test_receipt_and_created_identity_before_start(self):
        for name in ("create-S","created-S"):
            with self.subTest(name=name):
                x=Scenario()
                if name=="create-S":x.mutate(name,{"Id":h("1"),"Warnings":["unexpected"]})
                else:
                    row=deepcopy(x.h.rows["S"]);row["State"].update(Running=False,Status="created");row["Mounts"][0]["Name"]="foreign"
                    x.mutate(name,row)
                with self.assertRaises(a.Hold):x.run()
                self.assertNotIn("start-S",x.io.log);self.assertEqual(x.h.calls,[])
    def test_collector_rejects_restart_and_volume_identity_drift(self):
        for name in ("S","collect-volume-S"):
            with self.subTest(name=name):
                x=Scenario()
                if name=="S":
                    row=deepcopy(x.h.rows["S"]);row["State"]["StartedAt"]="other-generation"
                else:
                    row=deepcopy(x.vol["S"]);row["CreatedAt"]="foreign"
                x.mutate(name,row)
                with self.assertRaises(a.Hold):x.run()
                self.assertEqual(x.h.calls,[]);self.assertFalse(any(s.startswith("stop-") for s in x.io.log))
    def test_unknown_start_never_retries_or_cleans(self):
        x=Scenario()
        x.mutate("start-S",{"message":"unexpected"},500)
        with self.assertRaises(a.Hold):x.run()
        self.assertEqual(x.io.outcome,"UNKNOWN_NO_RETRY")
        self.assertEqual(x.io.log.count("start-S"),1);self.assertNotIn("create-S_HELPER",x.io.log)
        self.assertTrue(x.io.closed)
    def test_cleanup_drift_and_failed_stop_preserve_remaining(self):
        for name in ("cleanup-check-T_HELPER","stop-T_HELPER","stopped-T_HELPER"):
            with self.subTest(name=name):
                x=Scenario()
                if name.startswith("cleanup"):
                    row=deepcopy(x.h.rows["T_HELPER"]);row["Created"]="different"
                    x.mutate(name,row)
                elif name=="stopped-T_HELPER":
                    row=deepcopy(x.stopped["T_HELPER"]);row["State"]["StartedAt"]="replaced";x.mutate(name,row)
                else:x.mutate(name,{"message":"unknown"},500)
                with self.assertRaises(a.Hold):x.run()
                self.assertNotIn("delete-T_HELPER",x.io.log);self.assertNotIn("stop-T",x.io.log)
    def _assert_delete_failure(self,name,status,body):
        x=Scenario()
        x.mutate(name,body,status)
        lifecycles=[]
        original=el.Lifecycle.finish
        def observe(lifecycle,*args):
            lifecycles.append(lifecycle)
            return original(lifecycle,*args)
        with patch.object(el.Lifecycle,"finish",observe), \
             patch.object(socket.socket,"connect",side_effect=AssertionError("real connect prohibited")) as connect:
            with self.assertRaisesRegex(a.Hold,"HTTP status"):
                x.run()
            connect.assert_not_called()
        self.assertEqual(x.h.calls,["0009","restore","0010"])
        self.assertEqual(len(lifecycles),1)
        self.assertEqual(lifecycles[0].cleanup,[])
        self.assertTrue(lifecycles[0]._finished)
        self.assertTrue(x.io.closed)
        self.assertEqual(x.io.outcome,"UNKNOWN_NO_RETRY")
        self.assertEqual(x.io.log.count("delete-T_HELPER"),1)
        self.assertEqual(x.io.log[-1],name)
        self.assertEqual([n for n in x.io.log if n.startswith(("stop-","delete-","removed-"))],
                         ["stop-T_HELPER","delete-T_HELPER"]+
                         (["removed-T_HELPER"] if name=="removed-T_HELPER" else []))
        self.assertEqual(x.io.pos,next(i for i,(op,_) in enumerate(x.rows) if op.name==name)+1)
    def test_unknown_delete_never_retries_or_cleans_remaining(self):
        self._assert_delete_failure("delete-T_HELPER",500,{"message":"unknown delete outcome"})
    def test_delete_success_without_404_never_confirms_or_cleans_remaining(self):
        self._assert_delete_failure("removed-T_HELPER",200,{"message":"container still present"})
    def test_cleanup_requires_completed_bound_controller(self):
        x=Scenario()
        original=el.Lifecycle.finish
        def wrong(self,transport,allocation,pair,fence):
            allocation._stage=1
            return original(self,transport,allocation,pair,fence)
        with patch.object(el.Lifecycle,"finish",wrong):
            with self.assertRaises(a.Hold):x.run()
        self.assertFalse(any(s.startswith("stop-") for s in x.io.log))
    def test_failed_phase_never_cleans_and_activation_hold(self):
        x=Scenario();x.h.mutate=lambda phase,r:dict(r,command_sha256=h("f"))
        with self.assertRaises(a.Hold):x.run()
        self.assertFalse(any(s.startswith("stop-") for s in x.io.log))
        with self.assertRaises(a.Hold):el.activate_live()
