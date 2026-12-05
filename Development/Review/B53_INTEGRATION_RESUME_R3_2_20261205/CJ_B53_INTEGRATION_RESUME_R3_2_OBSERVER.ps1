#Requires -Version 7.6.10
# R3.2 external observer: REVIEW ONLY, no permission to execute.
# Native Job Object lifetime and actual controller exit; no public worker mode.
[CmdletBinding(PositionalBinding=$false)]
param(
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ExpectedObserverSha256,
    [Parameter(Mandatory)][ValidateNotNullOrEmpty()][string]$ReviewReference,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-f]{40}$')][string]$ApprovedGovernanceMain,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-f]{40}$')][string]$ApprovedRegistryBlob,
    [switch]$AuthorizeSyntheticMigration,
    [switch]$ExclusiveTrustedSession
)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$ObserverSourceSha256=$ExpectedObserverSha256.ToLowerInvariant()
$SourceHash='2a7616682a0ec1bd22e1e8588b2cbb7ab17e44c83c17a4f9a04b040998bdcd9f'
$NativeHashExpected='c56cd8d9a54c05dad7f0b33e6082585658db57b476fdcae196ae312f74eeeec1'
$ProjectRoot = 'E:\Code\Unity Hub\Code\CoupleJudge'
$GitExe = 'D:\Program Files\Git\cmd\git.exe'
$TechnicalBase = 'f6ff398ae7d953fe2917eb1057907285df4fb15a'
$PreviousMain = 'fa5334f3b8c70ded5f8afbbc963fde4638067831'
$PR66Main = 'a389bd9f8dda1c9eec2207bf9ad63ce4f574a652'
$R2GovernanceMain = 'a4bf3a4c2782653f5ce253fa439202e1369ab9e1'
$R2RegistryBlob = 'b40293353a72f75ea2c7a0b8a02847b91a51c291'
$PR68Main = '62fcaba2f10496a31e9fe9f76c276c8434030cd8'
$PreparationMain = '7d90f5ac682e73f10e89a32686199014c6ead4b4'
$PreparationRegistryBlob = 'b053f72de1559dd9e76077d0e09b55a36f18617b'
$GovernanceMain = $ApprovedGovernanceMain.ToLowerInvariant()
$RegistryBlob = $ApprovedRegistryBlob.ToLowerInvariant()
$CurrentRegistryVersion='NOT_VERIFIED';$CurrentRegistryCount=$null;$CurrentLLVersion='NOT_VERIFIED'
$RejectedR31SourceHash='d2fff4596e77e8328d1cf30cff5b88e8cc870bd6aae8994e70d19eb4fa3afb86'
$RejectedR31Checkpoint='9968460c597d1de3a088e7e79f4257beff251071'
$Recovered0010Checkpoint='b5fce0fda1781092158d3646d854348a51b87a6e'
$ExpectedProbeHash='9e5b2243edaf56e1cba48c34255cf45654665114bc4572d201aabdc2b7aa38e8'
$ExpectedHttpHash='cc365dc3ba19c695fb60c0ebdf7a1e4b5afba48a5b6cd672f0f57fbdffcb6982'
$ExpectedMigrationHash='dd09967070ab80e014ac78d61e71a175b243d545fd3b097c37e47e52f8d1133f'
$Expected0010Sha256='b787eb22804b64eacd6d47419ba3d46b44b36958d94360886ff888fb5d27fad1'
$OriginalR3Hash = '446e0246e81b35923a27a4d4fcd3a4830bd7875897648bf2bfd68f364838dea2'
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

