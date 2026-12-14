"""Windows G02 negative-only adapter, candidate for review. Nothing runs on import.

python -I -B stage_remaining.py measure|negative COMMIT REVIEW_ID GRANT_ID
One PR111 grant per action. Measurement returns a digest, not field authority.
No Echo, lifecycle, installation, SQL, FIFO write, retry or fallback.
"""
import hashlib
import json
import re
import secrets
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from types import ModuleType

HERE = Path(__file__).resolve().parent
BASE = 'd56c1a9a97b5f3d560d606fa9770605cbb0669dd'
BASE_TREE = '93154b02d49216dba458e9175e8ced0e97ba6013'
PR118 = '39d16731ad3a379c611b4b3e5aa894384b0e0f8d'
DOC = 'b320b201142783b359af98a0e5a29fd59bc90426'
PR119_TREE = '60837d44b00af519e03ca1a15dc7389a29f9eabe'
PR119_MAIN = '32146f7db268c17ae3eae092d06f589a5bb813b0'
PR120_HEAD = '918cd09cdad8b059ecc096052cb4681b1ee12209'
PR120_PARENTS = ('e72f91a0bbd46498e57eea23217cb0bdb0cf4a7e',
                 '0eb6ca54556e987e151e3e39dc99954b97bd39e5')
TREE = 'b7f6d84bd9a1a54523b545ca4442af7448cc3146'
PLAN = '063fb28e588847a2de8d980031d2355ed410c74d'
MAIN = 'bba25393c68d2e105fe1032b90cda017c3719878'
PR120_FILES = {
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
}
BRANCH = 'commits/review/g02-negative-entry-32146f7'
DEPS = {
    'tcp4_continuation.py': '6a56672ba930fbf656d4310ee8834a462ab69b813fcfed1e97dc40af31685578',
    'continuation_binding.py': 'eb1a5b7b49d13ded1bed99fb9d0fc74a00b5918510e77df94e249527421a4139',
    'remaining_window.py': '52ed54a634fd972007420bf4a7baabcd21205c4b8516fd1be40b8c84983c104b',
    'fixture/host.py': '767c59d80a7655bc93e6a66e2be500a4700c0a49d9b5888636736941cca8b2af',
    'h3_preflight.py': 'a2cca437eef2a701c8e695568f7aab67badcd096ed71467f5c89c37f7015fe9b',
}
ORDER = ('tcp6', 'dns-tcp6', 'dns-tcp4', 'new3306')
SCOPE = 'tcp6@::1/41371,dns-tcp6@::1/53,dns-tcp4@127.0.0.1/53,new3306@127.0.0.1/41371:src3306'
RUN = 'h3-negatives-7710313145'
SELF = 'stage_remaining.py'


def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()


def pinned(name):
    path = HERE / name
    raw = path.read_bytes()
    require(digest(raw) == DEPS[name], 'dependency drift')
    module = ModuleType(path.stem)
    module.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module


