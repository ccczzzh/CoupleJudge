"""Reproduce only the six PR #154 process-pin tests from an exact Git candidate."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HEAD = "3e1970b66b7ac52b82363505535ffb0262b373fd"
TREE = "67b7ad3edbd4b11e04a981f1f0f252a11dd6f6a8"
PREFIX = "Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/"
PINNED = {
    "engine_identity.py": ("24f93e9e28034dfff38410e9fb5845ba50b78b36",
                           "8bb8046878ce945c69b1ef51b6a8fd1cf1b3366724581a8ee0df0879b3250b97"),
    "test_engine_process_pin.py": ("74381ae3fcf43bbf5838a648252c3dc1cf94bf57",
                                  "f9346a44e92b59e3621e548d9f3ba604d87e8ba6f2e64d78f92d79237dc437d4"),
}
MODULES = ("authorization.py", "controller_helper.py", "engine_identity.py", "targets.py",
           "test_engine_process_pin.py", "transport.py", "trusted_helper.py")
# Isolated interpreter ignores environment and user imports. Explicitly expose
# only the newly extracted subject files to the test interpreter.
BOOTSTRAP = (
    "import os, runpy, sys;"
    "sys.path.insert(0, os.getcwd());"
    "runpy.run_module('unittest', run_name='__main__')"
)
TEST_ARGS = ("-I", "-B", "-c", BOOTSTRAP, "-v", "test_engine_process_pin")


def emit(line):
    print(line, flush=True)


def reject_unless(condition, message):
    if not condition:
        raise ValueError(message)


def run(repo):
    # Do not let a configured alternate index, object directory or worktree
    # silently supply a different Git repository.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_NO_REPLACE_OBJECTS="1", GIT_OPTIONAL_LOCKS="0")

    def git(*args, data=None):
        return subprocess.run(("git", "-C", str(repo), *args), input=data, env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True).stdout

    reject_unless(Path(os.fsdecode(git("rev-parse", "--show-toplevel").strip())).resolve() == repo,
                  "--repo must name the checkout root")
    reject_unless(git("rev-parse", HEAD + "^{commit}").decode().strip() == HEAD,
                  "candidate commit missing or wrong")
    reject_unless(git("rev-parse", HEAD + "^{tree}").decode().strip() == TREE,
                  "candidate tree mismatch")
    emit("Python: " + sys.version.splitlines()[0])
    emit("Git: " + git("--version").decode().strip())
    emit("Candidate commit: " + HEAD)
    emit("Candidate tree: " + TREE)
    emit("Runner SHA-256: " + hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    emit("Git read directory: supplied --repo (checkout root); test cwd: fresh isolated fixture directory")
    with tempfile.TemporaryDirectory(prefix="cj-pr154-fixtures-") as directory:
        for name in MODULES:
            oid = git("rev-parse", HEAD + ":" + PREFIX + name).decode().strip()
            blob = git("cat-file", "blob", oid)
            reject_unless(git("hash-object", "--stdin", data=blob).decode().strip() == oid,
                          "Git blob verification failed: " + name)
            digest = hashlib.sha256(blob).hexdigest()
            if name in PINNED:
                reject_unless(PINNED[name] == (oid, digest),
                              "approved Git Blob/SHA-256 pair mismatch: " + name)
            (Path(directory) / name).write_bytes(blob)
            emit(name + " Git Blob=" + oid + " SHA-256=" + digest)
        emit("Test argv: " + repr(("python3", *TEST_ARGS)))
        result = subprocess.run((sys.executable, *TEST_ARGS), cwd=directory, env=env, check=False)
        emit("Unittest exit code: " + str(result.returncode))
        return 0 if result.returncode == 0 else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    args = parser.parse_args()
    try:
        return run(args.repo.resolve(strict=True))
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        # Do not emit private paths or arbitrary subprocess logs on preflight failure.
        reason = str(error) if isinstance(error, ValueError) else type(error).__name__
        emit("Preflight HOLD: " + reason)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
