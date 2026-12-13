"""Offline-reviewable G02 continuation authorization; no runtime entry point.
Caller must use the original receipt-verified installer's API and guards.
This module does not start a field window or modify any local/remote state.
"""
import base64
import hashlib
from pathlib import Path
import re

REPO = 'ccczzzh/CoupleJudge'
BASE = '101f2470ec1a7eb450fa9c43e7eeaed96184ef4e'
DOC_HEAD = '3fbbdb5a4a42fb8af71f0dbb68a2aab688e9419d'
DOC_TREE = '6d09c6d9181abddaf658e20df6a7b73cf2c7a1d2'
RUN_TREE = 'dcade7a7e37083156dd24ea0d387aa456da25672'
IGNORE = '7f1f07f12e502e2451e4db561c144e3b8c87cc8a'
SCOPE = 'Testing/Runs/G02_20261213_NETNS/'
PATH = 'Development/Review/G02_R7_20261213/egress-review/h3/continuation_binding.py'
DOCS = {'TODOLIST.md', 'docs/BASELINE_REGISTRY.json', 'docs/LESSONS_LEARNED.md',
        'docs/BTWN_V1_0_Daily_Handover_2026-12-09_EOD.md'}
OWNER = 28344912


def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git_sha(data):
    return hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()


def oid(value):
    return isinstance(value, str) and re.fullmatch('[0-9a-f]{40}', value) is not None


def positive(value):
    return type(value) is int and value > 0


def blob(api, path, ref):
    item = api(f'contents/{path}?ref={ref}')
    require(item['encoding'] == 'base64', 'blob encoding')
    raw = base64.b64decode(''.join(item['content'].split()), validate=True)
    require(git_sha(raw) == item['sha'], 'blob integrity')
    return raw


def merged(api, number, base, expected_head=None, expected_tree=None):
    p = api(f'pulls/{number}')
    head, merge = p['head']['sha'], p['merge_commit_sha']
    require(p['number'] == number and p['merged'] is True and p['state'] == 'closed'
            and p['base']['ref'] == 'main' and p['base']['repo']['full_name'] == REPO
            and p['head']['repo']['full_name'] == REPO and oid(head) and oid(merge)
            and (expected_head is None or head == expected_head), 'PR identity')
    candidate, actual = api('commits/' + head), api('commits/' + merge)
    tree = candidate['commit']['tree']['sha']
    require(candidate['sha'] == head and actual['sha'] == merge and oid(tree)
            and actual['commit']['tree']['sha'] == tree
            and [x['sha'] for x in actual['parents']] == [base, head]
            and (expected_tree is None or tree == expected_tree), 'exact merge/tree')
    diff = api(f'compare/{base}...{head}')
    require(diff['merge_base_commit']['sha'] == base and diff['status'] == 'ahead'
            and diff['behind_by'] == 0, 'compare base')
    return p, head, tree, merge, diff['files'], candidate


def review(api, ident, pr, prefix):
    r = api(f'issues/comments/{ident}')
    reviewer, author = r['user']['id'], pr['user']['id']
    require(positive(ident) and r['id'] == ident
            and r['issue_url'] == f'https://api.github.com/repos/{REPO}/issues/{pr["number"]}'
            and r['created_at'] == r['updated_at'] and r['created_at'] <= pr['merged_at']
            and positive(reviewer) and positive(author)
            and (reviewer not in (OWNER, author) or reviewer == author == OWNER)
            and r['body'].splitlines()[0] == prefix, 'independent review binding')
    return r


def authorize(api, delivery, docs_review, owner_id, storage_pr=None, storage_review=None):
    """Validate exact approved transition(s); returns a fresh-main check closure.
    Only callable by future separately reviewed runtime glue using the pinned API.
    No authorization is inferred from this function or its offline tests.
    """
    require(oid(delivery) and positive(docs_review) and positive(owner_id)
            and docs_review != owner_id, 'binding arguments')
    source = Path(__file__).read_bytes()
    require(blob(api, PATH, delivery) == source, 'continuation source drift')
    source_pin = f'{delivery} {sha(source)}'
    p, h, t, final, files, _ = merged(api, 116, BASE, DOC_HEAD, DOC_TREE)
    require(len(files) == 4 and {x['filename'] for x in files} == DOCS
            and all(x['status'] == 'modified' for x in files), 'document paths')
    r = review(api, docs_review, p, f'PASS_SCOPED G02_CONTINUATION {source_pin} PR116 {BASE} {h} {t}')
    reviews = [r]
    last_merge = p['merged_at']
    require((storage_pr is None) == (storage_review is None), 'incomplete storage binding')
    if storage_pr is not None:
        require(positive(storage_pr) and storage_pr > 116 and positive(storage_review)
                and storage_review not in (docs_review, owner_id), 'storage arguments')
        b = final
        p, h, t, final, files, candidate = merged(api, storage_pr, b)
        require([x['sha'] for x in candidate['parents']] == [b], 'storage parent')
        run = api(f'git/trees/{RUN_TREE}?recursive=1')
        entries = [x for x in run['tree'] if x['type'] != 'tree']
        require(run['sha'] == RUN_TREE and run['truncated'] is False and len(entries) == 207
                and all(x['type'] == 'blob' and x['mode'] == '100644' and oid(x['sha'])
                        and re.fullmatch(r'[A-Za-z0-9_.\-/]+', x['path'])
                        and all(k not in ('', '.', '..') for k in x['path'].split('/')) for x in entries),
                'run tree identity')
        expected = {SCOPE + x['path'] for x in entries}
        require(len(expected) == 207 and len(files) == 208
                and {x['filename'] for x in files if x['status'] == 'removed'} == expected
                and [x['filename'] for x in files if x['status'] == 'modified'] == ['.gitignore'],
                'storage paths')
        old = blob(api, '.gitignore', b)
        require(git_sha(old) == IGNORE, 'ignore baseline')
        new = old + (b'' if old.endswith(b'\n') else b'\n') + ('/' + SCOPE + '\n').encode()
        require(blob(api, '.gitignore', h) == new, 'ignore delta')
        reviews.append(review(api, storage_review, p,
            f'PASS_SCOPED G02_STORAGE {source_pin} PR{storage_pr} {b} {h} {t} {RUN_TREE}'))
        require(p['merged_at'] > last_merge, 'storage merge order')
        last_merge = p['merged_at']
    owner = api(f'issues/comments/{owner_id}')
    refs = ' '.join(f'{x["id"]}:{x["user"]["id"]}:{sha(x["body"].encode())}' for x in reviews)
    expected = f'AUTHORIZE_TCP4_RETRY_ONLY {source_pin} {final} {refs} INDEPENDENT_SESSION_CONFIRMED NO_FIFO'
    if any(x['user']['id'] == OWNER for x in reviews):
        expected = expected.replace(' NO_FIFO', ' SAME_ACCOUNT_REVIEW_NO_DEVELOPMENT_ATTESTED NO_FIFO')
    require(owner['id'] == owner_id and owner['issue_url'] == f'https://api.github.com/repos/{REPO}/issues/111'
            and owner['author_association'] == 'OWNER' and owner['user']['id'] == OWNER
            and owner['user']['login'] == 'ccczzzh' and owner['created_at'] == owner['updated_at']
            and owner['created_at'] > last_merge and all(owner['created_at'] > x['created_at'] for x in reviews)
            and owner['body'].strip() == expected, 'Owner retry authorization')

    def check_current():
        require(api('commits/main')['sha'] == final, 'main drift')
        return final

    check_current()
    return check_current
