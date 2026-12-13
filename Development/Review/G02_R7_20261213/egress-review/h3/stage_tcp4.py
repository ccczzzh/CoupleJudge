"""Verify the isolated caller in memory. No installation or action on import."""
import hashlib
from pathlib import Path
import sys
import types

CALLER = '1266f6d600093e51ced51ac8690f952bb4c9ff5e72ac3631985db94ba0ef2cfe'


def stage():
    path = Path(__file__).resolve().with_name('tcp4_continuation.py')
    source = path.read_bytes()
    if hashlib.sha256(source).hexdigest() != CALLER:
        raise RuntimeError('caller drift')
    module = types.ModuleType(path.stem)
    module.__file__ = str(path)
    exec(compile(source, str(path), 'exec'), module.__dict__)
    return module


if __name__ == '__main__':
    if not (sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
            and len(sys.argv) == 3 and sys.argv[1] == 'tcp4' and sys.argv[2].isdecimal()):
        raise SystemExit('requires isolated -I -B, tcp4 and exact Owner comment ID')
    stage().retry(sys.argv[1], int(sys.argv[2]))
