"""Synthetic API fixtures only; no subprocess, network, GitHub or runtime calls."""
import base64
from copy import deepcopy
from pathlib import Path
import unittest
import continuation_binding as c

DELIVERY, DOC_MERGE, STORAGE_HEAD, STORAGE_MERGE, STORAGE_TREE = (x * 40 for x in '12345')
SOURCE = Path(c.__file__).read_bytes()
OLD = (b'# Python local environment and generated files\n.venv/\n__pycache__/\n'
       b'*.py[cod]\n.pytest_cache/\n\n# Local secrets\n.env\n.env.*\n!.env.example\n'
       b'backend/instance/\n*.sqlite3\n*.sqlite3-journal\n*.sqlite3-wal\n*.sqlite3-shm')
NEW = OLD + ('\n/' + c.SCOPE + '\n').encode()


def fixture(storage=False):
    responses = {}
    repo = {'full_name': c.REPO}
    def put_blob(path, ref, raw):
        responses[f'contents/{path}?ref={ref}'] = dict(encoding='base64', sha=c.git_sha(raw), content=base64.b64encode(raw).decode())
    def put_pr(n, base, head, tree, merge, date, files):
        p = dict(number=n, merged=True, state='closed', base=dict(ref='main', repo=repo),
                 head=dict(sha=head, repo=repo), merge_commit_sha=merge, merged_at=date, user={'id': c.OWNER})
        responses[f'pulls/{n}'] = p
        responses['commits/' + head] = dict(sha=head, commit={'tree': {'sha': tree}}, parents=[{'sha': base}])
        responses['commits/' + merge] = dict(sha=merge, commit={'tree': {'sha': tree}}, parents=[{'sha': base}, {'sha': head}])
        responses[f'compare/{base}...{head}'] = dict(merge_base_commit={'sha': base}, status='ahead', behind_by=0, files=files)
    def comment(i, n, who, body, date):
        r = dict(id=i, issue_url=f'https://api.github.com/repos/{c.REPO}/issues/{n}',
                 user=dict(id=who, login='ccczzzh' if who == c.OWNER else 'reviewer'),
                 author_association='OWNER' if who == c.OWNER else 'COLLABORATOR',
                 body=body, created_at=date, updated_at=date)
        responses[f'issues/comments/{i}'] = r
        return r
    pin = f'{DELIVERY} {c.sha(SOURCE)}'
    put_blob(c.PATH, DELIVERY, SOURCE)
    put_pr(116, c.BASE, c.DOC_HEAD, c.DOC_TREE, DOC_MERGE, '2026-12-13T21:02:00Z',
           [dict(filename=p, status='modified') for p in sorted(c.DOCS)])
    reviews = [comment(11, 116, c.OWNER, f'PASS_SCOPED G02_CONTINUATION {pin} PR116 {c.BASE} {c.DOC_HEAD} {c.DOC_TREE}', '2026-12-13T21:01:00Z')]
    final = DOC_MERGE
    if storage:
        entries = [dict(path=f'local/{i:04}.txt', type='blob', mode='100644', sha='f'*40) for i in range(207)]
        responses[f'git/trees/{c.RUN_TREE}?recursive=1'] = dict(sha=c.RUN_TREE, truncated=False, tree=entries)
        files = [dict(filename=c.SCOPE + x['path'], status='removed') for x in entries] + [dict(filename='.gitignore', status='modified')]
        put_pr(117, DOC_MERGE, STORAGE_HEAD, STORAGE_TREE, STORAGE_MERGE, '2026-12-13T21:04:00Z', files)
        put_blob('.gitignore', DOC_MERGE, OLD)
        put_blob('.gitignore', STORAGE_HEAD, NEW)
        reviews.append(comment(12, 117, 42, f'PASS_SCOPED G02_STORAGE {pin} PR117 {DOC_MERGE} {STORAGE_HEAD} {STORAGE_TREE} {c.RUN_TREE}', '2026-12-13T21:03:00Z'))
        final = STORAGE_MERGE
    refs = ' '.join(f'{r["id"]}:{r["user"]["id"]}:{c.sha(r["body"].encode())}' for r in reviews)
    comment(13, 111, c.OWNER, f'AUTHORIZE_TCP4_RETRY_ONLY {pin} {final} {refs} INDEPENDENT_SESSION_CONFIRMED SAME_ACCOUNT_REVIEW_NO_DEVELOPMENT_ATTESTED NO_FIFO', '2026-12-13T21:05:00Z')
    responses['commits/main'] = {'sha': final}
    return responses


