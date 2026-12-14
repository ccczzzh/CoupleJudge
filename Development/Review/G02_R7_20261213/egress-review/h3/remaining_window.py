"""G02 remaining negative windows. No CLI, live adapter or grant authority.

The pinned caller must authenticate the exact plan, enforce expiry and
one-use paths, verify the installed receipt and hold shared_window throughout.
Its current() rechecks that binding, deadline, live guard and lock ownership.
collect(case, token) must durably capture a separate verified window, retaining
partial evidence on failure. Echo is deliberately outside this negative plan.
"""
import secrets

NEGATIVES = ('tcp6', 'dns-tcp6', 'dns-tcp4', 'new3306')
STAMPS = ('quiet.json_start', 'quiet.json_end', 'start.json_start', 'start.json_end',
          'before', 'ready', 'send_start', 'send_end', 'complete', 'after',
          'end.json_start', 'end.json_end', 'tail.json_start', 'tail.json_end')


def ordered_negatives(host, installed, cases, current, collect):
    """Called inside the existing exclusive window. Propagate every failure."""
    require = host.require
    require(type(cases) is tuple and cases == NEGATIVES, 'unexpected negative plan')
    used = set()
    previous_end = -1
    previous_tail = None
    for case in NEGATIVES:
        current()
        token = secrets.token_hex(16)
        require(token not in used, 'reused window token')
        used.add(token)
        log, files = collect(case, token)
        current()
        require(log['case'] == case and log['token'] == token
                and log['elf'] == host.ELF_SHA and 'failure' not in log
                and log['status'] == 'SCOPED_WINDOW_ONLY', 'window identity')
        times = [log[k] for k in STAMPS]
        require(all(type(t) is int and t >= 0 for t in times)
                and previous_end < times[0]
                and all(a < b for a, b in zip(times, times[1:]))
                and log['after'] - log['before'] <= 9_000_000_000
                and log['end.json_end'] - log['start.json_start'] <= 15_000_000_000,
                'overlap or timing ambiguity')
        for role in ('send', 'receive'):
            code = log[role + '_exit']
            pid = log['sender_pid' if role == 'send' else 'receiver_pid']
            require(type(pid) is int and pid > 0 and type(code) is int
                    and code == 0 and files[role + '.err'] == b'', 'process exit')
        require(log['receiver_pid'] != log['sender_pid'], 'same process')
        start, end = files['start.json'], files['end.json']
        require(files['quiet.json'] == start and files['tail.json'] == end
                and (previous_tail is None or previous_tail == start), 'background activity')
        witness = host._check_pair(case, token, files['send.out'], files['receive.out'])
        require(witness == log['socket'], 'socket receipt mismatch')
        delta = host._deltas(case, installed, start, end)
        require([list(row) for row in delta] == [list(row) for row in log['delta']],
                'counter receipt mismatch')
        previous_end, previous_tail = times[-1], end
        current()
