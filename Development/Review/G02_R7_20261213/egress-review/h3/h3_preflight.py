"""H3 read-only feasibility: no packets, listeners, SQL, rule writes or lifecycle actions."""
import copy
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys

ROOT = Path(r'E:\Code\Unity Hub\Code\CoupleJudge\Testing\Runs\G02_20261213_NETNS')
INSTALL_SHA = '2629104dc00c224e7f1a68080b330af4be976e9dda77a1a1665ec82aef8f46ca'
AFTER_SHA = 'c115f2b067f156b272b6626c6984a88ed444b161a2495f3b7acdd49dd3ee986b'
RULE_SHA = 'e9fbb13b948c7c79a18f1eb7d8b0404ed89c46015fe47455c9336edbce44cf33'
MERGE = 'a5f953914652909af4cd4d3f84e455c3f45d45cc'
BASE = '9160cd70f9eb14637f9d6c0927348a67c8f2530b'
HEAD = 'b2af98a263dddbc11c98bc0966dd06a6a18d101e'
CANDIDATE = '5b8542950217a458ce13fba6555e37773101c25d'
MAIN = '5638e6ef9c0e9b0448a95b2c0b20b4a509c7295b192cf8359ccb6f0f95dc9651'
NS = 'net:[4026532388]'
LIST = ['-j', '-a', 'list', 'ruleset']


def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def checked(path, expected):
    data = path.read_bytes()
    require(sha(data) == expected, 'hash drift: ' + path.name)
    return data


def receipt(root):
    folder = root / 'g02-egress-install'
    delivery = root / 'egress-review' / 'revision2-reconciled'
    require(not (folder / 'failure.json').exists(), 'installation failure evidence exists')
    installer = delivery / 'install.py'
    checked(installer, INSTALL_SHA)
    checked(delivery / 'g02-egress.nft', RULE_SHA)
    after = checked(folder / 'after.json', AFTER_SHA)
    require((folder / 'verified').read_bytes() == AFTER_SHA.encode(), 'verified marker drift')
    require((folder / 'intent').read_bytes() == RULE_SHA.encode(), 'intent drift')
    expected = {'review': [CANDIDATE, '7677593165', '7677681958'], 'source': INSTALL_SHA,
                'rules': RULE_SHA, 'baseline': {'base': BASE, 'head': HEAD, 'merge': MERGE}}
    require(json.loads((folder / 'binding.json').read_bytes()) == expected, 'binding drift')
    before = (folder / 'before.json').read_bytes()
    require(before == (folder / 'latest.json').read_bytes(), 'precommit snapshot drift')
    return installer, before, after


def stable_shape(raw):
    """Only target rule counters may advance; retain all handles and all other objects."""
    obj = json.loads(raw)
    require(type(obj) is dict and set(obj) == {'nftables'}, 'ruleset envelope')
    normalized = copy.deepcopy(obj)
    counters = []
    for entry in normalized['nftables']:
        rule = entry.get('rule', {})
        if rule.get('family') == 'inet' and rule.get('table') == 'btwn_g02':
            ctr = rule['expr'][-2]['counter']
            require(set(ctr) == {'packets', 'bytes'} and all(type(v) is int and v >= 0 for v in ctr.values()), 'counter schema')
            counters.append([rule['handle'], ctr['packets'], ctr['bytes']])
            rule['expr'][-2]['counter'] = None
    require(len(counters) == 4 and len({c[0] for c in counters}) == 4, 'target counter count/handles')
    return normalized, counters


def compare(installed, live):
    a, old = stable_shape(installed)
    b, new = stable_shape(live)
    require(a == b, 'rule/handle or protected ruleset drift')
    require(all(x[0] == y[0] and y[1] >= x[1] and y[2] >= x[2] for x, y in zip(old, new)), 'counter regression')
    return new