def transition(api, b, old):
    old.transitions(api, b)
    # PR118 landed as a single-parent commit, unlike PR116/117/119.
    reuse = api('pulls/118')
    head = '16cd9d1f9cd024677b886949f7c4b795a16d2e8f'
    tree = '638c09c24f223174e9933d624981d1f3898d0e15'
    require(reuse['number'] == 118 and reuse['merged'] is True and reuse['state'] == 'closed'
            and reuse['base']['ref'] == 'main' and reuse['head']['sha'] == head
            and all(reuse[k]['repo']['full_name'] == b.REPO for k in ('base', 'head'))
            and reuse['merge_commit_sha'] == PR118, 'reuse PR')
    exact(api, 'commits/' + head, head, tree)
    previous = exact(api, 'commits/' + PR118, PR118, tree)
    files = previous['files']
    require([p['sha'] for p in previous['parents']] == [old.FINAL]
            and len(files) == 1 and files[0]['filename'] == 'TODOLIST.md'
            and files[0]['sha'] == '63f0997b66b6e022c861fdc3efda9f22e98801d1'
            and files[0]['status'] == 'modified', 'reuse transition')
    pr, _, _, main, files, _ = b.merged(api, 119, PR118, DOC, PR119_TREE)
    require(main == PR119_MAIN and len(files) == 3 and {f['filename'] for f in files} == {
        'TODOLIST.md', 'docs/LESSONS_LEARNED.md', 'docs/BASELINE_REGISTRY.json'}
        and all(f['status'] == 'modified' for f in files), 'record transition')
    joint, _, _, final, files, candidate = b.merged(api, 120, PR119_MAIN, PR120_HEAD, TREE)
    require(final == MAIN and joint['merged_at'] > pr['merged_at']
            and tuple(x['sha'] for x in candidate['parents']) == PR120_PARENTS
            and len(files) == len(PR120_FILES)
            and {(f['filename'], f['status'], f['sha']) for f in files} == PR120_FILES,
            'joint document transition')
    b.review(api, 7715919662, joint,
             f'PASS_SCOPED PR120_JOINT_TEN_PATH {PR120_HEAD} {TREE} {PR119_MAIN} {PR119_TREE}')
    return final, joint['merged_at']


def exact(api, ref, sha, tree):
    row = api(ref)
    require(row['sha'] == sha and row['commit']['tree']['sha'] == tree, 'ref drift')
    return row


def identity(api, b, old, commit):
    main, merged = transition(api, b, old)
    exact(api, 'commits/main', main, TREE)
    exact(api, 'commits/' + BASE, BASE, BASE_TREE)
    delivery = api(BRANCH)
    tree = delivery['commit']['tree']['sha']
    require(delivery['sha'] == commit and b.oid(tree)
            and [x['sha'] for x in delivery['parents']] == [BASE], 'source parent')
    folder = b.PATH.rsplit('/', 1)[0]
    plan = b.blob(api, folder.rsplit('/', 1)[0] + '/revision2/acceptance.md', PLAN)
    require(b.git_sha(plan) == '8fa61e03bd2d3b19b96fb2ca2eca2046df350d6a', 'plan')
    sources = dict(DEPS)
    sources[SELF] = digest((HERE / SELF).read_bytes())
    for name, sha in sources.items():
        require(digest(b.blob(api, folder + '/' + name, commit)) == sha
                and digest((HERE / name).read_bytes()) == sha, 'source drift')
    pins = ' '.join((commit, tree, main, TREE, PLAN, digest(encode(sources)), old.ELF))
    return pins, merged, sources


def comment(api, b, number):
    row = api('issues/comments/' + str(number))
    require(b.positive(number) and b.positive(row['id']) and row['id'] == number
            and row['created_at'] == row['updated_at'] and b.positive(row['user']['id'])
            and row['issue_url'] == f'https://api.github.com/repos/{b.REPO}/issues/111',
            'review/grant identity')
    return row


