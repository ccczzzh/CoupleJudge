"""Pre-run planning and post-launch binding only; no actual resource creation."""
from dataclasses import FrozenInstanceError, replace
import unittest
from unittest.mock import Mock, patch

import authorization as a
import hosted_engine_scope as scope
import transport as tr
from mutation_recipe import HostedAllocationRecipe, MutationRecipe
from test_engine_lifecycle import Scenario
from test_offline import RID, GEN, NOW, h, gh

BODY = b"synthetic backend"
PIN = tr.Generation(f"/run/cj-p026-{RID}/e.sock",1,2,3,4)


class HostedAllocationRecipeTests(unittest.TestCase):
    def setUp(self):
        self.x=Scenario()
        self.pins=self.x.pins
        self.recipe=HostedAllocationRecipe(self.pins,BODY)
        self.pins["mutation_recipe_sha256"]=self.recipe.sha256
        # Existing fabricated grant fixture; no real Grant/consumption.
        e,p,d,g,api,resign=self.x.h.f
        body="PASS_SCOPED CJ_P026_HOSTED_MYSQL INDEPENDENT_SESSION_CONFIRMED SAME_ACCOUNT_REVIEW_NO_DEVELOPMENT_ATTESTED "+a.canonical(p).decode()
        d["/issues/comments/11"]["body"]=body
        g["payload"]["review_hash"]=a.digest(body.encode())
        resign()
        rec=a.authorize(a.canonical(g),e,observed_pins=p,review_pr=999,api=api,now=NOW,monotonic_ns=1_000_000_000)
        self.lease=dict(rec,consumed=True,deadline=rec["deadline_ns"]/1e9)
        self.child=object()
        self.writer=scope._HostedWriter(PIN,self.child,self.lease,Mock())
        self.marker=patch.object(scope,"_marker_check")
        self.marker.start()
        self.addCleanup(self.marker.stop)

    def bind(self,**kwargs):
        args=dict(writer=self.writer,generation=PIN,lease=self.lease,pins=self.pins,backend_bytes=BODY)
        args.update(kwargs)
        return self.recipe.bind_launch(**args)

    def test_pre_run_recipe_stable_without_run_or_generation(self):
        same=HostedAllocationRecipe(self.pins,BODY)
        self.assertEqual(same.sha256,self.recipe.sha256)
        self.assertTrue(any("@RUN@" in op.path for op in self.recipe._operations))
        self.assertTrue(any("@S@" in op.path for op in self.recipe._operations))
        old=MutationRecipe(GEN,[op for op,_ in self.x.rows],BODY)
        self.assertNotEqual(old.sha256,self.recipe.sha256)
        with self.assertRaises(FrozenInstanceError):
            self.recipe._operations=()

    def test_post_launch_binding_only_resolves_run_and_matches_fixture_after_preview(self):
        b=self.bind()
        self.assertEqual((b.generation,b.run_id,b.recipe_sha256,b.grant_hash),
                         (PIN,RID,self.recipe.sha256,self.lease["grant_hash"]))
        self.assertEqual(len(b.operations),31)
        self.assertTrue(any("@S@" in op.path for op in b.operations))
        self.assertFalse(any("@RUN@" in op.path or b"@RUN@" in op.body for op in b.operations))
        # Pure offline comparison, not authentic generated IDs or write permission.
        preview=tuple(tr.resolve_operation(op,self.x.ids) for op in b.operations)
        self.assertEqual(preview,tuple(op for op,_ in self.x.rows[:31]))
        with self.assertRaises(FrozenInstanceError):
            b.operations=()
        with self.assertRaises(a.Hold):
            tr.BoundTransport(PIN,b.operations,self.lease,Mock(),lambda:1)
        with self.assertRaises(a.Hold):
            self.writer.claim(PIN,self.child,self.lease)

    def test_duplicate_launch_binding_even_new_definition_terminal(self):
        self.bind()
        other=HostedAllocationRecipe(self.pins,BODY)
        with self.assertRaises(a.Hold):
            other.bind_launch(self.writer,PIN,self.lease,self.pins,BODY)
        with self.assertRaises(a.Hold):
            self.writer()

    def test_wrong_source_before_bind(self):
        with self.assertRaises(a.Hold):
            self.bind(backend_bytes=b"other")
        with self.assertRaises(a.Hold):
            self.writer()

    def test_wrong_generation_same_path_before_bind(self):
        with self.assertRaises(a.Hold):
            self.bind(generation=replace(PIN,ino=8))

    def test_wrong_run_path_before_bind(self):
        with self.assertRaises(a.Hold):
            self.bind(generation=replace(PIN,path="/run/cj-p026-7/e.sock"))

    def test_pins_drift_including_tool_lock_hash_before_bind(self):
        with self.assertRaises(a.Hold):
            self.bind(pins=dict(self.pins,dependency_lock_sha256=h("8")))
        with self.assertRaises(a.Hold):
            self.writer()

    def test_old_fixture_digest_cannot_be_reinterpreted(self):
        legacy=MutationRecipe(GEN,[op for op,_ in self.x.rows],BODY)
        pins=dict(self.pins,mutation_recipe_sha256=legacy.sha256)
        lease=dict(self.lease,mutation_recipe_sha256=legacy.sha256,pins_hash=a.digest(a.canonical(pins)))
        writer=scope._HostedWriter(PIN,self.child,lease,Mock())
        with self.assertRaises(a.Hold):
            self.bind(writer=writer,lease=lease,pins=pins)
        with self.assertRaises(a.Hold):
            writer()

    def test_unbound_recipe_cannot_claim_observation_path(self):
        with self.assertRaises(a.Hold):
            self.writer.claim(PIN,self.child,self.lease)
        with self.assertRaises(a.Hold):
            self.writer()

    def test_marker_failure_no_binding_or_claim(self):
        with patch.object(scope,"_marker_check",side_effect=a.Hold("marker drift")):
            with self.assertRaises(a.Hold):
                self.bind()
        with self.assertRaises(a.Hold):
            self.writer()

    def test_pin_and_backend_changes_change_approval_hash(self):
        for changed in (dict(self.pins,dependency_lock_sha256=h("8")),
                        dict(self.pins,source_sha=gh("4"))):
            self.assertNotEqual(HostedAllocationRecipe(changed,BODY).sha256,self.recipe.sha256)
        self.assertNotEqual(HostedAllocationRecipe(self.pins,b"other").sha256,self.recipe.sha256)


if __name__=="__main__":
    unittest.main()
