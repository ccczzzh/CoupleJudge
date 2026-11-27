import hashlib
import json
import re
import shutil
import subprocess
import traceback
from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd().resolve()

CHECKPOINT = "e8683e824d352e35c72aa5e4f2deb51b4ace0509"

B5 = ROOT / "Development/Stage/B4_9B5_UNLINK_UI_R1_20261125_225009_f9078e24"

B6D = ROOT / "Testing/Runs/B4_9B6D_WEAPP_REAL_R1_20261126_191944_db0b1619/frontend"

B6A = ROOT / "Testing/Runs/B4_9B6A_TARO_BUILD_R1_20261125_225159_e49c392f"

PAGE = "src/pages/decision-recommendation/index.tsx"
CONFIG = "config/index.ts"

EXPECTED = {
    PAGE: "4ffe5d770981dc9ad33b602a7b98d189f7661650966a6c84308eebb44ee8dfd6",
    CONFIG: "6b2e5145d1aba3352c007dc2323c8d9ca835a8a5bac9a5fb0ad3373cb2ce86e0",
    "package-lock.json": "6a521e9816f170843241ff40881288fa257d867cbbbe222dc90d602c40f398a9",
    "tsconfig.json": "647994dd98859858ea1a36344c9ca1311313d5149547aec8588650f3ed7a0898"
}

STAMP = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid4().hex[:8]

STAGE = ROOT / "Development/Stage" / ("B4_UNIFIED_INTEGRATION_R1_" + STAMP)

RUN = ROOT / "Testing/Runs" / ("B4_UNIFIED_U3_U5_R1_" + STAMP)

def need(condition, message):
    if not condition:
        raise RuntimeError("STOP: " + message)

def say(message):
    print(message, flush=True)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def git(*args):
    return subprocess.check_output(
        ["git", "-C", str(ROOT), *args]
    )

def git_text(*args):
    return git(*args).decode("utf-8").strip()

def save_json(path, value):
    with path.open("x", encoding="utf-8") as f:
        json.dump(value, f, indent=2, ensure_ascii=True)

def manifest(folder):
    return {
        p.relative_to(folder).as_posix(): sha(p)
        for p in sorted(folder.rglob("*"))
        if p.is_file()
    }

def safe_path(folder, relative):
    p = Path(relative)
    need(not p.is_absolute() and not p.drive and ".." not in p.parts,
         "Unsafe manifest path")
    target = folder / p
    need(target.resolve().is_relative_to(folder.resolve()),
         "Manifest path escapes source directory")
    return target

def read_hash_manifest(path):
    need(path.is_file(), "Missing historical manifest: " + str(path))
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    need(isinstance(data, dict), "Unsupported manifest structure")
    result = {}
    for k, v in data.items():
        need(isinstance(k, str) and isinstance(v, str),
             "Unsupported manifest entry")
        need(re.fullmatch(r"[0-9a-fA-F]{64}", v) is not None,
             "Invalid historical SHA256 entry")
        key = Path(k).as_posix()
        need(key not in result, "Duplicate manifest path")
        result[key] = v.lower()
    return result

def verify_files(folder, files):
    for name, expected in files.items():
        p = safe_path(folder, name)
        need(p.is_file(), "Missing file: " + name)
        need(sha(p) == expected, "SHA256 mismatch: " + name)

def permitted(name):
    p = Path(name)
    parts = [x.lower() for x in p.parts]
    if any(x in {
        "dist", "node_modules", ".git", "__pycache__",
        "venv", ".venv", ".pytest_cache"
    } for x in parts):
        return False
    n = p.name.lower()
    if n.startswith(".env"):
        return False
    if n in {"project.config.json", "project.private.config.json"}:
        return False
    if p.suffix.lower() in {
        ".db", ".sqlite", ".sqlite3", ".pem", ".key",
        ".pfx", ".p12"
    }:
        return False
    if any(x in n for x in ("credential", "private_key", "appsecret")):
        return False
    return True

def copy_verified(source, target, files):
    for name, expected in files.items():
        need(permitted(name), "Excluded source file: " + name)
        src = safe_path(source, name)
        dst = safe_path(target, name)
        need(not dst.exists(), "Destination already exists: " + name)
        need(sha(src) == expected, "Source changed: " + name)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        need(sha(dst) == expected, "Copy verification failed: " + name)

def block(data, start, end):
    data = data.replace(b"\r\n", b"\n")
    need(data.count(start) == 1, "Patch start anchor is not unique")
    a = data.index(start)
    b = data.find(end, a)
    need(b >= a, "Patch end anchor missing")
    return data[a:b + len(end)]

def replace_exact(path, old, new):
    raw = path.read_bytes()
    if b"\r\n" in raw:
        old = old.replace(b"\n", b"\r\n")
        new = new.replace(b"\n", b"\r\n")
    need(raw.count(old) == 1, "Patch anchor mismatch: " + path.name)
    updated = raw.replace(old, new, 1)
    need(updated != raw, "Patch did not change source")
    path.write_bytes(updated)