def authorize(api, b, mode, pins, merged, review_id, grant_id, *, valid_at=None, before=None):
    require(mode in ('measure', 'negative') and grant_id > review_id > 7710313145
            and ((valid_at is None and before is None) or
                 (mode == 'measure' and valid_at is not None and before is not None)),
            'wrong operation or chronology')
    review = comment(api, b, review_id)
    require(review['created_at'] > merged and review['body'].splitlines()[0] ==
            'PASS_SCOPED G02_NEGATIVE_ENTRY ' + pins, 'entry review')
    grant = comment(api, b, grant_id)
    require(grant['author_association'] == 'OWNER' and grant['user']['id'] == b.OWNER
            and grant['user']['login'] == 'ccczzzh'
            and grant['created_at'] > review['created_at']
            and (before is None or grant['created_at'] < before), 'not Owner or chronology')
    who = review['user']['id']
    ref = f"{review_id}:{who}:{digest(review['body'].encode())}"
    suffix = 'INDEPENDENT_SESSION_CONFIRMED'
    if who == b.OWNER:
        suffix += ' SAME_ACCOUNT_REVIEW_NO_DEVELOPMENT_ATTESTED'
    op = 'READ_ONLY_PREREQUISITES' if mode == 'measure' else SCOPE
    destination = RUN + '-measure' if mode == 'measure' else RUN
    prefix = (f'AUTHORIZE_G02_{mode.upper()} {pins} {ref} {suffix} OPERATOR={b.OWNER} '
              f'{op} NO_ECHO NO_FIFO ONCE {destination} HOST9 COUNTER15')
    match = re.fullmatch(re.escape(prefix) + r' ([0-9]{10}) (-|[a-f0-9]{64})', grant['body'])
    require(match is not None, 'grant bytes')
    expiry, local = int(match[1]), match[2]
    issued = datetime.strptime(grant['created_at'], '%Y-%m-%dT%H:%M:%SZ').replace(
        tzinfo=timezone.utc).timestamp()
    now = time.time() if valid_at is None else valid_at
    require(issued <= now < expiry <= issued + 1800
            and (local == '-') == (mode == 'measure'), 'expiry or missing measurement')
    return expiry, local, digest(grant['body'].encode()), ref


def verify_measurement(api, b, pins, merged, review_id, grant_id, prior, ref):
    # The historical grant must have been valid at release, not necessarily now.
    previous = prior.get('grant')
    completed = prior.get('completed_at')
    require(b.positive(previous) and review_id < previous < grant_id
            and prior.get('review') == review_id
            and prior.get('scope') == 'READ_ONLY_PREREQUISITES'
            and prior.get('folder') == RUN + '-measure'
            and type(prior.get('expires')) is int
            and type(completed) in (int, float), 'measurement provenance')
    negative = comment(api, b, grant_id)
    issued = datetime.strptime(negative['created_at'], '%Y-%m-%dT%H:%M:%SZ').replace(
        tzinfo=timezone.utc).timestamp()
    require(completed <= issued, 'measurement completed after negative grant')
    expected = authorize(api, b, 'measure', pins, merged, review_id, previous,
                         valid_at=completed, before=negative['created_at'])
    require(expected == (prior['expires'], '-', prior.get('grant_sha256'), ref),
            'measurement grant binding')


def operator():
    return json.loads(subprocess.check_output(
        ['gh', 'api', '--hostname', 'github.com', '--method', 'GET', 'user'],
        stderr=subprocess.DEVNULL, timeout=20))['id']


def verify_elf(guard, legacy):
    # Fixed target, metadata and nonprivileged read/execute checks only.
    script = ('set -eu; f=/tmp/h3-fixture; test -f "$f"; test ! -L "$f"; '
              'test -r "$f"; test -x "$f"; test ! -w "$f"; '
              'test "$(readlink /proc/self/ns/net)" = "$1"; '
              'test "$(stat -c "%u:%g %a %d:%i %h %s" "$f")" = "0:0 555 89:60937 1 1926600"; '
              'sha256sum "$f"')
    p = subprocess.run(['docker', '--context', 'desktop-linux', 'exec', '--user',
                        '65534:65534', guard['MAIN'], '/bin/bash', '-c', script,
                        'g02', guard['NS']], capture_output=True, timeout=15)
    require(p.returncode == 0 and not p.stderr and
            p.stdout == (legacy.ELF + '  /tmp/h3-fixture\n').encode(), 'ELF drift')


