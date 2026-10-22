CoupleJudge 安全识别规则修复包 v1.1

包含：
  backend/app/services/decision_recommendations.py
  backend/tests/test_decision_recommendations_safety.py

说明：
  1. 该版本仅修改安全关键词识别，不更改数据库结构、评分算法或 API 接口。
  2. 安全路径规则版本为 rules-v1.1-safety；普通模板规则版本维持 rules-v1。
  3. 安全识别仍为有限规则匹配，不能可靠理解所有威胁、否定、引用和隐晦表达。
  4. 检测出潜在风险时继续返回 safety_support，不自动裁决。
  5. 旧的数据库记录不会被重新生成推荐。

安装（在 CoupleJudge 项目根目录的 PowerShell 运行）：
  $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
  Copy-Item '.\backend\app\services\decision_recommendations.py' ".\backend\app\services\decision_recommendations.py.bak-$stamp"
  Copy-Item '.\backend\tests\test_decision_recommendations_safety.py' ".\backend\tests\test_decision_recommendations_safety.py.bak-$stamp"

  $zip = (Read-Host '粘贴下载好的 ZIP 文件完整路径').Trim('"')
  if (-not (Test-Path -LiteralPath $zip)) { throw "未找到 ZIP: $zip" }
  Expand-Archive -LiteralPath $zip -DestinationPath (Get-Location).Path -Force

运行：
  & '.\.venv\Scripts\python.exe' -m py_compile '.\backend\app\services\decision_recommendations.py'
  & '.\.venv\Scripts\python.exe' '.\backend\tests\test_decision_recommendations_safety.py'

预期输出：Ran 23 tests ... OK
注意：23 项通过指该安全补丁的定向测试通过，不代表完整项目/真实 API/UI 已验收。
