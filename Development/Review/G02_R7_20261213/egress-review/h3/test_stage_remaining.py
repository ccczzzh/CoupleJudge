"""Incremental entry tests. No external commands, sockets or live paths."""
import runpy
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch


def deny(event, args):
    if event.startswith(('socket.', 'subprocess.', 'sqlite3.', 'os.system', 'os.spawn')):
        raise AssertionError(event)


sys.addaudithook(deny)
here = Path(__file__).resolve().parent
e = NS(**runpy.run_path(str(here / 'stage_remaining.py')))
b = e.pinned('continuation_binding.py')
legacy = e.pinned('tcp4_continuation.py')
plan = e.pinned('remaining_window.py')
host = e.pinned('fixture/host.py')
review, grant = 8000000001, 8000000002
pins = 'synthetic'
merged = '2026-01-01T00:00:00Z'


class Binding(unittest.TestCase):
    def setUp(self):
        def row(n, t, body):
            return dict(id=n, created_at=t, updated_at=t, body=body,
                        user=dict(login='ccczzzh', id=b.OWNER), author_association='OWNER',
                        issue_url=f'https://api.github.com/repos/{b.REPO}/issues/111')
        self.r = row(review, '2026-01-01T00:00:01Z', 'PASS_SCOPED G02_NEGATIVE_ENTRY ' + pins)
        self.body = (f'AUTHORIZE_G02_MEASURE {pins} {review}:{b.OWNER}:'
                     + e.digest(self.r['body'].encode()) + ' INDEPENDENT_SESSION_CONFIRMED '
                     'SAME_ACCOUNT_REVIEW_NO_DEVELOPMENT_ATTESTED OPERATOR=28344912 '
                     'READ_ONLY_PREREQUISITES NO_ECHO NO_FIFO ONCE h3-negatives-7710313145-measure '
                     'HOST9 COUNTER15 1767225900 -')
        self.g = row(grant, '2026-01-01T00:00:02Z', self.body)

    def auth(self, now=1767225610, mode='measure'):
        with patch.object(time, 'time', return_value=now):
            return e.authorize(lambda p: self.r if p.endswith(str(review)) else self.g,
                               b, mode, pins, merged, review, grant)

    def test_distinct_grants(self):
        self.assertEqual(self.auth()[1], '-')
        self.assertRaises(RuntimeError, self.auth, mode='negative')
        self.g['body'] = self.body.replace('_MEASURE', '_NEGATIVE').replace(
            'READ_ONLY_PREREQUISITES', e.SCOPE).replace('-measure ', ' ')[:-1] + 'a'*64
        self.assertEqual(self.auth(mode='negative')[1], 'a'*64)
        self.assertRaises(RuntimeError, self.auth)

    def test_authority_and_expiry(self):
        for now in (1767225601, 1767225900):
            self.assertRaises(RuntimeError, self.auth, now)
        for part in ('SAME_ACCOUNT', pins, 'NO_ECHO', 'HOST9', 'NO_FIFO'):
            self.g['body'] = self.body.replace(part, '')
            self.assertRaises(RuntimeError, self.auth)
        self.g['body'] = self.body
        self.g['user']['id'] += 1
        self.assertRaises(RuntimeError, self.auth)
        self.g['user']['id'] = b.OWNER
        self.r['updated_at'] = merged
        self.assertRaises(RuntimeError, self.auth)

    def test_transition_requires_both_exact_merges(self):
        def rows(extra=False):
            files = [dict(filename=f, status='modified') for f in
                     ['TODOLIST.md','docs/LESSONS_LEARNED.md','docs/BASELINE_REGISTRY.json']]
            return [(None,None,None,e.PR118,files[:1],None),
                    (dict(merged_at=merged),None,None,'m',files + files[:int(extra)],None)]
        binding = Mock()
        binding.merged.side_effect = rows()
        self.assertEqual(e.transition(None, binding, Mock()), ('m', merged))
        binding.merged.assert_called_with(None,119,e.PR118,e.DOC,e.TREE)
        binding.merged.side_effect = rows(True)
        self.assertRaises(RuntimeError, e.transition, None, binding, Mock())
        binding.merged.side_effect = rows()[:1] + [RuntimeError('not merged')]
        self.assertRaises(RuntimeError, e.transition, None, binding, Mock())
        api = lambda _: dict(sha='m', commit=dict(tree=dict(sha=e.TREE)))
        self.assertRaises(RuntimeError, e.exact, api, 'main', 'other', e.TREE)
        self.assertRaises(RuntimeError, e.exact, api, 'main', 'm', 'other')

    def test_cli_rejects_out_of_scope(self):
        for op in ('echo','tcp4','udp','retry',''):
            self.assertRaises(RuntimeError, e.main, [op, e.BASE, str(review), str(grant)])
        self.assertEqual(host.ELF_SHA, legacy.ELF)
        self.assertEqual(plan.NEGATIVES, e.ORDER)


