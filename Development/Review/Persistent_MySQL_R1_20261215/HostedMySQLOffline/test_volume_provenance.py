from dataclasses import replace
from hashlib import sha256
from unittest import TestCase
from authorization import Hold
from engine_lifecycle import volume_labels, volume_name
from volume_provenance import FixtureVolume, remove_volume, verify_fixture_volumes, SLOTS, ROLES

class VolumeProvenanceTests(TestCase):
    def setUp(self):
        self.source = {"backend/env.py": b"migration"}
        self.rows = {r: FixtureVolume("g", volume_name("7",r), "local", "local", "t",
                     tuple(sorted(volume_labels("7",r).items())),
                     (("backend/env.py", sha256(b"migration").hexdigest()),) if r == "source" else ())
                     for r in ROLES}
        self.mounts = {s: (self.rows[r].name, "/cj-input" if r=="source" else "/var/lib/mysql",r!="source")
                       for s,r in SLOTS.items()}

    def verify(self, current=None, created=None, mounts=None):
        return verify_fixture_volumes(run_id="7", generation="g", source_files=self.source,
                 created=self.rows if created is None else created, current=self.rows if current is None else current,
                 mounts=self.mounts if mounts is None else mounts)

    def test_exact_fixture_and_deletion_hold(self):
        self.assertEqual(self.verify(), "PRESERVED_PENDING_EXCLUSIVE_OWNERSHIP")
        with self.assertRaises(Hold):
            remove_volume(self.rows["S"])

    def test_wrong_volume_contents(self):
        for role, files in (("source", ()), ("T", (("unexpected", "0"*64),))):
            with self.subTest(role=role):
                rows = dict(self.rows, **{role: replace(self.rows[role], files=files)})
                with self.assertRaisesRegex(Hold, "content provenance"):
                    self.verify(current=rows, created=rows)

    def test_recreated_volume(self):
        with self.assertRaisesRegex(Hold, "receipt drift"):
            self.verify(current=dict(self.rows, S=replace(self.rows["S"], created="new")))

    def test_mount_bleed(self):
        for slot, bad in (("S_HELPER", (self.rows["source"].name, "/cj-input", True)), ("T", self.mounts["S"])):
            with self.subTest(slot=slot), self.assertRaisesRegex(Hold, "mount isolation"):
                self.verify(mounts=dict(self.mounts, **{slot: bad}))