class Offline(unittest.TestCase):
    def bind(self, data, storage=False):
        return c.authorize(lambda endpoint: deepcopy(data[endpoint]), DELIVERY, 11, 13, *( (117, 12) if storage else () ))

    def test_docs_positive(self):
        data = fixture()
        self.assertEqual(self.bind(data)(), DOC_MERGE)

    def test_storage_positive(self):
        data = fixture(True)
        self.assertEqual(self.bind(data, True)(), STORAGE_MERGE)

    def test_after_binding_drift(self):
        data = fixture()
        check = self.bind(data)
        data['commits/main']['sha'] = '0'*40
        with self.assertRaisesRegex(RuntimeError, 'main drift'):
            check()

    def test_docs_negative(self):
        cases = [
            ('wrong repo', lambda d: d['pulls/116']['head']['repo'].update(full_name='other/repo')),
            ('wrong head', lambda d: d['pulls/116']['head'].update(sha='0'*40)),
            ('unmerged', lambda d: d['pulls/116'].update(merged=False)),
            ('wrong parent', lambda d: d['commits/'+DOC_MERGE]['parents'][0].update(sha='0'*40)),
            ('wrong tree', lambda d: d['commits/'+DOC_MERGE]['commit']['tree'].update(sha='0'*40)),
            ('unexpected path', lambda d: d[f'compare/{c.BASE}...{c.DOC_HEAD}']['files'][0].update(filename='backend/app.py')),
            ('wrong status', lambda d: d[f'compare/{c.BASE}...{c.DOC_HEAD}']['files'][0].update(status='added')),
            ('source drift', lambda d: d[f'contents/{c.PATH}?ref={DELIVERY}'].update(sha='0'*40)),
            ('missing review', lambda d: d.pop('issues/comments/11')),
            ('edited review', lambda d: d['issues/comments/11'].update(updated_at='2026-12-13T21:01:01Z')),
            ('stale review', lambda d: d['issues/comments/11'].update(body='PASS_SCOPED other source')),
            ('late review', lambda d: d['issues/comments/11'].update(created_at='2026-12-13T21:03:00Z', updated_at='2026-12-13T21:03:00Z')),
            ('wrong owner', lambda d: d['issues/comments/13']['user'].update(id=42)),
            ('missing owner', lambda d: d.pop('issues/comments/13')),
            ('stale owner', lambda d: d['issues/comments/13'].update(created_at='2026-12-13T21:00:00Z', updated_at='2026-12-13T21:00:00Z')),
            ('missing session attestation', lambda d: d['issues/comments/13'].update(body=d['issues/comments/13']['body'].replace(' SAME_ACCOUNT_REVIEW_NO_DEVELOPMENT_ATTESTED', ''))),
            ('main drift', lambda d: d['commits/main'].update(sha='0'*40)),
        ]
        for name, mutate in cases:
            with self.subTest(name=name):
                data = fixture()
                mutate(data)
                with self.assertRaises((RuntimeError, KeyError)):
                    self.bind(data)

    def test_storage_negative(self):
        compare = f'compare/{DOC_MERGE}...{STORAGE_HEAD}'
        tree = f'git/trees/{c.RUN_TREE}?recursive=1'
        cases = [
            ('extra path', lambda d: d[compare]['files'].append(dict(filename='unrelated', status='removed'))),
            ('wrong deletion', lambda d: d[compare]['files'][0].update(filename='other/run.txt')),
            ('truncated scope', lambda d: d[tree].update(truncated=True)),
            ('symlink', lambda d: d[tree]['tree'][0].update(mode='120000')),
            ('wrong parent', lambda d: d['commits/'+STORAGE_HEAD]['parents'][0].update(sha='0'*40)),
            ('ignore change', lambda d: d[f'contents/.gitignore?ref={STORAGE_HEAD}'].update(content=base64.b64encode(b'/Testing/').decode(), sha=c.git_sha(b'/Testing/'))),
            ('review wrong head', lambda d: d['issues/comments/12'].update(body='PASS_SCOPED G02_STORAGE wrong')),
            ('wrong final', lambda d: d['commits/main'].update(sha=DOC_MERGE)),
        ]
        for name, mutate in cases:
            with self.subTest(name=name):
                data = fixture(True)
                mutate(data)
                with self.assertRaises((RuntimeError, KeyError)):
                    self.bind(data, True)

    def test_no_implicit_storage_allowance(self):
        with self.assertRaises(RuntimeError):
            self.bind(fixture(True))


if __name__ == '__main__':
    unittest.main(verbosity=2)
