#Requires -Version 7.6.10
# R3 REVIEW CANDIDATE ONLY: preserve R2, reuse scoped SQLite evidence.
# New bounded tests: uninstalled-supervisor HTTP rejection and owned synthetic SQLite migration.
# Does not execute historical supervised HTTP positive flows or Taro.
# Independent exact-source review and specific synthetic execution authorization required.
# No patch application, worktree creation, fetch/merge/push, install, real DB, Docker or release.
param(
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ExpectedSourceSha256,
    [Parameter(Mandatory)][ValidateNotNullOrEmpty()][string]$ReviewReference,
    [switch]$AuthorizeSyntheticMigration
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
Write-Host "$([char]27)[1;38;2;0;160;210m===== B5.3 BACKEND INTEGRATION RESUME R3 =====$([char]27)[0m"
$ProjectRoot = 'E:\Code\Unity Hub\Code\CoupleJudge'
$GitExe = 'D:\Program Files\Git\cmd\git.exe'
$TechnicalBase = 'f6ff398ae7d953fe2917eb1057907285df4fb15a'
$PreviousMain = 'fa5334f3b8c70ded5f8afbbc963fde4638067831'
$PR66Main = 'a389bd9f8dda1c9eec2207bf9ad63ce4f574a652'
$GovernanceMain = 'a4bf3a4c2782653f5ce253fa439202e1369ab9e1'
$RegistryBlob = 'b40293353a72f75ea2c7a0b8a02847b91a51c291'
$Candidate = Join-Path $ProjectRoot 'Development\Stage\B53_INT_d43591484b76'
$Venv = Join-Path $ProjectRoot '.venv'
$Python = Join-Path $Venv 'Scripts\python.exe'
$ExpectedPythonHash = '72b29481593c5da37c99248c82777fbfb56217ea7809b771bc760d0a9ecb179b'
# Registry 1.92, owner adoption and independent review 6205397326 at PR67.
# Exact expected identities for this scope; not independent vendor certification.
$ExpectedCfgHash = '97c01973f045303c8e0a51f494262e840f2acd6d9171fc575ba8407e83b480e8'
$ExpectedBaseExe = 'D:\Python 3\python.exe'
$ExpectedBaseHash = '85b71d8c6ec1905935f74be0c9869aae198d00e98f39df699ec66f9c5a84cecd'
$ExpectedStableDllHash = '76e7fd69a01081726308317d6e502721c2ba6792b48880dc1ef649c755788db7'
$ExpectedVersionDllHash = 'e820bf024efd2b56bb2b82791e6b6ddc7303f070f8e72cba7637482a8a906238'
$ExpectedBaseVersion = '3.13.15'
$GitHashExpected = 'c470d205517c7a53ceca321df16a6e4549fcd52b576ab4d09536d36f26fda5a9'
$PwshHashExpected = 'e94166ed9f376559c1359bafb08bc49e463a494c330f67644ec1d9f1ffeb5ee5'
$PriorReport = Join-Path $ProjectRoot 'Testing\Runs\CJ_B53_INTEGRATION_20261205_184119_54a399a948ab4b2caf0cdca2e372382e\FINAL_REPORT.json'
$PriorReportHash = 'c143ba5838c013e17168e011d9776ed8742666627448f420db012110ab1c4e96'
$PriorSource = Join-Path $ProjectRoot 'Testing\Scripts\CJ_B53_INTEGRATION_EXECUTE_R1.ps1'
$PriorSourceHash = 'ebc94918f13a80529d1731d321b167e36b251320bef3199ebc292ca49143ab25'
$BlockedResumeSource = Join-Path $ProjectRoot 'Testing\Scripts\CJ_B53_INTEGRATION_RESUME_R1.ps1'
$BlockedResumeSourceHash = '1fe96c3bd5bb73e322333c0bdb246f157c1d4b4abc41b803723c4bf5de2e6b20'
$BlockedResumeReport = Join-Path $ProjectRoot 'Testing\Runs\CJ_B53_INTEGRATION_RESUME_20261205_185913_cdbaf4c1f9df42c3a4299cb8d99a51a5\FINAL_REPORT.json'
$BlockedResumeReportHash = 'f4f53daf4996316e038aa12eb1723b216509f940f209035510ccbf41247e43b4'
$R2Source = Join-Path $ProjectRoot 'Testing\Scripts\CJ_B53_INTEGRATION_RESUME_R2.ps1'
$R2SourceHash = '547f7400e1fbd9d5e0feaa26c13e42892f4594985cb5431d6d3afd3048782b0c'
$R2Report = Join-Path $ProjectRoot 'Testing\Runs\CJ_B53_INTEGRATION_RESUME_20261205_192457_8b6e4abde68842bfbe18d2ac4cedf61c\FINAL_REPORT.json'
$R2ReportHash = '223f518b5bb4785fa7c87aa38702cd7d572bb41602ae9a7b577eba50f0687088'
$HttpScope='NOT_EXECUTED'; $MigrationScope='NOT_EXECUTED'
$Checks = [ordered]@{}
$GitCalls = [System.Collections.Generic.List[object]]::new()
$PythonCalls = [System.Collections.Generic.List[object]]::new()
$RunDir = $null; $ReportPath = $null; $ReportHash = $null; $ReportFailure = $null
$SourceHash = $null; $Stage = 'INITIAL'; $Status = 'BLOCKED'; $Failure = $null; $ExitCode = 1
$Backend = 'NOT_EXECUTED'; $TestExit = $null; $Dependency = 'NOT_EXECUTED'
$TargetPins = @'
{"backend/app/api/decision_constraints.py":"1c141b1ed6b431d86cdbf5bc0ad182577257b85d","backend/app/api/decisions.py":"17d07d9a9e3b817c9154185a918cfc16c49e06a9","backend/app/models/decision.py":"a0daca67eb43e96efbac12c39834181e8f9d6472","backend/app/schemas/decision_constraints.py":"6d50daea25a7521bd2c89d68c408a44666dbccae","backend/app/schemas/decisions.py":"73d94f82ef5b4a27e996f473f518ab9c9673d030","backend/app/schemas/outcome_reviews.py":"3e7ee5c4c405a3823e8847a9915e520a40d526ae","backend/app/services/couple_business_write.py":"2c39ac7481900b465f28cfab44a17eb09c19fbee","backend/app/services/decision_constraints.py":"1b88e5214224ee6c4364febcce20394a0f5cb3f6","backend/app/services/decision_proposals.py":"f6b217262b7a6a9d7bc6c62e5f88f3faf4d960bf","backend/app/services/g01_business_write_safe_send_candidate.py":"eb899997fa561af4aef9d029e4cefcfce53776bd","backend/app/services/g01_couple_me_safe_send_candidate.py":"911042a0f6f3fb6d448912275083f0fd4dff7155","backend/app/services/outcome_reviews.py":"4b02cb6cbad4788afdfc424a6f87f8df1cd2f46a","backend/migrations/versions/0010_b53_edit_revision.py":"48b5d2a22859f01fe6dd09ab60ed743f55760f76","frontend/src/pages/decisions/index.tsx":"ccc4b280509eb990965817935267b5c8ed368423","frontend/src/services/api-client.ts":"76aa6032f3439f20e8e5b23493033e5b97328969","frontend/src/services/decision-api.ts":"a6367241508553cca384816e44ac30532ba7c528","frontend/src/pages/my-proposal/index.tsx":"ce61cb647f543671a096a7154b9606ce3f5fed8e","backend/tests/test_decision_proposals.py":"e48dad38ec58d7ee298d54a6be6c504fba41101c","backend/tests/test_couple_linking.py":"ae8204a5f159a66ea4d56354e5a757874d114f3a","backend/tests/test_http_concurrency_revision.py":"4f88d52a6c8c34617b15d235fbd08cb2295a5edc","backend/tests/test_step28d_expected_revision.py":"e1ea22f12545609a4f2e9c7013821fa307ee08d7","backend/tests/test_step09_api.py":"6c5c7b84f97fa49af61217fb553b5b456c47689c","backend/tests/test_step22_8_invitations.py":"60d9a975f70a3b0e8bf84f0350ad4c88a01b83cf","backend/tests/test_step13_outcome_reviews.py":"a0949bef481b887e7e4ac074b3fc92ef1134b23e"}
'@ | ConvertFrom-Json -AsHashtable
function Assert-ExactPath {
    param([Parameter(Mandatory)][string]$Path)
    $current = [System.IO.Path]::GetFullPath($Path)
    while ($current) {
        $item = Get-Item -LiteralPath $current -Force
        if ($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
            throw 'UNEXPECTED_REPARSE_POINT'
        }
        $current = [System.IO.Path]::GetDirectoryName($current)
    }
}

function Invoke-CheckedGit {
    param([Parameter(Mandatory)][string[]]$Arguments)
    # Reuse the actual Windows-tested Git wrapper; only fixed scoped commands.
    $n = $GitCalls.Count + 1
    $prefix = Join-Path $RunDir ('git-{0:D3}' -f $n)
    $stdout = "$prefix.stdout"
    $stderr = "$prefix.stderr"
    $record = [ordered]@{ number=$n; argv=@($Arguments); started=$false; exit_code=$null; timed_out=$false; stdout=$null; stderr=$null }
    $GitCalls.Add($record)
    $psi = [System.Diagnostics.ProcessStartInfo]::new()
    $psi.FileName = $GitExe
    $psi.WorkingDirectory = $ProjectRoot
    $psi.UseShellExecute = $false
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $psi.CreateNoWindow = $true
    $psi.Environment['GIT_TERMINAL_PROMPT'] = '0'
    $psi.Environment['GIT_OPTIONAL_LOCKS'] = '0'
    $psi.Environment['GCM_INTERACTIVE'] = 'Never'
    foreach ($key in @('GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_COMMON_DIR','GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_CONFIG_COUNT','GIT_CONFIG_PARAMETERS')) {
        if ($psi.Environment.ContainsKey($key)) { throw 'UNEXPECTED_GIT_ENVIRONMENT_OVERRIDE' }
    }
    $psi.ArgumentList.Add('-C')
    $psi.ArgumentList.Add($ProjectRoot)
    foreach ($arg in $Arguments) { $psi.ArgumentList.Add($arg) }
    $process = [System.Diagnostics.Process]::new()
    $process.StartInfo = $psi
    $outStream = $null
    $errStream = $null
    try {
        $outStream = [System.IO.File]::Open($stdout,[System.IO.FileMode]::CreateNew,[System.IO.FileAccess]::Write,[System.IO.FileShare]::Read)
        $errStream = [System.IO.File]::Open($stderr,[System.IO.FileMode]::CreateNew,[System.IO.FileAccess]::Write,[System.IO.FileShare]::Read)
        if (-not $process.Start()) { throw 'GIT_START_FAILED' }
        $record.started = $true
        $outTask = $process.StandardOutput.BaseStream.CopyToAsync($outStream)
        $errTask = $process.StandardError.BaseStream.CopyToAsync($errStream)
        if (-not $process.WaitForExit(60000)) {
            $record.timed_out = $true
            $process.Kill($true)
            if (-not $process.WaitForExit(10000)) { throw 'GIT_TERMINATION_TIMEOUT' }
        }
        $record.exit_code = $process.ExitCode
        if (-not [System.Threading.Tasks.Task]::WaitAll([System.Threading.Tasks.Task[]]@($outTask,$errTask),10000)) { throw 'GIT_STREAM_TIMEOUT' }
        $null = $outTask.GetAwaiter().GetResult()
        $null = $errTask.GetAwaiter().GetResult()
    }
    finally {
        if ($null -ne $outStream) { $outStream.Dispose() }
        if ($null -ne $errStream) { $errStream.Dispose() }
        $process.Dispose()
        foreach ($stream in @('stdout','stderr')) {
            $path = if ($stream -eq 'stdout') { $stdout } else { $stderr }
            if (Test-Path -LiteralPath $path -PathType Leaf) {
                $record[$stream] = [ordered]@{ file=[System.IO.Path]::GetFileName($path); bytes=(Get-Item -LiteralPath $path).Length; sha256=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash }
            }
        }
    }
    if ($record.timed_out -or $record.exit_code -ne 0) { throw "GIT_CALL_${n}_FAILED" }
    return [System.IO.File]::ReadAllText($stdout)
}


function Ensure-Directory {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path -PathType Container)) {
        Assert-ExactPath (Split-Path -Parent $Path)
        $null = New-Item -ItemType Directory -Path $Path
    }
    Assert-ExactPath $Path
}

