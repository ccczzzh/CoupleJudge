param([ValidateSet('tests','fix')][string]$Stage)
$ErrorActionPreference = 'Stop'
$repoRoot = 'E:\Code\Unity Hub\Code\CoupleJudge'
$utf8 = New-Object System.Text.UTF8Encoding($false)
function Replace-Once([string]$Text,[string]$Old,[string]$New) {
    if ([regex]::Matches($Text,[regex]::Escape($Old)).Count -ne 1) { throw "Unexpected source for: $Old" }
    return $Text.Replace($Old,$New)
}
if ($Stage -eq 'tests') {
    $path=Join-Path $repoRoot 'backend\tests\test_http_idor.py'
    $content=[IO.File]::ReadAllText($path,$utf8).Replace("`r`n","`n")
    if ($content.Contains('def _report_legacy_feedback')) { throw 'Tests already installed' }
    $addition=[IO.File]::ReadAllText((Join-Path $PSScriptRoot 'btwn_legacy_privacy_tests.txt'),$utf8)
    $marker='if __name__ == "__main__":'
    $content=Replace-Once $content $marker ($addition+"`n`n"+$marker)
    [IO.File]::WriteAllText($path,$content,$utf8)
    Write-Output 'Added three isolated HTTP privacy regressions.'
} else {
    $path=Join-Path $repoRoot 'backend\app\api\outcomes.py'
    $content=[IO.File]::ReadAllText($path,$utf8).Replace("`r`n","`n")
    $content=Replace-Once $content 'def _result(decision: Decision, db: Session) -> OutcomeResult:' ("def _result(decision: Decision, db: Session, *, actor: UUID) -> OutcomeResult:`n    # Legacy feedback belongs to the reporter, not to the shared outcome.`n    owns_feedback = actor == decision.outcome_reported_by")
    foreach ($field in @('satisfaction_score','would_repeat','resolved')) {
        $content=Replace-Once $content ("        $field=decision.$field,") ("        $field=decision.$field if owns_feedback else None,")
    }
    $content=Replace-Once $content 'result = _result(report_outcome(db, case_id=case_id, actor=actor, data=payload), db)' 'result = _result(report_outcome(db, case_id=case_id, actor=actor, data=payload), db, actor=actor)'
    $content=Replace-Once $content 'return _result(decision, db)' 'return _result(decision, db, actor=actor)'
    $revisionPath=Join-Path $repoRoot 'backend\app\api\outcome_revisions.py'
    $revision=[IO.File]::ReadAllText($revisionPath,$utf8).Replace("`r`n","`n")
    $revision=Replace-Once $revision 'response = _result(decision, db)' 'response = _result(decision, db, actor=actor)'
    [IO.File]::WriteAllText($path,$content,$utf8)
    [IO.File]::WriteAllText($revisionPath,$revision,$utf8)
    Write-Output 'Updated outcome serialization and all three callers.'
}
