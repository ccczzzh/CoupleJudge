$ErrorActionPreference = 'Stop'
$utf8 = New-Object System.Text.UTF8Encoding($false)
$path = 'E:\Code\Unity Hub\Code\CoupleJudge\backend\tests\test_http_idor.py'
$text = [IO.File]::ReadAllText($path,$utf8).Replace("`r`n","`n")
if ($text.Contains('def _permission_db_snapshot')) { throw 'Cross-couple tests already installed' }
$marker = 'if __name__ == "__main__":'
if ([regex]::Matches($text,[regex]::Escape($marker)).Count -ne 1) { throw 'Unexpected test layout' }
$addition = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'btwn_cross_couple_write_tests.txt'),$utf8)
[IO.File]::WriteAllText($path,$text.Replace($marker,$addition+"`n`n"+$marker),$utf8)
Write-Output 'Added two real-Bearer cross-couple regressions.'
