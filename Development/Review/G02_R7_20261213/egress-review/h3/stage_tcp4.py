"""Verify the isolated caller in memory. No installation or action on import."""
import hashlib
from pathlib import Path
import sys
import types

CALLER = '6a56672ba930fbf656d4310ee8834a462ab69b813fcfed1e97dc40af31685578'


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


def main(args):
    if not (sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize):
        raise SystemExit('requires isolated -I -B')
    if len(args) == 2 and args[0] == 'measure' and args[1].isdecimal():
        try:
            digest = stage().measure(int(args[1]))
        except Exception:
            raise SystemExit('measurement stopped') from None
        print(digest)
    elif len(args) == 3 and args[0] == 'tcp4' and all(i.isdecimal() for i in args[1:]):
        stage().retry('tcp4', *map(int, args[1:]))
    else:
        raise SystemExit('expected measure REVIEW or tcp4 REVIEW OWNER')


if __name__ == '__main__':
    main(sys.argv[1:])
