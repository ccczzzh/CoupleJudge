$scriptPath='E:/Code/Unity Hub/Code/CoupleJudge/Development/R33Candidate/Development/Review/B53_F06_R33/Run-Synthetic.ps1'
$head='57400f0611ed6bf69059274602c61787cc791a41'
& 'C:/Program Files/PowerShell/7/pwsh.exe' -NoProfile -NonInteractive -File $scriptPath -Run 'pr75-neg-57400f0-traversal-b/..' -ExpectedHead $head > "$PSScriptRoot/traversal.stdout" 2> "$PSScriptRoot/traversal.stderr"
$code=$LASTEXITCODE
$msg=Get-Content -Raw "$PSScriptRoot/traversal.stderr"
$passed=$code -eq 1 -and $msg -like "*Cannot validate argument on parameter 'Run'*" -and $msg.Contains('pr75-neg-57400f0-traversal-b/..')
@{head=$head;test='traversal';exit=$code;status=$(if($passed){'PASS'}else{'FAIL'});prior='pr75-neg-57400f0-a/traversal.stderr'}|ConvertTo-Json|Set-Content "$PSScriptRoot/results.json"
if(!$passed){exit 1}
