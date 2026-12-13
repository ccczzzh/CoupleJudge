"""Verify the isolated caller in memory. No installation or action on import."""
import hashlib
from pathlib import Path
import sys
import types

CALLER = '750819333f884e035016a68b1c695b3d1650125e17c71419e1a3cab1ec024bff'


def stage():
    path = Path(__file__).resolve().with_name('tcp4_continuation.py')
    source = path.read_bytes()
    if hashlib.sha256(source).hexdigest() != CALLER:
        raise RuntimeError('caller drift')
    module = types.ModuleType(path.stem)
    module.__file__ = str(path)
    exec(compile(source, str(path), 'exec'), module.__dict__)
    module.STAGE_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    module.CALLER_SHA = CALLER
    return module


if __name__ == '__main__':
    if not (sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
            and len(sys.argv) == 5 and sys.argv[1] == 'tcp4' and all(i.isdecimal() for i in sys.argv[2:])):
        raise SystemExit('requires isolated -I -B, tcp4, transition Owner, review and final Owner IDs')
    stage().retry(sys.argv[1], *map(int, sys.argv[2:]))
