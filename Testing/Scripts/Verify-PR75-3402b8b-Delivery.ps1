param([Parameter(Mandatory)][string]$Root)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location -LiteralPath $Root
$id = 'df75ff50f3ec4c1581831cc96d14e59d'
$wt = "Development/Stage/R33_Registry_$id"
$outer = "Testing/Runs/CJ_R33_REGISTRY_$id"
$inner = 'Testing/Runs/pr75-registry-df75ff50f3ec4c15'
$build = "$inner/build-a"
$head = '3402b8bdf365e2fcfb18b7312d307a09b1279229'
$out = 'Testing/Evidence/PR75-3402b8b-registry'
New-Item -ItemType Directory -Path $out -ErrorAction Stop | Out-Null
$test = Get-Content -LiteralPath "$inner/results.json" -Raw | ConvertFrom-Json
$inputs = Get-Content -LiteralPath "$build/inputs.json" -Raw | ConvertFrom-Json -AsHashtable
foreach ($source in $test.sources) {
    $rel = 'Development/Review/B53_F06_R33/' + $source.file
    if ((git -C $wt rev-parse "${head}:$rel") -ne $source.blob) { throw "Blob mismatch: $rel" }
    git -C $wt cat-file blob $source.blob > "$out/source.tmp"
    if ((Get-FileHash "$out/source.tmp").Hash -ne $source.sha256) { throw "Source mismatch: $rel" }
    if ($inputs.Contains($source.file) -and ((Get-FileHash "$build/src/$($source.file)").Hash -ne $source.sha256 -or $inputs[$source.file] -ne $source.sha256)) { throw "Input mismatch: $rel" }
}
git -C $wt diff --binary 0aba977789a7cc1e876374dd772050cd325e9daa $head > "$out/git.patch"
if ((Get-FileHash "$out/git.patch").Hash -ne (Get-FileHash "$outer/increment.patch").Hash) { throw 'Patch mismatch' }
$files = @("Testing/Scripts/CJ_R33_REGISTRY_$id.ps1","$outer/increment.patch","$outer/run.json","$outer/results.json","$outer/runner-stdout.txt","$outer/runner-stderr.txt","$outer/stderr.txt","$inner/compile.json","$inner/results.json","$inner/exit.txt","$inner/stdout.txt","$inner/stderr.txt","$build/inputs.json","$build/toolchain.json","$build/statement.json","$build/Start-VerifiedIssuer.ps1")
foreach ($role in 'issuer','observer','controller') { $files += "$build/$role/$role.exe" }
$record = foreach ($file in $files) {
    $bytes = [IO.File]::ReadAllBytes((Resolve-Path $file))
    foreach ($encoding in [Text.Encoding]::UTF8,[Text.Encoding]::Unicode) {
        $content = $encoding.GetString($bytes)
        if ($content -match '(?i)-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|(?:github_pat_|gh[pousr]_)[a-zA-Z0-9_]{20,}|[A-Z]:[\\/]+Users[\\/]|Authorization:\s*Bearer\s+\S+|://[^/\s]+:[^/\s]+@') { throw "Sensitive material: $file" }
    }
    [pscustomobject]@{path=$file;bytes=$bytes.Length;sha256=(Get-FileHash -LiteralPath $file).Hash}
}
$record | ConvertTo-Json | Set-Content -Encoding utf8NoBOM "$out/manifest.json"
tar -cJf "$out/evidence.tar.xz" @files "$out/manifest.json"
tar -tf "$out/evidence.tar.xz" | Set-Content "$out/members.txt"
Get-FileHash "$out/evidence.tar.xz" | Format-List
