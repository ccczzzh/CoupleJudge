"""Offline synthetic checks only: no Docker or API calls."""
import copy
import hashlib
import json
from pathlib import Path
import runpy
import subprocess

p = Path(__file__).with_name('h3_preflight.py')
compile(p.read_bytes(), str(p), 'exec')
m = runpy.run_path(str(p))
subprocess.run(['bash', '-n'], input=m['DISCOVER'].encode(), check=True)
base = {'nftables': [{'metainfo': {'version': 'fixture'}}, {'table': {'family': 'inet', 'name': 'btwn_g02', 'handle': 1}}] + [
    {'rule': {'family': 'inet', 'table': 'btwn_g02', 'chain': 'outbound' if i < 3 else 'transit', 'handle': i + 2,
              'expr': [{'counter': {'packets': 1, 'bytes': 10}}, {'drop': None}]}} for i in range(4)] +
    [{'table': {'family': 'ip', 'name': 'other', 'handle': 10}}]}


def raw(o):
    return json.dumps(o).encode()


def reject(x):
    try:
        m['compare'](raw(base), raw(x))
    except (RuntimeError, KeyError, TypeError):
        return
    raise AssertionError('accepted altered snapshot')


assert len(m['compare'](raw(base), raw(base))) == 4
x = copy.deepcopy(base); x['nftables'][2]['rule']['expr'][0]['counter']['packets'] = 2; assert m['compare'](raw(base), raw(x))[0][1] == 2
x = copy.deepcopy(base); x['nftables'][2]['rule']['handle'] = 99; reject(x)
x = copy.deepcopy(base); x['nftables'][2]['rule']['expr'][0]['counter']['bytes'] = 0; reject(x)
x = copy.deepcopy(base); x['nftables'][-1]['table']['name'] = 'altered'; reject(x)
x = copy.deepcopy(base); x['nftables'][2]['rule']['expr'][-1] = {'accept': None}; reject(x)
x = copy.deepcopy(base); x['nftables'].pop(2); reject(x)
x = copy.deepcopy(base); x['nftables'][2]['rule']['expr'][0]['counter']['packets'] = True; reject(x)
x = copy.deepcopy(base); x['nftables'][3]['rule']['handle'] = 2; reject(x)
print('COMPILE=PASS; BASH_SYNTAX=PASS; COUNTER_AND_SHAPE_FIXTURES=9/9 PASS (synthetic only); Docker/API not called')
print('SHA256=' + hashlib.sha256(p.read_bytes()).hexdigest())