$HeldDirs=[Collections.Generic.Dictionary[string,Microsoft.Win32.SafeHandles.SafeFileHandle]]::new([StringComparer]::OrdinalIgnoreCase)
$HeldFiles=[Collections.Generic.Dictionary[string,IO.FileStream]]::new([StringComparer]::OrdinalIgnoreCase)
$Utf8=[Text.UTF8Encoding]::new($false,$true)
function Get-BytesHash([byte[]]$Bytes) { return [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($Bytes)).ToLowerInvariant() }
function Initialize-Native {
    if (-not $IsWindows -or $PSVersionTable.PSVersion.ToString() -ne '7.6.10') {throw 'WINDOWS_POWERSHELL_VERSION_MISMATCH'}
    if ((Get-BytesHash $Utf8.GetBytes($NativeCode)) -ne $NativeHashExpected) {throw 'NATIVE_HELPER_HASH_MISMATCH'}
    if ('B53R31Native' -as [type]) {throw 'UNEXPECTED_PRELOADED_NATIVE_TYPE'}
    Add-Type -TypeDefinition $NativeCode -Language CSharp -ErrorAction Stop
}
function Lock-Directory([string]$Path) {
    $full=[IO.Path]::GetFullPath($Path)
    if ([IO.Path]::GetPathRoot($full) -notin @('C:\','D:\','E:\')) {throw 'PATH_OUTSIDE_APPROVED_DRIVES'}
    if ($HeldDirs.ContainsKey($full)) {return}
    $parent=[IO.Path]::GetDirectoryName($full)
    if ($parent) {Lock-Directory $parent}
    $HeldDirs.Add($full,[B53R31Native]::DirectoryLock($full))
}
function Lock-File([string]$Path) {
    $full=[IO.Path]::GetFullPath($Path)
    if (-not $HeldFiles.ContainsKey($full)) {
        Lock-Directory ([IO.Path]::GetDirectoryName($full))
        $HeldFiles.Add($full,[B53R31Native]::FileLock($full))
    }
    return ,$HeldFiles[$full]
}
function Get-LockedHash([string]$Path) {return [B53R31Native]::Sha256((Lock-File $Path))}
function Read-LockedText([string]$Path) {return [B53R31Native]::ReadText((Lock-File $Path))}
function Assert-ExactPath([string]$Path) {
    $full=[IO.Path]::GetFullPath($Path)
    if ($HeldDirs.ContainsKey($full) -or $HeldFiles.ContainsKey($full)) {return}
    Lock-Directory ([IO.Path]::GetDirectoryName($full))
    $item=Get-Item -LiteralPath $full -Force
    if ($item.PSIsContainer) {Lock-Directory $full} else {$null=Lock-File $full}
}
function Release-Locks {
    foreach($f in $HeldFiles.Values){$f.Dispose()};$HeldFiles.Clear()
    foreach($d in $HeldDirs.Values){$d.Dispose()};$HeldDirs.Clear()
}
function New-OwnedDirectory([string]$Path) {
    Lock-Directory ([IO.Path]::GetDirectoryName($Path))
    # Restrict new run directories to the current identity and SYSTEM. No product ACL edits.
    $sid=[Security.Principal.WindowsIdentity]::GetCurrent().User
    $acl=[Security.AccessControl.DirectorySecurity]::new()
    $acl.SetOwner($sid); $acl.SetAccessRuleProtection($true,$false)
    foreach($principal in @($sid,[Security.Principal.SecurityIdentifier]::new('S-1-5-18'))) {
        $acl.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new($principal,'FullControl','ContainerInherit,ObjectInherit','None','Allow'))
    }
    [B53R31Native]::NewDirectory($Path,$acl.GetSecurityDescriptorBinaryForm())
    Lock-Directory $Path
    $actual=Get-Acl -LiteralPath $Path
    if(-not $actual.AreAccessRulesProtected -or $actual.GetOwner([Security.Principal.SecurityIdentifier]).Value -ne $sid.Value){throw 'OWNED_DIRECTORY_ACL_MISMATCH'}
    foreach($rule in $actual.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])) {if($rule.IdentityReference.Value -notin @($sid.Value,'S-1-5-18')){throw 'UNEXPECTED_RUN_DIRECTORY_PRINCIPAL'}}
}
function Save-NewBytes([string]$Path,[byte[]]$Bytes) {
    Lock-Directory ([IO.Path]::GetDirectoryName($Path))
    $f=[IO.File]::Open($Path,[IO.FileMode]::CreateNew,[IO.FileAccess]::ReadWrite,[IO.FileShare]::Read)
    try{$f.Write($Bytes,0,$Bytes.Length);$f.Flush($true);if([B53R31Native]::Sha256($f) -ne (Get-BytesHash $Bytes)){throw 'WRITE_READBACK_MISMATCH'}}finally{$f.Dispose()}
    if((Get-LockedHash $Path) -ne (Get-BytesHash $Bytes)){throw 'PERSISTED_FILE_HASH_MISMATCH'}
}
function Save-NewText([string]$Path,[string]$Text){Save-NewBytes $Path ($Utf8.GetBytes($Text))}
function Publish-Report([string]$Path,[object]$Object) {
    # A temporary file is never interpreted as final evidence. Same-directory non-overwrite publish.
    $bytes=$Utf8.GetBytes(($Object|ConvertTo-Json -Depth 20)+"`n")
    $pending=$Path+'.pending'
    Lock-Directory ([IO.Path]::GetDirectoryName($Path))
    $f=[IO.File]::Open($pending,[IO.FileMode]::CreateNew,[IO.FileAccess]::ReadWrite,[IO.FileShare]::Read)
    try{$f.Write($bytes,0,$bytes.Length);$f.Flush($true);if([B53R31Native]::Sha256($f) -ne (Get-BytesHash $bytes)){throw 'REPORT_READBACK_MISMATCH'}}finally{$f.Dispose()}
    [IO.File]::Move($pending,$Path,$false)
    $actual=Get-LockedHash $Path
    if($actual -ne (Get-BytesHash $bytes)){throw 'REPORT_PUBLICATION_MISMATCH'}
    return $actual
}
function Invoke-Contained([string]$Exe,[string[]]$Arguments,[string]$WorkingDir,[System.Collections.Generic.IDictionary[string,string]]$Environment,[string]$Stdout,[string]$Stderr,[uint32]$Timeout,[System.Collections.IDictionary]$Record){
    $null=Lock-File $Exe; Lock-Directory $WorkingDir
    $envCopy=[Collections.Generic.Dictionary[string,string]]::new([StringComparer]::OrdinalIgnoreCase)
    foreach($key in $Environment.Keys){$envCopy.Add($key,$Environment[$key])}
    $r=[B53R31Native]::Run($Exe,$Arguments,$WorkingDir,$envCopy,$Stdout,$Stderr,$Timeout)
    $Record.started=$r.Started;$Record.exit_code=$r.ExitCode;$Record.timed_out=$r.TimedOut
    $Record.tree_empty=$r.TreeEmpty;$Record.primary_failure=$r.PrimaryFailure;$Record.cleanup_failure=$r.CleanupFailure
    foreach($stream in @('stdout','stderr')){
        $path=if($stream -eq 'stdout'){$Stdout}else{$Stderr}
        try{if(Test-Path -LiteralPath $path -PathType Leaf){$f=Lock-File $path;$Record[$stream]=@{file=[IO.Path]::GetFileName($path);bytes=$f.Length;sha256=[B53R31Native]::Sha256($f)}}}catch{$Record.evidence_failure=$_.Exception.Message}
    }
    if(-not $r.Started -or -not $r.TreeEmpty -or $r.TimedOut -or $r.PrimaryFailure -or $r.CleanupFailure -or $Record.evidence_failure -or $null -eq $Record.stdout -or $null -eq $Record.stderr){throw 'CONTAINED_PROCESS_OR_EVIDENCE_FAILED'}
    return $r.ExitCode
}