function Assert-VenvRuntimeIdentity {
    $result=[ordered]@{}
    foreach ($f in $runtimeFiles) {
        Assert-ExactPath $f.Path
        $item=Get-Item -LiteralPath $f.Path -Force
        if ($item.PSIsContainer) {throw 'RUNTIME_FILE_NOT_REGULAR'}
        $hash=(Get-FileHash -LiteralPath $f.Path -Algorithm SHA256).Hash
        if ($hash -ne $f.Hash) {throw ('RUNTIME_IDENTITY_HASH_MISMATCH: '+[IO.Path]::GetFileName($f.Path))}
        $version=if ($f.Version) {$item.VersionInfo.FileVersion} else {''}
        if ($f.Version -and $version -ne $f.Version) {throw ('RUNTIME_IDENTITY_VERSION_MISMATCH: '+[IO.Path]::GetFileName($f.Path))}
        $result[$f.Path]=[ordered]@{sha256=$hash;file_version=$version}
    }
    return $result
}
function Invoke-IsolatedPython {
    param([string]$Name,[string]$WorkingDir,[string[]]$Arguments,[string]$TempPath)
    $record = [ordered]@{name=$Name;argv=@($Arguments);started=$false;exit_code=$null;timed_out=$false;stdout=$null;stderr=$null}
    $PythonCalls.Add($record)
    $null=Assert-VenvRuntimeIdentity
    $stdout=Join-Path $RunDir "$Name.stdout"; $stderr=Join-Path $RunDir "$Name.stderr"
    $psi=[System.Diagnostics.ProcessStartInfo]::new()
    $psi.FileName=$Python; $psi.WorkingDirectory=$WorkingDir
    $psi.UseShellExecute=$false; $psi.RedirectStandardOutput=$true; $psi.RedirectStandardError=$true; $psi.CreateNoWindow=$true
    $psi.Environment.Clear()
    $psi.Environment['SystemRoot']=$env:SystemRoot; $psi.Environment['WINDIR']=$env:SystemRoot
    $psi.Environment['PATH']=(Split-Path -Parent $Python)+';'+(Join-Path $env:SystemRoot 'System32')
    $psi.Environment['TEMP']=$TempPath; $psi.Environment['TMP']=$TempPath
    foreach ($arg in @('-I','-B','-X','utf8','-u')+$Arguments) { $psi.ArgumentList.Add($arg) }
    $p=[System.Diagnostics.Process]::new(); $p.StartInfo=$psi; $os=$null; $es=$null
    try {
        $os=[System.IO.File]::Open($stdout,[System.IO.FileMode]::CreateNew,[System.IO.FileAccess]::Write,[System.IO.FileShare]::Read)
        $es=[System.IO.File]::Open($stderr,[System.IO.FileMode]::CreateNew,[System.IO.FileAccess]::Write,[System.IO.FileShare]::Read)
        if (-not $p.Start()) { throw 'PYTHON_START_FAILED' }
        $record.started=$true
        $ot=$p.StandardOutput.BaseStream.CopyToAsync($os); $et=$p.StandardError.BaseStream.CopyToAsync($es)
        if (-not $p.WaitForExit(120000)) {
            $record.timed_out=$true; $p.Kill($true)
            if (-not $p.WaitForExit(10000)) { throw 'PYTHON_TERMINATION_TIMEOUT' }
        }
        $record.exit_code=$p.ExitCode
        if (-not [System.Threading.Tasks.Task]::WaitAll([System.Threading.Tasks.Task[]]@($ot,$et),10000)) { throw 'PYTHON_STREAM_TIMEOUT' }
        $null=$ot.GetAwaiter().GetResult(); $null=$et.GetAwaiter().GetResult()
    } finally {
        if ($null -ne $os) { $os.Dispose() }; if ($null -ne $es) { $es.Dispose() }; $p.Dispose()
        foreach ($stream in @('stdout','stderr')) {
            $file=if ($stream -eq 'stdout') {$stdout} else {$stderr}
            if (Test-Path -LiteralPath $file -PathType Leaf) { $record[$stream]=@{file=[IO.Path]::GetFileName($file);bytes=(Get-Item -LiteralPath $file).Length;sha256=(Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash} }
        }
    }
    $null=Assert-VenvRuntimeIdentity
    if ($record.timed_out) { throw "${Name}_TIMEOUT" }
    return $record.exit_code
}
function Assert-CandidateUnchanged {
    if ((Invoke-CheckedGit ($g+@('rev-parse','HEAD'))).Trim() -ne $TechnicalBase) {throw 'CANDIDATE_HEAD_CHANGED'}
    if ([IO.Path]::GetFullPath((Invoke-CheckedGit ($g+@('rev-parse','--show-toplevel'))).Trim()) -ne $Candidate) {throw 'CANDIDATE_ROOT_MISMATCH'}
    $raw=(Invoke-CheckedGit ($g+@('diff','--cached','--raw','--abbrev=40','--no-renames','--'))).Trim()
    $rows=@($raw -split '\r?\n'); $seen=@{}
    foreach ($row in $rows) {
        if ($row -notmatch '^:[0-7]{6} [0-7]{6} [0-9a-f]{40} ([0-9a-f]{40}) [AM]\t(.+)$') {throw 'CANDIDATE_INDEX_CHANGED'}
        $blob=$Matches[1];$path=$Matches[2]
        if (-not $TargetPins.ContainsKey($path) -or $seen.ContainsKey($path) -or $TargetPins[$path] -ne $blob) {throw 'CANDIDATE_INDEX_CHANGED'}
        $seen[$path]=$blob
    }
    if ($seen.Count -ne $TargetPins.Count) {throw 'CANDIDATE_INDEX_PATH_SET_CHANGED'}
    if (-not [string]::IsNullOrWhiteSpace((Invoke-CheckedGit ($g+@('diff','--no-ext-diff','--no-textconv','--name-only','--'))))) {throw 'CANDIDATE_UNSTAGED_CHANGES'}
    $flags=(Invoke-CheckedGit ($g+@('ls-files','-v','--','backend','frontend'))).Trim() -split '\r?\n'
    if (@($flags | Where-Object {$_ -notmatch '^H '}).Count -ne 0) {throw 'CANDIDATE_INDEX_FLAGS_REQUIRE_REVIEW'}
    # No shadowing untracked/ignored Python files. Nothing is deleted automatically.
    if (-not [string]::IsNullOrWhiteSpace((Invoke-CheckedGit ($g+@('ls-files','--others','--exclude-standard','--','backend'))))) {throw 'BACKEND_UNTRACKED_FILES_REQUIRE_REVIEW'}
    if (-not [string]::IsNullOrWhiteSpace((Invoke-CheckedGit ($g+@('ls-files','--others','--ignored','--exclude-standard','--','backend'))))) {throw 'BACKEND_IGNORED_FILES_REQUIRE_REVIEW'}
}
try {
    $Stage='SOURCE_AND_REUSED_EVIDENCE'
    # The reference is recorded, not authenticated by this script. Independent review
    # must verify this exact source hash and owner authority before invoking it.
    if (-not $AuthorizeSyntheticMigration -or [string]::IsNullOrWhiteSpace($ReviewReference)) {throw 'EXTERNAL_REVIEW_AND_SYNTHETIC_AUTHORIZATION_REQUIRED'}
    if (-not $IsWindows -or $PSVersionTable.PSEdition -ne 'Core' -or $PSVersionTable.PSVersion.ToString() -ne '7.6.10') {throw 'WINDOWS_POWERSHELL_VERSION_MISMATCH'}
    Assert-ExactPath $ProjectRoot; Assert-ExactPath $PSCommandPath
    if ((Split-Path -Parent $PSCommandPath) -ne (Join-Path $ProjectRoot 'Testing\Scripts') -or (Split-Path -Leaf $PSCommandPath) -ne 'CJ_B53_INTEGRATION_RESUME_R3.ps1') {throw 'SOURCE_LOCATION_MISMATCH'}
    $SourceHash=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash
    if ($SourceHash -ne $ExpectedSourceSha256) {throw 'SOURCE_SHA256_MISMATCH'}
    $tokens=$null;$parseErrors=$null
    $null=[System.Management.Automation.Language.Parser]::ParseFile($PSCommandPath,[ref]$tokens,[ref]$parseErrors)
    if ($parseErrors.Count -ne 0) {throw 'SOURCE_PARSER_FAILED'}
    $runs=Join-Path $ProjectRoot 'Testing\Runs'; Assert-ExactPath $runs
    $RunDir=Join-Path $runs ('CJ_B53_INTEGRATION_RESUME_R3_'+[DateTime]::UtcNow.ToString('yyyyMMdd_HHmmss')+'_'+[Guid]::NewGuid().ToString('N'))
    $null=New-Item -ItemType Directory -Path $RunDir; Assert-ExactPath $RunDir
    [IO.File]::Copy($PSCommandPath,(Join-Path $RunDir 'SOURCE.ps1'),$false)
    Assert-ExactPath $PriorReport; Assert-ExactPath $PriorSource
    if ((Get-FileHash -LiteralPath $PriorReport -Algorithm SHA256).Hash -ne $PriorReportHash -or (Get-FileHash -LiteralPath $PriorSource -Algorithm SHA256).Hash -ne $PriorSourceHash) {throw 'PRIOR_EVIDENCE_MISMATCH'}
    $prior=Get-Content -LiteralPath $PriorReport -Raw | ConvertFrom-Json
    if ($prior.candidate -ne $Candidate -or $prior.technical_base -ne $TechnicalBase -or $prior.governance_main -ne $PreviousMain -or $prior.stage -ne 'REVIEWED_BACKEND_SQLITE' -or $prior.checks.target_blob_count -ne 24 -or $prior.checks.cumulative_patch -ne 'PASS_APPLIED_EXACT' -or $prior.checks.historical_patch -ne 'PASS_APPLIED_EXACT') {throw 'PRIOR_SCOPE_MISMATCH'}
    Assert-ExactPath $BlockedResumeSource; Assert-ExactPath $BlockedResumeReport
    if ((Get-FileHash -LiteralPath $BlockedResumeSource -Algorithm SHA256).Hash -ne $BlockedResumeSourceHash -or (Get-FileHash -LiteralPath $BlockedResumeReport -Algorithm SHA256).Hash -ne $BlockedResumeReportHash) {throw 'BLOCKED_RESUME_EVIDENCE_MISMATCH'}
    $blockedResume=Get-Content -LiteralPath $BlockedResumeReport -Raw | ConvertFrom-Json
    if ($blockedResume.source_sha256 -ne $BlockedResumeSourceHash -or $blockedResume.governance_main -ne $PR66Main -or $blockedResume.technical_base -ne $TechnicalBase -or $blockedResume.candidate -ne $Candidate -or $blockedResume.failure -ne 'BASE_RUNTIME_NOT_PREVIOUSLY_OBSERVED' -or $blockedResume.stage -ne 'VENV_IDENTITY' -or $blockedResume.intended_exit -ne 1 -or @($blockedResume.python_calls).Count -ne 0 -or $blockedResume.checks.candidate_binding -ne 'MATCH_EXISTING_STAGED_24_PATHS_NO_REAPPLICATION') {throw 'BLOCKED_RESUME_SCOPE_MISMATCH'}
    Assert-ExactPath $R2Source; Assert-ExactPath $R2Report
    if ((Get-FileHash -LiteralPath $R2Source -Algorithm SHA256).Hash -ne $R2SourceHash -or (Get-FileHash -LiteralPath $R2Report -Algorithm SHA256).Hash -ne $R2ReportHash) {throw 'R2_EVIDENCE_HASH_MISMATCH'}
    $r2=Get-Content -LiteralPath $R2Report -Raw | ConvertFrom-Json
    if ($r2.source_sha256 -ne $R2SourceHash -or $r2.status -ne 'PASS_SCOPED_15_DIRECT_SQLITE' -or $r2.stage -ne 'COMPLETE_SCOPED_BACKEND' -or $r2.intended_exit -ne 0 -or $r2.backend_process_exit -ne 0 -or $r2.dependency -ne 'PASS_SCOPED_IMPORTS_AND_PIP_CHECK' -or $r2.governance_main -ne $GovernanceMain -or $r2.registry_blob -ne $RegistryBlob -or $r2.technical_base -ne $TechnicalBase -or $r2.candidate -ne $Candidate -or $r2.checks.final_integrity -ne 'MATCH' -or $r2.full_backend -ne 'NOT_EXECUTED') {throw 'R2_EVIDENCE_SCOPE_MISMATCH'}
    $r2Dir=Split-Path -Parent $R2Report
    foreach ($name in @('backend-reviewed.stdout','backend-reviewed.stderr')) {
        $itemPath=Join-Path $r2Dir $name; Assert-ExactPath $itemPath
        $wanted=if($name.EndsWith('.stdout')){'0d375876fc44dafe30a71877e4a8a91760cae44949a04c62577a56a90bacb9c9'}else{'e2ac2fd4708463d7373b486b65d3bc0479452d05059ba6f4dc8ebe404ee15bf2'}
        if ((Get-FileHash -LiteralPath $itemPath -Algorithm SHA256).Hash -ne $wanted) {throw 'R2_TEST_STREAM_HASH_MISMATCH'}
    }
    $summary=Get-Content -LiteralPath (Join-Path $r2Dir 'backend-reviewed.stdout')
    foreach ($line in @('TESTS_RUN=15','TESTS_FAILURES=0','TESTS_ERRORS=0','TESTS_SKIPPED=0')) {if ($line -notin $summary) {throw 'R2_TEST_SUMMARY_MISMATCH'}}
    $Checks.r2_evidence='HASH_MATCH_REPORT_SOURCE_AND_STREAMS'
    $Checks.external_review_reference=$ReviewReference
    $Checks.prior_resume_failure='PRESERVED_CJ_LL_069_MATCH'
    $Checks.prior_preflight='REUSED_PASS_SCOPED';$Checks.prior_patch_application='REUSED_PASS_APPLIED_EXACT';$Checks.prior_97_git_calls='REUSED'
    Assert-ExactPath $GitExe; $pwsh=Join-Path $PSHOME 'pwsh.exe'; Assert-ExactPath $pwsh
    if (-not [string]::Equals([Environment]::ProcessPath,$pwsh,[StringComparison]::OrdinalIgnoreCase) -or (Get-FileHash -LiteralPath $pwsh -Algorithm SHA256).Hash -ne $PwshHashExpected -or (Get-FileHash -LiteralPath $GitExe -Algorithm SHA256).Hash -ne $GitHashExpected) {throw 'REGISTERED_TOOL_IDENTITY_CHANGED'}
    $Stage='CURRENT_CANDIDATE_BINDING'
    if ([IO.Path]::GetFullPath((Invoke-CheckedGit @('rev-parse','--show-toplevel')).Trim()) -ne $ProjectRoot) {throw 'REPOSITORY_ROOT_MISMATCH'}
    $origin=(Invoke-CheckedGit @('config','--get','remote.origin.url')).Trim()
    if ($origin -notin @('https://github.com/ccczzzh/CoupleJudge','https://github.com/ccczzzh/CoupleJudge.git')) {throw 'ORIGIN_MISMATCH'}
    if ((Invoke-CheckedGit @('ls-remote','--exit-code','origin','refs/heads/main')).Trim() -ne ($GovernanceMain+"`trefs/heads/main")) {throw 'REMOTE_MAIN_CHANGED'}
    $localMain=(Invoke-CheckedGit @('rev-parse','HEAD')).Trim()
    if ($localMain -notin @($PreviousMain,$PR66Main,$GovernanceMain) -or (Invoke-CheckedGit @('branch','--show-current')).Trim() -ne 'main' -or -not [string]::IsNullOrWhiteSpace((Invoke-CheckedGit @('status','--porcelain=v1','--untracked-files=no')))) {throw 'LOCAL_MAIN_STATE_CHANGED'}
    $Checks.local_main_before=$localMain; $Checks.canonical_main=$GovernanceMain; $Checks.canonical_registry_blob=$RegistryBlob
    $Checks.local_sync='NOT_NEEDED_FOR_ISOLATED_TEST_NO_MUTATION'
    Assert-ExactPath $Candidate; $g=@('-C',$Candidate,'-c','core.autocrlf=false','-c','core.eol=lf')
    $worktrees=(Invoke-CheckedGit @('worktree','list','--porcelain')).Trim()
    if ($worktrees -notmatch ('(?m)^worktree '+[regex]::Escape($Candidate.Replace('\','/'))+'\r?$')) {throw 'CANDIDATE_WORKTREE_NOT_REGISTERED'}
    Assert-CandidateUnchanged
    $Checks.candidate_binding='MATCH_EXISTING_STAGED_24_PATHS_NO_REAPPLICATION'
    $backendPath=Join-Path $Candidate 'backend'; Assert-ExactPath $backendPath
    $req=Join-Path $backendPath 'requirements.txt'; Assert-ExactPath $req
    if ((Invoke-CheckedGit ($g+@('hash-object','--no-filters','--',$req))).Trim() -ne '92f1f57f6ecf7a0d0ce5208ebd255a4dc1946ddf') {throw 'REQUIREMENTS_CHANGED'}
    $Stage='REMAINING_TEST_SOURCE_BINDING'
    $reviewedFiles=[ordered]@{
        'backend/app/main.py'='5ebc1accf1735bda4d9ac07f402cde40272edc5c';
        'backend/app/database.py'='466c320dc8c67b292382aee598dfac56676b599a';
        'backend/app/services/g01_send_supervisor_candidate.py'='b8a83bd82938890671d04d5efe94c19f24c08f1a';
        'backend/migrations/env.py'='fc741c7ef0853608597d567169eaf16b9f45c243';
        'backend/migrations/g01_sqlite_implementation.py'='1838899a2482a4ce423f167e2c7298b8bcf37a00';
        'backend/migrations/versions/0010_b53_edit_revision.py'='48b5d2a22859f01fe6dd09ab60ed743f55760f76'
    }
    foreach($path in $reviewedFiles.Keys) {
        $absolute=Join-Path $Candidate $path; Assert-ExactPath $absolute
        if ((Invoke-CheckedGit ($g+@('hash-object','--no-filters','--',$absolute))).Trim() -ne $reviewedFiles[$path]) {throw 'REVIEWED_SOURCE_BLOB_MISMATCH'}
    }
    $Checks.remaining_entrypoint_blobs='MATCH'
    $Stage='VENV_IDENTITY'
    Assert-ExactPath $Python; Assert-ExactPath (Join-Path $Venv 'Lib\site-packages')
    $Checks.python_path=$Python;$Checks.python_sha256=(Get-FileHash -LiteralPath $Python -Algorithm SHA256).Hash
    if ($Checks.python_sha256 -ne $ExpectedPythonHash) {throw 'VENV_PYTHON_HASH_MISMATCH'}
    $cfgPath=Join-Path $Venv 'pyvenv.cfg'; Assert-ExactPath $cfgPath
    $Checks.pyvenv_cfg_sha256=(Get-FileHash -LiteralPath $cfgPath -Algorithm SHA256).Hash
    if ($Checks.pyvenv_cfg_sha256 -ne $ExpectedCfgHash) {throw 'VENV_CFG_HASH_MISMATCH'}
    $cfg=@{}; foreach ($line in (Get-Content -LiteralPath $cfgPath)) {
        if ($line -match '^\s*([^=]+?)\s*=\s*(.*?)\s*$') { $k=$Matches[1].Trim(); if ($cfg.ContainsKey($k)) {throw 'VENV_CFG_DUPLICATE'}; $cfg[$k]=$Matches[2] }
    }
    if (-not $cfg.ContainsKey('home') -or -not $cfg.ContainsKey('include-system-site-packages') -or $cfg['include-system-site-packages'] -ne 'false') {throw 'VENV_CFG_ISOLATION_MISMATCH'}
    if (-not [IO.Path]::IsPathFullyQualified($cfg['home'])) {throw 'BASE_RUNTIME_PATH_NOT_ABSOLUTE'}
    $baseExe=[IO.Path]::GetFullPath((Join-Path $cfg['home'] 'python.exe'))
    if ([IO.Path]::GetPathRoot($baseExe) -notin @('C:\','D:\','E:\') -or $baseExe -ne $ExpectedBaseExe) {throw 'BASE_RUNTIME_PATH_MISMATCH'}
    if (-not $cfg.ContainsKey('executable') -or -not [IO.Path]::IsPathFullyQualified($cfg['executable']) -or [IO.Path]::GetFullPath($cfg['executable']) -ne $baseExe) {throw 'VENV_CFG_EXECUTABLE_MISMATCH'}
    if (-not $cfg.ContainsKey('version') -or $cfg['version'] -ne $ExpectedBaseVersion) {throw 'VENV_CFG_VERSION_MISMATCH'}
    $stableDll=Join-Path (Split-Path -Parent $baseExe) 'python3.dll'
    $versionDll=Join-Path (Split-Path -Parent $baseExe) 'python313.dll'
    $runtimeFiles=@(
        [pscustomobject]@{Path=$Python;Hash=$ExpectedPythonHash;Version=''},
        [pscustomobject]@{Path=$cfgPath;Hash=$ExpectedCfgHash;Version=''},
        [pscustomobject]@{Path=$baseExe;Hash=$ExpectedBaseHash;Version=$ExpectedBaseVersion},
        [pscustomobject]@{Path=$stableDll;Hash=$ExpectedStableDllHash;Version=$ExpectedBaseVersion},
        [pscustomobject]@{Path=$versionDll;Hash=$ExpectedVersionDllHash;Version=$ExpectedBaseVersion}
    )
    $Checks.base_runtime=Assert-VenvRuntimeIdentity
    $Checks.base_runtime_scope='OWNER_ADOPTED_PR66_PR67_FRESH_FILE_IDENTITIES_MATCH'
    $Checks.include_system_site_packages=$false
    [IO.File]::Copy($cfgPath,(Join-Path $RunDir 'pyvenv.cfg'),$false)
    $temp=Join-Path $RunDir 'synthetic-temp'; Ensure-Directory $temp
    $Stage='VENV_IMPORT_AND_DEPENDENCY_CHECK'
    $probe=@'
import importlib, importlib.metadata as md, json, os, pathlib, site, sys
p = pathlib.Path
venv, expected_base, candidate = map(lambda s: p(s).resolve(), sys.argv[1:4])
assert p(sys.executable).resolve() == (venv/'Scripts'/'python.exe').resolve(), 'venv launcher identity'
assert p(sys.prefix).resolve() == venv and p(sys.base_prefix).resolve() == expected_base.parent, 'prefix identity'
assert p(sys._base_executable).resolve() == expected_base, 'base executable identity'
assert tuple(sys.version_info[:3]) == (3,13,15), 'base version mismatch'
assert sys.flags.isolated and not site.ENABLE_USER_SITE and sys.flags.dont_write_bytecode, 'isolation flags'
assert not any(k.upper().startswith(('COUPLEJUDGE','MYSQL','POSTGRES','DATABASE','DB_','PYTHONPATH','PYTHONHOME')) for k in os.environ), 'unexpected ambient DB/Python environment'
site_root = (venv/'Lib'/'site-packages').resolve()
for entry in sys.path:
    if not entry: raise RuntimeError('empty import path')
    q=p(entry).resolve()
    assert q.is_relative_to(venv) or q.is_relative_to(expected_base.parent), 'external import path'
    if q.is_relative_to(expected_base.parent) and not q.is_relative_to(venv):
        assert 'site-packages' not in [v.lower() for v in q.parts], 'system site-packages'
expected={'sqlalchemy':'2.1.4','fastapi':'0.143.1','uvicorn':'0.54.0','httpx':'0.28.1','alembic':'1.20.0'}
for name, version in expected.items():
    assert md.version(name)==version, 'dependency metadata changed: '+name
    module=importlib.import_module(name)
    assert p(module.__file__).resolve().is_relative_to(site_root), 'dependency origin: '+name
    print('IMPORT_PASS='+name+'=='+version)
assert not any(k.startswith('app.') or k=='app' for k in sys.modules), 'unexpected product import'
print(json.dumps({'python_version':sys.version,'prefix':str(venv),'base_executable':str(expected_base),'isolated':True,'database_environment':'ABSENT','imports':expected}))
'@
    [IO.File]::WriteAllText((Join-Path $RunDir 'venv-probe.py'),$probe,[Text.UTF8Encoding]::new($false))
    $Dependency='FAIL_OR_INTERRUPTED'
    if ((Invoke-IsolatedPython 'venv-probe' $RunDir @('-c',$probe,$Venv,$baseExe,$Candidate) $temp) -ne 0) {throw 'VENV_IMPORT_OR_IDENTITY_FAILED'}
    if ((Invoke-IsolatedPython 'pip-check' $RunDir @('-m','pip','check') $temp) -ne 0) {throw 'VENV_DEPENDENCY_CONSISTENCY_FAILED'}
    $Dependency='PASS_SCOPED_IMPORTS_AND_PIP_CHECK'
    $Backend='REUSED_PASS_SCOPED_15_DIRECT_SQLITE'
    $Checks.r2_retest='NOT_RERUN_REUSED_EXACT_EVIDENCE'
    $Stage='HTTP_FAIL_CLOSED_NEGATIVE'
    $HttpScope='FAIL_OR_INTERRUPTED'
    $httpCode=@'
import pathlib, sys
backend=pathlib.Path(sys.argv[1]).resolve(strict=True)
sys.path.insert(0,str(backend))
from fastapi.testclient import TestClient
from app.services.g01_send_supervisor_candidate import installed
from app.main import app
assert not installed(), 'Unexpected installed supervisor'
client=TestClient(app, raise_server_exceptions=True)
try:
    for method,path in [('GET','/health'),('GET','/api/v1/couples/me'),('POST','/api/v1/decisions')]:
        response=client.request(method,path)
        assert response.status_code==503, (method,path,response.status_code)
        assert response.json()=={'detail':'Unavailable'}, 'unexpected rejection body'
        assert 'no-store' in response.headers.get('cache-control','').lower(), 'missing no-store'
        print('PASS_SUPERVISOR_ABSENT_REJECTION='+method+' '+path)
finally:
    client.close()
assert not installed(), 'Supervisor unexpectedly changed'
print('HTTP_NEGATIVE_CASES=3')
'@
    $httpFile=Join-Path $RunDir 'http-fail-closed.py'
    [IO.File]::WriteAllText($httpFile,$httpCode,[Text.UTF8Encoding]::new($false))
    $Checks.http_helper_sha256=(Get-FileHash -LiteralPath $httpFile -Algorithm SHA256).Hash
    if ((Invoke-IsolatedPython 'http-fail-closed' $backendPath @($httpFile,$backendPath) $temp) -ne 0) {throw 'HTTP_FAIL_CLOSED_NEGATIVE_FAILED'}
    if ('HTTP_NEGATIVE_CASES=3' -notin (Get-Content -LiteralPath (Join-Path $RunDir 'http-fail-closed.stdout'))) {throw 'HTTP_NEGATIVE_EVIDENCE_MISSING'}
    $HttpScope='PASS_SCOPED_3_SUPERVISOR_ABSENT_REJECTIONS'
    $Stage='SYNTHETIC_SQLITE_MIGRATION'
    $MigrationScope='FAIL_OR_INTERRUPTED'
    $migrationCode=@'
import json, os, pathlib, sqlite3, stat, sys, uuid
from contextlib import closing
backend=pathlib.Path(sys.argv[1]).resolve(strict=True)
run=pathlib.Path(sys.argv[2]).resolve(strict=True)
sys.path.insert(0,str(backend))
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy.engine import URL
HEAD='0010_b53_edit_revision'
PREV='0009_g01_unlink_lifecycle'
keys=('CJ_B4_CLI_RUN','CJ_B4_CLI_NONCE','CJ_B4_CLI_URL')
for key in (*keys,'DATABASE_URL','COUPLEJUDGE_DATABASE_URL','SQLALCHEMY_DATABASE_URL','COUPLEJUDGE_MIGRATION_SQLITE_PATH'):
    assert key not in os.environ, 'ambient migration configuration'

def regular_path(p):
    for part in (p,*p.parents):
        info=part.lstat()
        assert not part.is_symlink() and not (getattr(info,'st_file_attributes',0)&stat.FILE_ATTRIBUTE_REPARSE_POINT), 'reparse path'

def config():
    return Config(str(backend/'alembic.ini'))
assert ScriptDirectory.from_config(config()).get_heads()==[HEAD], 'unexpected migration heads'

def scenario(name, staged):
    folder=run/name
    folder.mkdir(exist_ok=False)
    regular_path(folder)
    db=folder/'cli_synthetic.sqlite3'
    assert not db.exists() and not db.is_symlink(), 'target must be new'
    nonce=uuid.uuid4().hex
    with (folder/'cli_test_proof.json').open('x',encoding='utf-8') as out:
        json.dump({'nonce':nonce,'backend':str(backend)},out)
    url=URL.create('sqlite+pysqlite',database=str(db))
    assert url.host is None and url.database==str(db) and not url.query
    env=dict(zip(keys,(str(folder),nonce,url.render_as_string(hide_password=False))))
    os.environ.update(env)
    try:
        if staged:
            command.upgrade(config(),PREV)
            regular_path(db)
            with closing(sqlite3.connect(db)) as c:
                assert c.execute('SELECT version_num FROM alembic_version').fetchall()==[(PREV,)]
                assert 'edit_revision' not in [r[1] for r in c.execute('PRAGMA table_info(decisions)')]
                c.execute('PRAGMA foreign_keys=ON')
                a,b,couple,case=[uuid.uuid4().hex for _ in range(4)]
                for uid,name in [(a,'synthetic A'),(b,'synthetic B')]:
                    c.execute('INSERT INTO users(user_id,user_name,role,is_couple_linked,long_distance) VALUES (?,?,?,?,?)',(uid,name,'user',1,0))
                c.execute('INSERT INTO couples(couple_id,partner_a_id,partner_b_id,status,version) VALUES (?,?,?,?,?)',(couple,a,b,'active',0))
                c.execute('INSERT INTO current_couple_memberships(user_id,couple_id,side,created_at) VALUES (?,?,?,?)',(a,couple,'A','2026-01-01 00:00:00'))
                c.execute('INSERT INTO current_couple_memberships(user_id,couple_id,side,created_at) VALUES (?,?,?,?)',(b,couple,'B','2026-01-01 00:00:00'))
                c.execute('INSERT INTO decisions(case_id,created_by,couple_id,title,outcome_submitted,status,outcome_revision) VALUES (?,?,?,?,?,?,?)',(case,a,couple,'synthetic B53',0,'created',1))
                c.commit()
                before=c.execute('SELECT * FROM decisions WHERE case_id=?',(case,)).fetchone()
            command.upgrade(config(),HEAD)
        else:
            command.upgrade(config(),HEAD)
        regular_path(db)
        with closing(sqlite3.connect(db)) as c:
            assert c.execute('SELECT version_num FROM alembic_version').fetchall()==[(HEAD,)]
            columns=[r for r in c.execute('PRAGMA table_info(decisions)') if r[1]=='edit_revision']
            assert len(columns)==1 and columns[0][2].upper()=='INTEGER' and columns[0][3]==1 and str(columns[0][4]).strip("'\"")== '1', 'edit_revision schema mismatch'
            assert not c.execute('PRAGMA foreign_key_check').fetchall(), 'foreign key violations'
            assert c.execute('PRAGMA integrity_check').fetchall()==[('ok',)], 'SQLite integrity failed'
            if staged:
                after=c.execute('SELECT * FROM decisions WHERE case_id=?',(case,)).fetchone()
                assert after==before+(1,), 'legacy decision changed or backfill incorrect'
        print('PASS_SYNTHETIC_MIGRATION='+name)
    finally:
        for key in keys: os.environ.pop(key,None)

scenario('migration-fresh',False)
scenario('migration-from-0009',True)
print('MIGRATION_SCENARIOS=2')
'@
    $migrationFile=Join-Path $RunDir 'migration-synthetic.py'
    [IO.File]::WriteAllText($migrationFile,$migrationCode,[Text.UTF8Encoding]::new($false))
    $Checks.migration_helper_sha256=(Get-FileHash -LiteralPath $migrationFile -Algorithm SHA256).Hash
    if ((Invoke-IsolatedPython 'migration-synthetic' $backendPath @($migrationFile,$backendPath,$RunDir) $temp) -ne 0) {throw 'SYNTHETIC_MIGRATION_FAILED'}
    if ('MIGRATION_SCENARIOS=2' -notin (Get-Content -LiteralPath (Join-Path $RunDir 'migration-synthetic.stdout'))) {throw 'MIGRATION_EVIDENCE_MISSING'}
    $MigrationScope='PASS_SCOPED_FRESH_AND_0009_TO_0010'
    $Stage='FINAL_INTEGRITY'
    Assert-CandidateUnchanged
    if ((Invoke-CheckedGit @('rev-parse','HEAD')).Trim() -ne $localMain -or -not [string]::IsNullOrWhiteSpace((Invoke-CheckedGit @('status','--porcelain=v1','--untracked-files=no')))) {throw 'MAIN_TRACKED_STATE_CHANGED'}
    if ((Invoke-CheckedGit @('worktree','list','--porcelain')).Trim() -ne $worktrees) {throw 'WORKTREE_STATE_CHANGED'}
    $Checks.runtime_final=Assert-VenvRuntimeIdentity
    $Checks.final_integrity='MATCH';$Stage='COMPLETE_SCOPED_R3';$Status='PASS_SCOPED_R3_NEGATIVE_HTTP_AND_SQLITE_MIGRATION';$ExitCode=0
} catch { $Failure=$_.Exception.Message }
finally {
    if ($null -ne $RunDir) {
        try {
            $ReportPath=Join-Path $RunDir 'FINAL_REPORT.json'
            $report=[ordered]@{status=$Status;stage=$Stage;failure=$Failure;intended_exit=$ExitCode;source_sha256=$SourceHash;scope='R3_REUSE_15_DIRECT_SQLITE_AND_TEST_HTTP_NEGATIVE_AND_SYNTHETIC_MIGRATION';technical_base=$TechnicalBase;governance_main=$GovernanceMain;ll_version='3.86';registry_version='1.92';registry_count=697;registry_blob=$RegistryBlob;prior_runtime_review=6205397326;prior_independent_review=6205310460;r3_review_reference_owner_supplied=$ReviewReference;r3_review_reference_verified_by_script=$false;owner_adoption='PR66_PR67_MERGE_SCOPED_VENV_AND_BASE';prior_report_sha256=$PriorReportHash;blocked_resume_report_sha256=$BlockedResumeReportHash;blocked_resume_source_sha256=$BlockedResumeSourceHash;candidate=$Candidate;checks=$Checks;git_calls=$GitCalls.ToArray();python_calls=$PythonCalls.ToArray();dependency=$Dependency;backend_reviewed=$Backend;backend_process_exit=$TestExit;r2_report_sha256=$R2ReportHash;http_negative=$HttpScope;sqlite_migration=$MigrationScope;supervised_http='NOT_EXECUTED';LL_RETEST='PRIOR_R2_EVIDENCE_NOT_RERUN';full_backend='NOT_EXECUTED';taro_build='NOT_EXECUTED';full_integration='BLOCKED';r1_2='PAUSED';release_gate='V1_NO_GO';limitations=@('Only scoped R3 tests; supervised positive HTTP, other historical regressions, production-engine migration, Taro and full acceptance remain pending; no independent review is inferred from supplied reference','Base EXE, both DLLs and cfg compared with PR67 owner-adopted identities; launcher compared with PR66; installed dependency provenance not certified by file hashes or pip check','No local main sync or product modification; no install, real DB, Docker, F drive, product push or release')}
            $bytes=[Text.UTF8Encoding]::new($false).GetBytes(($report | ConvertTo-Json -Depth 15)+"`n")
            $fs=[IO.File]::Open($ReportPath,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read)
            try {$fs.Write($bytes,0,$bytes.Length)} finally {$fs.Dispose()}
            $ReportHash=(Get-FileHash -LiteralPath $ReportPath -Algorithm SHA256).Hash
        } catch {$ReportFailure=$_.Exception.Message;$Status='BLOCKED_REPORT_FAILURE';$ExitCode=1}
    }
    Write-Host '===== FINAL RESULT =====' -ForegroundColor Cyan
    Write-Host "STATUS=$Status";Write-Host "STAGE=$Stage";Write-Host "FAILURE=$Failure";Write-Host "CANDIDATE=$Candidate"
    Write-Host "DEPENDENCY=$Dependency";Write-Host "BACKEND_REVIEWED=$Backend";Write-Host "HTTP_NEGATIVE=$HttpScope";Write-Host "SQLITE_MIGRATION=$MigrationScope";Write-Host 'SUPERVISED_HTTP=NOT_EXECUTED'
    Write-Host "REPORT_PATH=$ReportPath";Write-Host "REPORT_SHA256=$ReportHash";Write-Host "REPORT_FAILURE=$ReportFailure";Write-Host "EXIT_CODE=$ExitCode"
    Write-Host 'FULL_INTEGRATION=BLOCKED';Write-Host 'RELEASE_GATE=V1_NO_GO'
}
exit $ExitCode