# Read-only, fixed commands. No socket opens, listeners, package installs or external addresses.
DISCOVER = r'''set -eu
[ "$(readlink /proc/self/ns/net)" = "$1" ]
[ "$(id -u)" = 65534 ] && [ "$(id -g)" = 65534 ]
for k in CapEff CapPrm CapInh CapAmb; do
  grep -Eq "^${k}:[[:space:]]*0+$" "/proc/$$/status"
 done
grep -Eq '^NoNewPrivs:[[:space:]]*1$' "/proc/$$/status"
for p in /proc/sys/net/ipv4/ip_forward /proc/sys/net/ipv6/conf/all/forwarding /proc/sys/net/ipv6/conf/all/disable_ipv6 /proc/sys/net/ipv6/conf/lo/disable_ipv6 /proc/net/dev /proc/net/route /proc/net/ipv6_route /proc/net/if_inet6 /proc/net/tcp /proc/net/tcp6 /proc/net/udp /proc/net/udp6 /etc/resolv.conf; do
  printf '\nFILE %s\n' "$p"
  if [ -r "$p" ]; then cat -- "$p"; else printf 'UNAVAILABLE\n'; fi
 done
for t in python3 python perl socat nc ncat busybox timeout setpriv ip ss gcc cc; do
  if command -v "$t" >/dev/null 2>&1; then printf 'TOOL %s PRESENT\n' "$t"; else printf 'TOOL %s ABSENT\n' "$t"; fi
 done'''


def main():
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and len(sys.argv) == 1, 'use python -I -B with no arguments')
    installer, before, after = receipt(ROOT)
    mod = runpy.run_path(str(installer))  # not __main__; exact bytes checked above
    require(mod['api']('commits/main')['sha'] == MERGE, 'main drift')
    mod['verify'](before, after)
    mod['live_guard']()
    first = mod['nft'](LIST)
    mod['verify'](before, first)
    start = compare(after, first)
    result = subprocess.run(['docker', '--context', 'desktop-linux', 'exec', '--user', '65534:65534',
                             MAIN, '/bin/bash', '-c', DISCOVER, 'h3', NS],
                            capture_output=True, timeout=30)
    require(result.returncode == 0 and not result.stderr, 'read-only discovery failed: ' + str(result.returncode))
    output = result.stdout.decode('utf-8', 'strict')
    require(output.count('FILE ') == 13 and output.count('TOOL ') == 13, 'discovery incomplete')
    last = mod['nft'](LIST)
    mod['verify'](before, last)
    end = compare(first, last)
    require(start == end, 'background target counter activity during discovery')
    mod['live_guard']()
    require(mod['api']('commits/main')['sha'] == MERGE, 'main drift after discovery')
    report = ROOT / 'h3-preflight.json'
    mod['save'](report, json.dumps({'status': 'PREFLIGHT_ONLY', 'after_sha256': AFTER_SHA,
        'live_first_sha256': sha(first), 'live_last_sha256': sha(last), 'counters': end,
        'discovery': output, 'network_probes': 'NOT_EXECUTED', 'fifo': 'NOT_RELEASED'}, indent=2).encode())
    print('INSTALL_RECEIPT=PASS\nLIVE_IDENTITIES_AND_RULES=PASS\nH3_DISCOVERY=PASS')
    lines = output.splitlines()
    for i, line in enumerate(lines):
        if line.startswith('FILE /proc/sys/net/'):
            print(line.removeprefix('FILE ') + '=' + lines[i + 1])
        elif line.startswith('TOOL '):
            print(line)
    print('REPORT_SHA256=' + sha(report.read_bytes()))
    print('NETWORK_PROBES=NOT_EXECUTED\nFIFO_RELEASE=NOT_REQUESTED\nG02_FINAL_ACCEPTANCE=PENDING')


if __name__ == '__main__':
    try:
        require(not (ROOT / 'h3-preflight.json').exists(), 'existing preflight report; preserve it')
        main()
    except Exception as exc:
        print('H3_PREFLIGHT=STOPPED: ' + (str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__), file=sys.stderr)
        raise SystemExit(1)
