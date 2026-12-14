"""Isolated selection of the changed Transition methods; no runtime entry, no external I/O."""
import ast
import json
import runpy
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock

here = Path(__file__).resolve().parent
source = here / 'stage_remaining.py'
test = here / 'test_stage_remaining.py'
for path in (source, test):
    compile(path.read_bytes(), str(path), 'exec')
print('COMPILE=2/2 PASS', flush=True)
module = ast.parse(test.read_bytes(), filename=str(test))
# Use the exact audit guard and Transition class from the full, compiled test file.
namespace = dict(json=json, unittest=unittest, NS=NS, Mock=Mock)
for node in module.body:
    if isinstance(node, ast.FunctionDef) and node.name == 'deny':
        exec(compile(ast.Module(body=[node], type_ignores=[]), str(test), 'exec'), namespace)
sys.addaudithook(namespace['deny'])
e = NS(**runpy.run_path(str(source)))
# Actual unchanged, SHA256-pinned continuation_binding.py; PR116/117 implementation is mocked
# in the original Transition fixture. The literal legacy FINAL is its verified GitHub value.
b = e.pinned('continuation_binding.py')
namespace.update(e=e, b=b, legacy=NS(FINAL='a2ba30c7179bbe9f4698c477e52cea1d8cbe1dc9'))
for node in module.body:
    if isinstance(node, ast.ClassDef) and node.name == 'Transition':
        exec(compile(ast.Module(body=[node], type_ignores=[]), str(test), 'exec'), namespace)
names = ['test_actual_graph', 'test_wrong_joint_merge', 'test_reordered_parents_120',
         'test_reordered_joint_candidate_parents', 'test_wrong_joint_tree_or_main',
         'test_wrong_joint_path_status_blob', 'test_wrong_joint_review',
         'test_stale_live_main_and_predecessor', 'test_premerge_review_not_reusable']
suite = unittest.TestSuite(namespace['Transition'](name) for name in names)
result = unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(0 if result.wasSuccessful() and result.testsRun == len(names) else 1)
