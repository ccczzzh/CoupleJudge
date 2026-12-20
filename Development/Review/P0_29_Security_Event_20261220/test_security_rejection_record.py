import unittest
from datetime import datetime, timedelta, timezone
from uuid import UUID

from security_rejection_record import SecurityRejection, rejection_record


STAMP = datetime(2026, 12, 20, 13, 15, 29, 123456, tzinfo=timezone.utc)


class RejectionRecordTests(unittest.TestCase):
    def test_supported_events_have_only_reviewed_fields(self):
        for event in SecurityRejection:
            with self.subTest(event=event):
                record = rejection_record(event=event, observed_at=STAMP)
                event_id = record.pop("event_id")
                self.assertEqual(UUID(hex=event_id).version, 4)
                self.assertEqual(record, {
                    "event": event.value,
                    "outcome": "rejected",
                    "occurred_at": "2026-12-20T13:15:29+00:00",
                })

    def test_freeform_events_do_not_enter_output_or_errors(self):
        for value in ("authentication_failed", "Bearer fixture-token"):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "^unsupported security event$"):
                    rejection_record(event=value, observed_at=STAMP)

    def test_timestamp_must_be_explicit_utc_datetime(self):
        class UntrustedDatetime(datetime):
            pass

        for invalid in (
            STAMP.replace(tzinfo=None),
            STAMP.replace(tzinfo=timezone(timedelta(hours=1))),
            UntrustedDatetime(2026, 12, 20, tzinfo=timezone.utc),
            "2026-12-20T13:15:29+00:00",
        ):
            with self.assertRaisesRegex(ValueError, "^security event time must be UTC$"):
                rejection_record(event=SecurityRejection.ACCESS_DENIED, observed_at=invalid)

    def test_request_fields_and_caller_event_id_are_not_inputs(self):
        event = SecurityRejection.ACCESS_DENIED
        for key in ("token", "request", "message", "account_id", "event_id"):
            with self.subTest(key=key), self.assertRaises(TypeError):
                rejection_record(event=event, observed_at=STAMP, **{key: "fixture-text"})

    def test_records_do_not_share_state_or_identifiers(self):
        event = SecurityRejection.ACCESS_DENIED
        first = rejection_record(event=event, observed_at=STAMP)
        second = rejection_record(event=event, observed_at=STAMP)
        self.assertNotEqual(first["event_id"], second["event_id"])
        first["outcome"] = "changed by caller"
        self.assertEqual(second["outcome"], "rejected")


if __name__ == "__main__":
    unittest.main()
