CoupleJudge test alignment for keyword-weighted recommendation (2026-10-22)

This archive updates only these test files:
  backend/tests/test_step17_recommendations.py
  backend/tests/test_step18_constraints.py
  backend/tests/test_step22_8_invitations.py

No production code or database schema is changed.

From CoupleJudge project root in PowerShell:
  # 1. Backup existing test files BEFORE extracting the ZIP:
  $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
  foreach ($name in @('test_step17_recommendations.py','test_step18_constraints.py','test_step22_8_invitations.py')) {
    Copy-Item ".\backend\tests\$name" ".\backend\tests\$name.bak-$stamp" -ErrorAction Stop
  }
  # 2. Extract ZIP into the CoupleJudge project ROOT with -Force.
  # 3. Run all tests, supplying backend on PYTHONPATH:
  $env:PYTHONPATH = (Resolve-Path '.\backend').Path
  & '.\.venv\Scripts\python.exe' -m unittest discover -s '.\backend\tests' -p 'test_*.py' -v

Rationale:
- New different/unstructured proposals use keyword_weighted_random, version keyword-random-v0.1.
- Pure formulate_recommendation() is a template helper, not the default new-case API route.
- Love Bank independence must compare the SAME draw; draw_recommendation is mocked for determinism.
- Truly old NULL-version template recommendations should continue to display rules-v1.

The updated .py files have passed syntax checks. Full integration tests must be run in your project; the package is not a claim that those tests already passed locally.
