"""New fixture-only authorization/recipe tests. No real Engine or GitHub calls."""
from dataclasses import replace
import socket
import unittest
from unittest.mock import patch
import authorization as a
import engine_lifecycle as el
from mutation_recipe import MutationRecipe, activate_live
from test_engine_lifecycle import Scenario
from test_offline import GEN, RID

BODY=b"synthetic backend"

def fixture():
    x=Scenario()
    recipe=MutationRecipe(GEN,[o for o,_ in x.rows],BODY)
    e,p,d,g,api,resign=x.h.f
    p["mutation_recipe_sha256"]=recipe.sha256
    body="PASS_SCOPED CJ_P026_HOSTED_MYSQL INDEPENDENT_SESSION_CONFIRMED SAME_ACCOUNT_REVIEW_NO_DEVELOPMENT_ATTESTED "+a.canonical(p).decode()
    d["/issues/comments/11"]["body"]=body
    g["payload"]["review_hash"]=a.digest(body.encode())
    resign()
    return x,recipe

def run(x,recipe,source=BODY,generation=GEN):
    x.io=el.Transcript(generation,x.rows,x.clock,2000,recipe)
    with patch.object(socket.socket,"connect",side_effect=AssertionError("real connect prohibited")) as s:
        try:
            return el.run_offline_engine(transcript=x.io,generation=generation,pins=x.pins,env=x.env,
                probe=lambda r:x.h.details[r]["probe"],grant_bytes=a.canonical(x.grant),
                api=x.api,review_pr=999,phase_receipt=x.h.receipt,restore_receipt=x.h.restore,
                backend_bytes=source,backend_sha256=a.digest(source),now=lambda:x.h.time,clock=x.clock)
        finally:s.assert_not_called()