def collect(folder, host, mod, guard, prior, installed, current, clock, case, token, previous=None):
    require(case in ORDER, 'case outside scope')
    out = folder / case
    out.mkdir()
    files = {}
    log = dict(case=case, token=token, elf=host.ELF_SHA, status='STOPPED')

    def capture(name):
        clock()
        log[name + '_start'] = time.monotonic_ns()
        raw = mod.nft(guard['LIST'])
        log[name + '_end'] = time.monotonic_ns()
        mod.save(out / name, raw)
        files[name] = raw
        mod.verify(prior, raw)
        guard['compare'](installed, raw)
        return raw

    try:
        quiet = capture('quiet.json')
        require(previous is None or previous == quiet, 'intercase activity')
        current()
        start = capture('start.json')
        require(start == quiet, 'background activity')
        clock(15)
        log['before'] = time.monotonic_ns()
        host._collect(out, case, token, log)
        log['after'] = time.monotonic_ns()
        end = capture('end.json')
        log['delta'] = host._deltas(case, installed, start, end)
        current()
        require(capture('tail.json') == end, 'trailing activity')
        for role in ('send', 'receive'):
            for suffix in ('.out', '.err'):
                name = role + suffix
                files[name] = (out / name).read_bytes()
        require(log['socket'] == host._check_pair(case, token, files['send.out'],
                                                  files['receive.out']), 'witness drift')
        log['status'] = 'SCOPED_WINDOW_ONLY'
        return log, files
    except BaseException as exc:
        log['failure'] = type(exc).__name__
        raise
    finally:
        log['files'] = {p.name: digest(p.read_bytes()) for p in out.iterdir()}
        mod.save(out / 'record.json', encode(log))


def execute(mode, pins, review_id, grant_id, auth, root, legacy, plan, mod,
            recheck, snapshot, collect_one, *, verify_prior):
    expiry, local, grant_hash, ref = auth
    active = root / 'h3-fixture-window' / 'active'
    measurement = root / (RUN + '-measure')
    folder = measurement if mode == 'measure' else root / RUN
    require(mode in ('measure', 'negative'), 'operation')
    if mode == 'negative':
        raw = (measurement / 'released.json').read_bytes()
        prior = json.loads(raw)
        require(digest(raw) == local and prior['status'] == 'MEASURED'
                and prior['released'] is True and prior['mode'] == 'measure'
                and prior['pins'] == pins and prior['review_ref'] == ref
                and not (measurement / 'failure.json').exists(), 'measurement receipt')
        verify_prior(prior)
        verified = dict(prior, status='VERIFIED_BEFORE_RELEASE')
        del verified['released'], verified['completed_at']
        require((measurement / 'verified.json').read_bytes() == encode(verified),
                'measurement verification receipt')
        local = prior['measured']
    require(not active.exists() and not folder.exists(), 'active or consumed')
    limit = time.monotonic() + expiry - time.time()

    def clock(reserve=0):
        if owned_check is not None:
            owned_check()
        require(time.time() + reserve < expiry and time.monotonic() + reserve < limit,
                'grant expired')

    owned_check = None
    clock()
    recheck()
    clock()
    folder.mkdir()
    info = dict(mode=mode, pins=pins, review=review_id, review_ref=ref,
                grant=grant_id, grant_sha256=grant_hash, expires=expiry, scope=SCOPE if mode == 'negative' else 'READ_ONLY_PREREQUISITES',
                folder=folder.name, status='STOPPED')
    try:
        mod.save(folder / 'intent.json', encode(info))
        with legacy.shared_window(active, secrets.token_hex(16), require) as owned:
            owned_check = owned

            def current():
                clock()
                owned()
                recheck()
                clock()
                actual = snapshot()
                owned()
                clock()
                require(mode == 'measure' or actual == local, 'measured state drift')
                return actual

            measured = current()
            info['measured'] = measured
            if mode == 'negative':
                def one(case, token):
                    return collect_one(folder, current, clock, case, token)
                plan(current, one)
                info['records'] = {case: digest((folder / case / 'record.json').read_bytes())
                                   for case in ORDER}
            else:
                require(mode == 'measure', 'unknown action')
            require(current() == measured, 'final drift')
            mod.save(folder / 'verified.json', encode(dict(info, status='VERIFIED_BEFORE_RELEASE')))
            clock()
        owned_check = None
        require(not active.exists(), 'release unconfirmed')
        clock()
        if mode == 'measure':
            info['completed_at'] = time.time()
            clock()
        mod.save(folder / 'released.json', encode(dict(info, released=True,
                 status='MEASURED' if mode == 'measure' else 'FOUR_WINDOWS_PENDING_REVIEW')))
        clock()
        return digest((folder / 'released.json').read_bytes())
    except BaseException as exc:
        mod.save(folder / 'failure.json', encode(dict(info, failure=type(exc).__name__,
                 marker_present=active.exists())))
        raise


