"""Synthetic gap checks only. Run with isolated Python -I -B."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import ModuleType
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent


def offline(event, args):
    if event.startswith(('subprocess.', 'socket.', 'os.exec', 'os.spawn', 'os.system')):
        raise RuntimeError('external operation prohibited')


sys.addaudithook(offline)


def load(name, digest):
    path = HERE / name
    source = path.read_bytes()
    if sha256(source).hexdigest() != digest:
        raise RuntimeError('pinned source drift')
    module = ModuleType(path.stem)
    module.__file__ = str(path)
    exec(compile(source, str(path), 'exec'), module.__dict__)
    return module


host = load('fixture/host.py', '767c59d80a7655bc93e6a66e2be500a4700c0a49d9b5888636736941cca8b2af')
plan = load('remaining_window.py', '52ed54a634fd972007420bf4a7baabcd21205c4b8516fd1be40b8c84983c104b')
ORDER = ('tcp6', 'dns-tcp6', 'dns-tcp4', 'new3306')


def snapshot(counts):
    return json.dumps({'nftables': [
        {'rule': {'family': 'inet', 'table': 'btwn_g02', 'handle': i + 2,
                  'expr': [{'counter': {'packets': n, 'bytes': n*(80 if i == 2 else 60)}},
                           {'drop' if i else 'accept': None}]}}
        for i, n in enumerate(counts)]}).encode()


class Remaining(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.guards = 0
        self.counts = [0]*4
        self.base = snapshot(self.counts)
        self.change = lambda log, files: None

    def current(self):
        self.guards += 1
        if self.guards == getattr(self, 'stop', None):
            raise RuntimeError('lost guard')

    def collect(self, case, token):
        self.calls.append(case)
        i = len(self.calls) - 1
        family = (2, 2, 1, 1)[i]
        src = 3306 if i == 3 else 45000+i
        dst = (41371, 53, 53, 41371)[i]
        start = snapshot(self.counts)
        self.counts[family] += 1
        end = snapshot(self.counts)
        delta = [[0, 0] for _ in range(4)]
        delta[family] = [1, 80 if family == 2 else 60]
        log = {key: i*100_000_000_000+j*1_000_000_000 for j,key in enumerate(plan.STAMPS)}
        log.update(case=case, token=token, elf=host.ELF_SHA, status='SCOPED_WINDOW_ONLY',
                   sender_pid=11, receiver_pid=12, send_exit=0, receive_exit=0, delta=delta,
                   socket=dict(source_port=src, destination_port=dst, inode=i+100,
                               witness_pid=21, sender_pid=22, segs_out=1, retrans=0))
        triple = f'{src} {dst} {i+100}'
        rx, tx = f'receive {case} {token} 21', f'send {case} {token} 22'
        files = {'quiet.json':start, 'start.json':start, 'end.json':end, 'tail.json':end,
                 'receive.err':b'', 'send.err':b'',
                 'receive.out':(f'{rx} 1 READY\n{rx} 3 WITNESS {triple}\n'
                                f'{rx} 4000000001 NO_DELIVERY\n').encode(),
                 'send.out':f'{tx} 2 START\n{tx} 4 SOCKET {triple} 2 1 0 0 0 0\n'.encode()}
        self.change(log,files)
        return log,files

    def series(self, order=ORDER):
        plan.ordered_negatives(host, self.base, order, self.current, self.collect)

    def test_four_separate_receipts(self):
        self.series()
        self.assertEqual(self.calls, list(ORDER))
        self.assertEqual(self.guards, 12)
        self.assertEqual(self.counts, [0,2,2,0])

    def test_omissions_reordering_echo_and_replays_rejected_before_collection(self):
        for bad in (ORDER[1:], ORDER[::-1], ORDER+('echo',), ('tcp4',), ('udp6',), ORDER*2):
            with self.assertRaisesRegex(ValueError, 'unexpected negative plan'):
                self.series(bad)
        self.assertFalse(self.calls)

    def test_reused_token_stops_before_dns(self):
        with patch.object(plan.secrets, 'token_hex', return_value='a'*32):
            with self.assertRaisesRegex(ValueError, 'reused window token'):
                self.series()
        self.assertEqual(self.calls, ['tcp6'])

    def test_loss_of_ownership_stops_before_next_attempt(self):
        self.stop = 3
        with self.assertRaisesRegex(RuntimeError, 'lost guard'):
            self.series()
        self.assertEqual(self.calls, ['tcp6'])

    def test_dns_cannot_reuse_ordinary_socket_witness(self):
        def wrong(log,files):
            if log['case']=='dns-tcp6':
                files['receive.out']=files['receive.out'].replace(b' 53 ',b' 41371 ')
        self.change = wrong
        with self.assertRaisesRegex(ValueError,'independent socket mismatch'):
            self.series()
        self.assertEqual(self.calls, list(ORDER[:2]))

    def test_intercase_activity(self):
        def unrelated(log,files):
            if log['case']=='tcp6':
                self.counts[1] += 1
        self.change = unrelated
        with self.assertRaisesRegex(ValueError,'background activity'):
            self.series()
        self.assertEqual(self.calls,list(ORDER[:2]))

    def test_late_or_ambiguous_exit_stops(self):
        for key,value,reason in [('send_exit',False,'process exit'),
                                 ('receive_exit',1,'process exit'),
                                 ('end.json_end',19_000_000_000,'timing ambiguity'),
                                 ('status','STOPPED','window identity'),
                                 ('delta',[[0,0]]*4,'counter receipt mismatch')]:
            with self.subTest(key=key):
                self.setUp()
                self.change=lambda log,files:log.update({key:value})
                with self.assertRaisesRegex(ValueError,reason):
                    self.series()
                self.assertEqual(self.calls,['tcp6'])

    def test_new3306_source_is_not_destination(self):
        def wrong(log,files):
            if log['case']=='new3306':
                files['send.out']=files['send.out'].replace(b' 3306 ',b' 44000 ')
        self.change=wrong
        with self.assertRaisesRegex(ValueError,'TCP identity'):
            self.series()
        self.assertEqual(self.calls,list(ORDER))


if __name__ == '__main__':
    unittest.main(verbosity=2)
