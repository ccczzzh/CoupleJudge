"""One supervised retry. Load only through the separately pinned staging entry."""
import hashlib
import json
from pathlib import Path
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


def retry(case, owner_id):
    if case != 'tcp4' or type(owner_id) is not int or owner_id <= 7681660452:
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
    check = binding.authorize(mod.api, DELIVERY, 7681214469, owner_id, 117, 7681378360)

    def current():
        require(check() == FINAL, 'unexpected transition')
        require(not active.exists(), 'active window')

    def observe():
        require(guard['receipt'](root) == (installer, prior, installed), 'receipt drift')
        current()
        mod.verify(prior, installed)
        mod.live_guard()
        raw = mod.nft(guard['LIST'])
        mod.verify(prior, raw)
        compare(installed, raw)
        mod.live_guard()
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
               caller=binding.sha(Path(__file__).read_bytes()))
    current()
    run.mkdir()  # Exclusive, retained even on failure. No automatic replay.
    try:
        quiet = capture('quiet.json', observe)
        def immediate():
            return mod.nft(guard['LIST'])

        current()
        start = capture('start.json', immediate)
        mod.verify(prior, start)
        require(compare(quiet, start) == compare(installed, quiet), 'background activity')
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
