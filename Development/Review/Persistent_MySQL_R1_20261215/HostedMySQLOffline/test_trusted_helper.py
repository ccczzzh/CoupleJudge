"""Only new local IPC / receipt binding tests. No external socket, SQL or Exec dispatch."""
from dataclasses import replace
import os
import socket
import time
import unittest
from unittest.mock import patch
import authorization as a
import transport as tr
import targets as tg
import trusted_helper as th
from test_offline import target, targets_fixture, h, GEN, RID, NOW, gh, KEY
from test_controller_helper import Harness

def proof_inputs():
    f,s,t,p,l=targets_fixture()
    raw=tg.make_proof(p,s,l,gh("3"),h("b"),"0009",now=NOW,key=KEY,fence=tg.PhaseFence(p))
    return dict(proof=raw,key=KEY,target=s,lease=l,source_sha=gh("3"),backend_sha256=h("b"),
                phase="0009",now=NOW,command=th.phase_command(s,"0009"))

def collector():
    x=Harness()
    pins=x.f[1]
    ar=th.AllocationReceipts(GEN,RID,pins)
    l=dict(run_id=RID,plan_sha256=tr.plan_hash(th.PLAN),attempt=1,consumed=True,deadline=10)
    slots=tr.IdentitySlots(GEN,RID,l["plan_sha256"])
    for i,slot in enumerate(th.SLOTS):
        ident,w=x.allocate(slot)
        ar.accept(slot,a.canonical({"Id":ident,"Warnings":[]}))
        slots.bind(slot,ident,w)
        x.rows[slot]["Name"]="/"+ar.intents[i]["name"]
    return x,ar,tr.BoundTransport(GEN,th.PLAN,l,x.connect,lambda:1,slots)