def main(args):
    require(sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize,
            'isolated Python -I -B required')
    require(len(args) == 4 and args[0] in ('measure', 'negative')
            and re.fullmatch('[0-9a-f]{40}', args[1])
            and all(re.fullmatch('[1-9][0-9]{0,18}', a) for a in args[2:]), 'arguments')
    mode, commit = args[:2]
    review_id, grant_id = map(int, args[2:])
    old = pinned('tcp4_continuation.py')
    b = pinned('continuation_binding.py')
    plan = pinned('remaining_window.py')
    host = pinned('fixture/host.py')
    guard = host.read_guard()
    require(old.ELF == host.ELF_SHA and plan.NEGATIVES == ORDER, 'fixture or order')
    root = guard['ROOT']
    receipt = guard['receipt'](root)
    installer, prior, installed = receipt
    require(digest(prior) == '5a2e54516f150c71f9cee12d31b10254180efdf37e3258c6a94346e20daa2019',
            'original receipt')
    mod = old.pinned(installer, guard['INSTALL_SHA'])
    api = mod.api
    pins, merged, sources = identity(api, b, old, commit)
    auth = authorize(api, b, mode, pins, merged, review_id, grant_id)
    _, tree, main_sha, *_ = pins.split()

    def recheck():
        require(operator() == b.OWNER, 'operator mismatch')
        exact(api, BRANCH, commit, tree)
        exact(api, 'commits/main', main_sha, TREE)
        require(authorize(api, b, mode, pins, merged, review_id, grant_id) == auth,
                'authorization drift')
        for name, expected in sources.items():
            require(digest((HERE / name).read_bytes()) == expected, 'staging drift')
        require(guard['receipt'](root) == receipt, 'receipt drift')
        guard['checked'](root / 'resume-1eb8cf2dcc0f42a299fb3c9a7b165e54' / 'stage_resume.py',
                         'a35f0dc1896ccbc73c7efb1b1ba688b497189d56dd76268221a864014b085940')
        guard['checked'](root / 'tools.json',
                         '8b949f219d168a95ee15d58b27d578ab27e67b58f7a949a37e72d97f2232f4f6')

    tail = None

    def snapshot():
        mod.verify(prior, installed)
        report = mod.live_guard()
        raw = mod.nft(guard['LIST'])
        mod.verify(prior, raw)
        guard['compare'](installed, raw)
        require(tail is None or raw == tail, 'post-window activity')
        verify_elf(guard, old)
        return old.local_digest(b, guard, prior, installed, report)

    def series(current, one):
        plan.ordered_negatives(host, installed, ORDER, current, one)

    def one(folder, current, clock, case, token):
        nonlocal tail
        previous, tail = tail, None
        record, files = collect(folder, host, mod, guard, prior, installed, current,
                                clock, case, token, previous)
        tail = files['tail.json']
        return record, files

    def verify_prior(previous):
        verify_measurement(api, b, pins, merged, review_id, grant_id, previous, auth[3])

    result = execute(mode, pins, review_id, grant_id, auth, root, old, series,
                     mod, recheck, snapshot, one, verify_prior=verify_prior)
    if mode == 'measure':
        print(result)


if __name__ == '__main__':
    try:
        main(sys.argv[1:])
    except Exception:
        raise SystemExit('G02 stopped; preserve evidence, no retry') from None
