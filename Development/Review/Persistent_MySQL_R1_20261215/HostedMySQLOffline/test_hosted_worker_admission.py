from dataclasses import replace
import unittest
from unittest.mock import patch

import authorization as auth
from hosted_specialty_preflight import HostedInputEvidence
from hosted_worker_admission import evaluate_bound_input


class WorkerAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.pins = dict.fromkeys(auth.PINS | {"mutation_recipe_sha256"}, "synthetic")
        self.pins.update(workflow_sha="a"*40, execution_sha="b"*40,
                         source_sha="c"*40, dependency_lock_sha256="d"*64)
        self.env = dict(GITHUB_RUN_ID="12", GITHUB_RUN_ATTEMPT="1",
                        GITHUB_WORKFLOW_SHA="a"*40, GITHUB_SHA="b"*40)
        self.expected = HostedInputEvidence(
            execution_status="NOT_EXECUTED", run_id="12", attempt=1,
            workflow_sha="a"*40, execution_sha="b"*40, source_sha="c"*40,
            dependency_lock_sha256="d"*64, payload_sha256="e"*64,
            tools=(("/usr/bin/test", "f"*64),),
        )
        self.options = dict(interpreter="/usr/bin/test", interpreter_sha256="1"*64,
                            entry=b"test", entry_sha256="2"*64)
        self.payload = dict(pins=dict(self.pins), run_id="12", run_attempt=1, expires=2000)
        self.start = self.enterContext(patch("hosted_worker_admission.evaluate_pinned_worker"))
        self.enterContext(patch("hosted_worker_admission.time", return_value=1000))

    def raw(self, **replace_values):
        return auth.canonical({"grant_id": 11, "payload": self.payload | replace_values})

    def run_input(self, raw, *, env=None, expected=None):
        return evaluate_bound_input(raw, self.env if env is None else env,
                                    observed_pins=self.pins,
                                    expected=self.expected if expected is None else expected,
                                    **self.options)

    def assert_rejected(self, raw, **kwargs):
        with self.assertRaises(auth.Hold):
            self.run_input(raw, **kwargs)
        self.start.assert_not_called()

    def test_passes_exact_bytes_and_independent_expected_evidence_to_existing_gate(self):
        raw = self.raw()
        self.start.return_value = self.expected
        self.assertIs(self.run_input(raw), self.expected)
        self.start.assert_called_once_with(self.expected, private_input=raw, **self.options)

    def test_rejects_missing_oversize_wrong_type_and_duplicate_input(self):
        for raw in (None, b"", b"x"*(auth.MAX_GRANT+1), bytearray(b"x"),
                    b'{"grant_id":11,"grant_id":22,"payload":{}}'):
            with self.subTest(kind=type(raw)):
                self.assert_rejected(raw)

    def test_rejects_different_run_attempt_and_boolean_attempt(self):
        for raw in (self.raw(run_id="13"), self.raw(run_attempt=2), self.raw(run_attempt=True)):
            self.assert_rejected(raw)
        self.assert_rejected(self.raw(), env=self.env | {"GITHUB_RUN_ATTEMPT": "2"})
        self.assert_rejected(self.raw(), expected=replace(self.expected, run_id="13"))

    def test_rejects_expired_exact_reserve_and_bool_expiry(self):
        for expires in (999, 1000 + auth.JOB_RESERVE, True):
            self.assert_rejected(self.raw(expires=expires))

    def test_rejects_workflow_execution_source_or_lock_drift_before_start(self):
        for name in ("workflow_sha", "execution_sha", "source_sha", "dependency_lock_sha256"):
            with self.subTest(pin=name):
                self.assert_rejected(self.raw(pins=self.pins | {name: "z"}))
                self.assert_rejected(self.raw(), expected=replace(self.expected, **{name: "z"}))

    def test_worker_hold_is_not_retried_or_converted_into_receipt(self):
        self.start.side_effect = auth.Hold("synthetic child rejected")
        with self.assertRaisesRegex(auth.Hold, "synthetic child rejected"):
            self.run_input(self.raw())
        self.start.assert_called_once()