class TrustedHelperTests(unittest.TestCase):
    def test_real_local_process_channel_and_terminal(self):
        channel=th.LocalHelperChannel()
        p=proof_inputs();r=channel.exchange(**p)
        self.assertEqual(r["kind"],"LOCAL_IPC_PROOF_ONLY")
        self.assertNotEqual(r["helper_pid"],os.getpid())
        self.assertEqual(r["command_sha256"],a.digest(a.canonical(p["command"])))
        self.assertEqual(r["runtime_authorization"],"HOLD")
        with self.assertRaisesRegex(a.Hold,"no retry"):channel.exchange(**p)
    def test_ipc_bad_proof_or_command_rejects_before_launch(self):
        for field in ("proof","command"):
            p=proof_inputs()
            if field=="proof":
                obj=a.json_object(p["proof"]);obj["mac"]=h("f");p["proof"]=a.canonical(obj)
            else:
                p["command"]["argv"].append("unexpected")
            with self.subTest(field=field),patch.object(th.subprocess,"Popen") as launch:
                with self.assertRaises(a.Hold):th.LocalHelperChannel().exchange(**p)
                launch.assert_not_called()
    def test_peer_pid_and_generation_mismatch(self):
        for wrong_pid,wrong_start in ((True,False),(False,True)):
            left,right=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
            with left,right:
                right.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
                left.send(b"{}")
                pid=os.getpid();start=th.process_start(pid)
                with self.assertRaises(a.Hold):
                    th._recv_packet(right,pid+int(wrong_pid),os.getuid(),start+int(wrong_start),time.monotonic()+1)
    def test_packet_rejects_missing_credential_and_oversize(self):
        for data,passcred in ((b"{}",False),(b"x"*(th.MAX_MESSAGE+1),True)):
            left,right=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
            with left,right:
                right.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,int(passcred))
                left.send(data);pid=os.getpid()
                with self.assertRaises(a.Hold):
                    th._recv_packet(right,pid,os.getuid(),th.process_start(pid),time.monotonic()+1)
    def test_allocator_collector_exact_ids(self):
        x,ar,tx=collector()
        r=ar.collect(tx)
        self.assertEqual(set(r),set(th.SLOTS))
        self.assertEqual(len(x.sockets),4)
        self.assertTrue(all(s.closed and s.sends[0].startswith(b"GET ") for s in x.sockets))
        with self.assertRaises(a.Hold):ar.collect(tx)
    def test_allocator_bad_order_and_alias(self):
        x=Harness()
        ar=th.AllocationReceipts(GEN,RID,x.f[1])
        with self.assertRaises(a.Hold):ar.accept("T",a.canonical({"Id":h("a"),"Warnings":[]}))
        with self.assertRaises(a.Hold):ar.accept("S",a.canonical({"Id":h("a"),"Warnings":[]}))
        ar=th.AllocationReceipts(GEN,RID,x.f[1]);raw=a.canonical({"Id":h("a"),"Warnings":[]})
        ar.accept("S",raw)
        with self.assertRaises(a.Hold):ar.accept("S_HELPER",raw)
    def test_collector_rejects_wrong_resource(self):
        x,ar,tx=collector();x.rows["S_HELPER"]["Name"]="/wrong"
        with self.assertRaises(a.Hold):ar.collect(tx)
        self.assertTrue(tx.closed);self.assertEqual(len(x.sockets),2)
    def test_sql_observation_binds_real_local_namespace_and_candidate_session(self):
        pid=os.getpid();start=th.process_start(pid);ns=th.process_namespace(pid,start)
        t=replace(target("S"),namespace=ns)
        row=(44,t.server_uuid,"btwn_b4_synthetic","btwn_b4_test@localhost")
        obs=th.session_observation(t,row,None,pid,start)
        self.assertTrue(a.hex64(obs["session"]))
        with self.assertRaises(a.Hold):th.session_observation(t,(44,target("T").server_uuid,*row[2:]),None,pid,start)
        with self.assertRaises(a.Hold):th.session_observation(t,row,None,pid,start+1)
    def test_exec_command_and_session_fence(self):
        for failure in ("none","argv","session","exit","inspect_helper","inspect_argv"):
            x,ar,tx=collector();t=target("S");cmd=th.phase_command(t,"0009")
            before=dict(container_id=t.container_id,helper_id=t.helper_id,namespace=t.namespace,server_uuid=t.server_uuid,session=h("a"),revision=None)
            after=dict(before,revision=th.REV9)
            if failure=="argv":cmd["argv"].append("other")
            if failure=="session":after["session"]=h("b")
            raw=a.canonical({"ID":h("e"),"Running":False,"ExitCode":7 if failure=="exit" else 0,
                "ContainerID":h("f") if failure=="inspect_helper" else t.helper_id,
                "ProcessConfig":{"entrypoint":cmd["argv"][0],"arguments":["wrong"] if failure=="inspect_argv" else cmd["argv"][1:]}})
            if failure=="none":self.assertEqual(th.validate_exec(tx,t,"0009",cmd,before,after,h("e"),b"",b"",raw)[2],0)
            else:
                with self.assertRaises(a.Hold):th.validate_exec(tx,t,"0009",cmd,before,after,h("e"),b"",b"",raw)
                self.assertTrue(tx.closed)
            self.assertEqual(x.sockets,[])
    def test_phase_channel_before_fixture_and_exact_receipt(self):
        for bad in (False,True):
            x,ar,tx=collector();p=proof_inputs();p.pop("command");t=p["target"]
            calls=[]
            def fixture_receipt(proof_hash,cmd_hash):
                calls.append("receipt")
                cmd=th.phase_command(t,"0009")
                before=dict(container_id=t.container_id,helper_id=t.helper_id,namespace=t.namespace,server_uuid=t.server_uuid,session=h("a"),revision=None)
                return dict(proof_sha256=proof_hash,command_sha256=h("f") if bad else cmd_hash,before=before,
                    after=dict(before,revision=th.REV9),exec_id=h("e"),stdout=b"",stderr=b"",
                    inspect=a.canonical(dict(ID=h("e"),Running=False,ExitCode=0,ContainerID=t.helper_id,
                    ProcessConfig=dict(entrypoint=cmd["argv"][0],arguments=cmd["argv"][1:]))))
            phase=th.LocalPhase()
            if bad:
                with self.assertRaises(a.Hold):phase.run(transport=tx,receipt_factory=fixture_receipt,**p)
                self.assertTrue(tx.closed)
            else:
                self.assertEqual(phase.run(transport=tx,receipt_factory=fixture_receipt,**p)["exit"],0)
            self.assertEqual(calls,["receipt"])
            self.assertEqual(x.sockets,[])
    def test_activation_hold(self):
        with self.assertRaises(a.Hold):th.activate_live()
