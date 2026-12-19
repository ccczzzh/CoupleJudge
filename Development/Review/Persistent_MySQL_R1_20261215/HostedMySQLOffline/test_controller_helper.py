"""Only newly integrated offline paths. Reuse PR139 fixtures; no real API/socket/SQL."""
from dataclasses import asdict
import unittest
import authorization as a
import transport as tr
import controller_helper as cj
import trusted_helper as th
from test_offline import fixture, target, inspect_fixture, restore_witness, response, FakeSocket, st, GEN, NOW, RID, h

class Harness:
    def __init__(self):
        self.f = fixture(tr.plan_hash(cj.PLAN))
        self.rows = {}
        self.details = {}
        self.calls = []
        self.sockets = []
        self.time = NOW
        self.clock = 1
        self.mutate = lambda phase,r: r
        self.restore_mutate = lambda r:r
        for role in ("S","T"):
            inp = inspect_fixture(target(role))
            self.rows[role], self.rows[role+"_HELPER"] = inp["db"], inp["helper"]
            self.details[role] = {k:inp[k] for k in ("volume","db_image","helper_image","probe")}
            self.details[role]["probe"]["engine_generation"] = a.digest(a.canonical(asdict(GEN)))
        for slot in cj.SLOTS:
            self.rows[slot]["Name"]="/"+th.allocation_intent(RID,slot,self.rows[slot]["Image"])["name"]
        self.controller = cj.OfflineController()
    def allocate(self, slot):
        i = self.rows[slot]["Id"]
        return i,dict(id=i,slot=slot,engine=GEN,run_id=RID,
                      plan_sha256=tr.plan_hash(cj.PLAN),ownership_verified=True)
    def allocate_receipt(self,slot):
        i,w=self.allocate(slot)
        return i,w,a.canonical({"Id":i,"Warnings":[]})
    def connect(self, gen, deadline):
        slot = cj.SLOTS[len(self.sockets)]
        s = FakeSocket(response(a.canonical(self.rows[slot])))
        self.sockets.append(s)
        return tr.open_peer(gen,lstat=lambda _:st(),process_start=lambda _:4,
                            socket_factory=lambda *_:s,deadline=deadline,clock=lambda:self.clock)
    def receipt(self,t,phase,ipc):
        self.calls.append(phase)
        cmd=th.phase_command(t,phase)
        before = dict(container_id=t.container_id,helper_id=t.helper_id,namespace=t.namespace,
                      values=[44,t.server_uuid,"btwn_b4_synthetic","btwn_b4_test@localhost"],
                      revision=cmd["before_revision"],
                      **{k:ipc[k] for k in ("helper_pid","helper_start","helper_namespace")})
        after = dict(before,revision=cmd["after_revision"])
        after["values"]=list(before["values"])
        eid=h("b" if phase=="0009" else "c")
        return self.mutate(phase,dict(proof_sha256=ipc["proof_sha256"],command_sha256=ipc["command_sha256"],
            before=before,after=after,exec_id=eid,stdout=b"synthetic",stderr=b"",
            inspect=a.canonical(dict(ID=eid,Running=False,ExitCode=0,ContainerID=t.helper_id,
            ProcessConfig=dict(entrypoint=cmd["argv"][0],arguments=cmd["argv"][1:])))))
    def restore(self,s,t):
        self.calls.append("restore")
        return self.restore_mutate(restore_witness(s,t))
    def run(self):
        e,p,_,g,api,_=self.f
        return self.controller.run(grant_bytes=a.canonical(g),env=e,pins=p,api=api,review_pr=999,
            generation=GEN,allocator=self.allocate_receipt,connector=self.connect,fixtures=lambda role:self.details[role],
            phase_receipt=self.receipt,restore_receipt=self.restore,backend_bytes=b"synthetic backend",
            backend_sha256=a.digest(b"synthetic backend"),now=lambda:self.time,clock=lambda:self.clock)

