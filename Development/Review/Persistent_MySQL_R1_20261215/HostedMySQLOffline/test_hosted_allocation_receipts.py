"""Source-only allocation exchange tests using original in-memory lifecycle rows."""
from contextlib import contextmanager, ExitStack
from dataclasses import replace
import unittest
from unittest.mock import Mock, patch

import authorization as a
import engine_lifecycle as el
import hosted_engine_scope as scope
from controller_helper import SLOTS
import test_hosted_allocation_recipe as recipe_fixture
from test_hosted_allocation_recipe import PIN
from test_offline import FakeSocket, NOW, h


class HostedReceiptTests(unittest.TestCase):
    def setUp(self):
        self.recipe_fixture=recipe_fixture.HostedAllocationRecipeTests("test_pre_run_recipe_stable_without_run_or_generation")
        self.recipe_fixture.setUp()
        self.addCleanup(self.recipe_fixture.doCleanups)
        f=self.recipe_fixture
        self.x,self.writer,self.lease,self.pins,self.child=f.x,f.writer,f.lease,f.pins,f.child
        self.binding=f.bind()
        self.stack=ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(el.time,"monotonic",return_value=1))
        self.stack.enter_context(patch.object(el.time,"time",return_value=NOW))
        self.dials=[]
        self.bad_close_at=None

        @contextmanager
        def peer(pin,child,deadline,guard,*,request_check):
            index=len(self.dials)
            self.assertEqual(pin,PIN)
            self.assertIs(child,self.child)
            op,raw=self.x.rows[index]
            sock=FakeSocket(raw)
            self.dials.append((op,sock))
            checked=scope._CheckedObservationPeer(sock,guard,deadline,request_check)
            try:
                yield checked
                checked.finish()
                if self.bad_close_at==op.name:
                    raise a.Hold("same-peer final check failed")
            finally:
                checked.retire()
                sock.close()

        self.stack.enter_context(patch.object(scope,"_connect_hosted_peer",peer))

    def lifecycle(self,binding=None):
        return el._HostedLifecycle(binding=binding or self.binding,writer=self.writer,child=self.child,
                                  lease=self.lease,pins=self.pins)

    def test_actual_gate_stops_before_first_post_and_no_resource_ids(self):
        life=self.lifecycle()
        with self.assertRaisesRegex(a.Hold,"HOSTED MUTATION HOLD"):
            life.allocate("S")
        self.assertEqual(len(self.dials),9)
        self.assertTrue(all(op.method=="GET" for op,_ in self.dials))
        self.assertEqual(life.io.receipts._ids,{})
        self.assertTrue(life.io.closed)
        with self.assertRaises(a.Hold):
            life.allocate("S")

    def test_mocked_full_exact_receipt_path_no_ownership_claim(self):
        life=self.lifecycle()
        # Test only downstream code against the old synthetic transcript.
        # Real nonactivated gate remains unconditional HOLD in source.
        with patch.object(el,"_require_hosted_mutation_acceptance",return_value=None):
            for slot in SLOTS:
                result=life.allocate(slot)
                self.assertEqual(result["id"],self.x.ids[slot])
                self.assertEqual(result["allocation_provenance"],"NOT_ESTABLISHED")
                self.assertEqual(result["runtime_authorization"],"HOLD")
                self.assertNotIn("ownership_verified",result)
        self.assertEqual(life.io.pos,31)
        self.assertEqual(life.io.receipts._ids,self.x.ids)
        self.assertEqual(len(self.dials),31)
        self.assertTrue(all(len(s.sends)==1 and s.sends[0]==el._wire(op) and s.closed for op,s in self.dials))
        self.assertTrue(life.io.closed)
        self.writer.claim(PIN,self.child,self.lease)

    def test_peer_close_failure_prevents_id_commit_and_retry(self):
        life=self.lifecycle()
        self.bad_close_at="create-S"
        with patch.object(el,"_require_hosted_mutation_acceptance",return_value=None):
            with self.assertRaises(a.Hold):
                life.allocate("S")
        self.assertEqual(life.io.receipts._ids,{})
        self.assertEqual(life.io.pos,15)
        with self.assertRaises(a.Hold):
            life.allocate("S")

    def test_duplicate_id_prevents_second_slot_and_retry(self):
        life=self.lifecycle()
        self.x.mutate("create-S_HELPER",{"Id":self.x.ids["S"],"Warnings":[]})
        with patch.object(el,"_require_hosted_mutation_acceptance",return_value=None):
            life.allocate("S")
            with self.assertRaises(a.Hold):
                life.allocate("S_HELPER")
        self.assertEqual(life.io.receipts._ids,{"S":self.x.ids["S"]})
        self.assertTrue(life.io.closed)
        with self.assertRaises(a.Hold):
            self.writer()

    def test_wrong_created_inspect_cannot_use_id_to_start(self):
        life=self.lifecycle()
        wrong=dict(self.x.h.rows["S"],Id=h("9"))
        self.x.mutate("created-S",wrong)
        with patch.object(el,"_require_hosted_mutation_acceptance",return_value=None):
            with self.assertRaises(a.Hold):
                life.allocate("S")
        self.assertFalse(any(op.name=="start-S" for op,_ in self.dials))
        self.assertTrue(life.io.closed)

    def test_wrong_operation_no_dial(self):
        life=self.lifecycle()
        with self.assertRaises(a.Hold):
            life.io.exchange(replace(self.binding.operations[0],path="/info"))
        self.assertEqual(self.dials,[])

    def test_equal_but_substituted_binding_rejected_before_dial(self):
        copy=replace(self.binding)
        self.assertEqual(copy,self.binding)
        self.assertIsNot(copy,self.binding)
        with self.assertRaises(a.Hold):
            self.lifecycle(copy)
        self.assertEqual(self.dials,[])

    def test_second_allocation_session_terminal_before_dial(self):
        self.lifecycle()
        with self.assertRaises(a.Hold):
            self.lifecycle()
        self.assertEqual(self.dials,[])

    def test_no_observation_claim_until_allocation_completed(self):
        self.lifecycle()
        with self.assertRaises(a.Hold):
            self.writer.claim(PIN,self.child,self.lease)

    def test_injected_receipt_id_cannot_be_used(self):
        life=self.lifecycle()
        life.io.receipts.accept("S",a.canonical({"Id":h("9"),"Warnings":[]}))
        with self.assertRaises(a.Hold):
            life.allocate("S")
        self.assertEqual(self.dials,[])
        self.assertTrue(life.io.closed)

    def test_cursor_is_read_only(self):
        life=self.lifecycle()
        with self.assertRaises(AttributeError):
            life.io.pos=15
        self.assertEqual(life.io.pos,0)

    def test_binding_replacement_after_claim_fails(self):
        life=self.lifecycle()
        life.io.binding=replace(self.binding)
        with self.assertRaises(a.Hold):
            life.allocate("S")
        self.assertEqual(self.dials,[])

    def test_mismatched_image_stops_before_resource_mutation(self):
        life=self.lifecycle()
        self.x.mutate("image-db",{"Id":"sha256:"+h("9"),"Os":"linux","Architecture":"amd64","RepoDigests":[]})
        with self.assertRaises(a.Hold):
            life.allocate("S")
        self.assertEqual(len(self.dials),1)
        self.assertTrue(life.io.closed)


if __name__=="__main__":
    unittest.main()
