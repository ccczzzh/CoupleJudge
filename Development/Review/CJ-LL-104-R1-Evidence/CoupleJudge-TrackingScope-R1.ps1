$ErrorActionPreference = 'Stop'
$root = 'E:\Code\Unity Hub\Code\CoupleJudge'
$base = '101f2470ec1a7eb450fa9c43e7eeaed96184ef4e'
$scope = 'Testing/Runs/CJ_L3_P1F_R2_CHECKPOINT_R3_OWNER_20261204_104232_f89b24c7ef9a/PRIVATE_GIT/'
$result = [ordered]@{ Result = 'BLOCKED'; Base = $base; Scope = $scope; ExpectedFiles = 1075; CandidateTree = 'NOT_CREATED'; LocalFileVerification = 'NOT_EXECUTED'; MainIndex = 'NOT_VERIFIED'; Commit = 'NO'; Push = 'NO' }
$oldLocation = Get-Location
$oldIndex = $env:GIT_INDEX_FILE
$tempIndex = $null
$tempIgnore = $null
function Git-Read {
    $output = @(& git --no-optional-locks @args)
    if ($LASTEXITCODE -ne 0) { throw "Git command failed (exit $LASTEXITCODE): $($args[0])" }
    $output
}
function Assert-True([bool]$condition, [string]$message) {
    if (-not $condition) { throw $message }
}
function File-Fingerprints([string[]]$paths) {
    $map = @{}
    foreach ($p in $paths) {
        $item = Get-Item -LiteralPath (Join-Path $root $p) -Force
        Assert-True (-not $item.PSIsContainer -and -not ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) 'Non-regular candidate file.'
        $map[$p] = "$($item.Length):$((Get-FileHash -LiteralPath $item.FullName -Algorithm SHA256).Hash)"
    }
    return $map
}
Write-Host 'COUPLEJUDGE - ISOLATED TRACKING CORRECTION' -ForegroundColor Cyan
try {
    Assert-True ([string]::IsNullOrEmpty($oldIndex)) 'Existing alternate index is active.'
    Set-Location -LiteralPath $root
    $actualRoot = @(Git-Read rev-parse --show-toplevel)[0]
    Assert-True ($actualRoot.Replace('\','/') -eq $root.Replace('\','/')) 'Unexpected repository root.'
    Assert-True (@(Git-Read branch --show-current)[0] -eq 'main') 'Expected main worktree.'
    Assert-True (@(Git-Read rev-parse HEAD)[0] -eq $base) 'Local HEAD changed.'
    Assert-True (@(Git-Read rev-parse origin/main)[0] -eq $base) 'Local origin/main ref changed.'
    $live = @(Git-Read ls-remote --exit-code origin refs/heads/main)
    Assert-True ($live.Count -eq 1 -and ($live[0] -split '\s+')[0] -eq $base) 'Live remote main changed.'
    Assert-True (@(Git-Read diff --cached --name-only).Count -eq 0) 'Existing staged changes.'
    Assert-True (@(Git-Read diff --name-only).Count -eq 0) 'Existing tracked working-tree changes.'
    $indexPath = @(Git-Read rev-parse --git-path index)[0]
    if (-not [IO.Path]::IsPathRooted($indexPath)) { $indexPath = Join-Path $root $indexPath }
    $indexHash = (Get-FileHash -LiteralPath $indexPath -Algorithm SHA256).Hash
    $statusBefore = @(Git-Read status --porcelain=v1 --untracked-files=normal)
    $files = @(Git-Read ls-files -- $scope)
    Assert-True ($files.Count -eq 1075) 'Unexpected candidate count.'
    foreach ($p in $files) {
        Assert-True ($p.StartsWith($scope,[StringComparison]::Ordinal) -and $p.Substring($scope.Length) -cmatch '^\d{4}\.(start\.json|result\.json|stdout|stderr)$') 'Unexpected candidate path.'
    }
    # Reject reparse points in the directory chain before reading any log bytes.
    $dir = Get-Item -LiteralPath (Join-Path $root $scope) -Force
    while ($dir) {
        Assert-True (-not ($dir.Attributes -band [IO.FileAttributes]::ReparsePoint)) 'Reparse point in candidate path.'
        if ($dir.FullName -eq $root) { break }
        $dir = $dir.Parent
    }
    Assert-True ($null -ne $dir) 'Candidate path is outside the repository.'
    $before = File-Fingerprints $files
    $result['MatchedFiles'] = $files.Count
    $ignorePath = Join-Path $root '.gitignore'
    $ignoreBefore = (Get-FileHash -LiteralPath $ignorePath -Algorithm SHA256).Hash
    $ignoreBlob = @(Git-Read rev-parse 'HEAD:.gitignore')[0]
    Assert-True ($ignoreBlob -eq '7f1f07f12e502e2451e4db561c144e3b8c87cc8a') 'Unexpected base ignore blob.'
    $gitDir = @(Git-Read rev-parse --absolute-git-dir)[0]
    $id = [Guid]::NewGuid().ToString('N')
    $tempIndex = Join-Path $gitDir "tracking-scope-$id.index"
    $tempIgnore = Join-Path $gitDir "tracking-scope-$id.ignore"
    $env:GIT_INDEX_FILE = $tempIndex
    $null = Git-Read read-tree $base
    $null = Git-Read rm -r --cached -- $scope
    $baseIgnore = @(Git-Read cat-file blob 'HEAD:.gitignore') -join "`n"
    $encoding = [Text.UTF8Encoding]::new($false)
    [IO.File]::WriteAllBytes($tempIgnore, $encoding.GetBytes($baseIgnore))
    if (@(Git-Read hash-object --no-filters $tempIgnore)[0] -ne $ignoreBlob) {
        $baseIgnore += "`n"
        [IO.File]::WriteAllBytes($tempIgnore, $encoding.GetBytes($baseIgnore))
    }
    Assert-True (@(Git-Read hash-object --no-filters $tempIgnore)[0] -eq $ignoreBlob) 'Cannot reproduce exact base ignore bytes.'
    if (-not $baseIgnore.EndsWith("`n")) { $baseIgnore += "`n" }
    [IO.File]::WriteAllBytes($tempIgnore, $encoding.GetBytes($baseIgnore + "/$scope`n"))
    $blob = @(Git-Read hash-object -w --no-filters $tempIgnore)[0]
    $null = Git-Read update-index --cacheinfo "100644,$blob,.gitignore"
    $deleted = @(Git-Read diff --cached --name-only --diff-filter=D --no-renames $base)
    $modified = @(Git-Read diff --cached --name-only --diff-filter=M --no-renames $base)
    $all = @(Git-Read diff --cached --name-only --no-renames $base)
    Assert-True ($deleted.Count -eq $files.Count -and @(Compare-Object $files $deleted -CaseSensitive).Count -eq 0) 'Deletion set mismatch.'
    Assert-True ($modified.Count -eq 1 -and $modified[0] -eq '.gitignore' -and $all.Count -eq ($files.Count+1)) 'Unexpected candidate changes.'
    Assert-True (@(Git-Read ls-files -- $scope).Count -eq 0) 'Candidate index still tracks private streams.'
    $tree = @(Git-Read write-tree)[0]
    $result['CandidateTree'] = $tree
    $result['CandidateRemovedFromTracking'] = $deleted.Count
    $result['CandidateIgnoreChanges'] = 1
    $result['CandidateIndex'] = $tempIndex
    $result['CandidateIgnoreBlob'] = $blob
    $after = File-Fingerprints $files
    foreach ($p in $files) { Assert-True ($before[$p] -eq $after[$p]) 'Local file fingerprint mismatch.' }
    $result['LocalFileVerification'] = "MATCH $($files.Count)/$($files.Count)"
    Assert-True ((Get-FileHash -LiteralPath $ignorePath -Algorithm SHA256).Hash -eq $ignoreBefore) 'Working-tree ignore file changed.'
    $env:GIT_INDEX_FILE = $oldIndex
    Assert-True ((Get-FileHash -LiteralPath $indexPath -Algorithm SHA256).Hash -eq $indexHash) 'Original index changed.'
    Assert-True (@(Git-Read rev-parse HEAD)[0] -eq $base) 'Main HEAD changed.'
    $statusAfter = @(Git-Read status --porcelain=v1 --untracked-files=normal)
    Assert-True (($statusBefore -join "`n") -ceq ($statusAfter -join "`n")) 'Original worktree status changed.'
    $result['MainIndex'] = 'UNCHANGED'
    $result['Result'] = 'PASS_SCOPED_CANDIDATE_ONLY'
} catch {
    $result['Error'] = $_.Exception.Message
} finally {
    $env:GIT_INDEX_FILE = $oldIndex
    Set-Location -LiteralPath $oldLocation.Path
    Write-Host "`n========================================" -ForegroundColor Cyan
    Write-Host 'TRACKING SCOPE - FINAL RESULT' -ForegroundColor Cyan
    Write-Host '========================================' -ForegroundColor Cyan
    foreach ($key in $result.Keys) { Write-Host "$key : $($result[$key])" }
    Write-Host '========================================' -ForegroundColor Cyan
}
if ($result['Result'] -ne 'PASS_SCOPED_CANDIDATE_ONLY') { exit 1 }
exit 0
