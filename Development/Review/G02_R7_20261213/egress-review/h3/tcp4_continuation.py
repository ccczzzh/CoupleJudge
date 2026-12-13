"""One supervised retry. Load only through the separately pinned staging entry."""
import hashlib
import json
from pathlib import Path
import os
import secrets
import time
import types

HERE = Path(__file__).resolve().parent
DELIVERY = '9c470c1c8bc5bebd184148fa8d79b34d0e692f50'
FINAL = 'a2ba30c7179bbe9f4698c477e52cea1d8cbe1dc9'
BINDING = 'eb1a5b7b49d13ded1bed99fb9d0fc74a00b5918510e77df94e249527421a4139'
HOST = '767c59d80a7655bc93e6a66e2be500a4700c0a49d9b5888636736941cca8b2af'
ELF = 'a22a0af6e27b003f68696a299bbef20994c381611a1ea2178550a05d18c8a10b'
WINDOW = 'h3-fixture-window-tcp4-retry'


def pinned(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise RuntimeError('source drift: ' + path.name)
    module = types.ModuleType(path.stem)
    module.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), module.__dict__)
    return module


BASE = '5baa10e5db36199e569ca8a32b4638c140cfd308'
HEAD = 'commits/review%2Fg02-r7-source-delivery-20261213'


def approval(api, binding, transition_id, review_id, owner_id):
    """Additional PR111 approval. Never rewrite or project the old Owner comment."""
    require = binding.require
    candidate = api(HEAD)
    commit, tree = candidate['sha'], candidate['commit']['tree']['sha']
    require(binding.oid(commit) and binding.oid(tree)
            and [p['sha'] for p in candidate['parents']] == [BASE], 'repair candidate')
    folder = binding.PATH.rsplit('/', 1)[0]
    sources = {}
    for name in ('stage_tcp4.py', 'tcp4_continuation.py', 'fixture/host.py', 'continuation_binding.py'):
        raw = binding.blob(api, folder + '/' + name, commit)
        require(raw == (HERE / name).read_bytes(), 'candidate source drift')
        sources[name] = binding.sha(raw)
    require(list(sources.values()) == [STAGE_SHA, CALLER_SHA, HOST, BINDING], 'loaded pins')
    pins = ' '.join([commit, tree, *sources.values(), ELF])

    def comment(number):
        row = api(f'issues/comments/{number}')
        require(row['id'] == number and row['created_at'] == row['updated_at']
                and row['issue_url'] == f'https://api.github.com/repos/{binding.REPO}/issues/111'
                and binding.positive(row['user']['id']), 'PR111 comment identity')
        return row

    review, transition, owner = map(comment, (review_id, transition_id, owner_id))
    reviewer = review['user']['id']
    require(review['body'].splitlines()[0] == 'PASS_SCOPED G02_TCP4_RETRY ' + pins
            and review['created_at'] < transition['created_at'] < owner['created_at'],
            'independent retry review')
    refs = ' '.join(f'{r["id"]}:{r["user"]["id"]}:{binding.sha(r["body"].encode())}'
                    for r in (review, transition))
    expected = f'AUTHORIZE_G02_TCP4_ONLY {pins} {FINAL} {refs} INDEPENDENT_SESSION_CONFIRMED'
    if reviewer == binding.OWNER:
        expected += ' SAME_ACCOUNT_REVIEW_NO_DEVELOPMENT_ATTESTED'
    prefix, _, local = owner['body'].rpartition(' ')
    require(owner['author_association'] == 'OWNER' and owner['user']['id'] == binding.OWNER
            and owner['user']['login'] == 'ccczzzh' and prefix == expected + ' NO_FIFO'
            and len(local) == 64 and all(c in '0123456789abcdef' for c in local),
            'exact Owner retry authorization')
    return pins, local, sources, transition


def local_digest(binding, guard, prior, installed, report):
    # Only the guard's observation timestamp varies between identical snapshots.
    state = [guard['MERGE'], guard['INSTALL_SHA'], guard['RULE_SHA'], binding.sha(prior),
             binding.sha(installed), {k: v for k, v in report.items() if k != 'utc'}]
    return binding.sha(json.dumps(state, sort_keys=True, separators=(',', ':')).encode())


