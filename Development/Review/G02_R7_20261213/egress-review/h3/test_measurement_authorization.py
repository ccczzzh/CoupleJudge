"""Synthetic gap-only authorization-chain tests; no Windows/Docker operations."""
import json
import runpy
import sys
import tempfile
import time
import unittest
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch


def deny(event, args):
    if event.startswith(('socket.', 'subprocess.', 'sqlite3.', 'os.system', 'os.spawn', 'os.exec')):
        raise AssertionError(event)


sys.addaudithook(deny)
e = NS(**runpy.run_path(str(Path(__file__).with_name('stage_remaining.py'))))
b = NS(REPO='ccczzzh/CoupleJudge', OWNER=28344912,
       positive=lambda value: type(value) is int and value > 0)
REVIEW, MEASURE, NEGATIVE = 8000000011, 8000000012, 8000000013
MERGED = '2026-01-01T00:00:00Z'
PINS = 'synthetic'
ISSUED = 1767225602
COMPLETED = ISSUED + 8
EXPIRES = ISSUED + 20
NEG_ISSUED = EXPIRES + 10
STATE = 'a'*64


def stamp(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def row(number, when, body):
    return dict(id=number, created_at=stamp(when), updated_at=stamp(when), body=body,
                user=dict(id=b.OWNER, login='ccczzzh'), author_association='OWNER',
                issue_url=f'https://api.github.com/repos/{b.REPO}/issues/111')


def save(path, data):
    with path.open('xb') as stream:
        stream.write(data)


class MeasurementAuthorization(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.measure = self.root / (e.RUN + '-measure')
        self.active = self.root / 'h3-fixture-window' / 'active'
        self.negative = self.root / e.RUN
        self.clock = COMPLETED
        review = row(REVIEW, ISSUED-1, 'PASS_SCOPED G02_NEGATIVE_ENTRY ' + PINS)
        self.ref = f"{REVIEW}:{b.OWNER}:{e.digest(review['body'].encode())}"
        self.rows = {REVIEW: review}
        self.rows[MEASURE] = row(MEASURE, ISSUED, self.body('measure', EXPIRES, '-'))
        self.legacy = NS(shared_window=Mock(side_effect=self.window))
        self.snapshot = Mock(return_value=STATE)
        self.recheck = Mock()
        self.plan = Mock(side_effect=self.series)
        self.one = Mock(side_effect=self.collect_one)
        self.mod = NS(save=save)
        self.measure_digest = self.invoke('measure', MEASURE)
        self.assertFalse(self.active.exists())
        self.assertFalse(self.plan.called)
        self.legacy.shared_window.reset_mock()
        self.snapshot.reset_mock()
        self.recheck.reset_mock()
        self.clock = NEG_ISSUED + 2

    def api(self, path):
        return self.rows[int(path.rsplit('/', 1)[1])]

    def body(self, mode, expires, local):
        scope = 'READ_ONLY_PREREQUISITES' if mode == 'measure' else e.SCOPE
        folder = e.RUN + '-measure' if mode == 'measure' else e.RUN
        return (f'AUTHORIZE_G02_{mode.upper()} {PINS} {self.ref} '
                'INDEPENDENT_SESSION_CONFIRMED SAME_ACCOUNT_REVIEW_NO_DEVELOPMENT_ATTESTED '
                f'OPERATOR={b.OWNER} {scope} NO_ECHO NO_FIFO ONCE {folder} '
                f'HOST9 COUNTER15 {expires} {local}')

    @contextmanager
    def window(self, marker, token, require):
        marker.parent.mkdir(exist_ok=True)
        save(marker, token.encode())
        yield lambda: require(marker.read_bytes() == token.encode(), 'ownership')
        marker.unlink()

    def series(self, current, one):
        for case in e.ORDER:
            current()
            one(case, 'synthetic')

    def collect_one(self, folder, current, clock, case, token):
        self.assertTrue(self.active.exists())
        path = folder / case
        path.mkdir()
        save(path / 'record.json', b'{}')

    def invoke(self, mode, grant):
        with patch.object(time, 'time', side_effect=lambda: self.clock):
            auth = e.authorize(self.api, b, mode, PINS, MERGED, REVIEW, grant)
            return e.execute(mode, PINS, REVIEW, grant, auth, self.root, self.legacy,
                             self.plan, self.mod, self.recheck, self.snapshot, self.one,
                             verify_prior=lambda prior: e.verify_measurement(
                                 self.api, b, PINS, MERGED, REVIEW, grant, prior, auth[3]))

    def bind_negative(self, issued=NEG_ISSUED, digest=None):
        # Model a valid subsequent Owner grant even if local evidence is altered.
        local = digest or e.digest((self.measure/'released.json').read_bytes())
        self.rows[NEGATIVE] = row(NEGATIVE, issued, self.body('negative', issued+300, local))

    def mutate_receipt(self, change, align_verified=True):
        path = self.measure/'released.json'
        receipt = json.loads(path.read_bytes())
        change(receipt)
        path.write_bytes(e.encode(receipt))
        if align_verified:
            prior = dict(receipt, status='VERIFIED_BEFORE_RELEASE')
            prior.pop('released', None)
            prior.pop('completed_at', None)
            (self.measure/'verified.json').write_bytes(e.encode(prior))

    def assert_blocked(self):
        self.bind_negative()
        with self.assertRaises((RuntimeError, KeyError, FileNotFoundError)):
            self.invoke('negative', NEGATIVE)
        self.legacy.shared_window.assert_not_called()
        self.snapshot.assert_not_called()
        self.recheck.assert_not_called()
        self.plan.assert_not_called()
        self.one.assert_not_called()
        self.assertFalse(self.negative.exists())
        self.assertFalse(self.active.exists())

    def test_valid_released_measurement_after_measure_grant_expires(self):
        receipt = json.loads((self.measure/'released.json').read_bytes())
        self.assertEqual(receipt['completed_at'], COMPLETED)
        self.assertEqual(receipt['grant_sha256'], e.digest(self.rows[MEASURE]['body'].encode()))
        self.assertEqual(self.measure_digest, e.digest((self.measure/'released.json').read_bytes()))
        self.assertGreater(self.clock, EXPIRES)
        self.bind_negative()
        self.invoke('negative', NEGATIVE)
        self.legacy.shared_window.assert_called_once()
        self.assertEqual(self.one.call_count, len(e.ORDER))
        self.assertFalse(self.active.exists())

    def test_missing_measurement_grant(self):
        del self.rows[MEASURE]
        self.assert_blocked()

    def test_non_owner_and_edited_measurement_grant(self):
        original = json.loads(json.dumps(self.rows[MEASURE]))
        for field, value in [('author_association','MEMBER'), ('updated_at',stamp(COMPLETED)),
                             ('issue_url','wrong'), ('user',dict(id=42,login='other'))]:
            with self.subTest(field=field):
                self.rows[MEASURE] = dict(original, **{field:value})
                self.assert_blocked()

    def test_wrong_measurement_grant_body(self):
        original = self.rows[MEASURE]['body']
        for old, new in [('READ_ONLY_PREREQUISITES',e.SCOPE), (e.RUN+'-measure',e.RUN),
                         ('NO_FIFO','FIFO'), ('OPERATOR=28344912','OPERATOR=42')]:
            with self.subTest(old=old):
                self.rows[MEASURE]['body'] = original.replace(old,new)
                self.mutate_receipt(lambda x: x.update(grant_sha256=e.digest(self.rows[MEASURE]['body'].encode())))
                self.assert_blocked()

    def test_wrong_receipt_provenance_even_with_new_owner_digest(self):
        original = json.loads((self.measure/'released.json').read_bytes())
        for key,value in [('grant_sha256','0'*64), ('review',REVIEW+1), ('scope','wrong'),
                          ('folder','wrong'), ('expires',EXPIRES+1), ('grant',True), ('grant',NEGATIVE)]:
            with self.subTest(key=key,value=value):
                self.mutate_receipt(lambda x: (x.update(original),x.update({key:value})))
                self.assert_blocked()

    def test_completion_outside_original_grant_or_after_negative_issue(self):
        for value in (ISSUED-1, EXPIRES, EXPIRES+1, NEG_ISSUED+1, None, True, float('nan')):
            with self.subTest(value=value):
                self.mutate_receipt(lambda x: x.update(completed_at=value))
                self.assert_blocked()

    def test_verified_record_missing_or_inconsistent(self):
        path = self.measure/'verified.json'
        path.write_bytes(b'{}')
        self.assert_blocked()
        path.unlink()
        self.assert_blocked()

    def test_failure_record_blocks_released_measurement(self):
        save(self.measure/'failure.json',b'{}')
        self.assert_blocked()

    def test_release_receipt_is_not_accepted_if_grant_expires_during_save(self):
        # Fresh isolated synthetic measure folder; old measurement evidence is untouched.
        self.root = self.root/'expiry-case'
        self.root.mkdir()
        self.active = self.root/'h3-fixture-window'/'active'
        self.measure = self.root/(e.RUN+'-measure')
        self.clock = COMPLETED
        def expire_after_write(path, data):
            save(path,data)
            if path.name == 'released.json':
                self.clock = EXPIRES
        self.mod = NS(save=expire_after_write)
        with self.assertRaisesRegex(RuntimeError,'grant expired'):
            self.invoke('measure',MEASURE)
        self.assertTrue((self.measure/'failure.json').exists())
        self.assertFalse(self.active.exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
