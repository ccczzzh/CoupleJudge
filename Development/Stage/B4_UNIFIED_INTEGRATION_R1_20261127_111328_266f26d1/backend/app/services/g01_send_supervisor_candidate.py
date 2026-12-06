"""B4.8A single-worker external send watchdog candidate, not deployment wiring."""
import multiprocessing as mp
import os
import time
import uuid
import threading
import sys
import signal

_channel = None


def installed():
    return _channel is not None


def install_child(channel):
    global _channel
    if _channel is not None:
        raise RuntimeError('Supervisor already installed')
    _channel = channel
    # A second containment layer for parent disappearance. Deployment must
    # additionally use OS process-group/container containment.
    parent = mp.parent_process()
    if parent is None:
        raise RuntimeError('Missing parent process')
    def monitor_parent():
        while parent.is_alive():
            time.sleep(.1)
        os._exit(74)
    threading.Thread(target=monitor_parent, daemon=True).start()


def _exchange(message):
    # Only the event-loop thread calls this synchronous bounded IPC handshake.
    try:
        _channel.send(message)
        if not _channel.poll(2) or _channel.recv() != ('ack', message[1]):
            os._exit(73)
    except BaseException:
        os._exit(73)


def arm(seconds):
    if _channel is None:
        raise RuntimeError("Supervisor required before protected send")
    if not 0 < seconds <= 10:
        raise RuntimeError('Invalid send lease')
    lease = uuid.uuid4().hex
    _exchange(('arm', lease, float(seconds)))
    return lease


def disarm(lease):
    if lease is not None:
        _exchange(('done', lease))


def _child(channel, target, args, parent_pid):
    if sys.platform == 'linux':
        # Kernel containment even when the worker's Python threads cannot run.
        import ctypes
        libc = ctypes.CDLL(None, use_errno=True)
        if libc.prctl(1, int(signal.SIGKILL), 0, 0, 0) != 0:
            os._exit(74)
        if os.getppid() != parent_pid:
            os._exit(74)
    install_child(channel)
    try:
        target(*args)
    finally:
        channel.close()


def supervise(target, args=(), *, grace=.75, lifetime=45, observer=None, on_start=None):
    """Own exactly one spawned child. No automatic restart. Observer is test-only.

    ACK precedes downstream send. Parent uses its own monotonic clock, never a
    child timestamp. No renewal. Any expired lease terminates the whole worker.
    """
    if not 0 < grace <= 2 or (lifetime is not None and not 0 < lifetime <= 3600):
        raise ValueError('Invalid watchdog policy')
    ctx = mp.get_context('spawn')
    parent, child = ctx.Pipe(duplex=True)
    proc = ctx.Process(target=_child, args=(child, target, tuple(args), os.getpid()))
    leases = {}; armed = done = 0; reason = None
    started = time.monotonic(); proc.start(); child.close()
    try:
        if on_start is not None: on_start(proc.pid)
        while True:
            now = time.monotonic()
            if any(now >= d for d in leases.values()):
                reason = 'send_lease_expired'; break
            if lifetime is not None and now-started >= lifetime:
                reason = 'worker_lifetime_expired'; break
            if parent.poll(.025):
                try: msg = parent.recv()
                except (EOFError, OSError):
                    # EOF alone is not proof that the child has exited.
                    proc.join(2 if not leases else 0)
                    reason = 'child_exit' if not proc.is_alive() and not leases and proc.exitcode == 0 else 'control_channel_lost'
                    break
                if not isinstance(msg, tuple) or len(msg) not in (2,3):
                    reason = 'invalid_control_message'; break
                op, ident = msg[:2]
                if not isinstance(ident,str) or len(ident)!=32:
                    reason = 'invalid_control_message'; break
                if op=='arm' and len(msg)==3 and ident not in leases and type(msg[2]) is float and 0<msg[2]<=10 and len(leases)<4096:
                    leases[ident] = time.monotonic()+msg[2]+grace; armed+=1
                elif op=='done' and len(msg)==2 and ident in leases:
                    # Never accept a late disarm as success.
                    if time.monotonic() >= leases[ident]:
                        reason='send_lease_expired';break
                    del leases[ident];done+=1
                else:
                    reason='invalid_control_message';break
                parent.send(('ack',ident))
                if observer is not None:observer(op,armed,done)
            elif not proc.is_alive():
                reason='child_exit' if not leases and proc.exitcode==0 else 'unexpected_child_exit';break
    finally:
        if proc.is_alive():
            proc.kill()
        proc.join(5)
        parent.close()
        if proc.is_alive():raise RuntimeError('Worker termination not confirmed')
    return dict(reason=reason,exitcode=proc.exitcode,armed=armed,completed=done,worker_dead=not proc.is_alive())