def save(path, data):
    with path.open('xb') as f:
        f.write(data)


class Entry(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir='Testing/Runs/G02_7710313145')
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.active = self.root / 'h3-fixture-window' / 'active'
        self.out = self.root / e.RUN
        self.state = 'stable'
        self.invoked = []
        self.mod = NS(save=save, verify=Mock(), nft=Mock(return_value=b'constant'))
        self.snapshot = lambda: self.state

    def invoke(self, receipt='-', recheck=lambda: None):
        mode = 'measure' if receipt == '-' else 'negative'
        auth = (time.time()+300, receipt, 'grant-hash', 'ref')
        return e.execute(mode,pins,review,grant+int(mode=='negative'),auth,self.root,
                         legacy,self.series,self.mod,recheck,self.snapshot,self.one)

    def series(self, current, one):
        for case in e.ORDER:
            current()
            one(case,'synthetic')

    def one(self, folder, current, clock, case, token):
        self.assertTrue(self.active.exists())
        def child(out, label, nonce, log):
            self.invoked.append(label)
            for role in ('send','receive'):
                save(out/(role+'.out'),b'mock')
                save(out/(role+'.err'),b'')
            log['socket'] = 'mock'
        stub = NS(ELF_SHA='mock', _collect=child, _deltas=Mock(return_value=[]),
                  _check_pair=Mock(return_value='mock'))
        return e.collect(folder,stub,self.mod,dict(LIST=[],compare=Mock()),b'',b'',
                         current,clock,case,token)

    def test_receipt_release_and_one_use(self):
        receipt = self.invoke()
        self.assertFalse(self.active.exists())
        self.assertEqual(self.invoked, [])
        self.assertRaises(RuntimeError,self.invoke)
        self.assertRaises(RuntimeError,self.invoke,'a'*64)
        self.invoke(receipt)
        self.assertEqual(self.invoked,list(e.ORDER))
        self.assertFalse(self.active.exists())
        for case in e.ORDER:
            self.assertEqual(len(list((self.out/case).iterdir())),9)
        self.assertRaises(RuntimeError,self.invoke,receipt)

    def test_state_change_retains_marker(self):
        receipt = self.invoke()
        self.state = 'changed'
        self.assertRaises(RuntimeError,self.invoke,receipt)
        self.assertTrue(self.active.exists())
        self.assertTrue((self.out/'failure.json').exists())
        self.assertFalse((self.out/'released.json').exists())
        self.assertEqual(self.invoked,[])

    def test_quiet_violation_no_dispatch(self):
        receipt = self.invoke()
        self.mod.nft.side_effect = [b'quiet',b'changed']
        self.assertRaises(RuntimeError,self.invoke,receipt)
        self.assertEqual(self.invoked,[])
        self.assertTrue((self.out/e.ORDER[0]/'record.json').exists())
        self.assertTrue(self.active.exists())

    def test_trailing_activity_no_next_case(self):
        receipt = self.invoke()
        self.mod.nft.side_effect = [b's',b's',b'e',b'changed']
        self.assertRaises(RuntimeError,self.invoke,receipt)
        self.assertEqual(self.invoked,[e.ORDER[0]])
        self.assertFalse((self.out/'released.json').exists())

    def test_revocation_and_lock(self):
        receipt = self.invoke()
        check = Mock(side_effect=[None,RuntimeError('revoked')])
        self.assertRaises(RuntimeError,self.invoke,receipt,check)
        self.assertTrue(self.active.exists())
        self.assertEqual(self.invoked,[])

    def test_existing_lock_not_removed(self):
        self.active.parent.mkdir()
        save(self.active,b'other')
        self.assertRaises(RuntimeError,self.invoke)
        self.assertEqual(self.active.read_bytes(),b'other')


if __name__ == '__main__':
    unittest.main(verbosity=2)
