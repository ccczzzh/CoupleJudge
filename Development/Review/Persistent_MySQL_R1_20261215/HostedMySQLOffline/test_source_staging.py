"""Source bytes delivered through the existing isolated lifecycle fixture."""
import io
import unittest
from unittest.mock import patch

from authorization import Hold, digest
from source_staging import stage_source
from test_mutation_recipe import BODY, fixture, run


class SourceStagingTests(unittest.TestCase):
    def test_verified_snapshot_runs_existing_offline_entry(self):
        scenario, recipe = fixture()
        stream = io.BytesIO(BODY)
        staged = stage_source(stream, expected_sha256=digest(BODY), recipe=recipe)
        stream.seek(0)
        stream.write(b"x")
        self.assertEqual(staged, BODY)
        self.assertEqual(run(scenario, recipe, source=staged)["runtime_authorization"], "HOLD")

    def test_changed_bytes_fail_even_with_updated_untrusted_digest(self):
        _, recipe = fixture()
        altered = b"altered"
        for expected in (digest(BODY), digest(altered)):
            with self.subTest(expected=expected), self.assertRaises(Hold):
                stage_source(io.BytesIO(altered), expected_sha256=expected, recipe=recipe)

    def test_bounds_fail_before_any_recipe_operation(self):
        _, recipe = fixture()
        with patch("source_staging.MAX_SOURCE_BYTES", len(BODY) - 1):
            with self.assertRaisesRegex(Hold, "size limit"):
                stage_source(io.BytesIO(BODY), expected_sha256=digest(BODY), recipe=recipe)

    def test_broken_read_never_returns_partial_bytes(self):
        class Broken:
            def read(self, count):
                raise OSError("fixture read error")
        _, recipe = fixture()
        with self.assertRaisesRegex(Hold, "read failed"):
            stage_source(Broken(), expected_sha256=digest(BODY), recipe=recipe)