class ControllerHelperTests(unittest.TestCase):
    def test_full_offline_sequence_and_terminal_success(self):
        x=Harness(); r=x.run()
        self.assertEqual(r["result"],"OFFLINE_SYNTHETIC_SEQUENCE_ONLY")
        self.assertEqual(r["runtime_authorization"],"HOLD")
        self.assertEqual(x.calls,["0009","restore","0010"])
        self.assertEqual(len(x.sockets),4)
        self.assertTrue(all(s.closed and len(s.sends)==1 and s.sends[0].startswith(b"GET ") for s in x.sockets))
        with self.assertRaises(a.Hold):x.run()
        self.assertEqual(len(x.sockets),4)
    def test_invalid_grant_stops_before_transport(self):
        x=Harness(); x.f[3]["payload"]["run_attempt"]=2
        with self.assertRaises(a.Hold):x.run()
        self.assertEqual(x.sockets,[])
    def test_generation_probe_drift_stops_before_phase(self):
        x=Harness();x.details["T"]["probe"]["engine_generation"]=h("9")
        with self.assertRaises(a.Hold):x.run()
        self.assertEqual(x.calls,[])
    def test_wrong_inspect_identity_stops(self):
        x=Harness()
        original=x.allocate
        x.allocate=lambda slot: original(slot) if slot!="S" else (h("f"),dict(original(slot)[1],id=h("f")))
        with self.assertRaises(a.Hold):x.run()
        self.assertEqual(len(x.sockets),1)
        self.assertEqual(x.calls,[])
    def test_session_namespace_uuid_and_revision_drift(self):
        for field,value in (("values",[45,target("S").server_uuid,"btwn_b4_synthetic","btwn_b4_test@localhost"]),("namespace","1:99"),("values",[44,target("T").server_uuid,"btwn_b4_synthetic","btwn_b4_test@localhost"]),("revision",cj.REV10),("helper_id",h("f")),("helper_pid",1),("helper_start",1),("helper_namespace","1:99")):
            with self.subTest(field=field):
                x=Harness()
                def change(phase,r):
                    r["after"][field]=value
                    return r
                x.mutate=change
                with self.assertRaises(a.Hold):x.run()
                self.assertEqual(x.calls,["0009"])
    def test_receipt_proof_mismatch(self):
        x=Harness();x.mutate=lambda phase,r:dict(r,proof_sha256=h("f"))
        with self.assertRaises(a.Hold):x.run()
        self.assertEqual(x.calls,["0009"])
    def test_nonzero_exit_stops_restore_and_retry(self):
        x=Harness()
        x.mutate=lambda phase,r:dict(r,inspect=a.canonical(dict(a.json_object(r["inspect"]),ExitCode=7)))
        with self.assertRaisesRegex(a.Hold,"nonzero"):x.run()
        with self.assertRaisesRegex(a.Hold,"no retry"):x.run()
        self.assertEqual(x.calls,["0009"])
    def test_restore_mismatch_stops_target_phase(self):
        x=Harness();x.restore_mutate=lambda r:dict(r,restore_rows_sha256=h("f"))
        with self.assertRaises(a.Hold):x.run()
        self.assertEqual(x.calls,["0009","restore"])
    def test_expired_between_phases_stops(self):
        x=Harness()
        def expire(r):
            x.time=NOW+1200
            return r
        x.restore_mutate=expire
        with self.assertRaises(a.Hold):x.run()
        self.assertEqual(x.calls,["0009","restore"])
    def test_tampered_proof_stops_before_phase_receipt(self):
        from unittest.mock import patch
        x=Harness()
        original=cj.make_proof
        def tampered(*args,**kwargs):
            raw=original(*args,**kwargs)
            proof=a.json_object(raw)
            proof["mac"]=h("0")
            return a.canonical(proof)
        with patch.object(cj,"make_proof",tampered):
            with self.assertRaisesRegex(a.Hold,"proof integrity"):x.run()
        self.assertEqual(x.calls,[])
    def test_allocator_raw_create_mismatch_stops_before_get(self):
        x=Harness()
        allocate=x.allocate_receipt
        def wrong(slot):
            i,w,raw=allocate(slot)
            return i,w,a.canonical({"Id":h("f"),"Warnings":[]}) if slot=="S" else raw
        x.allocate_receipt=wrong
        with self.assertRaises(a.Hold):x.run()
        self.assertEqual(x.sockets,[])
        self.assertEqual(x.calls,[])
    def test_lease_and_pair_mismatch_before_helper_launch(self):
        from unittest.mock import patch
        original=th.LocalPhase.run
        for case in ("lease","pair","transport","fence","proof_observation"):
            with self.subTest(case=case):
                x=Harness()
                def altered(obj,**kw):
                    if case=="lease":kw["lease"]=dict(kw["lease"],grant_hash=h("f"))
                    elif case=="pair":
                        from dataclasses import replace
                        kw["pair"]=replace(kw["pair"],observation_hash=h("f"))
                    elif case=="transport":kw["transport"].pos=3
                    elif case=="fence":kw["fence"].evidence_hash=h("f")
                    else:
                        import hashlib,hmac
                        obj=a.json_object(kw["proof"]);obj["payload"]["pair_observation_hash"]=h("f")
                        obj["mac"]=hmac.new(kw["key"],a.canonical(obj["payload"]),hashlib.sha256).hexdigest()
                        kw["proof"]=a.canonical(obj)
                        return original(th.LocalPhase(),**kw)
                    return original(obj,**kw)
                with patch.object(th.LocalPhase,"run",altered),patch.object(th.subprocess,"Popen") as launch:
                    with self.assertRaises(a.Hold):x.run()
                    launch.assert_not_called()
                self.assertEqual(x.calls,[])
    def test_expiry_during_receipt_stops(self):
        x=Harness()
        def expire(phase,r):
            x.time=NOW+1200
            return r
        x.mutate=expire
        with self.assertRaises(a.Hold):x.run()
        self.assertEqual(x.calls,["0009"])
    def test_command_receipt_substitution_stops(self):
        x=Harness();x.mutate=lambda phase,r:dict(r,command_sha256=h("f"))
        with self.assertRaises(a.Hold):x.run()
        self.assertEqual(x.calls,["0009"])
    def test_activation_hold(self):
        with self.assertRaises(a.Hold):cj.activate_live()