def main():
    need(ROOT.drive.upper() == "E:", "Project must be on E drive")

    need(Path(git_text("rev-parse", "--show-toplevel")).resolve() == ROOT,
         "Git root mismatch")

    need(git_text("rev-parse", "HEAD") == CHECKPOINT,
         "Unexpected checkpoint")

    need(git_text("status", "--porcelain", "--untracked-files=no") == "",
         "Tracked working tree is not clean")

    say("PASS: CHECKPOINT_VERIFIED")

    front_old = read_hash_manifest(B5 / "frontend_manifest.json")
    back_old = read_hash_manifest(B5 / "candidate_manifest.json")

    need(len(front_old) == 37, "Unexpected B5 frontend manifest count")
    need(len(back_old) == 92, "Unexpected B5 backend manifest count")

    verify_files(B5 / "frontend", front_old)
    verify_files(B5 / "backend", back_old)
    verify_files(B6D, EXPECTED)

    say("PASS: B5_FRONTEND_37_OF_37")
    say("PASS: B5_BACKEND_92_OF_92")
    say("PASS: B6D_FOUR_FIXED_HASHES")

    front = {}

    for name, expected in front_old.items():
        if name in {CONFIG, "tsconfig.json"}:
            expected = EXPECTED[name]
        need(sha(safe_path(B6D, name)) == expected,
             "Unexpected B6D source difference: " + name)
        front[name] = expected

    front.update(EXPECTED)

    # Copy additional build resources only when historically verified.
    # Historical project configuration and dotenv files remain excluded.
    resource_pending = []

    resource_path = B6A / "resource_manifest.json"

    if resource_path.is_file():
        resources = read_hash_manifest(resource_path)

        for name, expected in resources.items():
            if not permitted(name):
                continue

            p = safe_path(B6D, name)

            if not p.is_file() or sha(p) != expected:
                resource_pending.append(name)
                continue

            if name not in front:
                front[name] = expected
    else:
        resource_pending.append("historical resource_manifest.json")

    verify_files(B6D, front)

    say("PASS: B6D_SOURCE_CHAIN")

    need(not STAGE.exists() and not RUN.exists(),
         "New candidate directory already exists")

    STAGE.mkdir(parents=True)
    RUN.mkdir(parents=True)

    frontend = STAGE / "frontend"
    backend = STAGE / "backend"

    copy_verified(B6D, frontend, front)
    copy_verified(B5 / "backend", backend, back_old)

    before = manifest(STAGE)

    save_json(RUN / "SOURCE_BASELINE_SHA256.json", before)

    say("PASS: ISOLATED_SOURCE_COPY")

    # Extract the exact parser patch from the approved checkpoint.
    relative_page = "frontend/" + PAGE

    old_source = git("show", CHECKPOINT + "^:" + relative_page)
    new_source = git("show", CHECKPOINT + ":" + relative_page)

    start = b"  const remainder = content.slice("
    end = b"  return { side, optionText, reminder }"

    old_block = block(old_source, start, end)
    new_block = block(new_source, start, end)

    replace_exact(frontend / PAGE, old_block, new_block)

    say("PASS: CHECKPOINT_PARSER_PATCH_APPLIED")

    # Port only the checkpoint's configuration opening block.
    checkpoint_config = git(
        "show", CHECKPOINT + ":frontend/config/index.ts"
    )

    config_start = b"export default defineConfig<'webpack5'>("
    config_end = b"    projectName: 'frontend',"

    new_config = block(
        checkpoint_config, config_start, config_end
    )

    old_config = (
        b"export default defineConfig<'webpack5'>(async (merge) => {\n"
        b"  const baseConfig: UserConfigExport<'webpack5'> = {\n"
        b"    projectName: 'frontend',"
    )

    replace_exact(frontend / CONFIG, old_config, new_config)

    say("PASS: CHECKPOINT_RUNTIME_CONFIG_PATCH_APPLIED")

    after = manifest(STAGE)

    need(set(before) == set(after), "Unexpected added or removed source")

    changed = sorted(
        k for k in before if before[k] != after[k]
    )

    need(changed == sorted([
        "frontend/" + PAGE,
        "frontend/" + CONFIG
    ]), "Unexpected changed file scope")

    save_json(RUN / "SOURCE_INTEGRATED_SHA256.json", after)

    say("PASS: EXACT_TWO_FILE_CHANGE_SCOPE")

    # Confirm the security wrappers were not modified.
    original_page = (B6D / PAGE).read_text(encoding="utf-8-sig")
    integrated_page = (frontend / PAGE).read_text(encoding="utf-8-sig")

    for marker in [
        "privacyPage", "guard.run", "guard.current", "guard.fire"
    ]:
        need(original_page.count(marker) > 0,
             "Missing original security marker")
        need(original_page.count(marker) == integrated_page.count(marker),
             "Security marker count changed")

    say("PASS: SECURITY_WRAPPER_SOURCE_PRESERVED")

    # Focused test of the actual integrated TypeScript parser.
    # This is not the full React or privacy lifecycle test.
    ts = B6D / "node_modules/typescript"

    need((ts / "package.json").is_file(), "TypeScript dependency missing")

    test_script = RUN / "test_parser_core.cjs"

    test_script.write_text(r"""
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const ts = require(process.argv[2]);
const filename = process.argv[3];

const text = fs.readFileSync(filename, 'utf8');

const ast = ts.createSourceFile(
  filename, text, ts.ScriptTarget.Latest,
  true, ts.ScriptKind.TSX
);

const parser = ast.statements.find(
  n => ts.isFunctionDeclaration(n)
    && n.name?.text === 'readSavedRandomDisplay'
);

assert.ok(parser, 'Actual parser function missing');

const js = ts.transpileModule(parser.getText(ast), {
  compilerOptions: {
    target: ts.ScriptTarget.ES2020,
    module: ts.ModuleKind.None
  }
}).outputText;

const parse = vm.runInNewContext(
  js + '\nreadSavedRandomDisplay;',
  Object.create(null)
);

const detail = {
  option_a: 'Museum',
  option_b: 'Park'
};

const run = s => parse({
  recommendation: s
}, detail);

const prefix = '\u672c\u6b21\u968f\u673a\u62bd\u4e2d\u4e86\u65b9\u6848 B\uff1aPark';
const dot = '\u3002';
const reminder = '\u63d0\u9192\uff1a';

const tests = [
  ['positive notice', () => {
    const r = run(prefix + dot + 'Within budget.');
    assert.equal(r.side, 'B');
    assert.equal(r.optionText, 'Park');
    assert.equal(r.reminder, 'Within budget.');
  }],
  ['conflict notice', () => {
    const r = run(prefix + dot + reminder + 'Over budget.');
    assert.equal(r.reminder, 'Over budget.');
  }],
  ['multiple sentences preserved', () => {
    const notice = 'First' + dot + 'Second' + dot;
    assert.equal(run(prefix + dot + reminder + notice).reminder, notice);
  }],
  ['no notice', () => {
    assert.equal(run(prefix).reminder, null);
  }],
  ['invalid option boundary', () => {
    assert.equal(run(prefix + 'side'), null);
  }],
  ['unknown format fallback', () => {
    assert.equal(run('Unknown legacy format'), null);
  }],
  ['stored A selected', () => {
    const a = prefix.replace('B\uff1aPark', 'A\uff1aMuseum');
    assert.equal(run(a).side, 'A');
    assert.equal(run(a).optionText, 'Museum');
  }],
  ['repeat read stable', () => {
    const value = prefix + dot + 'Saved result.';
    assert.deepEqual(run(value), run(value));
  }]
];

for (const [name, fn] of tests) {
  fn();
  console.log('PASS: ' + name);
}

console.log('PARSER_CORE_PASS: ' + tests.length + '/' + tests.length);
""", encoding="utf-8")

    result = subprocess.run([
        "node",
        str(test_script),
        str(ts),
        str(frontend / PAGE)
    ], capture_output=True, text=True, timeout=60)

    log = result.stdout + "\n" + result.stderr

    (RUN / "PARSER_CORE_TEST.log").write_text(
        log, encoding="utf-8"
    )

    say(result.stdout)

    need(result.returncode == 0, "Parser core tests failed")

    # Check historical source and Git checkpoint again.
    verify_files(B5 / "frontend", front_old)
    verify_files(B5 / "backend", back_old)
    verify_files(B6D, front)

    need(git_text("rev-parse", "HEAD") == CHECKPOINT,
         "Checkpoint changed")

    need(git_text("status", "--porcelain", "--untracked-files=no") == "",
         "Original tracked files changed")

    need(manifest(STAGE) == after, "Integrated source changed during tests")

    report = {
        "status": "SOURCE_INTEGRATION_PASS",
        "stage": str(STAGE),
        "checkpoint": CHECKPOINT,
        "changed_files": changed,
        "parser_core_tests_passed": 8,
        "resource_inputs_pending": resource_pending,
        "original_source_unchanged": True,
        "checkpoint_unchanged": True,
        "full_frontend_regression": "NOT_EXECUTED",
        "privacy_lifecycle_regression": "NOT_EXECUTED",
        "backend_security_regression": "NOT_EXECUTED",
        "typescript_project_check": "NOT_EXECUTED",
        "build": "NOT_EXECUTED",
        "release_status": "V1_NO_GO"
    }

    save_json(RUN / "INTEGRATION_GATE.json", report)

    say("PASS: ORIGINAL_SOURCE_UNCHANGED")
    say("PASS: CHECKPOINT_UNCHANGED")
    say("RESOURCE_INPUTS_PENDING: " + str(len(resource_pending)))
    say("NEW_CANDIDATE_PATH: " + str(STAGE))
    say("EVIDENCE_PATH: " + str(RUN))
    say("PASS: B4_UNIFIED_U3_U5_SOURCE_GATE")
    say("V1_NO_GO")

if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        print("FAIL: B4_UNIFIED_U3_U5_SOURCE_GATE", flush=True)
        print("V1_NO_GO", flush=True)
        raise SystemExit(1)