function Assert-RegisteredValues([object]$Registry) {
    if($Registry.records.Count -ne $Registry.scope.total_records -or $Registry.records.Count -lt 710){throw 'APPROVED_REGISTRY_COUNT_MISMATCH'}
    $expected=[ordered]@{
        CJ_B53_INTEGRATION_RESUME_R32_SOURCE=@('SCRIPT_SHA256',$SourceHash,'Testing/Scripts/CJ_B53_INTEGRATION_RESUME_R3_2.ps1')
        CJ_B53_INTEGRATION_RESUME_R32_OBSERVER=@('SCRIPT_SHA256',$ObserverSourceSha256,'Testing/Scripts/CJ_B53_INTEGRATION_RESUME_R3_2_OBSERVER.ps1')
        CJ_B53_MIGRATION_0010_APPROVED_SOURCE=@('FILE_SHA256',$Expected0010Sha256,'backend/migrations/versions/0010_b53_edit_revision.py')
        CJ_B53_WINDOWS_GIT_EXE=@('TOOL_SHA256',$GitHashExpected,$null)
        CJ_B53_WINDOWS_PWSH_EXE=@('TOOL_SHA256',$PwshHashExpected,$null)
        CJ_B53_PROJECT_VENV_PYTHON_CANDIDATE=@('TOOL_SHA256',$ExpectedPythonHash,$null)
        CJ_B53_PROJECT_VENV_CFG_CANDIDATE=@('FILE_SHA256',$ExpectedCfgHash,$null)
        CJ_B53_PROJECT_VENV_BASE_EXE_CANDIDATE=@('TOOL_SHA256',$ExpectedBaseHash,$null)
        CJ_B53_PROJECT_VENV_BASE_STABLE_DLL_CANDIDATE=@('TOOL_SHA256',$ExpectedStableDllHash,$null)
        CJ_B53_PROJECT_VENV_BASE_VERSION_DLL_CANDIDATE=@('TOOL_SHA256',$ExpectedVersionDllHash,$null)
    }
    foreach($key in $expected.Keys){
        if(-not $Registry.records.ContainsKey($key)){throw ('APPROVED_REGISTRY_KEY_MISSING: '+$key)}
        $r=$Registry.records[$key];$want=$expected[$key]
        if($r.status -cne 'REFERENCE_CURRENT_RECHECK_REQUIRED' -or $r.type -cne $want[0] -or $r.value -cne $want[1] -or ($null -ne $want[2] -and $r.object -cne $want[2])){throw ('APPROVED_REGISTRY_PIN_MISMATCH: '+$key)}
    }
}

