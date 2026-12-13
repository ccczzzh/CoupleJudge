"""One supervised retry. Load only through the separately pinned staging entry."""
import _winapi
import ctypes
import hashlib
import msvcrt
import re
from contextlib import contextmanager
from collections import namedtuple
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


BASE = 'bb180f7349b5afe2f20fdf87b9807b39d0751540'
HEAD = 'commits/review%2Fg02-r7-source-delivery-20261213'


def transitions(api, b):
    """Fixed PR116 + PR117 subset of binding.authorize, without its legacy grant."""
    require = b.require
    source = Path(b.__file__).read_bytes()
    require(b.sha(source) == BINDING and b.blob(api, b.PATH, DELIVERY) == source,
            'continuation source drift')
    pin = f'{DELIVERY} {BINDING}'
    p, h, t, merge, files, _ = b.merged(api, 116, b.BASE, b.DOC_HEAD, b.DOC_TREE)
    require(len(files) == 4 and {x['filename'] for x in files} == b.DOCS
            and all(x['status'] == 'modified' for x in files), 'document paths')
    docs = b.review(api, 7681214469, p, f'PASS_SCOPED G02_CONTINUATION {pin} PR116 {b.BASE} {h} {t}')
    storage, h, t, final, files, candidate = b.merged(api, 117, merge)
    require(final == FINAL and storage['merged_at'] > p['merged_at']
            and [x['sha'] for x in candidate['parents']] == [merge], 'storage transition')
    run = api(f'git/trees/{b.RUN_TREE}?recursive=1')
    entries = [x for x in run['tree'] if x['type'] != 'tree']
    require(run['sha'] == b.RUN_TREE and run['truncated'] is False and len(entries) == 207
            and all(x['type'] == 'blob' and x['mode'] == '100644' and b.oid(x['sha'])
                    and re.fullmatch(r'[A-Za-z0-9_.\-/]+', x['path'])
                    and all(k not in ('', '.', '..') for k in x['path'].split('/')) for x in entries),
            'run tree identity')
    expected = {b.SCOPE + x['path'] for x in entries}
    require(len(expected) == 207 and len(files) == 208
            and {x['filename'] for x in files if x['status'] == 'removed'} == expected
            and [x['filename'] for x in files if x['status'] == 'modified'] == ['.gitignore'],
            'storage paths')
    old = b.blob(api, '.gitignore', merge)
    require(b.git_sha(old) == b.IGNORE, 'ignore baseline')
    new = old + (b'' if old.endswith(b'\n') else b'\n') + ('/' + b.SCOPE + '\n').encode()
    require(b.blob(api, '.gitignore', h) == new, 'ignore delta')
    tracked = b.review(api, 7681378360, storage,
        f'PASS_SCOPED G02_STORAGE {pin} PR117 {merge} {h} {t} {b.RUN_TREE}')
    return docs, tracked, storage['merged_at']


def reviewed(api, binding, review_id):
    require = binding.require
    require(type(review_id) is int and review_id > 7682089824, 'review ID')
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

    docs, storage, merged_at = transitions(api, binding)
    review = comment(review_id)
    require(review['body'].splitlines()[0] == 'PASS_SCOPED G02_TCP4_RETRY ' + pins
            and review['created_at'] > merged_at, 'independent retry review')
    return pins, sources, (docs, storage, review), comment


def approval(binding, pins, reviews, comment, owner_id):
    require = binding.require
    owner = comment(owner_id)
    refs = ' '.join(f'{r["id"]}:{r["user"]["id"]}:{binding.sha(r["body"].encode())}'
                    for r in reviews)
    expected = f'AUTHORIZE_G02_TCP4_ONLY {pins} {DELIVERY} {FINAL} {refs} INDEPENDENT_SESSION_CONFIRMED'
    if any(r['user']['id'] == binding.OWNER for r in reviews):
        expected += ' SAME_ACCOUNT_REVIEW_NO_DEVELOPMENT_ATTESTED'
    prefix, _, local = owner['body'].rpartition(' ')
    require(all(owner['created_at'] > r['created_at'] for r in reviews)
            and owner['author_association'] == 'OWNER' and owner['user']['id'] == binding.OWNER
            and owner['user']['login'] == 'ccczzzh' and prefix == expected + ' NO_FIFO'
            and len(local) == 64 and all(c in '0123456789abcdef' for c in local),
            'exact Owner retry authorization')
    return local