class MutationRecipeTests(unittest.TestCase):
    def test_bound_recipe_full_fixture_sequence(self):
        x,r=fixture();result=run(x,r)
        self.assertEqual(result["container_cleanup"],"SYNTHETIC_4_OF_4")
        self.assertEqual(result["runtime_authorization"],"HOLD")
        self.assertEqual(x.io.pos,len(x.rows));self.assertTrue(x.io.closed)
        self.assertEqual(x.h.calls,["0009","restore","0010"])
    def test_wrong_source_or_peer_before_any_operation(self):
        for source,gen in ((b"changed",GEN),(BODY,replace(GEN,ino=8))):
            with self.subTest(source=source,gen=gen):
                x,r=fixture()
                with self.assertRaises(a.Hold):run(x,r,source,gen)
                self.assertEqual(x.io.log,[]);self.assertTrue(x.io.closed)
    def test_modified_operation_before_any_operation(self):
        x,r=fixture()
        i=next(i for i,(op,_) in enumerate(x.rows) if op.name=="create-S")
        op,raw=x.rows[i];x.rows[i]=(replace(op,body=b"{}"),raw)
        with self.assertRaisesRegex(a.Hold,"recipe"):run(x,r)
        self.assertEqual(x.io.log,[]);self.assertTrue(x.io.closed)
    def test_new_pin_cannot_use_legacy_route(self):
        x,r=fixture()
        with self.assertRaisesRegex(a.Hold,"route mismatch"):run(x,None)
        self.assertEqual(x.io.log,[]);self.assertTrue(x.io.closed)
    def test_grant_pin_mismatch_fails_before_operations(self):
        x,r=fixture();x.grant["payload"]["pins"]=dict(x.pins,mutation_recipe_sha256="f"*64)
        x.h.f[-1]()
        with self.assertRaises(a.Hold):run(x,r)
        self.assertEqual(x.io.log,[]);self.assertTrue(x.io.closed)
    def test_live_entry_still_hold(self):
        with self.assertRaises(a.Hold):activate_live()


    def test_definition_cannot_be_reassigned(self):
        x,r=fixture()
        for field,value in (("_generation",None),("_operations",()),("_source","0"*64)):
            with self.assertRaises((AttributeError,TypeError)):
                setattr(r,field,value)

    def test_one_binding_and_next_operation_drift(self):
        x,r=fixture()
        io=el.Transcript(GEN,x.rows,x.clock,2000,r)
        lease=dict(consumed=True,attempt=1,grant_hash="a"*64,
                   mutation_recipe_sha256=r.sha256,pins_hash=a.digest(a.canonical(x.pins)))
        r.bind(io,lease,x.pins)
        op=x.rows[0][0]
        r.check(io,op)
        io.exchange(op)
        with self.assertRaises(a.Hold):
            r.check(io,replace(x.rows[1][0],body=b"changed"))
        self.assertTrue(io.closed)
        self._assert_no_retry(x,io,1,[op.name])
        with self.assertRaises(a.Hold):
            r.check(el.Transcript(GEN,x.rows,x.clock,2000,r),op)
        x,r=fixture()
        io=el.Transcript(GEN,x.rows,x.clock,2000,r)
        lease=dict(consumed=True,attempt=1,grant_hash="a"*64,
                   mutation_recipe_sha256=r.sha256,pins_hash=a.digest(a.canonical(x.pins)))
        r.bind(io,lease,x.pins)
        with self.assertRaises(a.Hold):
            r.bind(io,lease,x.pins)
        self._assert_no_retry(x,io,0,[])

    def test_bound_transcript_keeps_enforcing_recipe_after_assignment_attempts(self):
        x,r=fixture()
        io=el.Transcript(GEN,x.rows,x.clock,2000,r)
        lease=dict(consumed=True,attempt=1,grant_hash="a"*64,
                   mutation_recipe_sha256=r.sha256,pins_hash=a.digest(a.canonical(x.pins)))
        r.bind(io,lease,x.pins)
        io.exchange(x.rows[0][0])
        next_op,raw=x.rows[1]
        changed=replace(next_op,body=b"changed")
        replacement=(*io.rows[:1],(changed,raw),*io.rows[2:])
        for name,value in (("mutation_recipe",None),("rows",replacement),
                           ("_Transcript__recipe",None),("_Transcript__rows",replacement)):
            with self.subTest(field=name):
                with self.assertRaises(AttributeError):
                    setattr(io,name,value)
        self.assertIs(io.mutation_recipe,r)
        self.assertEqual(io.rows[1][0],next_op)
        with self.assertRaisesRegex(a.Hold,"recipe"):
            io.connect(changed,GEN,2000)
        self.assertTrue(io.closed)
        self.assertEqual(io.pos,1)
        self.assertEqual(io.log,[x.rows[0][0].name])
        with self.assertRaises(a.Hold):
            io.connect(next_op,GEN,2000)

    def _bound_transcript(self):
        x,r=fixture()
        io=el.Transcript(GEN,x.rows,x.clock,2000,r)
        lease=dict(consumed=True,attempt=1,grant_hash="a"*64,
                   mutation_recipe_sha256=r.sha256,pins_hash=a.digest(a.canonical(x.pins)))
        r.bind(io,lease,x.pins)
        io.exchange(x.rows[0][0])
        return x,io

    def _assert_no_retry(self,x,io,pos,log):
        for op in (x.rows[0][0],x.rows[1][0],x.rows[2][0]):
            with self.assertRaises(a.Hold):
                io.exchange(op)
            with self.assertRaises(a.Hold):
                io.connect(op,GEN,2000)
        self.assertTrue(io.closed)
        self.assertEqual(io.pos,pos)
        self.assertEqual(io.log,log)

    def test_bound_closed_assignment_is_terminal(self):
        x,io=self._bound_transcript()
        with self.assertRaises(AttributeError):
            io.closed=False
        self._assert_no_retry(x,io,1,[x.rows[0][0].name])

    def test_failed_transcript_cannot_reopen(self):
        x,io=self._bound_transcript()
        with self.assertRaises(a.Hold):
            io.connect(replace(x.rows[1][0],body=b"wrong"),GEN,2000)
        with self.assertRaises(AttributeError):
            io.closed=False
        self._assert_no_retry(x,io,1,[x.rows[0][0].name])

    def test_bound_cursor_cannot_rewind(self):
        x,io=self._bound_transcript()
        with self.assertRaises(AttributeError):
            io.pos=0
        self._assert_no_retry(x,io,1,[x.rows[0][0].name])

    def test_bound_cursor_cannot_skip(self):
        x,io=self._bound_transcript()
        with self.assertRaises(AttributeError):
            io.pos=2
        self._assert_no_retry(x,io,1,[x.rows[0][0].name])

    def test_failed_peer_cannot_retry_original_or_next(self):
        x,io=self._bound_transcript()
        with self.assertRaises(a.Hold):
            io.connect(x.rows[1][0],replace(GEN,ino=GEN.ino+1),2000)
        self._assert_no_retry(x,io,1,[x.rows[0][0].name])

    def test_private_cursor_state_cannot_be_replaced_or_deleted(self):
        for delete in (False,True):
            with self.subTest(delete=delete):
                x,io=self._bound_transcript()
                with self.assertRaises(AttributeError):
                    if delete:
                        del io._Transcript__state
                    else:
                        io._Transcript__state=(0,False)
                self._assert_no_retry(x,io,1,[x.rows[0][0].name])

    def test_engine_entry_rejects_advanced_transcript_terminally(self):
        x,io=self._bound_transcript()
        self.assertFalse(io.closed)
        pos,log=io.pos,list(io.log)
        with patch.object(socket.socket,"connect",side_effect=AssertionError("real connect prohibited")) as con:
            with patch.object(el,"OfflineController") as controller:
                with self.assertRaisesRegex(a.Hold,"one transcript only"):
                    el.run_offline_engine(transcript=io,generation=GEN,pins=x.pins,env=x.env,probe=None)
                controller.assert_not_called()
            self._assert_no_retry(x,io,pos,log)
            con.assert_not_called()

    def test_engine_entry_invalid_type_preserves_hold(self):
        with self.assertRaisesRegex(a.Hold,"one transcript only"):
            el.run_offline_engine(transcript=object(),generation=GEN,pins={},env={},probe=None)
