"""New check only; the GitHub GET transport is simulated, never used live."""
import unittest
from unittest.mock import MagicMock, patch
from urllib.error import URLError

from authorization import Hold, REPO, WORKFLOW_PATH
import hosted_specialty_workflow_step as step
import test_hosted_specialty_entry as existing


class HostedWorkflowStepTests(unittest.TestCase):
    def setUp(self):
        self.x = existing.HostedSpecialtyEntryTests()
        self.addCleanup(self.x.doCleanups)
        self.x.setUp()
        self.clock = self.enterContext(patch.object(step, "monotonic_ns", return_value=1))
        self.open = self.enterContext(patch.object(step, "build_opener")).return_value.open
        self.seen = []

    def reader(self):
        return step._github_metadata_reader(self.x.pins["workflow_sha"], self.x.lease["run_id"],
                                            self.x.lease["deadline_ns"])

    def invoke(self, fd=7):
        return step.post_consumption_specialty_step(
            self.x.env, observed_pins=self.x.pins, lease=self.x.lease, directory_fd=fd,
            basename="payload", dependency_lock=existing.tool_fixture.LOCK, recipe=self.x.recipe,
        )

    def mock_api(self, request, timeout):
        prefix = f"https://api.github.com/repos/{REPO}"
        self.assertTrue(request.full_url.startswith(prefix + "/"))
        self.assertEqual(request.get_method(), "GET")
        self.assertFalse(request.has_header("Authorization"))
        self.assertGreater(timeout, 0)
        self.assertLessEqual(timeout, 5)
        path = request.full_url[len(prefix):]
        self.seen.append(path)
        response = MagicMock()
        r = response.__enter__.return_value
        r.status = 200
        r.geturl.return_value = request.full_url
        r.read.return_value = step.auth.canonical(self.x.data[path])
        return response

    def test_uses_177_and_scopes_three_exact_gets(self):
        import os
        from pathlib import Path
        import tempfile

        folder = self.enterContext(tempfile.TemporaryDirectory())
        path = Path(folder) / "payload"
        path.write_bytes(existing.tool_fixture.BODY)
        fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY)
        self.addCleanup(os.close, fd)
        st = path.stat()
        self.open.side_effect = self.mock_api
        with patch.object(existing.scope, "_root_executable_identity", return_value=existing.scope._file_signature(st)), \
             patch.object(existing.preflight, "lstat", return_value=st):
            result = self.invoke(fd)
        self.assertEqual(result.execution_status, "NOT_EXECUTED")
        self.assertEqual(result.run_id, self.x.lease["run_id"])
        self.assertEqual(self.seen, [f"/contents/{WORKFLOW_PATH}?ref={self.x.pins['workflow_sha']}",
                                     self.x.endpoint, self.x.endpoint])
        self.x.launch.assert_not_called()

    def test_rejects_other_routes_without_http(self):
        read = self.reader()
        for path in ("/actions/workflows/1/dispatches", self.x.endpoint + "/approvals",
                     self.x.endpoint + "?extra=1", "https://api.github.com" + self.x.endpoint):
            with self.subTest(route=path), self.assertRaises(Hold):
                read(path)
        self.open.assert_not_called()

    def test_rejects_extended_url_or_non_success(self):
        read = self.reader()
        self.open.side_effect = None
        reply = self.open.return_value.__enter__.return_value
        url = f"https://api.github.com/repos/{REPO}" + self.x.endpoint
        for status, origin in ((200, url + "?changed"), (302, url)):
            reply.status, reply.geturl.return_value = status, origin
            with self.subTest(status=status), self.assertRaises(Hold):
                read(self.x.endpoint)
        self.assertIsNone(step._NoRedirect().redirect_request(None, None, 302, None, {}, url))

    def test_rejects_large_body_and_invalid_json(self):
        read = self.reader()
        reply = self.open.return_value.__enter__.return_value
        reply.status = 200
        reply.geturl.return_value = f"https://api.github.com/repos/{REPO}" + self.x.endpoint
        for body in (b" " * (step._MAX_RESPONSE + 1), b'{"id":1,"id":2}'):
            reply.read.return_value = body
            with self.assertRaises(Hold):
                read(self.x.endpoint)
        reply.read.assert_called_with(step._MAX_RESPONSE + 1)

    def test_expiry_and_unconsumed_lease_fail_without_http(self):
        self.clock.return_value = self.x.lease["deadline_ns"]
        with self.assertRaisesRegex(Hold, "expired"):
            self.reader()(self.x.endpoint)
        self.x.lease["consumed"] = False
        with self.assertRaises(Hold):
            self.invoke()
        self.open.assert_not_called()

    def test_http_failure_is_terminal(self):
        self.open.side_effect = URLError("fixture failure")
        with self.assertRaisesRegex(Hold, "metadata unavailable"):
            self.reader()(self.x.endpoint)
        self.open.assert_called_once()

    def test_remote_run_drift_cannot_reach_input_preflight(self):
        self.x.data[self.x.endpoint]["head_sha"] = "a" * 40
        self.open.side_effect = self.mock_api
        with patch.object(existing.entry, "verify_specialty_inputs") as preflight, self.assertRaises(Hold):
            self.invoke()
        preflight.assert_not_called()