function Assert-ExactArgv([string[]]$Actual,[string[]]$Expected) {
    if($Actual.Count -ne $Expected.Count){throw 'ARGUMENT_COUNT_MISMATCH'}
    for($i=0;$i -lt $Expected.Count;$i++){if($Actual[$i] -cne $Expected[$i]){throw 'ARGUMENT_VALUE_MISMATCH'}}
}
function Assert-CallEvidence([object]$Call,[string]$Root,[string]$Stem) {
    if($Call.started -ne $true -or $Call.tree_empty -ne $true -or $null -eq $Call.exit_code -or $Call.exit_code -ne 0 -or $Call.timed_out -or $Call.primary_failure -or $Call.cleanup_failure -or $Call.evidence_failure){throw ('CHILD_RESULT_NOT_ACCEPTABLE: '+$Stem)}
    foreach($stream in @('stdout','stderr')){
        $entry=$Call.$stream;$name=$Stem+'.'+$stream
        if($null -eq $entry -or $entry.file -cne $name -or $entry.sha256 -notmatch '^[0-9a-f]{64}$' -or $null -eq $entry.bytes){throw 'STREAM_IDENTITY_REJECTED'}
        $f=Lock-File (Join-Path $Root $name)
        if($f.Length -ne $entry.bytes -or [B53R31Native]::Sha256($f) -cne $entry.sha256){throw 'STREAM_EVIDENCE_MISMATCH'}
    }
}
function Assert-RunEvidence([string]$Root,[object[]]$GitRecords,[object[]]$PythonRecords) {
    # Expected success-path command vectors are independent of the submitted report.
    $g=@('-C',$Candidate,'-c','core.autocrlf=false','-c','core.eol=lf')
    $expected=[Collections.Generic.List[object]]::new()
    $expected.Add([string[]]@('rev-parse','--show-toplevel'))
    $expected.Add([string[]]@('config','--get','remote.origin.url'))
    $expected.Add([string[]]@('ls-remote','--exit-code','origin','refs/heads/main'))
    $expected.Add([string[]]@('merge-base','--is-ancestor',$PreparationMain,$GovernanceMain))
    $expected.Add([string[]]@('diff','--no-ext-diff','--no-textconv','--name-only','--no-renames',$PreparationMain,$GovernanceMain,'--'))
    $expected.Add([string[]]@('rev-parse',($PreparationMain+':docs/BASELINE_REGISTRY.json')))
    $expected.Add([string[]]@('rev-parse',($GovernanceMain+':docs/BASELINE_REGISTRY.json')))
    $expected.Add([string[]]@('cat-file','blob',$RegistryBlob))
    $expected.Add([string[]]@('cat-file','blob',($GovernanceMain+':docs/LESSONS_LEARNED.md')))
    $expected.Add([string[]]@('rev-parse','HEAD'))
    $expected.Add([string[]]@('branch','--show-current'))
    $expected.Add([string[]]@('status','--porcelain=v1','--untracked-files=no'))
    $expected.Add([string[]]@('worktree','list','--porcelain'))
    for($round=0;$round -lt 2;$round++){
        $expected.Add([string[]]($g+@('rev-parse','HEAD')))
        $expected.Add([string[]]($g+@('rev-parse','--show-toplevel')))
        $expected.Add([string[]]($g+@('diff','--cached','--raw','--abbrev=40','--no-renames','--')))
        $expected.Add([string[]]($g+@('diff','--no-ext-diff','--no-textconv','--name-only','--')))
        $expected.Add([string[]]($g+@('ls-files','-v','--','backend','frontend')))
        $expected.Add([string[]]($g+@('ls-files','--others','--exclude-standard','--','backend')))
        $expected.Add([string[]]($g+@('ls-files','--others','--ignored','--exclude-standard','--','backend')))
        $expected.Add([string[]]($g+@('ls-tree','-r','--full-tree',$TechnicalBase,'--','backend')))
        if($round -eq 0){
            $expected.Add([string[]]($g+@('hash-object','--no-filters','--',(Join-Path $Candidate 'backend\requirements.txt'))))
            foreach($rel in @('backend/app/main.py','backend/app/database.py','backend/app/services/g01_send_supervisor_candidate.py','backend/migrations/env.py','backend/migrations/g01_sqlite_implementation.py','backend/migrations/versions/0010_b53_edit_revision.py')){
                $expected.Add([string[]]($g+@('hash-object','--no-filters','--',(Join-Path $Candidate $rel))))
            }
        }
    }
    $expected.Add([string[]]@('rev-parse','HEAD'))
    $expected.Add([string[]]@('status','--porcelain=v1','--untracked-files=no'))
    $expected.Add([string[]]@('worktree','list','--porcelain'))
    $expected.Add([string[]]@('ls-remote','--exit-code','origin','refs/heads/main'))
    if($expected.Count -ne 40 -or $GitRecords.Count -ne $expected.Count){throw 'GIT_CALL_SET_MISMATCH'}
    for($i=0;$i -lt $expected.Count;$i++){
        $c=$GitRecords[$i];$n=$i+1
        if($c.number -ne $n){throw 'GIT_CALL_SEQUENCE_MISMATCH'}
        Assert-ExactArgv $c.argv $expected[$i]
        Assert-ExactArgv $c.full_argv (@('-C',$ProjectRoot)+$expected[$i])
        Assert-CallEvidence $c $Root ('git-{0:D3}' -f $n)
    }
    $backend=Join-Path $Root 'backend-projection\backend'
    $pExpected=@(
        @{name='venv-probe';argv=@((Join-Path $Root 'venv-probe.py'),$Venv,$ExpectedBaseExe,$Candidate)},
        @{name='pip-check';argv=@('-m','pip','check')},
        @{name='http-fail-closed';argv=@((Join-Path $Root 'http-fail-closed.py'),$backend)},
        @{name='migration-synthetic';argv=@((Join-Path $Root 'migration-synthetic.py'),$backend,$Root)}
    )
    if($PythonRecords.Count -ne 4){throw 'PYTHON_CALL_SET_MISMATCH'}
    for($i=0;$i -lt 4;$i++){
        $c=$PythonRecords[$i];$want=$pExpected[$i]
        if($c.name -cne $want.name){throw 'PYTHON_CALL_SEQUENCE_MISMATCH'}
        Assert-ExactArgv $c.argv $want.argv
        Assert-ExactArgv $c.full_argv (@('-I','-B','-X','utf8','-u')+$want.argv)
        Assert-CallEvidence $c $Root $want.name
    }
    foreach($pair in @(@('SOURCE.ps1',$SourceHash),@('native-helper.cs',$NativeHashExpected),@('venv-probe.py',$ExpectedProbeHash),@('http-fail-closed.py',$ExpectedHttpHash),@('migration-synthetic.py',$ExpectedMigrationHash))){
        if((Get-LockedHash (Join-Path $Root $pair[0])) -cne $pair[1]){throw 'INDEPENDENT_EXPECTED_HELPER_HASH_MISMATCH'}
    }
    $reg=Join-Path $Root 'git-008.stdout'
    if([B53R31Native]::GitBlob((Lock-File $reg)) -cne $RegistryBlob){throw 'REGISTRY_EVIDENCE_BLOB_MISMATCH'}
    Assert-RegisteredValues (Read-LockedText $reg|ConvertFrom-Json -AsHashtable)
    if('HTTP_NEGATIVE_CASES=3' -cnotin ((Read-LockedText (Join-Path $Root 'http-fail-closed.stdout')) -split '\r?\n')){throw 'HTTP_SUMMARY_MISMATCH'}
    foreach($line in @('PASS_SYNTHETIC_MIGRATION=migration-fresh','PASS_SYNTHETIC_MIGRATION=migration-from-0009','PASS_DEFAULT_NOTNULL_FK=migration-fresh','PASS_DEFAULT_NOTNULL_FK=migration-from-0009','MIGRATION_SCENARIOS=2','MIGRATION_SCHEMA_AND_CONSTRAINT_COVERAGE=2')){
        if($line -cnotin ((Read-LockedText (Join-Path $Root 'migration-synthetic.stdout')) -split '\r?\n')){throw 'MIGRATION_SUMMARY_MISMATCH'}
    }
}

