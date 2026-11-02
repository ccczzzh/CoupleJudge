$ErrorActionPreference = 'Stop'
$utf8 = New-Object System.Text.UTF8Encoding($false)
$path = 'E:\Code\Unity Hub\Code\CoupleJudge\backend\tests\test_http_idor.py'
$text = [IO.File]::ReadAllText($path,$utf8).Replace("`r`n","`n")
if ($text.Contains('def _assert_invalid_session_cannot_read_or_submit')) { throw 'Session tests already installed' }
$marker = 'if __name__ == "__main__":'
if ([regex]::Matches($text,[regex]::Escape($marker)).Count -ne 1) { throw 'Unexpected test layout' }
$addition = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'btwn_invalid_session_tests.txt'),$utf8)
$text = $text.Replace($marker,$addition+"`n`n"+$marker)
[IO.File]::WriteAllText($path,$text,$utf8)
Write-Output 'Added two isolated invalid-session regressions.'
