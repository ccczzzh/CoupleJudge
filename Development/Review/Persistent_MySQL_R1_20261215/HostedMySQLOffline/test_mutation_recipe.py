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