$outerRun=$null;$outerOwned=$false;$outerRecord=$null;$outerFailure=$null;$reportHash=$null;$reportPath=$null;$exitCode=1;$preSource=$null;$preObserver=$null
try {
    if(-not $IsWindows -or $PSVersionTable.PSEdition -ne 'Core' -or $PSVersionTable.PSVersion.ToString() -ne '7.6.10'){throw 'WINDOWS_POWERSHELL_VERSION_MISMATCH'}
    if(-not $AuthorizeSyntheticMigration -or -not $ExclusiveTrustedSession -or [string]::IsNullOrWhiteSpace($ReviewReference)){throw 'EXTERNAL_REVIEW_AUTHORIZATION_AND_EXCLUSIVE_SESSION_REQUIRED'}
    $scripts=Join-Path $ProjectRoot 'Testing\Scripts'
    $controller=Join-Path $scripts 'CJ_B53_INTEGRATION_RESUME_R3_2.ps1'
    if([IO.Path]::GetFullPath($PSCommandPath) -ne (Join-Path $scripts 'CJ_B53_INTEGRATION_RESUME_R3_2_OBSERVER.ps1')){throw 'OBSERVER_LOCATION_MISMATCH'}
    # Before compiling the native helper, read only the two exact reviewed sources.
    # Hold streams, verify bytes, then validate actual paths/bytes with native locks.
    $preSource=[IO.File]::Open($controller,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
    $preObserver=[IO.File]::Open($PSCommandPath,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
    $mem=[IO.MemoryStream]::new()
    try{$preSource.CopyTo($mem);$controllerBytes=$mem.ToArray()}finally{$mem.Dispose();$preSource.Position=0}
    $mem=[IO.MemoryStream]::new()
    try{$preObserver.CopyTo($mem);$observerBytes=$mem.ToArray()}finally{$mem.Dispose();$preObserver.Position=0}
    if((Get-BytesHash $controllerBytes) -cne $SourceHash -or (Get-BytesHash $observerBytes) -cne $ObserverSourceSha256){throw 'EXACT_REVIEWED_SOURCE_HASH_MISMATCH'}
    $controllerText=$Utf8.GetString($controllerBytes)
    $nativeMatches=[regex]::Matches($controllerText,'(?ms)^\$NativeCode=@''\n(.*?)\n''@(?=\n)')
    if($nativeMatches.Count -ne 1){throw 'NATIVE_SOURCE_EXTRACTION_MISMATCH'}
    $NativeCode=$nativeMatches[0].Groups[1].Value
    Initialize-Native
    if((Get-LockedHash $controller) -cne $SourceHash -or (Get-LockedHash $PSCommandPath) -cne $ObserverSourceSha256){throw 'NATIVE_SOURCE_READBACK_MISMATCH'}
    $preSource.Dispose();$preSource=$null;$preObserver.Dispose();$preObserver=$null
    foreach($code in @($controllerText,$Utf8.GetString($observerBytes))){
        $tokens=$null;$errors=$null;$null=[Management.Automation.Language.Parser]::ParseInput($code,[ref]$tokens,[ref]$errors)
        if($errors.Count){throw 'REVIEWED_SOURCE_PARSER_FAILED'}
    }
    $pwsh=Join-Path $PSHOME 'pwsh.exe'
    if([Environment]::ProcessPath -ne $pwsh -or (Get-LockedHash $pwsh) -ne $PwshHashExpected){throw 'REGISTERED_PWSH_IDENTITY_CHANGED'}
    $runs=Join-Path $ProjectRoot 'Testing\Runs';Lock-Directory $runs
    $outerRun=Join-Path $runs ('CJ_B53_INTEGRATION_RESUME_R32_OBSERVER_'+[DateTime]::UtcNow.ToString('yyyyMMdd_HHmmss')+'_'+[Guid]::NewGuid().ToString('N'))
    New-OwnedDirectory $outerRun; $outerOwned=$true
    Save-NewBytes (Join-Path $outerRun 'CONTROLLER_SOURCE.ps1') $controllerBytes
    Save-NewBytes (Join-Path $outerRun 'OBSERVER_SOURCE.ps1') $observerBytes
    Save-NewText (Join-Path $outerRun 'native-helper.cs') $NativeCode
    $envCopy=[Collections.Generic.Dictionary[string,string]]::new([StringComparer]::OrdinalIgnoreCase)
    foreach($pair in [Environment]::GetEnvironmentVariables().GetEnumerator()){if(-not ([string]$pair.Key).StartsWith('=')){$envCopy.Add([string]$pair.Key,[string]$pair.Value)}}
    $argv=@('-NoProfile','-NonInteractive','-File',$controller,'-ExpectedSourceSha256',$SourceHash,'-ObserverSourceSha256',$ObserverSourceSha256,'-ReviewReference',$ReviewReference,'-ApprovedGovernanceMain',$GovernanceMain,'-ApprovedRegistryBlob',$RegistryBlob,'-AuthorizeSyntheticMigration','-ExclusiveTrustedSession')
    $outerRecord=[ordered]@{argv=$argv;started=$false;exit_code=$null;timed_out=$false;stdout=$null;stderr=$null;evidence_failure=$null;tree_empty=$false;primary_failure=$null;cleanup_failure=$null}
    $actual=Invoke-Contained $pwsh $argv $ProjectRoot $envCopy (Join-Path $outerRun 'controller.stdout') (Join-Path $outerRun 'controller.stderr') 1800000 $outerRecord
    if($actual -ne 0){throw 'CONTROLLER_ACTUAL_EXIT_NONZERO'}
    Assert-CallEvidence $outerRecord $outerRun 'controller'
    $lines=(Read-LockedText (Join-Path $outerRun 'controller.stdout')) -split '\r?\n'
    $runLines=@($lines|Where-Object{$_ -cmatch '^RUN_DIR='})
    $hashLines=@($lines|Where-Object{$_ -cmatch '^REPORT_SHA256='})
    $pathLines=@($lines|Where-Object{$_ -cmatch '^REPORT_PATH='})
    if($runLines.Count -ne 1 -or $hashLines.Count -ne 1 -or $pathLines.Count -ne 1){throw 'CONTROLLER_EVIDENCE_MARKERS_MISMATCH'}
    $controllerRun=$runLines[0].Substring(8)
    if([IO.Path]::GetFullPath($controllerRun) -cne $controllerRun -or [IO.Path]::GetDirectoryName($controllerRun) -ne $runs -or [IO.Path]::GetFileName($controllerRun) -notmatch '^CJ_B53_INTEGRATION_RESUME_R32_[0-9]{8}_[0-9]{6}_[a-f0-9]{32}$'){throw 'CONTROLLER_RUN_IDENTITY_MISMATCH'}
    Lock-Directory $controllerRun
    $controllerReport=Join-Path $controllerRun 'CONTROLLER_REPORT.json'
    if($pathLines[0].Substring(12) -cne $controllerReport){throw 'CONTROLLER_REPORT_PATH_MISMATCH'}
    $controllerReportHash=Get-LockedHash $controllerReport
    if($hashLines[0].Substring(14) -cne $controllerReportHash){throw 'CONTROLLER_REPORT_HASH_MISMATCH'}
    $wr=Read-LockedText $controllerReport|ConvertFrom-Json
    if($wr.status -cne 'SCOPED_CHILDREN_VERIFIED_PENDING_EXTERNAL_OBSERVER' -or $wr.stage -cne 'COMPLETE_SCOPED_R32_CONTROLLER' -or $wr.intended_exit -ne $actual -or $wr.actual_controller_exit -cne 'EXTERNAL_OBSERVATION_REQUIRED' -or $wr.source_sha256 -cne $SourceHash -or $wr.observer_source_sha256 -cne $ObserverSourceSha256 -or $wr.preparation_main -cne $PreparationMain -or $wr.governance_main -cne $GovernanceMain -or $wr.registry_blob -cne $RegistryBlob -or $wr.checks.controller_job -cne 'KILL_ON_CLOSE_NO_BREAKAWAY_CHECKED' -or $wr.checks.final_integrity -cne 'MATCH' -or $wr.checks.projection_integrity -cne 'EXACT_MATCH' -or $wr.checks.complete_call_and_fixed_helper_evidence -cne 'MATCH_40_GIT_4_PYTHON' -or $wr.checks.approved_registry -cne 'EXACT_CANONICAL_ADOPTION_PINS_MATCH' -or $wr.backend_reviewed -cne 'REUSED_PASS_SCOPED_15_DIRECT_SQLITE' -or $wr.dependency -cne 'PASS_SCOPED_IMPORTS_AND_PIP_CHECK' -or $wr.http_negative -cne 'PASS_SCOPED_3_SUPERVISOR_ABSENT_REJECTIONS' -or $wr.sqlite_migration -cne 'PASS_SCOPED_FRESH_AND_0009_TO_0010_SCHEMA_FK_DEFAULTS' -or $wr.mysql_migration -cne 'NOT_EXECUTED' -or $wr.supervised_http -cne 'NOT_EXECUTED' -or $wr.full_backend -cne 'NOT_EXECUTED' -or $wr.taro_build -cne 'NOT_EXECUTED' -or $wr.full_integration -cne 'BLOCKED' -or $wr.r1_2 -cne 'PAUSED' -or $wr.release_gate -cne 'V1_NO_GO'){throw 'CONTROLLER_RESULT_NOT_ACCEPTABLE'}
    Assert-RunEvidence $controllerRun @($wr.git_calls) @($wr.python_calls)
    $reg=Read-LockedText (Join-Path $controllerRun 'git-008.stdout')|ConvertFrom-Json -AsHashtable
    $ll=Read-LockedText (Join-Path $controllerRun 'git-009.stdout')
    if($ll -notmatch '(?m)^\*\*Version:\*\* ([0-9]+\.[0-9]+)\s*$'){throw 'LL_EVIDENCE_MISMATCH'}
    if($wr.ll_version -cne $Matches[1] -or $wr.registry_version -cne $reg.version -or $wr.registry_count -ne $reg.records.Count){throw 'REPORTED_GOVERNANCE_VERSION_MISMATCH'}
    foreach($pair in @(@($controller,$SourceHash),@($PSCommandPath,$ObserverSourceSha256),@((Join-Path $outerRun 'CONTROLLER_SOURCE.ps1'),$SourceHash),@((Join-Path $outerRun 'OBSERVER_SOURCE.ps1'),$ObserverSourceSha256),@((Join-Path $outerRun 'native-helper.cs'),$NativeHashExpected))){
        if((Get-LockedHash $pair[0]) -cne $pair[1]){throw 'OBSERVER_EXECUTABLE_EVIDENCE_MISMATCH'}
    }
    $reportPath=Join-Path $outerRun 'FINAL_REPORT.json'
    $report=[ordered]@{status='SCOPED_CONTROLLER_AND_CHILD_VERIFIED_PENDING_OBSERVER_EXIT';scope='R32_NEGATIVE_HTTP_SYNTHETIC_SQLITE_ONLY';controller_source_sha256=$SourceHash;observer_source_sha256=$ObserverSourceSha256;native_helper_sha256=$NativeHashExpected;probe_sha256=$ExpectedProbeHash;http_helper_sha256=$ExpectedHttpHash;migration_helper_sha256=$ExpectedMigrationHash;migration_0010_sha256=$Expected0010Sha256;preparation_main=$PreparationMain;governance_main=$GovernanceMain;registry_blob=$RegistryBlob;ll_version=$wr.ll_version;registry_version=$wr.registry_version;registry_count=$wr.registry_count;review_reference_owner_supplied=$ReviewReference;controller_actual_exit=$actual;controller_report_sha256=$controllerReportHash;controller_run=$controllerRun;controller=$outerRecord;git_calls_verified=40;python_calls_verified=4;r2='REUSED_PASS_SCOPED_15_DIRECT_SQLITE';http_negative=$wr.http_negative;sqlite_migration=$wr.sqlite_migration;mysql_migration='NOT_EXECUTED';supervised_http='NOT_EXECUTED';full_backend='NOT_EXECUTED';taro_build='NOT_EXECUTED';intended_observer_exit=0;actual_observer_exit='EXTERNAL_OBSERVATION_REQUIRED';full_integration='BLOCKED';r1_2='PAUSED';release_gate='V1_NO_GO';limitations=@('Actual controller exit measured by outer Job Object observer; actual observer OS exit must be externally captured','No independent review inferred from supplied reference; canonical operational pins and separate owner authorization required','Controller current-job check is not exact parent authentication; no malicious same-identity/admin isolation claim; trusted exclusive session and native fixtures mandatory','Only scoped SQLite migration and negative HTTP; no MySQL, positive HTTP, full integration, Taro or release')}
    $reportHash=Publish-Report $reportPath $report
    $exitCode=0
}catch{
    $outerFailure=$_.Exception.Message
    if($outerOwned){try{$null=Publish-Report (Join-Path $outerRun 'OBSERVER_FAILURE.json') ([ordered]@{status='BLOCKED';failure=$outerFailure;controller=$outerRecord;intended_observer_exit=1;full_integration='BLOCKED';release_gate='V1_NO_GO'})}catch{[Console]::Error.WriteLine('OBSERVER_FAILURE_EVIDENCE: '+$_.Exception.Message)}}
}finally{
    if($null -ne $preSource){$preSource.Dispose()};if($null -ne $preObserver){$preObserver.Dispose()}
    try{Release-Locks}catch{$exitCode=1;[Console]::Error.WriteLine('OBSERVER_LOCK_RELEASE_FAILED: '+$_.Exception.Message)}
}
Write-Host "OBSERVER_RUN_DIR=$outerRun";Write-Host "REPORT_PATH=$reportPath";Write-Host "REPORT_SHA256=$reportHash";Write-Host "FAILURE=$outerFailure";Write-Host "INTENDED_OBSERVER_EXIT=$exitCode";Write-Host 'ACTUAL_OBSERVER_EXIT=EXTERNAL_OBSERVATION_REQUIRED';Write-Host 'FULL_INTEGRATION=BLOCKED';Write-Host 'RELEASE_GATE=V1_NO_GO'
exit $exitCode