def local_digest(binding, guard, prior, installed, report):
    # Only the guard's observation timestamp varies between identical snapshots.
    state = [guard['MERGE'], guard['INSTALL_SHA'], guard['RULE_SHA'], binding.sha(prior),
             binding.sha(installed), {k: v for k, v in report.items() if k != 'utc'}]
    return binding.sha(json.dumps(state, sort_keys=True, separators=(',', ':')).encode())


def release(marker):
    # FileDispositionInfo on the original open handle. No pathname deletion.
    delete = ctypes.c_ubyte(1)
    set_info = ctypes.WinDLL('kernel32', use_last_error=True).SetFileInformationByHandle
    handle = ctypes.c_void_p(msvcrt.get_osfhandle(marker.fileno()))
    if not set_info(handle, 4, ctypes.byref(delete), ctypes.sizeof(delete)):
        raise ctypes.WinError(ctypes.get_last_error())


def acquire(active):
    # GENERIC_READ | GENERIC_WRITE | DELETE, no sharing, CREATE_NEW.
    handle = _winapi.CreateFile(str(active), 0xC0010000, 0, 0, 1, 0x80, 0)
    try:
        fd = msvcrt.open_osfhandle(handle, os.O_RDWR | os.O_BINARY)
    except BaseException:
        _winapi.CloseHandle(handle)
        raise
    return os.fdopen(fd, 'r+b', buffering=0)


@contextmanager
def shared_window(active, token, require):
    active.parent.mkdir(exist_ok=True)
    with acquire(active) as marker:
        marker.write(token.encode())

        def owned():
            marker.seek(0)
            require(marker.read() == token.encode(), 'shared lock ownership')

        owned()
        yield owned
        owned()
        release(marker)


Prepared = namedtuple('Prepared', 'host binding guard mod prior installed active run '
                      'pins reviews comment check snapshot')


def prepare(review_id):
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
    pins, sources, reviews, comment = reviewed(mod.api, binding, review_id)

    def check():
        binding.require(mod.api('commits/main')['sha'] == FINAL, 'main drift')
        require(mod.api(HEAD)['sha'] == pins.split()[0], 'candidate drift')

    def snapshot():
        require(guard['receipt'](root) == (installer, prior, installed), 'receipt drift')
        require(all(binding.sha((HERE / name).read_bytes()) == digest
                    for name, digest in sources.items()), 'staging drift')
        host.read_guard()
        return local_digest(binding, guard, prior, installed, mod.live_guard())

    check()
    return Prepared(host, binding, guard, mod, prior, installed, active, run,
                    pins, reviews, comment, check, snapshot)


def measure(review_id):
    """Separately authorized read only. Never enter the retry path."""
    state = prepare(review_id)
    state.mod.verify(state.prior, state.installed)
    digest = state.snapshot()
    state.check()
    return digest


def retry(case, review_id, owner_id):
    if case != 'tcp4' or type(owner_id) is not int or owner_id <= 7682089824 or owner_id == review_id:
        raise ValueError('expected tcp4 and a future Owner comment')
    (host, binding, guard, mod, prior, installed, active, run,
     pins, reviews, comment, check, snapshot) = prepare(review_id)
    require = host.require
    local = approval(binding, pins, reviews, comment, owner_id)

    def prerequisites():
        require(snapshot() == local, 'local prerequisite drift')

    def current():
        check()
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
               caller=CALLER_SHA, pins=pins, review=review_id, local=local)
    check()
    prerequisites()
    with shared_window(active, token, require) as owned:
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
    return run
