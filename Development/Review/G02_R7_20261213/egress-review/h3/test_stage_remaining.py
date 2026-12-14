"""Incremental entry tests. No external commands, sockets or live paths."""
import json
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


class Transition(unittest.TestCase):
    def setUp(self):
        # Reduced GitHub readback, no raw comments, credentials or runtime records.
        self.rows = json.loads(r'''{
  "pulls/118": {
    "number": 118,
    "state": "closed",
    "merged": true,
    "merge_commit_sha": "39d16731ad3a379c611b4b3e5aa894384b0e0f8d",
    "merged_at": "2026-12-14T10:11:26Z",
    "base": {
      "ref": "main",
      "repo": {
        "full_name": "ccczzzh/CoupleJudge"
      }
    },
    "head": {
      "sha": "16cd9d1f9cd024677b886949f7c4b795a16d2e8f",
      "repo": {
        "full_name": "ccczzzh/CoupleJudge"
      }
    }
  },
  "commits/16cd9d1f9cd024677b886949f7c4b795a16d2e8f": {
    "sha": "16cd9d1f9cd024677b886949f7c4b795a16d2e8f",
    "commit": {
      "tree": {
        "sha": "638c09c24f223174e9933d624981d1f3898d0e15"
      }
    },
    "parents": [
      {
        "sha": "e01fc1320326d0125800985248347388ed90d413"
      }
    ]
  },
  "commits/39d16731ad3a379c611b4b3e5aa894384b0e0f8d": {
    "sha": "39d16731ad3a379c611b4b3e5aa894384b0e0f8d",
    "commit": {
      "tree": {
        "sha": "638c09c24f223174e9933d624981d1f3898d0e15"
      }
    },
    "parents": [
      {
        "sha": "a2ba30c7179bbe9f4698c477e52cea1d8cbe1dc9"
      }
    ],
    "files": [
      {
        "filename": "TODOLIST.md",
        "status": "modified",
        "sha": "63f0997b66b6e022c861fdc3efda9f22e98801d1"
      }
    ]
  },
  "pulls/119": {
    "number": 119,
    "state": "closed",
    "merged": true,
    "merge_commit_sha": "32146f7db268c17ae3eae092d06f589a5bb813b0",
    "merged_at": "2026-12-14T20:07:19Z",
    "base": {
      "ref": "main",
      "repo": {
        "full_name": "ccczzzh/CoupleJudge"
      }
    },
    "head": {
      "sha": "b320b201142783b359af98a0e5a29fd59bc90426",
      "repo": {
        "full_name": "ccczzzh/CoupleJudge"
      }
    }
  },
  "commits/b320b201142783b359af98a0e5a29fd59bc90426": {
    "sha": "b320b201142783b359af98a0e5a29fd59bc90426",
    "commit": {
      "tree": {
        "sha": "60837d44b00af519e03ca1a15dc7389a29f9eabe"
      }
    },
    "parents": [
      {
        "sha": "b4460a5b333e5c65a091c929519df70a2ced05ff"
      }
    ]
  },
  "commits/32146f7db268c17ae3eae092d06f589a5bb813b0": {
    "sha": "32146f7db268c17ae3eae092d06f589a5bb813b0",
    "commit": {
      "tree": {
        "sha": "60837d44b00af519e03ca1a15dc7389a29f9eabe"
      }
    },
    "parents": [
      {
        "sha": "39d16731ad3a379c611b4b3e5aa894384b0e0f8d"
      },
      {
        "sha": "b320b201142783b359af98a0e5a29fd59bc90426"
      }
    ]
  },
  "compare/39d16731ad3a379c611b4b3e5aa894384b0e0f8d...b320b201142783b359af98a0e5a29fd59bc90426": {
    "merge_base_commit": {
      "sha": "39d16731ad3a379c611b4b3e5aa894384b0e0f8d"
    },
    "status": "ahead",
    "behind_by": 0,
    "files": [
      {
        "filename": "TODOLIST.md",
        "status": "modified"
      },
      {
        "filename": "docs/BASELINE_REGISTRY.json",
        "status": "modified"
      },
      {
        "filename": "docs/LESSONS_LEARNED.md",
        "status": "modified"
      }
    ]
  }
}''')
        self.old = NS(FINAL=legacy.FINAL, transitions=Mock())
        self.previous = self.rows['commits/' + e.PR118]
        self.current = self.rows['commits/' + e.PR119_MAIN]
        # PR120 reduced immutable readback after the one actual Main merge.
        old_main = '32146f7db268c17ae3eae092d06f589a5bb813b0'
        head = '918cd09cdad8b059ecc096052cb4681b1ee12209'
        final = 'bba25393c68d2e105fe1032b90cda017c3719878'
        tree = 'b7f6d84bd9a1a54523b545ca4442af7448cc3146'
        repo = dict(full_name='ccczzzh/CoupleJudge')
        def commit(sha, parents):
            return dict(sha=sha, commit=dict(tree=dict(sha=tree)),
                        parents=[dict(sha=p) for p in parents])
        self.rows['pulls/120'] = dict(number=120, merged=True, state='closed',
            merge_commit_sha=final, merged_at='2026-12-14T22:26:35Z',
            base=dict(ref='main', repo=repo), head=dict(sha=head, repo=repo), user=dict(id=28344912))
        self.joint = self.rows['commits/' + head] = commit(head, (
            'e72f91a0bbd46498e57eea23217cb0bdb0cf4a7e', '0eb6ca54556e987e151e3e39dc99954b97bd39e5'))
        self.final = self.rows['commits/' + final] = commit(final, (old_main, head))
        paths = (
            ('AGENTS.md', 'modified', '24caf80dd7787e4b22c5dc6d0d300c1f38768ac2'),
            ('PROJECT_CONTROL_CENTER.md', 'modified', '0efbce34c38ca52ea799829f8db4557c7450e703'),
            ('README.en.md', 'modified', '8131687c69f04ece4eb84e8d41a969f1b1ff2a37'),
            ('README.md', 'modified', '8baf5eef9be72354a6e590fdf4c74ac41d5013ae'),
            ('RELEASE_EFFORT_ESTIMATE.md', 'added', '4313c94f16a565fb635a3509e83a6a20f3844716'),
            ('TODOLIST.md', 'modified', '37e018775be35fc0305aa131e52d06e8d0995683'),
            ('docs/BASELINE_REGISTRY.json', 'modified', '69dbbb51a5f80753e277ad0e21c7278c335cbeab'),
            ('docs/BTWN_V1_0_Daily_Handover_2026-12-14_EOD.md', 'added', 'ef454d4d469e752ce10c524bd969666380a64e4b'),
            ('docs/INDEX.md', 'modified', '7fd880c42fb63e26b5291489b578da7fac1109ef'),
            ('docs/LESSONS_LEARNED.md', 'modified', 'd1d84e35fd4185781d3e36af7b248675b14c4c18'),
        )
        self.files = [dict(filename=p, status=s, sha=h) for p, s, h in paths]
        self.rows[f'compare/{old_main}...{head}'] = dict(merge_base_commit=dict(sha=old_main),
            status='ahead', behind_by=0, files=self.files)
        self.review120 = self.rows['issues/comments/7715919662'] = dict(id=7715919662,
            issue_url='https://api.github.com/repos/ccczzzh/CoupleJudge/issues/120',
            created_at='2026-12-14T22:24:11Z', updated_at='2026-12-14T22:24:11Z', user=dict(id=28344912),
            body=f'PASS_SCOPED PR120_JOINT_TEN_PATH {head} {tree} {old_main} 60837d44b00af519e03ca1a15dc7389a29f9eabe')

    def verify(self):
        return e.transition(self.rows.__getitem__, b, self.old)

    def test_actual_graph(self):
        self.assertEqual(self.verify(), ('bba25393c68d2e105fe1032b90cda017c3719878', '2026-12-14T22:26:35Z'))
        self.old.transitions.assert_called_once()

    def test_wrong_parent_count_118(self):
        self.previous['parents'].append(self.rows['pulls/118']['head'])
        self.assertRaises(RuntimeError, self.verify)

    def test_wrong_blob_118(self):
        self.previous['files'][0]['sha'] = 'a'*40
        self.assertRaises(RuntimeError, self.verify)

    def test_missing_merge_119(self):
        self.rows['pulls/119']['merged'] = False
        self.assertRaises(RuntimeError, self.verify)

    def test_reordered_parents_119(self):
        self.current['parents'].reverse()
        self.assertRaises(RuntimeError, self.verify)

    def test_same_tree_different_main(self):
        other = 'c'*40
        self.rows['pulls/119']['merge_commit_sha'] = self.current['sha'] = other
        self.rows['commits/' + other] = self.current
        self.assertRaises(RuntimeError, self.verify)

    def test_extra_path(self):
        self.rows['compare/' + e.PR118 + '...' + e.DOC]['files'].append(
            dict(filename='extra', status='modified'))
        self.assertRaises(RuntimeError, self.verify)


    def test_wrong_joint_merge(self):
        self.rows['pulls/120']['merged'] = False
        self.assertRaises(RuntimeError, self.verify)

    def test_reordered_parents_120(self):
        self.final['parents'].reverse()
        self.assertRaises(RuntimeError, self.verify)

    def test_reordered_joint_candidate_parents(self):
        self.joint['parents'].reverse()
        self.assertRaises(RuntimeError, self.verify)

    def test_wrong_joint_tree_or_main(self):
        tree = self.final['commit']['tree']
        saved = tree['sha']
        tree['sha'] = 'a'*40
        self.assertRaises(RuntimeError, self.verify)
        tree['sha'] = saved
        other = 'c'*40
        self.rows['pulls/120']['merge_commit_sha'] = self.final['sha'] = other
        self.rows['commits/' + other] = self.final
        self.assertRaises(RuntimeError, self.verify)

    def test_wrong_joint_path_status_blob(self):
        for key, value in (('filename', 'extra'), ('status', 'removed'), ('sha', 'a'*40)):
            with self.subTest(key=key):
                saved = self.files[0][key]
                self.files[0][key] = value
                self.assertRaises(RuntimeError, self.verify)
                self.files[0][key] = saved
        self.files.append(dict(self.files[0]))
        self.assertRaises(RuntimeError, self.verify)

    def test_wrong_joint_review(self):
        self.review120['updated_at'] = '2026-12-14T22:25:00Z'
        self.assertRaises(RuntimeError, self.verify)
        self.review120['updated_at'] = self.review120['created_at']
        self.review120['body'] = 'PASS_SCOPED different pins'
        self.assertRaises(RuntimeError, self.verify)

    def test_stale_live_main_and_predecessor(self):
        self.rows['commits/main'] = self.current
        self.assertRaisesRegex(RuntimeError, 'ref drift', e.identity,
                               self.rows.__getitem__, b, self.old, e.BASE)
        self.rows['commits/main'] = self.final
        self.rows['commits/' + e.BASE] = dict(sha=e.BASE, commit=dict(tree=dict(sha=e.BASE_TREE)))
        self.rows[e.BRANCH] = dict(sha=e.BASE, commit=dict(tree=dict(sha=e.BASE_TREE)),
                                   parents=[dict(sha='daae944bfae5dcc13631b372209be72ed5bec2dd')])
        self.assertRaisesRegex(RuntimeError, 'source parent', e.identity,
                               self.rows.__getitem__, b, self.old, e.BASE)

    def test_premerge_review_not_reusable(self):
        _, new_merge = self.verify()
        old_review = dict(id=7715489916, created_at='2026-12-14T22:00:00Z',
            updated_at='2026-12-14T22:00:00Z', user=dict(id=28344912),
            issue_url='https://api.github.com/repos/ccczzzh/CoupleJudge/issues/111',
            body='PASS_SCOPED G02_NEGATIVE_ENTRY synthetic')
        self.rows['issues/comments/7715489916'] = old_review
        self.assertRaisesRegex(RuntimeError, 'entry review', e.authorize,
            self.rows.__getitem__, b, 'measure', 'synthetic', new_merge, 7715489916, 8000000002)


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
        # Historical downstream mechanics use a mocked authorization boundary;
        # the real chain is covered by test_measurement_authorization.py.
        return e.execute(mode,pins,review,grant+int(mode=='negative'),auth,self.root,
                         legacy,self.series,self.mod,recheck,self.snapshot,self.one,
                         verify_prior=Mock())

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
