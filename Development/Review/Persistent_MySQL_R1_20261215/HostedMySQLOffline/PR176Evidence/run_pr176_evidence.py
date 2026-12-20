"""Reproduce exactly PR #176's seven offline tests from fixed Git objects."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile

BASE = "fae3452778a3f54b36a9f3aa46dd9bab0b8928ca"
BASE_TREE = "2550ecc0785336e63756bd455d9ff26913d3046b"
HEAD = "f6851fd6e3a06095d520c0c72ea8ac4697857f99"
HEAD_TREE = "a2dc692eb157f599311fc63d8b6e9ad8336ec166"
PREFIX = "Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline"
ADDED = {
    "hosted_specialty_preflight.py": "e67f3d875e725eea159bbdf5d9861817fdc8d866",
    "test_hosted_specialty_preflight.py": "b6368ee54e088f9fdff8846a050a9e721ae8b10a",
}
TEST = "test_hosted_specialty_preflight"
EXPECTED_TESTS = 7

# Started in a new directory with no user site/PYTHONPATH/current directory
# imports. Only the exact verified test snapshot is added to Python's path.
CHILD = r"""
import pathlib, sys, unittest
root = pathlib.Path(sys.argv[1]).resolve()
names = {x.stem for x in root.glob("*.py")}
sys.path.insert(0, str(root))
suite = unittest.defaultTestLoader.loadTestsFromName("test_hosted_specialty_preflight")
if suite.countTestCases() != 7:
    raise SystemExit("Unexpected test count")
result = unittest.TextTestRunner(verbosity=2).run(suite)
seen = set()
for name, module in sorted(sys.modules.items()):
    if name in names:
        origin = getattr(module, "__file__", None)
        if not origin or pathlib.Path(origin).resolve() != root / (name + ".py"):
            raise SystemExit("Unexpected project import: " + name)
        seen.add(name)
        print("PROJECT_IMPORT " + name + " => " + name + ".py", flush=True)
if not {"test_hosted_specialty_preflight", "hosted_specialty_preflight", "hosted_engine_scope",
        "source_input", "authorization", "mutation_recipe"}.issubset(seen):
    raise SystemExit("Missing expected project modules")
raise SystemExit(0 if result.wasSuccessful() and result.testsRun == 7 else 1)
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True, type=Path, help="Git object store containing both fixed commits and blobs")
    parser.add_argument("--manifest", required=True, type=Path, help="New TSV output path")
    a = parser.parse_args()
    repo = a.repo.resolve()
    env = dict(os.environ, GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1")

    def git(*args, data=None):
        return subprocess.run(["git", "-C", str(repo), *args], env=env, input=data,
                              check=True, stdout=subprocess.PIPE).stdout

    def scalar(*args):
        return git(*args).decode("ascii").strip()

    if scalar("rev-parse", "--show-object-format") != "sha1":
        raise SystemExit("Unexpected Git object format")
    for commit, tree in ((BASE, BASE_TREE), (HEAD, HEAD_TREE)):
        if scalar("rev-parse", commit + "^{commit}") != commit or scalar("rev-parse", commit + "^{tree}") != tree:
            raise SystemExit("Candidate identity mismatch")
    commit_data = git("cat-file", "commit", HEAD).split(b"\n\n", 1)[0].splitlines()
    if [row for row in commit_data if row.startswith(b"parent ")] != [b"parent " + BASE.encode("ascii")]:
        raise SystemExit("Candidate parent mismatch")

    def python_blobs(commit):
        out = {}
        for row in git("ls-tree", "-rz", commit, "--", PREFIX + "/").split(b"\0"):
            if not row:
                continue
            meta, name = row.decode("ascii").split("\t", 1)
            if not name.endswith(".py"):
                continue
            mode, kind, blob = meta.split()
            leaf = name.removeprefix(PREFIX + "/")
            if kind != "blob" or mode != "100644" or "/" in leaf or not leaf.removesuffix(".py").isidentifier():
                raise SystemExit("Unexpected Python file in pinned tree")
            out[leaf] = blob
        return out

    old, actual = python_blobs(BASE), python_blobs(HEAD)
    if len(old) != 47 or set(old) & set(ADDED) or actual != old | ADDED:
        raise SystemExit("Python tree mismatch")
    print(f"BASE={BASE}\nBASE_TREE={BASE_TREE}\nHEAD={HEAD}\nHEAD_TREE={HEAD_TREE}", flush=True)
    print("GIT=" + scalar("--version"), flush=True)
    print("PYTHON=" + sys.version.splitlines()[0], flush=True)
    print("RUNNER_SHA256=" + hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), flush=True)
    rows = ["role\tgit_path\texpected_git_blob_sha1\tmaterialized_git_blob_sha1\tmaterialized_file_sha256"]
    with tempfile.TemporaryDirectory(prefix="pr176-verified-") as td:
        root = Path(td)
        expected_bytes = {}
        for leaf, oid in sorted(actual.items()):
            content = git("cat-file", "blob", oid)
            dest = root / leaf
            dest.write_bytes(content)
            checked = dest.read_bytes()
            actual_oid = git("hash-object", "--stdin", data=checked).decode("ascii").strip()
            if actual_oid != oid:
                raise SystemExit("Staged Git blob mismatch: " + leaf)
            expected_bytes[leaf] = checked
            role = "PR175_DEPENDENCY" if leaf in old else "PR176_DELTA"
            rows.append(f"{role}\t{PREFIX}/{leaf}\t{oid}\t{actual_oid}\t{hashlib.sha256(checked).hexdigest()}")
        data = ("\n".join(rows) + "\n").encode("utf-8")
        with a.manifest.open("xb") as fd:
            fd.write(data)
        print("MANIFEST_SHA256=" + hashlib.sha256(data).hexdigest(), flush=True)
        print("VERIFIED_PR175_DEPENDENCIES=47\nVERIFIED_PR176_PYTHON_FILES=2", flush=True)
        print("TEST_WORKDIR=isolated verified snapshot", flush=True)
        print("TEST_COMMAND=python3 -I -S -B -c <embedded unittest runner> <verified snapshot>", flush=True)
        result = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", CHILD, str(root)], cwd=root)
        print("UNITTEST_EXIT_CODE=" + str(result.returncode), flush=True)
        if sorted(p.name for p in root.iterdir()) != sorted(expected_bytes) or any(
                (root / leaf).read_bytes() != content for leaf, content in expected_bytes.items()):
            raise SystemExit("Verified snapshot changed during test")
        print("POST_TEST_SNAPSHOT_MATCH=49/49", flush=True)
        print("RUNNER_EXIT_CODE=" + str(result.returncode), flush=True)
        return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
