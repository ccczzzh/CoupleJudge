"""Offline integration only. No actual receipt, GitHub, Docker or socket operations."""
import base64
from concurrent.futures import ThreadPoolExecutor
import json
from threading import Barrier
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage_tcp4
import test_continuation_binding as fixtures

REVIEW, OWNER_COMMENT, EXACT = 7999999999, 8000000000, 8000000001
IDS = (OWNER_COMMENT, REVIEW, EXACT)


class Integration(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch('subprocess.Popen', side_effect=AssertionError('process')))
        self.enterContext(patch('socket.socket', side_effect=AssertionError('socket')))
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.app = app = stage_tcp4.stage()
        self.window = self.root / app.WINDOW
        self.host = host = app.pinned(app.HERE / 'fixture' / 'host.py', app.HOST)
        guard = host.read_guard()
        self.assertEqual(guard['MERGE'], 'a5f953914652909af4cd4d3f84e455c3f45d45cc')
        guard['ROOT'] = self.root
        host.read_guard = lambda: guard

        def snapshot(count):
            return json.dumps({'nftables': [{'rule': dict(family='inet', table='btwn_g02',
                handle=i, expr=[{'counter': dict(packets=n, bytes=n*60)}, {}])}
                for i, n in enumerate([0, count, 0, 0])]}).encode()

        zero, one = snapshot(0), snapshot(1)
        installer = self.root / 'install.py'
        self.receipt = guard['receipt'] = Mock(return_value=(installer, b'prior', zero))
        self.mod = Mock()
        self.mod.nft.side_effect = [zero, zero, one, one]
        with patch.multiple(fixtures, DELIVERY=app.DELIVERY, STORAGE_MERGE=app.FINAL):
            self.data = fixtures.fixture(True)
        self.owner = self.data['issues/comments/13']
        for old, new in [(11, 7681214469), (12, 7681378360), (13, OWNER_COMMENT)]:
            row = self.data.pop(f'issues/comments/{old}')
            row['id'] = new
            self.data[f'issues/comments/{new}'] = row
            self.owner['body'] = self.owner['body'].replace(f' {old}:', f' {new}:')
        self.active = self.root / 'h3-fixture-window' / 'active'
        self.mod.live_guard.return_value = {'utc': 'now', 'states': {'main': 'current'}}
        self.zero, self.one = zero, one
        c = fixtures.c
        commit, tree = 'a'*40, 'b'*40
        self.data[app.HEAD] = dict(sha=commit, commit={'tree': {'sha': tree}},
                                   parents=[{'sha': app.BASE}])
        for name in ('stage_tcp4.py', 'tcp4_continuation.py', 'fixture/host.py', 'continuation_binding.py'):
            raw = (app.HERE / name).read_bytes()
            key = 'contents/' + c.PATH.rsplit('/', 1)[0] + '/' + name + '?ref=' + commit
            self.data[key] = dict(encoding='base64', content=base64.b64encode(raw).decode(),
                                  sha=c.git_sha(raw))
        pins = f'{commit} {tree} {app.STAGE_SHA} {app.CALLER_SHA} {app.HOST} {app.BINDING} {app.ELF}'
        date = '2026-12-13T21:04:30Z'
        self.review = dict(self.owner, id=REVIEW, created_at=date, updated_at=date,
                           body='PASS_SCOPED G02_TCP4_RETRY ' + pins)
        self.data[f'issues/comments/{REVIEW}'] = self.review
        refs = ' '.join(f'{r["id"]}:{c.OWNER}:{c.sha(r["body"].encode())}'
                        for r in (self.review, self.owner))
        local = app.local_digest(c, guard, b'prior', zero, self.mod.live_guard.return_value)
        date = '2026-12-13T21:06:00Z'
        self.exact = dict(self.owner, id=EXACT, created_at=date, updated_at=date,
            body=f'AUTHORIZE_G02_TCP4_ONLY {pins} {app.FINAL} {refs} INDEPENDENT_SESSION_CONFIRMED '
                 f'SAME_ACCOUNT_REVIEW_NO_DEVELOPMENT_ATTESTED NO_FIFO {local}')
        self.data[f'issues/comments/{EXACT}'] = self.exact
        self.mod.api.side_effect = self.data.__getitem__
        original = app.pinned

        def load(path, digest):
            if path == installer:
                self.assertEqual(digest, guard['INSTALL_SHA'])
                return self.mod
            module = original(path, digest)
            return host if path.name == 'host.py' else module
        app.pinned = load
        clock = self.enterContext(patch('time.monotonic_ns', side_effect=range(100)))

        def collect(folder, case, token, log):
            self.assertEqual((folder, case), (self.window, 'tcp4'))
            for key in ('ready', 'send_start', 'send_end', 'complete'):
                log[key] = clock()
        host._collect = Mock(side_effect=collect)

    def retry(self):
        return self.app.retry('tcp4', *IDS)

    def test_success_and_no_replay(self):
        record = json.loads((self.retry() / 'record.json').read_bytes())
        self.assertEqual(record['status'], 'SCOPED_WINDOW_ONLY')
        self.assertEqual(record['delta'][1], [1, 60])
        self.assertFalse(self.active.exists())
        self.assertEqual(self.receipt.call_count, 7)
        self.assertEqual(self.mod.live_guard.call_count, 6)
        self.assertEqual(self.mod.verify.call_count, 6)
        with self.assertRaisesRegex(ValueError, 'existing'):
            self.retry()
        self.host._collect.assert_called_once()

    def test_invalid_or_stale(self):
        for change in [dict(body='wrong'), dict(created_at='2026-12-13T21:04:00Z',
                                                updated_at='2026-12-13T21:04:00Z')]:
            with patch.dict(self.owner, change), self.assertRaisesRegex(RuntimeError, 'Owner retry|retry review'):
                self.retry()
        self.assertFalse(self.window.exists())
        self.mod.nft.assert_not_called()

    def test_drift_before(self):
        self.data['commits/main']['sha'] = '0'*40
        with self.assertRaisesRegex(RuntimeError, 'main drift'):
            self.retry()
        self.assertFalse(self.window.exists())

    def test_drift_after(self):
        self.mod.api.side_effect = lambda key: ({'sha': '0'*40}
            if key == 'commits/main' and self.mod.nft.call_count == 4 else self.data[key])
        with self.assertRaisesRegex(RuntimeError, 'main drift'):
            self.retry()
        self.assertEqual(json.loads((self.window / 'record.json').read_bytes())['status'], 'STOPPED')
        self.assertTrue(self.active.exists())

    def test_pins(self):
        with patch.object(stage_tcp4, 'CALLER', '0'*64), self.assertRaises(RuntimeError):
            stage_tcp4.stage()
        for name in ('HOST', 'BINDING', 'ELF'):
            with patch.object(self.app, name, '0'*64), self.assertRaises((RuntimeError, ValueError)):
                self.retry()
        self.receipt.assert_not_called()

    def test_scope_and_active(self):
        with self.assertRaises(ValueError):
            self.app.retry('tcp6', *IDS)
        active = self.root / 'h3-fixture-window' / 'active'
        active.parent.mkdir()
        active.touch()
        with self.assertRaisesRegex(ValueError, 'active'):
            self.retry()
        self.receipt.assert_not_called()

    def test_live_guard_failure(self):
        self.mod.live_guard.side_effect = RuntimeError('guard')
        with self.assertRaisesRegex(RuntimeError, 'guard'):
            self.retry()
        self.host._collect.assert_not_called()


    def assert_blocked(self):
        with self.assertRaises((RuntimeError, ValueError)):
            self.retry()
        self.assertFalse(self.active.exists() or self.window.exists())
        self.host._collect.assert_not_called()

    def test_exact_tuple(self):
        words = self.exact['body'].split()
        for i, field in enumerate(('scope', 'commit', 'tree', 'stage', 'caller', 'host', 'binding',
                                   'elf', 'main', 'review', 'transition', 'session', 'attestation',
                                   'fifo', 'prerequisites')):
            altered = words.copy()
            altered[i] = '0' * len(words[i])
            with self.subTest(field=field), patch.dict(self.exact, body=' '.join(altered)):
                self.assert_blocked()

    def test_records(self):
        for row in (self.review, self.exact):
            for change in (dict(id=1), dict(issue_url='wrong'), dict(updated_at='edited'),
                           dict(user=dict(id=42, login='other')), dict(body='HOLD'),
                           dict(created_at='2026-12-13T21:05:00Z', updated_at='2026-12-13T21:05:00Z')):
                with self.subTest(row=row['id'], change=change), patch.dict(row, change):
                    self.assert_blocked()
        with patch.dict(self.exact, author_association='MEMBER'):
            self.assert_blocked()
        with patch.dict(self.data[self.app.HEAD], parents=[]):
            self.assert_blocked()
        with patch.dict(self.data[self.app.HEAD]['commit']['tree'], sha='c'*40):
            self.assert_blocked()
        raw = b'foreign'
        key = next(k for k in self.data if 'stage_tcp4.py?' in k)
        with patch.dict(self.data[key], sha=fixtures.c.git_sha(raw), content=base64.b64encode(raw).decode()):
            self.assert_blocked()

    def test_receipt_change_before_lock(self):
        path, prior, installed = self.receipt.return_value
        self.receipt.side_effect = [(path, prior, installed), (path, b'drift', installed)]
        self.assert_blocked()

    def test_live_change_before_entry(self):
        valid = self.mod.live_guard.return_value
        self.mod.live_guard.side_effect = [valid, valid, valid, {'states': {}}]
        with self.assertRaisesRegex(ValueError, 'prerequisite'):
            self.retry()
        self.assertTrue(self.active.exists())
        self.host._collect.assert_not_called()

    def test_setup_failure(self):
        mkdir = Path.mkdir
        def fail(path, *a, **kw):
            if path == self.window:
                raise OSError('setup')
            return mkdir(path, *a, **kw)
        with patch.object(Path, 'mkdir', fail), self.assertRaisesRegex(OSError, 'setup'):
            self.retry()
        self.assertEqual(len(self.active.read_bytes()), 32)
        self.host._collect.assert_not_called()

    def test_foreign_marker_on_release(self):
        dump = json.dump
        def replace(*args, **kwargs):
            dump(*args, **kwargs)
            self.active.unlink()
            self.active.write_bytes(b'foreign')
        with patch.object(json, 'dump', replace), self.assertRaisesRegex(ValueError, 'ownership'):
            self.retry()
        self.assertEqual(self.active.read_bytes(), b'foreign')

    def test_original_wins_after_retry_precheck(self):
        barrier = Barrier(2, timeout=10)
        def pause():
            barrier.wait()
            barrier.wait()
            return self.mod.live_guard.return_value
        self.mod.live_guard.side_effect = pause
        with ThreadPoolExecutor(1) as pool:
            retry = pool.submit(self.retry)
            barrier.wait()
            with patch.object(self.host.runpy, 'run_path', side_effect=RuntimeError('setup')), \
                    self.assertRaisesRegex(RuntimeError, 'setup'):
                self.host.run_case('tcp4')
            original = self.active.read_bytes()
            barrier.wait()
            with self.assertRaises(FileExistsError):
                retry.result()
        self.assertEqual(self.active.read_bytes(), original)
        self.assertFalse(self.window.exists())
        self.host._collect.assert_not_called()

    def test_retry_wins_original_contends(self):
        barrier = Barrier(2, timeout=10)
        collect = self.host._collect.side_effect
        def pause(*args):
            barrier.wait()
            barrier.wait()
            collect(*args)
        self.host._collect.side_effect = pause
        with ThreadPoolExecutor(1) as pool:
            retry = pool.submit(self.retry)
            barrier.wait()
            token = self.active.read_bytes()
            with self.assertRaises(FileExistsError):
                self.host.run_case('tcp4')
            self.assertEqual(token, self.active.read_bytes())
            barrier.wait()
            self.assertEqual(retry.result(), self.window)
        self.assertFalse(self.active.exists())
        self.host._collect.assert_called_once()

    def test_two_retries_one_exclusive_create(self):
        barrier = Barrier(2, timeout=10)
        original = Path.open
        def synchronized(path, mode='r', *args, **kwargs):
            if path == self.active and mode == 'x':
                barrier.wait()
                try:
                    return original(path, mode, *args, **kwargs)
                finally:
                    barrier.wait()
            return original(path, mode, *args, **kwargs)
        with patch.object(Path, 'open', synchronized), ThreadPoolExecutor(2) as pool:
            futures = [pool.submit(self.retry) for _ in range(2)]
            self.assertCountEqual([type(f.exception()) for f in futures], [type(None), FileExistsError])
        self.host._collect.assert_called_once()
        self.assertFalse(self.active.exists())

    def test_record_failure_retains_lock(self):
        with patch.object(json, 'dump', side_effect=OSError('record')), self.assertRaisesRegex(OSError, 'record'):
            self.retry()
        self.assertEqual(len(self.active.read_bytes()), 32)
        self.assertTrue((self.window / 'tail.json').exists())
        with self.assertRaisesRegex(ValueError, 'active'):
            self.retry()
        self.host._collect.assert_called_once()

    def test_original_success_releases(self):
        self.host.observe = Mock(side_effect=[(self.zero, self.zero), (self.zero, self.one)])
        self.mod.nft.side_effect = [self.zero, self.one]
        def collect(folder, case, token, log):
            self.assertEqual(self.active.read_text(), token)
            for key in ('ready', 'send_start', 'send_end', 'complete'):
                log[key] = self.host.time.monotonic_ns()
        self.host._collect.side_effect = collect
        with patch.object(self.host.runpy, 'run_path', return_value={'nft': self.mod.nft,
                                                                   'verify': self.mod.verify}):
            self.host.run_case('tcp4')
        self.assertFalse(self.active.exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