def retry(case, transition_id, review_id, owner_id):
    ids = (transition_id, review_id, owner_id)
    if (case != 'tcp4' or any(type(i) is not int or i <= 7681895718 for i in ids)
            or len(set(ids)) != 3):
        raise ValueError('expected tcp4 and a future Owner comment')
    host = pinned(HERE / 'fixture' / 'host.py', HOST)
    binding = pinned(HERE / 'continuation_binding.py', BINDING)
    require = host.require
    require(host.ELF_SHA == ELF, 'ELF drift')
    guard = host.read_guard()
    root = guard['ROOT']
    run = root / WINDOW
    active = root / 'h3-fixture-window' / 'active'
    require(not active.exists() and not run.exists(), 'active or existing window')
    installer, prior, installed = guard['receipt'](root)
    mod = pinned(installer, guard['INSTALL_SHA'])
    pins, local, sources, transition = approval(mod.api, binding, *ids)
    check = binding.authorize(mod.api, DELIVERY, 7681214469, transition_id, 117, 7681378360)
    require(mod.api(f'issues/comments/{transition_id}') == transition, 'transition drift')

    def prerequisites():
        require(guard['receipt'](root) == (installer, prior, installed), 'receipt drift')
        require(all(binding.sha((HERE / name).read_bytes()) == digest
                    for name, digest in sources.items()), 'staging drift')
        host.read_guard()
        require(local_digest(binding, guard, prior, installed, mod.live_guard()) == local,
                'local prerequisite drift')

    def owned():
        require(os.path.samestat(identity, active.lstat())
                and active.read_bytes() == token.encode(), 'shared lock ownership')

    def current():
        require(check() == FINAL, 'unexpected transition')
        owned()

    def observe():
        current()
        mod.verify(prior, installed)
        prerequisites()
        raw = mod.nft(guard['LIST'])
        mod.verify(prior, raw)
        compare(installed, raw)
        prerequisites()
        return raw

    def capture(name, reader):
        log[name + '_start'] = time.monotonic_ns()
        raw = reader()
        log[name + '_end'] = time.monotonic_ns()
        with (run / name).open('xb') as output:
            output.write(raw)
        return raw

    compare = guard['compare']
    token = secrets.token_hex(16)
    log = dict(case=case, token=token, elf=ELF, host=HOST, owner=owner_id,
               delivery=DELIVERY, main=FINAL, binding=BINDING, status='STOPPED',
               caller=CALLER_SHA, pins=pins, review=review_id, transition=transition_id, local=local)
    require(check() == FINAL and mod.api(HEAD)['sha'] == pins.split()[0], 'unexpected transition')
    prerequisites()
    active.parent.mkdir(exist_ok=True)
    with active.open('x') as marker:
        identity = os.fstat(marker.fileno())
        marker.write(token)
    owned()
    run.mkdir()  # Exclusive, retained even on failure. No automatic replay.
    try:
        quiet = capture('quiet.json', observe)
        def immediate():
            return mod.nft(guard['LIST'])

        current()
        prerequisites()
        owned()
        start = capture('start.json', immediate)
        mod.verify(prior, start)
        require(compare(quiet, start) == compare(installed, quiet), 'background activity')
        owned()
        log['before'] = time.monotonic_ns()
        host._collect(run, case, token, log)
        log['after'] = time.monotonic_ns()
        times = [log[k] for k in ('before', 'ready', 'send_start', 'send_end', 'complete', 'after')]
        require(all(x < y for x, y in zip(times, times[1:]))
                and times[-1] - times[0] <= 9_000_000_000, 'host window invalid')
        end = capture('end.json', immediate)
        mod.verify(prior, end)
        require(log['start.json_end'] <= times[0] and times[-1] <= log['end.json_start']
                and log['end.json_end'] - log['start.json_start'] <= 15_000_000_000,
                'counter window invalid')
        log['delta'] = host._deltas(case, installed, start, end)
        tail = capture('tail.json', observe)
        require(compare(end, tail) == compare(start, end), 'trailing activity')
        current()
        log['status'] = 'SCOPED_WINDOW_ONLY'
    except Exception as exc:
        log['failure'] = type(exc).__name__
        raise
    finally:
        log['files'] = {p.name: binding.sha(p.read_bytes()) for p in run.iterdir()}
        with (run / 'record.json').open('x') as output:
            json.dump(log, output, indent=2)
    owned()
    active.unlink()
    return run
