"""Check diagnostic policy without importing the application or opening an engine."""
import ast
from pathlib import Path
import unittest

from sqlalchemy.exc import StatementError


class SqlErrorPrivacy(unittest.TestCase):
    def test_engine_branches_hide_bound_values_in_statement_errors(self):
        # Read only literal options. Never invoke the session factory or a driver.
        source = Path(__file__).resolve().parents[1] / "app" / "database.py"
        tree = ast.parse(source.read_text(encoding="utf-8"))
        calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Name) and node.func.id == "create_engine"]
        self.assertTrue(calls)
        for call in calls:
            with self.subTest(line=call.lineno):
                options = {kw.arg: ast.literal_eval(kw.value) for kw in call.keywords
                           if kw.arg == "hide_parameters"}
                marker = "synthetic-private-value"
                error = StatementError("fixture", "SELECT :value", {"value": marker},
                                       RuntimeError("fixture"), **options)
                self.assertFalse(marker in str(error), "bound parameter visible in diagnostic")
                self.assertTrue(error.hide_parameters)
