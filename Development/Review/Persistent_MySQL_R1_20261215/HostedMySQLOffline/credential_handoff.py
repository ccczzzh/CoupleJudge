"""Offline credential handoff; no DB, process launcher, files, or global secret."""
import os
import secrets
from contextlib import contextmanager
from threading import Lock

from authorization import Hold

class OfflineCredentialHandoff:
    """Scoped callback receives a borrowed non-inheritable read fd, never a string."""
    def __init__(self, *, verify_binding):
        self._verify_binding = verify_binding
        self._used = False
        self._lock = Lock()

    @contextmanager
    def deliver(self, binding):
        with self._lock:
            if self._used:
                raise Hold("credential handoff already attempted")
            self._used = True
        if self._verify_binding(binding) is not True:
            raise Hold("credential recipient binding rejected")
        password = bytearray(48)
        reader = writer = None
        try:
            alphabet = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
            for i in range(len(password)):
                password[i] = alphabet[secrets.randbelow(len(alphabet))]
            reader, writer = os.pipe2(os.O_CLOEXEC)
            if os.write(writer, password) != len(password):
                raise Hold("credential handoff incomplete")
            os.close(writer)
            writer = None
            yield reader
        finally:
            for i in range(len(password)):
                password[i] = 0
            try:
                if writer is not None:
                    os.close(writer)
            finally:
                if reader is not None:
                    os.close(reader)

    def activate_live(self, *args, **kwargs):
        raise Hold("live credential generation and injection not authorized")
