[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ExpectedScriptSHA256,
    [string]$PackagePath = (Join-Path $env:USERPROFILE 'Downloads\CJ45_Windows_Joint_Acceptance.zip')
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
Write-Host '===== CJ45 WINDOWS JOINT ACCEPTANCE =====' -ForegroundColor Cyan
$Root = 'E:\Code\Unity Hub\Code\CoupleJudge'
$Target = 'dcdf719e57776dea5eef3dd3abd8efaf358ea4b2'
$PackageSHA = '646318728ce686443363540cf1f8f133783314952e4fece8d89fd966dd545f74'
$PackageSize = 32942221
$Expected = @{
    'CJ_L3_P1AB_R3_WINDOWS.zip' = @{ Size = 77717; SHA = '2c275eb32b91e6cc86b9d9e825618cbc57541edb96b2c8244384a4b062f7b1d3' }
    'CJ_L3_P1C_R1_BUILD_FAILED_EVIDENCE.zip' = @{ Size = 94738; SHA = 'c6ed1c4e109f715e97794f59aad998ed387ad797eb7eb1df128bf1a6fed86bce' }
    'CJ_L3_P1C_R2_WINDOWS.zip' = @{ Size = 184108; SHA = 'dec27afd284d635b8668401afe1b68229ab0077c4d0807f0ae743fd50f1a4841' }
    'CJ_L3_P1D_R1_ISOLATED_EVIDENCE.zip' = @{ Size = 395954; SHA = 'c25295251e41dfebbf942d761dd098767cbbef509fc6890d77276f68064ff2e2' }
    'CJ_L3_P1D_R1_WINDOWS.zip' = @{ Size = 373868; SHA = 'c2c37b48c95cef8be3ae2ff87f399c40355606e8e5ce0d353c4a7d899b1e7f97' }
    'CJ_L3_P1E_R1_ISOLATED_EVIDENCE.zip' = @{ Size = 2348510; SHA = 'e147ae5df4fe0d793952ba4411dff716b236093479e798db3e6b5ba588b5c3b5' }
    'CJ_L3_P1E_R1_WINDOWS.zip' = @{ Size = 1163734; SHA = 'eaebc54c7f8b481815bff788460f268a744d2623692ac65a91cea91ebc7aab23' }
    'CJ_L3_P1E_R2_ISOLATED_EVIDENCE.zip' = @{ Size = 9403768; SHA = '6335746cd87d543b95cd5027431ff52ab28adfc3125c06efa3fa8fd2674de49e' }
    'CJ_L3_P1E_R2_WINDOWS.zip' = @{ Size = 4690231; SHA = '3fba34a86e0ec7e1d429e3d87ce60b0df7223eb2f56f2a34f829d441f0eb3ade' }
    'CJ_L3_P1F_R1_BUILD_FAILED_EVIDENCE.zip' = @{ Size = 14103643; SHA = '8c1484212596b070ea9f08bb6fcc228634ac296bb6d6aa8482f477dc7d248ef8' }
    'P1E_R2_README.md' = @{ Size = 630; SHA = '4f8506fbe30d037ef99307180061a3544bf367c370d13077897f5d6f55ced24e' }
    'P1E_R2_SOURCE_SHA256.txt' = @{ Size = 2324; SHA = '35bc33dd624a15691cc5a68c7054e3deb01224b9dac6e3fc2a570f3856790b2a' }
    'P1E_README.md' = @{ Size = 1994; SHA = '4c17f25436da32c5f521feca045c2f7d272a1e9654ad38d2fb234872b25c5895' }
    'P1E_SOURCE_SHA256.txt' = @{ Size = 1710; SHA = '077e653d8b9a67fc3bab2d3c1db13a282f9f87d3224f2dd1fdcb25e7379a03b4' }
    'P1F_R2_README.md' = @{ Size = 563; SHA = '18dd9e2099ad7712ad0b947fbd15c92623e6f7fd1a655b48920e30b0bd0fd1ff' }
    'P1F_R2_SOURCE_SHA256.txt' = @{ Size = 3229; SHA = '89b8a8e4f4a54c5f989c014a1633e92842d1ee6f2695b302eab2b66fb512087e' }
    'R45_SHA256.txt' = @{ Size = 3577; SHA = 'b9694fed1c8e0c778b0a4ad80c2f2e8a54871fc750d6cf7fa6a68c7af15f08f7' }
    'README.md' = @{ Size = 924; SHA = 'e4b07d0f6c3ce855ea0cd0f34596fa9d017bef87e8c5ceb29bd2a3c9724d40d4' }
    'REGISTRY_CONTRACT_41.json' = @{ Size = 9856; SHA = '705c32ea7cabbe4be8a77a994837fcea2f0525a7213797ac1852bade3d518584' }
    'REGISTRY_CONTRACT_51.json' = @{ Size = 12394; SHA = '9a9752c808dbf6d9acce54ede539e1ae820d929c313f5e0dff70bbd0c282dbbe' }
    'SOURCE_SHA256.txt' = @{ Size = 1025; SHA = 'ad0c5477bd962e5912e10b6e339b8aa30212fcca892f5f1d20a9daf7954ce2fb' }
    'endpoint_compare.py' = @{ Size = 5506; SHA = '385e5cd053bb7d6a2977d8a5524261d40aec7db2829cdd31bf41d32816d20fad' }
    'fault_evidence.py' = @{ Size = 6944; SHA = 'd8084d1859aee153ad382a570e20786d5e03ec2a90564855fe3d016d99bbb16c' }
    'integrated_pipeline.py' = @{ Size = 6915; SHA = '2e1a55d84bf0e6f30b1b2710d2179ecec0408fc9d05e33455fcd1556a6aedfa7' }
    'projection.py' = @{ Size = 10971; SHA = '05736c39b3e86b3464ed21479eeca66362babd1b8cdecc14575ba783d2aaf2c9' }
    'revalidate_build_r45.py' = @{ Size = 15859; SHA = 'b351c2d0f672718f153d3830f167fa2939bdbe199334bd223d807980392e3590' }
    'run_joint_r45.py' = @{ Size = 16813; SHA = 'c5053bdfb44aa3e8f63cd290f0209c4daadd8520afc4839bea3985d7a6a848d6' }
    'run_p1d.py' = @{ Size = 14044; SHA = '385f2aba03dcafd7172f42fced17956017556b272be8d47846ee5d6823b88e7b' }
    'run_p1e.py' = @{ Size = 10996; SHA = '9dde9d6fc78997af91224ae0c0cc9e5ec40fb22aa8e57ea651ed0c71487413ad' }
    'run_p1e_r2.py' = @{ Size = 12030; SHA = 'bba93c4f559ada97246058cb53965db8bd243aad572fc48abee088f91f21ddea' }
    'run_p1f_r2.py' = @{ Size = 13966; SHA = '9529de63379e145f88670dca069198f08985b5ed191df2c6bf4b182a1a23dcac' }
    'sync_joint_r45.py' = @{ Size = 48154; SHA = 'afa39e388c0cb19572b4fb90a8254cef4e8a60d3fb7f021e16cff999c367e5af' }
    'sync_pr23.py' = @{ Size = 27975; SHA = '995477f62092ece98f6f4d5770b6a8674b461c7a045fc5ebd9bc27f078e8ad8c' }
    'sync_pr24.py' = @{ Size = 32525; SHA = 'fe3c24d29359cc151e5158056e235c4a5c40b67f4bbad00dc8a8133d086d357e' }
    'sync_pr25.py' = @{ Size = 38511; SHA = 'd4f24b977e9be34eee309fcba1e580591918a2b2c623f79056891ba7290739b7' }
    'sync_pr27.py' = @{ Size = 46320; SHA = '565def50a364f7982d76883aa08f7fcc30d18d7f46adc7f17862b35c371488fd' }
    'test_endpoint_compare.py' = @{ Size = 10094; SHA = 'd1f17ea07caee2d4f8966f6bff6a9c552e2f330dd08ec75d584fccc3a3dc36c6' }
    'test_fault_evidence.py' = @{ Size = 10579; SHA = '5c7fa162253ef507aa6a6c7f37836bd1953f0453e71a893f08eea9355b1a7f3e' }
    'test_integrated_pipeline.py' = @{ Size = 9373; SHA = '11206638051d862412030dc51ec919001c59af1483500ec74a8dcfdfc808de97' }
    'test_projection.py' = @{ Size = 11987; SHA = 'd9d279290c2f305879adee04033a62f394314f7778a3df86f2b7626c0c0ca3e2' }
    'test_transport.py' = @{ Size = 14365; SHA = 'c73edb1f4430ca78ff3408c2fbaee76f110dbc9eb2485ac5915053520d798a3e' }
    'transport.py' = @{ Size = 8986; SHA = '2fd780e5053dac70644f0f42ed85281f6a8c25ba46a4c5ff21077039032cac46' }
}
$Run = $null
$Report = [ordered]@{status='BLOCKED'; target=$Target; checks=@(); script_sha256=$null; package_sha256=$PackageSHA; candidate='CJ45'; python=$null; runner_exit=$null; runner_stderr_bytes=$null; joint_report_path=$null; joint_report_sha256=$null; local_sync='NOT_EXECUTED'; build_passed=0; joint_passed=0; release='V1_NO_GO'; error=$null}
function Require([bool]$Condition,[string]$Code) { if (-not $Condition) { throw $Code } }
function Hash([string]$Path) { return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
function Plain([string]$Path,[bool]$Directory) {
    Require ([IO.Path]::IsPathRooted($Path)) 'RELATIVE_PATH'
    $Item = Get-Item -LiteralPath $Path -Force -ErrorAction Stop
    Require (($Item -is [IO.DirectoryInfo]) -eq $Directory) 'WRONG_PATH_TYPE'
    if (-not $Directory) { Require ($Item -is [IO.FileInfo]) 'NONREGULAR_FILE' }
    while ($null -ne $Item) {
        Require (($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0) 'REPARSE_PATH'
        if ($Item -is [IO.FileInfo]) { $Parent = $Item.Directory } else { $Parent = $Item.Parent }
        if ($null -eq $Parent) { break }
        $Item = Get-Item -LiteralPath $Parent.FullName -Force -ErrorAction Stop
    }
}
function Pass([string]$Name) { $Report.checks += $Name; Write-Host ('PASS: ' + $Name) }
function Budget([string]$Path) { Require ($Path.Length -le 240) 'PATH_BUDGET_EXCEEDED' }
function Write-New([string]$Path,[byte[]]$Bytes) {
    $File = [IO.File]::Open($Path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
    try { $File.Write($Bytes,0,$Bytes.Length); $File.Flush($true) } finally { $File.Dispose() }
}
function Check-Candidate([string]$Directory) {
    Plain $Directory $true
    $Entries = @(Get-ChildItem -LiteralPath $Directory -Force)
    Require ($Entries.Count -eq $Expected.Count) 'PACKAGE_EXACT_SET'
    foreach ($Item in $Entries) {
        Require ($Expected.ContainsKey($Item.Name)) 'UNEXPECTED_MEMBER'
        Plain $Item.FullName $false
        Budget $Item.FullName
        $Pin = $Expected[$Item.Name]
        Require ($Item.Length -eq $Pin.Size -and (Hash $Item.FullName) -eq $Pin.SHA) 'MEMBER_PIN_MISMATCH'
    }
}
function Run-Python([string]$Label,[string]$File,[string]$Extra) {
    $Out = Join-Path $Run ($Label + '.stdout')
    $Err = Join-Path $Run ($Label + '.stderr')
    Require (-not (Test-Path -LiteralPath $Out) -and -not (Test-Path -LiteralPath $Err)) 'STREAM_ALREADY_EXISTS'
    $Args = $Prefix + '-I -B "' + $File + '"' + $Extra
    Write-New (Join-Path $Run ($Label + '.argv.txt')) ([Text.Encoding]::UTF8.GetBytes($PythonExe + "`r`n" + $Args + "`r`n"))
    $Process = Start-Process -FilePath $PythonExe -ArgumentList $Args -WorkingDirectory $Root -RedirectStandardOutput $Out -RedirectStandardError $Err -NoNewWindow -Wait -PassThru
    Write-New (Join-Path $Run ($Label + '.exit')) ([Text.Encoding]::ASCII.GetBytes(([string]$Process.ExitCode) + "`r`n"))
    if ($Label -eq 'RUN') { $Report.runner_exit = $Process.ExitCode; $Report.runner_stderr_bytes = (Get-Item -LiteralPath $Err).Length }
    Require ($Process.ExitCode -eq 0) ($Label + '_EXIT_NONZERO')
    Require ((Get-Item -LiteralPath $Err).Length -eq 0) ($Label + '_STDERR_NONEMPTY')
    return $Out
}
try {
    Require ([Environment]::OSVersion.Platform -eq [PlatformID]::Win32NT) 'WINDOWS_REQUIRED'
    Require (-not [string]::IsNullOrWhiteSpace($PSCommandPath)) 'SAVED_FILE_INVOCATION_REQUIRED'
    Plain $PSCommandPath $false
    $Report.script_sha256 = Hash $PSCommandPath
    Require ($Report.script_sha256 -eq $ExpectedScriptSHA256.ToLowerInvariant()) 'SCRIPT_SHA256_MISMATCH'
    $Tokens = $null; $ParseErrors = $null
    $Ast = [System.Management.Automation.Language.Parser]::ParseFile($PSCommandPath,[ref]$Tokens,[ref]$ParseErrors)
    Require ($null -ne $Ast -and @($ParseErrors).Count -eq 0) 'NATIVE_PARSE_FAILED'
    Pass 'SOURCE_HASH_AND_NATIVE_PARSE'
    Plain $Root $true
    $Scripts = Join-Path $Root 'Testing\Scripts'; $Runs = Join-Path $Root 'Testing\Runs'
    Plain $Scripts $true; Plain $Runs $true
    Plain $PackagePath $false
    Require ((Get-Item -LiteralPath $PackagePath).Length -eq $PackageSize -and (Hash $PackagePath) -eq $PackageSHA) 'PACKAGE_IDENTITY_MISMATCH'
    Pass 'DOWNLOAD_PACKAGE_IDENTITY'
    $Candidate = Join-Path $Scripts 'CJ45'
    Require (-not (Test-Path -LiteralPath $Candidate)) 'CANDIDATE_ALREADY_EXISTS_NO_OVERWRITE'
    foreach ($Name in $Expected.Keys) { Budget (Join-Path $Candidate $Name) }
    $Proposed = Join-Path $Runs ('CJ45L_' + [Guid]::NewGuid().ToString('N').Substring(0,12))
    Require (-not (Test-Path -LiteralPath $Proposed)) 'RUN_ALREADY_EXISTS'
    Budget (Join-Path $Proposed 'PACKAGE.zip')
    New-Item -Path $Proposed -ItemType Directory -ErrorAction Stop | Out-Null
    $Run = $Proposed; Plain $Run $true
    [IO.File]::Copy($PSCommandPath,(Join-Path $Run 'SOURCE.ps1'),$false)
    [IO.File]::Copy($PackagePath,(Join-Path $Run 'PACKAGE.zip'),$false)
    Require ((Hash (Join-Path $Run 'SOURCE.ps1')) -eq $Report.script_sha256 -and (Hash (Join-Path $Run 'PACKAGE.zip')) -eq $PackageSHA) 'PRESERVED_BYTES_MISMATCH'
    Pass 'EXCLUSIVE_SOURCE_AND_ARCHIVE_PRESERVED'
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $Zip = [IO.Compression.ZipFile]::OpenRead((Join-Path $Run 'PACKAGE.zip'))
    try {
        Require ($Zip.Entries.Count -eq $Expected.Count) 'ZIP_EXACT_SET'
        $Seen = @{}
        foreach ($Entry in $Zip.Entries) {
            Require ($Entry.FullName -cmatch '^CJ45/[A-Za-z0-9_.-]+$') 'UNSAFE_ZIP_MEMBER'
            $Name = $Entry.Name
            Require ($Expected.ContainsKey($Name) -and -not $Seen.ContainsKey($Name)) 'UNEXPECTED_OR_DUPLICATE_MEMBER'
            $Seen[$Name] = $true
            Require ($Entry.Length -eq $Expected[$Name].Size) 'ZIP_MEMBER_SIZE'
            $Stream = $Entry.Open(); $Hasher = [Security.Cryptography.SHA256]::Create()
            try { $Digest = ([BitConverter]::ToString($Hasher.ComputeHash($Stream))).Replace('-','').ToLowerInvariant() } finally { $Hasher.Dispose(); $Stream.Dispose() }
            Require ($Digest -eq $Expected[$Name].SHA) 'ZIP_MEMBER_HASH'
        }
        Require ($Seen.Count -eq $Expected.Count) 'ZIP_MEMBER_SET'
        Pass 'ZIP_ALL_42_MEMBERS_VERIFIED'
        New-Item -Path $Candidate -ItemType Directory -ErrorAction Stop | Out-Null
        Plain $Candidate $true
        foreach ($Entry in $Zip.Entries) {
            $Dest = Join-Path $Candidate $Entry.Name; Budget $Dest
            $In = $Entry.Open()
            try {
                $File = [IO.File]::Open($Dest,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
                try { $In.CopyTo($File); $File.Flush($true) } finally { $File.Dispose() }
            } finally { $In.Dispose() }
        }
    } finally { $Zip.Dispose() }
    Check-Candidate $Candidate
    Pass 'CANDIDATE_EXACT_42_READBACK'
    $Python = @(Get-Command py.exe -CommandType Application -ErrorAction SilentlyContinue)
    $Prefix = '-3 '
    if ($Python.Count -eq 0) { $Python = @(Get-Command python.exe -CommandType Application -ErrorAction SilentlyContinue); $Prefix = '' }
    Require ($Python.Count -gt 0) 'PYTHON_NOT_FOUND'
    $PythonExe = $Python[0].Source; Plain $PythonExe $false
    $Diagnostic = Join-Path $Run 'DIAG.py'
    Write-New $Diagnostic ([Text.Encoding]::ASCII.GetBytes("import sys, json`nassert sys.flags.isolated == 1 and sys.dont_write_bytecode and 'artifact_tool' not in sys.modules`nprint(json.dumps({'python': sys.version.split()[0], 'isolated': sys.flags.isolated}))`n"))
    $DiagnosticOut = Run-Python 'DIAG' $Diagnostic ''
    $DiagnosticResult = Get-Content -LiteralPath $DiagnosticOut -Raw | ConvertFrom-Json
    Require ($DiagnosticResult.isolated -eq 1) 'PYTHON_ISOLATION_FAILED'
    $Report.python = $DiagnosticResult.python
    Pass 'PYTHON_ISOLATED_STARTUP'
    Check-Candidate $Candidate
    $Runner = Join-Path $Candidate 'run_joint_r45.py'
    $Output = Run-Python 'RUN' $Runner ' --owner-windows-joint'
    $Log = @(Get-Content -LiteralPath $Output)
    Require ($Log.Count -ge 3 -and $Log[0] -cmatch '^RESULTS_SHA256=[0-9a-f]{64}$' -and $Log[-1].StartsWith('RESULTS_PATH=')) 'RUN_REPORT_FORMAT'
    $ResultPath = $Log[-1].Substring(13)
    $ExpectedPathPattern = '^' + [regex]::Escape($Runs + '\') + 'CJ45_\d{8}_\d{6}_[0-9a-f]{12}\\RESULTS\.json$'
    Require ($ResultPath -cmatch $ExpectedPathPattern) 'RUN_REPORT_PATH'
    Plain $ResultPath $false
    Require ((Hash $ResultPath) -eq $Log[0].Substring(15)) 'RUN_REPORT_SHA256'
    $Joint = Get-Content -LiteralPath $ResultPath -Raw | ConvertFrom-Json
    Require ($Joint.reviewed_main -eq $Target -and $Joint.mode -eq 'WINDOWS_GIT_SYNC_THEN_SYNTHETIC' -and $Joint.status -eq 'PASS_SCOPED_SYNTHETIC_REVIEW_REQUIRED' -and $Joint.local_sync -eq 'PASS_SCOPED' -and $Joint.build_passed -eq 23 -and $Joint.total_passed -eq 360 -and $Joint.total_expected -eq 360 -and $Joint.release -eq 'V1_NO_GO' -and $Joint.owner_recovery.restored_verified -eq 32) 'JOINT_REPORT_GATE'
    $Report.joint_report_path = $ResultPath; $Report.joint_report_sha256 = Hash $ResultPath; $Report.local_sync = $Joint.local_sync; $Report.build_passed = $Joint.build_passed; $Report.joint_passed = $Joint.total_passed
    Pass 'JOINT_REPORT_23_PLUS_360_AND_SYNC'
    Check-Candidate $Candidate
    Require ((Hash $PSCommandPath) -eq $Report.script_sha256 -and (Hash (Join-Path $Run 'SOURCE.ps1')) -eq $Report.script_sha256 -and (Hash $PackagePath) -eq $PackageSHA -and (Hash (Join-Path $Run 'PACKAGE.zip')) -eq $PackageSHA) 'SOURCE_OR_ARCHIVE_CHANGED'
    Pass 'FINAL_SOURCE_AND_PACKAGE_READBACK'
    $Report.status = 'PASS_SCOPED_WINDOWS_JOINT_REVIEW_REQUIRED'
} catch {
    $Report.error = $_.Exception.Message
    Write-Host ('BLOCKED: ' + $Report.error) -ForegroundColor Red
} finally {
    if ($null -ne $Run) {
        $ReportPath = Join-Path $Run 'FINAL_REPORT.json'
        Write-New $ReportPath ([Text.Encoding]::UTF8.GetBytes(($Report | ConvertTo-Json -Depth 8) + "`r`n"))
        Write-Host ('REPORT_PATH: ' + $ReportPath)
        Write-Host ('REPORT_SHA256: ' + (Hash $ReportPath))
        if ($null -ne $Report.joint_report_path) { Write-Host ('JOINT_REPORT_PATH: ' + $Report.joint_report_path); Write-Host ('JOINT_REPORT_SHA256: ' + $Report.joint_report_sha256) }
        Write-Host ('EVIDENCE_RUN: ' + $Run)
    }
}
if ($Report.status -ne 'PASS_SCOPED_WINDOWS_JOINT_REVIEW_REQUIRED') { exit 1 }
Write-Host '===== PASS_SCOPED_WINDOWS_JOINT_REVIEW_REQUIRED =====' -ForegroundColor Green
exit 0
