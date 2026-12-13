"""Offline integration only. No actual receipt, GitHub, Docker or socket operations."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage_tcp4
import test_continuation_binding as fixtures

OWNER_COMMENT = 8000000000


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
        return self.app.retry('tcp4', OWNER_COMMENT)

    def test_success_and_no_replay(self):
        record = json.loads((self.retry() / 'record.json').read_bytes())
        self.assertEqual(record['status'], 'SCOPED_WINDOW_ONLY')
        self.assertEqual(record['delta'][1], [1, 60])
        self.assertEqual(self.receipt.call_count, 3)
        self.assertEqual(self.mod.live_guard.call_count, 4)
        self.assertEqual(self.mod.verify.call_count, 6)
        with self.assertRaisesRegex(ValueError, 'existing'):
            self.retry()
        self.host._collect.assert_called_once()

    def test_invalid_or_stale(self):
        for change in [dict(body='wrong'), dict(created_at='2026-12-13T21:04:00Z',
                                                updated_at='2026-12-13T21:04:00Z')]:
            with patch.dict(self.owner, change), self.assertRaisesRegex(RuntimeError, 'Owner retry'):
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

    def test_pins(self):
        with patch.object(stage_tcp4, 'CALLER', '0'*64), self.assertRaises(RuntimeError):
            stage_tcp4.stage()
        for name in ('HOST', 'BINDING', 'ELF'):
            with patch.object(self.app, name, '0'*64), self.assertRaises((RuntimeError, ValueError)):
                self.retry()
        self.receipt.assert_not_called()

    def test_scope_and_active(self):
        with self.assertRaises(ValueError):
            self.app.retry('tcp6', OWNER_COMMENT)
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


if __name__ == '__main__':
    unittest.main(verbosity=2)
