# CoupleJudge A.5 Batch02 B02.2-B02.7: bounded six-file diagnosis.
# New evidence only. No history execution, no ZIP, no search, no Git writes.
# Never accept historical semantics or resolve CJ-LL-049 from this run.
[CmdletBinding()]
param()
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$Root='E:\Code\Unity Hub\Code\CoupleJudge'
$Main='5908c4b518caff90e8d814ce03a380d79a45f67b'
$Technical='1d3dbb63d88f4ce8c2c559178567f785d558199c'
$Git='D:\Program Files\Git\cmd\git.exe'
$GitSha='c470d205517c7a53ceca321df16a6e4549fcd52b576ab4d09536d36f26fda5a9'
$PwshSha='e94166ed9f376559c1359bafb08bc49e463a494c330f67644ec1d9f1ffeb5ee5'
$RunId='CJ_A5_BATCH02_DIAG_'+(Get-Date -Format yyyyMMdd_HHmmss)+'_'+[guid]::NewGuid().ToString('N').Substring(0,12)
$Pins = [ordered]@{
    'AGENTS.md' = 'f416254d4d8add025fd9965a28a6bc423b480381'
    'TODOLIST.md' = '66dc1c8607027ec5964ab7dc3277eaa59e1d1c7b'
    'docs/LESSONS_LEARNED.md' = '79f19f4d9c047ade06eab624265fabfb10e49fb6'
    'docs/BASELINE_REGISTRY.json' = '7ffed106305a012d6a84a9cc41e51f2da01ba06b'
    'docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md' = 'ebbeaccf263826656178f5c85b8854c5325d5138'
    'docs/standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md' = '41b7377a435d3cbf95fc3c3251b7a5955c3e7e76'
    'docs/standards/WINDOWS_DOCKER_DAILY_OPERATING_PROCEDURE.md' = 'ed854d226d7c014ee4145483c6e9f5e32db4686f'
    'docs/BTWN_V1_0_Daily_Handover_2026-12-01_FINAL.md' = '6317e4c3723002a6fcf7e069c34fc250c37a9391'
    'docs/INDEX.md' = 'a30bf6e08cd66d5d6e925960e1bb27b5e0f2a98c'
    'docs/BTWN_Docker_Collector_V1_1_Layered_Baseline_Contract.md' = '1e84db578908f5cbaee0cb9179a7b22b01a27e55'
}

$Utf8=[Text.UTF8Encoding]::new($false,$true)
$Specs=@(
    [ordered]@{key='CJ_L3_P2_ABC_R1_REPORT';rel='Testing/Runs/P2ABC_R1/FINAL_REPORT.json';size=2288;sha='9241318f6e043fcaa5502fc21edca40cd77c63aa96e501cb0083a4197f24f031';type='REPORT_SHA256';format='JSON'},
    [ordered]@{key='CJ_L3_P2_ABC_R1_OUTER_DISCREPANCY';rel='Testing/Runs/P2ABC_R1/OUTER_EXECUTION_DISCREPANCY.txt';size=674;sha='f3395b5a47785fe767455ace5c065532ed8f11b440516e826875d3f9df177553';type='FILE_SHA256';format='OUTER_NOTE'},
    [ordered]@{key='CJ_L3_P2_ABC_R1_TEST_STDOUT';rel='Testing/Runs/P2ABC_R1/TEST.stdout';size=2609;sha='4169b16f5827486a4d7787d90cb6e7b2c135c37c65dcac1708def0442c7fdf06';type='FILE_SHA256';format='STDOUT'},
    [ordered]@{key='CJ_L3_P2_ABC_R1_TEST_STDERR';rel='Testing/Runs/P2ABC_R1/TEST.stderr';size=0;sha='e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855';type='FILE_SHA256';format='STDERR'},
    [ordered]@{key='CJ_L3_P2_ABC_R1_TEST_EXIT';rel='Testing/Runs/P2ABC_R1/TEST.exit';size=2;sha='9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa';type='FILE_SHA256';format='EXIT'},
    [ordered]@{key='CJ_L3_P2_ABC_R1_SOURCE_MANIFEST';rel='Testing/Scripts/P2ABC/SOURCE_SHA256.txt';size=238;sha='0968e51545bf81935e90c8af4293b374d398ba3b983fde80799790d01bf69fa8';type='MANIFEST_SHA256';format='MANIFEST'}
)
$Tests=[Collections.Generic.List[object]]::new()
$Paths=[Collections.Generic.List[object]]::new()
$Gov=[Collections.Generic.List[object]]::new()
$Calls=[Collections.Generic.List[object]]::new()
$Opened=[Collections.Generic.List[object]]::new()
$Diag=[Collections.Generic.List[object]]::new()
$Posts=[Collections.Generic.List[object]]::new()
$Result=[ordered]@{RUN_ID=$RunId;FINAL_GATE='BLOCKED';BATCH02_GATE='NOT_EXECUTED';GOVERNANCE_MAIN=$Main;ORIGINAL_TECHNICAL_BASELINE=$Technical;LL='3.71';REGISTRY='1.88/674';CJ_LL_049='OPEN_UNKNOWN';CJ_LL_056='RESOLVED_SCOPED_INHERITED';HISTORICAL_CHILD_TESTS='34/34_INHERITED';HISTORICAL_OUTER_STATUS='1_INHERITED';BATCH01_TESTS='77/77_INHERITED';BATCH01_NODES='335_INHERITED';R3='19/19_AND_54/54_NOT_RERUN';HISTORICAL_SEMANTICS='0/8';SIX_HISTORICAL_GATES='OPEN';OPERATIONAL_BASELINE_APPROVED='NO';P2_D_APPROVAL_READY='NO';RELEASE_GATE='V1_NO_GO';HISTORICAL_FILES_AUTHORIZED=6;HISTORICAL_FILES_BYTE_READ=0;HISTORICAL_FILES_PARSED=0;OTHER_HISTORICAL_READS=0;HISTORICAL_FILE_WRITES=0;HISTORICAL_SOURCE_EXECUTIONS=0;ZIP_READS=0;DOCKER_CALLS=0;DATABASE_CALLS=0;F_DRIVE_OPERATIONS=0;RECURSIVE_FILESYSTEM_SEARCH=0;GITHUB_WRITES=0;BUSINESS_SOURCE_MERGE='NO';LL_REGISTRY_WRITES=0;SOURCE_INTEGRITY='NOT_CHECKED';GOVERNANCE_BLOBS='NOT_CHECKED';POSTCHECKS='NOT_EXECUTED';OUTER_PROCESS_EXIT='NOT_MEASURED_BY_SCRIPT'}
$SourceHash=$null;$SourceCopy=$null;$InputPath=$null;$ScriptDir=$null;$RunDir=$null;$ReportDir=$null;$Stage='INITIAL';$ExitCode=1;$PrimaryFailure=$null;$Analysis=[ordered]@{child_exit='UNKNOWN';stderr='UNKNOWN';stdout_rows='UNKNOWN';outer_status='UNKNOWN';final_report_status='UNKNOWN';manifest_entries='UNKNOWN';source_file_verification='NOT_AUTHORIZED';root_cause='UNKNOWN';historical_semantics_accepted=0;disposition='PENDING'}
function Need([bool]$Condition,[string]$Code) { if (-not $Condition) { throw $Code } }
function Sha([byte[]]$Bytes) { [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($Bytes)).ToLowerInvariant() }
function SafePath([string]$Path,[string]$AllowedRoot,[bool]$File) {
    Need ([IO.Path]::IsPathFullyQualified($Path) -and -not $Path.StartsWith('\\') -and $Path -notmatch '(^|[\\/])\.\.?([\\/]|$)') 'UNSAFE_PATH'
    $full=[IO.Path]::GetFullPath($Path); $base=[IO.Path]::GetFullPath($AllowedRoot).TrimEnd('\')
    Need ($full.Equals($base,[StringComparison]::OrdinalIgnoreCase) -or $full.StartsWith($base+'\',[StringComparison]::OrdinalIgnoreCase)) 'PATH_OUTSIDE_SCOPE'
    Need ($full.Substring(2) -notmatch ':' -and $full -notmatch '[\r\n]') 'UNSAFE_ADS_OR_CONTROL'
    $drive=[IO.Path]::GetPathRoot($full); Need ($drive -notmatch '^[Ff]:') 'F_DRIVE_FORBIDDEN'
    $cur=$drive
    $attr=[IO.File]::GetAttributes($cur); Need (($attr -band [IO.FileAttributes]::ReparsePoint) -eq 0) 'REPARSE_POINT'
    foreach($part in $full.Substring($drive.Length).Split('\',[StringSplitOptions]::RemoveEmptyEntries)) {
        $cur=[IO.Path]::Combine($cur,$part); $attr=[IO.File]::GetAttributes($cur)
        Need (($attr -band [IO.FileAttributes]::ReparsePoint) -eq 0) 'REPARSE_POINT'
    }
    if($File){Need ([IO.File]::Exists($full)) 'EXPECTED_FILE_MISSING'} else {Need ([IO.Directory]::Exists($full)) 'EXPECTED_DIRECTORY_MISSING'}
    return $full
}
function LocalPath([string]$Relative) {
    Need (-not [IO.Path]::IsPathRooted($Relative) -and $Relative -notmatch '(^|[\\/])\.\.?([\\/]|$)|:') 'INVALID_RELATIVE_PATH'
    return [IO.Path]::Combine($Root,$Relative.Replace('/','\'))
}
function NewDir([string]$Parent,[string]$Name) {
    $p=SafePath $Parent $Root $false; Need ($Name -match '^[A-Za-z0-9_-]+$') 'INVALID_NEW_DIRECTORY_NAME'
    $d=[IO.Path]::Combine($p,$Name); Need (-not [IO.Directory]::Exists($d) -and -not [IO.File]::Exists($d)) 'OUTPUT_ALREADY_EXISTS'
    [void][IO.Directory]::CreateDirectory($d); return (SafePath $d $Root $false)
}
function WriteNew([string]$Path,[byte[]]$Bytes) {
    [void](SafePath ([IO.Path]::GetDirectoryName($Path)) $Root $false)
    $s=[IO.File]::Open($Path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
    try {$s.Write($Bytes,0,$Bytes.Length);$s.Flush($true)} finally {$s.Dispose()}
    Need ((Sha ([IO.File]::ReadAllBytes((SafePath $Path $Root $true)))) -ceq (Sha $Bytes)) 'OUTPUT_READBACK_MISMATCH'
}
function WriteJson([string]$Path,$Data) { $s=ConvertTo-Json -InputObject $Data -Depth 50; WriteNew $Path ($Utf8.GetBytes($s+"`n")) }

function TestRecord([string]$Id,[string]$Purpose,$Expected,$Actual) {
    $ok=($Expected -ceq $Actual)
    $Tests.Add([ordered]@{id=$Id;purpose=$Purpose;expected=$Expected;actual=$Actual;passed=$ok})
    Need $ok ('TEST_FAILED_'+$Id)
}
function ErrorCode($ErrorRecord) {
    $m=$ErrorRecord.Exception.Message
    if($m -cmatch '^[A-Z][A-Z0-9_]{2,100}$'){return $m}
    if($ErrorRecord.Exception -is [IO.FileNotFoundException] -or $ErrorRecord.Exception -is [IO.DirectoryNotFoundException]){return 'EXACT_PATH_MISSING'}
    return 'REDACTED_EXCEPTION'
}
function ReadLocked([IO.FileStream]$Stream,[int]$Size) {
    Need ($Size -ge 0 -and $Size -le 2097152 -and $Stream.Length -eq $Size) 'SIZE_MISMATCH'
    $Stream.Position=0
    $bytes=[byte[]]::new($Size)
    if($Size -gt 0){$Stream.ReadExactly($bytes,0,$Size)}
    Need ($Stream.Length -eq $Size) 'SIZE_DRIFT'
    return ,$bytes
}
function Decode([byte[]]$Bytes) {
    $offset=0
    if($Bytes.Length -ge 3 -and $Bytes[0] -eq 239 -and $Bytes[1] -eq 187 -and $Bytes[2] -eq 191){$offset=3}
    try{$s=$Utf8.GetString($Bytes,$offset,$Bytes.Length-$offset)}catch{throw 'INVALID_UTF8'}
    Need (-not $s.StartsWith([string][char]0xFEFF,[StringComparison]::Ordinal)) 'REPEATED_BOM'
    Need ($s.IndexOf([char]0) -lt 0) 'NUL_IN_TEXT'
    return [ordered]@{text=$s;encoding=$(if($offset -eq 3){'UTF8_BOM'}else{'UTF8_NO_BOM'})}
}
function ParseExit([string]$Text) {
    if($Text -cmatch '\A(?:0|[1-9][0-9]{0,9})(?:\r\n|\n)?\z'){
        $n=0L;if([long]::TryParse($Text.TrimEnd("`r","`n"),[ref]$n) -and $n -le [int]::MaxValue){return [int]$n}
    }
    return 'UNKNOWN_FORMAT'
}
# Only known structural vocabulary may be exported as a key name. Unknown keys
# receive an ordinal placeholder; no original JSON string value is exported.
function KeyLabel([string]$Key) {
    if($Key.Length -le 80 -and $Key -cmatch '^[A-Za-z][A-Za-z0-9_]*$' -and $Key -notmatch 'secret|password|token|credential|verifier|authorization|cookie|private|email|connection'){
        if($Key -match '^(run_id|status|result|test|tests|test_id|name|id|phase|stage|gate|final_gate|failure|failures|error|errors|passed|failed|skipped|expected|actual|count|total|version|scope|mode|duration|elapsed|source|baseline|main|registry|ll|exit|exit_code|child_exit|outer_exit|outer_status|stdout|stderr|sha256|size|path|report|summary|checks|check|message|time|date|next_action|release_gate|implementation_authorized|next_stage_authorized|planned|executed|not_executed|success|complete|unknown|child_exit_code|outer_exit_code|test_exit|tests_passed|tests_failed|test_count|test_status|child_status|outer_status|test_results|test_name|source_sha256|source_hashes|test_summary|final_status|expected_exit|actual_exit)$'){return $Key}
    }
    return 'REDACTED_KEY'
}
function JsonShape([System.Text.Json.JsonElement]$E,[string]$Path,[string]$Label,[Collections.Generic.List[object]]$Rows,[int]$Depth){
    Need ($Depth -le 32 -and $Rows.Count -lt 2048) 'JSON_SHAPE_LIMIT'
    $kind=$E.ValueKind.ToString();$count=0;$value='REDACTED';$raw=$null
    if($kind -ceq 'Object'){$count=@($E.EnumerateObject()).Count}
    elseif($kind -ceq 'Array'){$count=$E.GetArrayLength()}
    elseif($kind -ceq 'Null'){$value='NULL'}
    elseif($kind -ceq 'String'){
        $s=$E.GetString();if($s.Length -eq 0){$value='EMPTY_STRING'}
        elseif($Label -match '^(status|result|gate|final_gate|release_gate|test_status|child_status|outer_status)$' -and $s -cmatch '^(PASS|PASS_SCOPED|OK|FAIL|FAILED|BLOCKED|PENDING|V1_NO_GO|NO_GO|UNKNOWN|NOT_EXECUTED)$'){$value=$s}
    }elseif($kind -cin @('True','False')){$value=$kind.ToUpperInvariant()}
    elseif($kind -ceq 'Number' -and $Label -match '^(exit|exit_code|child_exit|outer_exit|outer_status|test_exit|tests_passed|tests_failed|test_count|passed|failed|total|count)$'){
        $num=0L;if($E.TryGetInt64([ref]$num) -and $num -ge 0 -and $num -le 100000){$value=$num}
    }
    $Rows.Add([ordered]@{path=$Path;key_label=$Label;kind=$kind;children=$count;safe_value=$value;semantic='UNKNOWN_HISTORICAL'})
    if($kind -ceq 'Object'){
        $seen=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal);$i=0
        foreach($prop in $E.EnumerateObject()){
            Need ($seen.Add($prop.Name)) 'DUPLICATE_JSON_KEY'
            JsonShape $prop.Value ($Path+'/o'+$i) (KeyLabel $prop.Name) $Rows ($Depth+1);$i++
        }
    }elseif($kind -ceq 'Array'){
        $i=0;foreach($child in $E.EnumerateArray()){JsonShape $child ($Path+'/a'+$i) 'ARRAY_ITEM' $Rows ($Depth+1);$i++}
    }
}
function InspectJson([string]$Text){
    $options=[System.Text.Json.JsonDocumentOptions]::new();$options.MaxDepth=32;$options.AllowTrailingCommas=$false;$options.CommentHandling=[System.Text.Json.JsonCommentHandling]::Disallow
    try{$doc=[System.Text.Json.JsonDocument]::Parse($Text,$options)}catch{throw 'INVALID_JSON'}
    try{
        $rows=[Collections.Generic.List[object]]::new();JsonShape $doc.RootElement '$' 'ROOT' $rows 0
        return [ordered]@{root_kind=$doc.RootElement.ValueKind.ToString();node_count=$rows.Count;nodes=$rows.ToArray()}
    }finally{$doc.Dispose()}
}
# Deliberately conservative text diagnostics: line structure, no raw text or
# arbitrary filenames, test names, or source hashes emitted. These classifiers
# are not a claim that the actual historical format has already been seen.
function InspectLines([string]$Text,[string]$Format){
    $rows=[Collections.Generic.List[object]]::new();$i=0
    $lines=if($Text.Length -eq 0){@()}else{@($Text -split '\r\n|\n|\r')}
    foreach($line in $lines){
        $i++;Need ($i -le 4096 -and $line.Length -le 4096) 'TEXT_SHAPE_LIMIT'
        $kind='UNCLASSIFIED';$label='REDACTED';$safe='UNKNOWN'
        if($line.Length -eq 0){$kind='EMPTY'}
        elseif($line -cmatch '^\s*([A-Za-z][A-Za-z0-9_]{0,79})\s*[:=]\s*(.*?)\s*$'){
            $kind='KEY_VALUE';$label=KeyLabel $Matches[1];$v=$Matches[2]
            if($label -match '^(exit|exit_code|child_exit|child_exit_code|outer_exit|outer_exit_code|outer_status|test_exit|test_count|tests_passed|tests_failed|passed|failed|total|count)$' -and $v -cmatch '^(0|[1-9][0-9]{0,5})$'){$safe=[int]$v}
            elseif($label -match '^(status|result|gate|final_gate|release_gate|test_status|child_status|outer_status)$' -and $v -cmatch '^(PASS|PASS_SCOPED|OK|FAIL|FAILED|BLOCKED|UNKNOWN|NOT_EXECUTED|V1_NO_GO)$'){$safe=$v}
        }elseif($Format -ceq 'MANIFEST' -and $line -cmatch '^[0-9A-Fa-f]{64}[ \t]+\*?[^\r\n]+$'){$kind='HASH_PATH_SYNTAX'}
        elseif($Format -ceq 'MANIFEST' -and $line -cmatch '^[^\r\n]+[ \t]+[0-9A-Fa-f]{64}$'){$kind='PATH_HASH_SYNTAX'}
        elseif($Format -ceq 'STDOUT' -and $line -cmatch '^\s*(?:\[[0-9]+\]\s+)?[A-Za-z0-9_.-]+(?:\s+[A-Za-z0-9_.-]+)*\s+(?:OK|PASS)\s*$'){$kind='POSSIBLE_PASS_ROW'}
        elseif($line -cmatch '^\s*(?:=+|-+).*(?:=+|-+)\s*$'){$kind='HEADER_OR_SEPARATOR'}
        $rows.Add([ordered]@{line=$i;length=$line.Length;class=$kind;key_label=$label;safe_value=$safe;semantic='UNKNOWN_HISTORICAL'})
    }
    return [ordered]@{line_count=$rows.Count;lines=$rows.ToArray();crlf_count=([regex]::Matches($Text,'\r\n').Count);lf_only_count=([regex]::Matches($Text,'(?<!\r)\n').Count);cr_only_count=([regex]::Matches($Text,'\r(?!\n)').Count)}
}
function ReadOnlyGit([string]$Tag,[string[]]$Argv){
    # All invocations are fixed read-only commands. No arbitrary argv from inputs.
    $psi=[Diagnostics.ProcessStartInfo]::new();$psi.FileName=$Git;$psi.WorkingDirectory=$Root;$psi.UseShellExecute=$false;$psi.RedirectStandardOutput=$true;$psi.RedirectStandardError=$true;$psi.CreateNoWindow=$true
    $psi.Environment['GIT_TERMINAL_PROMPT']='0';$psi.Environment['GCM_INTERACTIVE']='Never';$psi.Environment['GIT_OPTIONAL_LOCKS']='0'
    foreach($arg in @('-c','gc.auto=0','-c','maintenance.auto=false','-c','core.fsmonitor=false','-c','core.untrackedCache=false','-c','submodule.recurse=false')+$Argv){$psi.ArgumentList.Add($arg)}
    $proc=[Diagnostics.Process]::new();$proc.StartInfo=$psi;$started=$false;$code=$null;$out='';$err='';$timedOut=$false
    try{
        $started=$proc.Start();Need $started 'GIT_START_FAILED';$o=$proc.StandardOutput.ReadToEndAsync();$e=$proc.StandardError.ReadToEndAsync()
        if(-not $proc.WaitForExit(60000)){$timedOut=$true;$proc.Kill($true);[void]$proc.WaitForExit(10000);throw 'GIT_TIMEOUT'}
        $code=$proc.ExitCode;$out=$o.GetAwaiter().GetResult();$err=$e.GetAwaiter().GetResult();Need ($code -eq 0 -and $err.Length -eq 0) ('GIT_CALL_FAILED_'+$Tag)
        return $out.TrimEnd("`r","`n")
    }finally{
        # Raw Git streams might contain credentials on failure; persist only redacted metadata.
        $Calls.Add([ordered]@{tag=$Tag;argv=$Argv;started=$started;exit=$code;timeout=$timedOut;stdout_chars=$out.Length;stderr_chars=$err.Length;stdout_text_sha256=(Sha ($Utf8.GetBytes($out)));stderr_text_sha256=(Sha ($Utf8.GetBytes($err)))})
        $proc.Dispose()
    }
}
function GitBlob([byte[]]$Bytes){$prefix=[Text.Encoding]::ASCII.GetBytes(('blob '+$Bytes.Length)+[char]0);[byte[]]$combined=$prefix+$Bytes;return [Convert]::ToHexString([Security.Cryptography.SHA1]::HashData($combined)).ToLowerInvariant()}
function VerifyGovernance {
    foreach($rel in $Pins.Keys){
        $expected=$Pins[$rel];$actual=ReadOnlyGit 'GOV_BLOB' @('rev-parse',($Main+':'+$rel));Need ($actual -ceq $expected) 'GOV_COMMIT_BLOB_MISMATCH'
        $p=SafePath (LocalPath $rel) $Root $true;$info=[IO.FileInfo]::new($p);Need ($info.Length -le 2097152) 'GOV_SIZE_LIMIT'
        $s=[IO.File]::Open($p,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
        try{$b=ReadLocked $s ([int]$info.Length)}finally{$s.Dispose()}
        $blob=GitBlob $b;if($blob -cne $actual){$blob=GitBlob ($Utf8.GetBytes($Utf8.GetString($b).Replace("`r`n","`n")))}
        Need ($blob -ceq $actual) 'GOV_WORKTREE_BLOB_MISMATCH';$Gov.Add([ordered]@{path=$rel;blob=$blob;raw_sha256=(Sha $b);status='MATCH'})
        if($rel -ceq 'docs/BASELINE_REGISTRY.json'){
            $reg=ConvertFrom-Json -InputObject ($Utf8.GetString($b)) -AsHashtable -Depth 100
            Need ($reg['version'] -ceq '1.88' -and $reg['records'].Count -eq 674) 'REGISTRY_VERSION_COUNT_MISMATCH'
            foreach($spec in $Specs){$r=$reg['records'][$spec.key];Need ($null -ne $r -and $r['object'] -ceq $spec.rel -and $r['value'] -ceq $spec.sha -and $r['size'] -eq $spec.size -and $r['type'] -ceq $spec.type -and $r['status'] -ceq 'HISTORICAL_REFERENCE') 'REGISTRY_RECORD_MISMATCH'}
        }elseif($rel -ceq 'docs/LESSONS_LEARNED.md'){
            $ll=$Utf8.GetString($b);Need ($ll.Contains('**Version:** 3.71  ') -and $ll.Contains('RESOLVED_SCOPED — candidate current status') -and $ll.Contains('CJ-LL-049 — L3-P2 ABC R1 outer execution status discrepancy (OPEN)')) 'LL_STATUS_MISMATCH'
        }
    }
}
function ExpectReject([string]$Id,[string]$Purpose,[string]$Expected,[scriptblock]$Action){
    $got='UNEXPECTED_ACCEPT';try{[void](& $Action)}catch{$got=ErrorCode $_};TestRecord $Id $Purpose $Expected $got
}
function RunSynthetic {
    TestRecord 'S01' 'empty stderr bytes stay valid empty text' 0 (Decode ([byte[]]::new(0))).text.Length
    TestRecord 'S02' 'exit integer with LF' 0 (ParseExit "0`n")
    TestRecord 'S03' 'reject misleading exit suffix' 'UNKNOWN_FORMAT' (ParseExit '0 PASS')
    TestRecord 'S04' 'reject multiple exit records' 'UNKNOWN_FORMAT' (ParseExit "0`n1`n")
    TestRecord 'S05' 'single initial BOM decoded in memory' 'UTF8_BOM' (Decode ([byte[]](239,187,191,123,125))).encoding
    ExpectReject 'S06' 'reject repeated BOM' 'REPEATED_BOM' {Decode ([byte[]](239,187,191,239,187,191,123,125))}
    ExpectReject 'S07' 'reject invalid UTF8' 'INVALID_UTF8' {Decode ([byte[]](195,40))}
    ExpectReject 'S08' 'reject duplicate exact key' 'DUPLICATE_JSON_KEY' {InspectJson '{"status":1,"status":2}'}
    ExpectReject 'S09' 'reject trailing comma' 'INVALID_JSON' {InspectJson '{"status":1,}'}
    TestRecord 'S10' 'preserve case-distinct keys and null' 3 (InspectJson '{"status":null,"STATUS":false}').node_count
    $x=InspectJson '{"password":"privatevalue","status":"PASS","unrelated_key":"privatevalue"}'
    TestRecord 'S11' 'redact arbitrary strings and sensitive keys' $false ((ConvertTo-Json -InputObject $x -Depth 10).Contains('privatevalue'))
    TestRecord 'S12' 'opaque unrecognized text is not accepted as status' 'UNCLASSIFIED' (InspectLines 'opaque sentence with punctuation!' 'OUTER_NOTE').lines[0].class
    TestRecord 'S13' 'detect a manifest syntax only, not source file verification' 'HASH_PATH_SYNTAX' (InspectLines (('a'*64)+'  fixture.txt') 'MANIFEST').lines[0].class
    TestRecord 'S14' 'do not accept a possible stdout row as a proven unique test' 'POSSIBLE_PASS_ROW' (InspectLines 'fixture OK' 'STDOUT').lines[0].class
    ExpectReject 'S15' 'block traversal relative path' 'INVALID_RELATIVE_PATH' {LocalPath '../fixture.txt'}
    TestRecord 'S16' 'exact six unique registered keys' 6 (@($Specs|ForEach-Object {$_.key}|Sort-Object -Unique).Count)
    TestRecord 'S17' 'fixed aggregate byte budget' 5811 ($Specs[0].size+$Specs[1].size+$Specs[2].size+$Specs[3].size+$Specs[4].size+$Specs[5].size)
}

try{
    $Stage='HOST_SOURCE_ARCHIVE'
    Need ($IsWindows -and $PSVersionTable.PSVersion.ToString() -ceq '7.6.10') 'POWERSHELL_VERSION_MISMATCH'
    [void](SafePath $Root $Root $false);[void](SafePath (LocalPath '.git') $Root $false)
    $pwsh=[Diagnostics.Process]::GetCurrentProcess().MainModule.FileName
    Need ($pwsh -match '^[CE]:\\' -and [IO.Path]::GetFileName($pwsh) -ieq 'pwsh.exe') 'POWERSHELL_PATH_UNAPPROVED'
    $pwsh=SafePath $pwsh ([IO.Path]::GetDirectoryName($pwsh)) $true
    Need ((Sha ([IO.File]::ReadAllBytes($pwsh))) -ceq $PwshSha) 'POWERSHELL_HASH_MISMATCH'
    [void](SafePath $Git 'D:\Program Files\Git\cmd' $true);Need ((Sha ([IO.File]::ReadAllBytes($Git))) -ceq $GitSha) 'GIT_HASH_MISMATCH'
    foreach($key in @('GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_COMMON_DIR','GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_CONFIG','GIT_CONFIG_COUNT','GIT_CONFIG_PARAMETERS','GIT_CONFIG_GLOBAL','GIT_CONFIG_SYSTEM','GIT_SSL_NO_VERIFY','GIT_NAMESPACE')){Need ([string]::IsNullOrEmpty([Environment]::GetEnvironmentVariable($key))) 'GIT_ENV_OVERRIDE'}
    Need (-not [string]::IsNullOrWhiteSpace($PSCommandPath) -and $PSCommandPath -match '^[CE]:\\') 'RUN_FROM_SAVED_SCRIPT_REQUIRED'
    $InputPath=SafePath $PSCommandPath ([IO.Path]::GetDirectoryName($PSCommandPath)) $true
    Need (([IO.FileInfo]::new($InputPath)).Length -le 262144) 'SOURCE_SIZE_LIMIT'
    $src=[IO.File]::ReadAllBytes($InputPath);$SourceHash=Sha $src
    $ScriptDir=NewDir (LocalPath 'Testing/Scripts') $RunId;$RunDir=NewDir (LocalPath 'Testing/Runs') $RunId;$ReportDir=NewDir (LocalPath 'Testing/Reports') $RunId
    $SourceCopy=[IO.Path]::Combine($ScriptDir,'batch02_diagnostic.ps1');WriteNew $SourceCopy $src
    $tokens=$null;$errors=$null;[void][Management.Automation.Language.Parser]::ParseFile($SourceCopy,[ref]$tokens,[ref]$errors);Need ($errors.Count -eq 0) 'SAVED_SOURCE_SYNTAX_ERROR'
    WriteJson ([IO.Path]::Combine($ScriptDir,'SOURCE_MANIFEST.json')) ([ordered]@{run_id=$RunId;source_sha256=$SourceHash;source_bytes=$src.Length;main=$Main;technical=$Technical;ll='3.71';registry='1.88/674';standard='1.9';pwsh_sha256=$PwshSha;git_sha256=$GitSha;algorithm='B02 bounded diagnostic v1';scope='ONLY_SIX_EXACT_FILES';historical_tests_rerun='NO';allowlist=$Specs;limitations='Point-in-time reparse checks and file-share locks; not OS sandbox; no raw historical value or raw Git stream exported.'})
    $Stage='GOVERNANCE_PREFLIGHT'
    Need ((ReadOnlyGit 'VERSION' @('--version')) -ceq 'git version 2.55.0.windows.4') 'GIT_VERSION_MISMATCH'
    Need ((ReadOnlyGit 'ROOT' @('rev-parse','--show-toplevel')).Replace('/','\') -ieq $Root) 'GIT_ROOT_MISMATCH'
    Need ((ReadOnlyGit 'BRANCH' @('branch','--show-current')) -ceq 'main') 'LOCAL_BRANCH_NOT_MAIN'
    Need ((ReadOnlyGit 'HEAD' @('rev-parse','HEAD')) -ceq $Main) 'LOCAL_MAIN_MISMATCH'
    $origin=ReadOnlyGit 'ORIGIN' @('remote','get-url','origin');$configured=ReadOnlyGit 'ORIGIN_CONFIG' @('config','--local','--get','remote.origin.url')
    Need ($origin -ceq $configured -and $origin -cin @('https://github.com/ccczzzh/CoupleJudge.git','https://github.com/ccczzzh/CoupleJudge')) 'ORIGIN_MISMATCH'
    Need ((ReadOnlyGit 'REMOTE_MAIN' @('ls-remote','--exit-code','origin','refs/heads/main')) -ceq ($Main+"`trefs/heads/main")) 'REMOTE_MAIN_MISMATCH'
    [void](ReadOnlyGit 'TECHNICAL_ANCESTOR' @('merge-base','--is-ancestor',$Technical,$Main))
    VerifyGovernance;Need ($Gov.Count -eq 10) 'GOV_COUNT_MISMATCH';$Result.GOVERNANCE_BLOBS='10/10 MATCH';$Result.REGISTRY_ALLOWLIST='6/6 MATCH'
    $Stage='SYNTHETIC_SAFETY';RunSynthetic
    $Stage='EXACT_PATH_METADATA'
    foreach($spec in $Specs){
        $row=[ordered]@{key=$spec.key;relative_path=$spec.rel;expected_size=$spec.size;expected_sha256=$spec.sha;location='PENDING';actual_size=$null;pre_hash='NOT_READ'};$Paths.Add($row)
        $path=LocalPath $spec.rel
        # Check all parent components before probing the exact leaf.
        try{[void](SafePath ([IO.Path]::GetDirectoryName($path)) $Root $false)}catch{$row.location='PARENT_MISSING_OR_UNSAFE';throw}
        if(-not [IO.File]::Exists($path)){$row.location='EXACT_PATH_MISSING';throw 'EXACT_PATH_MISSING'}
        $path=SafePath $path $Root $true;$row.location='EXACT_PATH_PRESENT';$info=[IO.FileInfo]::new($path);$row.actual_size=$info.Length;Need ($info.Length -eq $spec.size) 'SIZE_MISMATCH'
    }
    $Result.LOCATION_GATE='6/6 EXACT_PATH_SIZE_MATCH'
    # Acquire all six read handles before reading any bytes. FileShare.Read excludes
    # cooperating writers and delete/rename, but is not a system-wide sandbox.
    $Stage='OPEN_ALL_SIX'
    for($i=0;$i -lt $Specs.Count;$i++){
        $sp=$Specs[$i];$path=SafePath (LocalPath $sp.rel) $Root $true
        $h=[IO.File]::Open($path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
        $entry=[ordered]@{spec=$sp;path=$path;handle=$h;bytes=$null;hash=$null;read_attempted=$false};$Opened.Add($entry)
        Need ($h.Length -eq $sp.size) 'LOCKED_SIZE_MISMATCH'
    }
    $Stage='RAW_BYTE_PINS'
    for($i=0;$i -lt $Opened.Count;$i++){
        $e=$Opened[$i];$e.read_attempted=$true;$Result.HISTORICAL_FILES_BYTE_READ++
        $e.bytes=ReadLocked $e.handle $e.spec.size;$e.hash=Sha $e.bytes;$Paths[$i].pre_hash=$e.hash
        Need ($e.hash -ceq $e.spec.sha) 'HISTORICAL_SHA256_MISMATCH'
    }
    $Result.PIN_GATE='6/6 MATCH'
    # Only now may semantic-free format diagnostics start. Actual layouts are
    # measured first. No generic key match is treated as proof of report semantics.
    $Stage='REAL_STRUCTURE_DIAGNOSTIC'
    foreach($e in $Opened){
        $decoded=Decode $e.bytes;$fmt=$e.spec.format
        $detail=switch -CaseSensitive ($fmt){
            'JSON' {InspectJson $decoded.text}
            'EXIT' {[ordered]@{exit_value=(ParseExit $decoded.text);character_count=$decoded.text.Length;syntax='BOUNDED_DECIMAL_WITH_OPTIONAL_TERMINATOR'}}
            'STDERR' {[ordered]@{raw_empty=($e.bytes.Length -eq 0);character_count=$decoded.text.Length}}
            default {InspectLines $decoded.text $fmt}
        }
        $Diag.Add([ordered]@{key=$e.spec.key;format=$fmt;encoding=$decoded.encoding;raw_sha256=$e.hash;bytes=$e.bytes.Length;detail=$detail;semantic='UNKNOWN_HISTORICAL'});$Result.HISTORICAL_FILES_PARSED++
    }
    $Stage='LIMITED_CROSS_EVIDENCE'
    $exitRec=@($Diag|Where-Object {$_.format -ceq 'EXIT'})[0];$stderrRec=@($Diag|Where-Object {$_.format -ceq 'STDERR'})[0]
    $stdoutRec=@($Diag|Where-Object {$_.format -ceq 'STDOUT'})[0];$noteRec=@($Diag|Where-Object {$_.format -ceq 'OUTER_NOTE'})[0]
    $jsonRec=@($Diag|Where-Object {$_.format -ceq 'JSON'})[0];$manifestRec=@($Diag|Where-Object {$_.format -ceq 'MANIFEST'})[0]
    $Analysis.child_exit=$exitRec.detail.exit_value;$Analysis.stderr=if($stderrRec.detail.raw_empty){'EMPTY_0_BYTES'}else{'NONEMPTY'}
    $Analysis.stdout_rows=[ordered]@{possible_pass_syntax_count=@($stdoutRec.detail.lines|Where-Object {$_.class -ceq 'POSSIBLE_PASS_ROW'}).Count;unique_test_count='UNKNOWN_PENDING_ACTUAL_FORMAT_REVIEW';inherited='34/34'}
    $Analysis.outer_status=[ordered]@{inherited=1;observed_explicit_labels=@($noteRec.detail.lines|Where-Object {$_.key_label -match '^(outer_status|outer_exit|outer_exit_code)$' -and $_.safe_value -ne 'UNKNOWN'});binding='UNKNOWN_PENDING_ACTUAL_FORMAT_REVIEW'}
    $Analysis.final_report_status=[ordered]@{root_kind=$jsonRec.detail.root_kind;explicit_status_candidates=@($jsonRec.detail.nodes|Where-Object {$_.key_label -match '^(status|final_gate|child_exit|outer_status|outer_exit|exit_code)$' -and $_.safe_value -ne 'REDACTED'});binding='UNKNOWN_PENDING_ACTUAL_FORMAT_REVIEW'}
    $Analysis.manifest_entries=[ordered]@{recognized_hash_path_syntax=@($manifestRec.detail.lines|Where-Object {$_.class -cin @('HASH_PATH_SYNTAX','PATH_HASH_SYNTAX')}).Count;source_file_verification='NOT_AUTHORIZED';binding='UNKNOWN_PENDING_ACTUAL_FORMAT_REVIEW'}
    $Analysis.disposition=if($Analysis.child_exit -ceq 0 -and $Analysis.stderr -ceq 'EMPTY_0_BYTES'){'CHILD_EXIT_AND_STDERR_CONSISTENT_WITH_INHERITED_RECORD_OUTER_CAUSE_UNKNOWN'}else{'UNKNOWN_OR_DISCREPANCY_REQUIRES_REVIEW'}
    TestRecord 'A01' 'six exact sizes and raw pins passed before interpretation' 6 (@($Opened|Where-Object {$_.hash -ceq $_.spec.sha -and $_.bytes.Length -eq $_.spec.size}).Count)
    TestRecord 'A02' 'all six diagnostic objects present' 6 $Diag.Count
    TestRecord 'A03' 'exact exit artifact supports recorded child exit0' 0 $Analysis.child_exit
    TestRecord 'A04' 'zero-byte stderr is distinct from a missing file' 'EMPTY_0_BYTES' $Analysis.stderr
    TestRecord 'A05' 'no new historical semantics accepted' 0 $Analysis.historical_semantics_accepted
    $Stage='FINAL_GOVERNANCE_READBACK'
    Need ((ReadOnlyGit 'HEAD_FINAL' @('rev-parse','HEAD')) -ceq $Main) 'LOCAL_MAIN_DRIFT'
    Need ((ReadOnlyGit 'REMOTE_FINAL' @('ls-remote','--exit-code','origin','refs/heads/main')) -ceq ($Main+"`trefs/heads/main")) 'REMOTE_MAIN_DRIFT'
    foreach($g in $Gov){$p=SafePath (LocalPath $g.path) $Root $true;Need ((Sha ([IO.File]::ReadAllBytes($p))) -ceq $g.raw_sha256) 'GOV_POST_HASH_MISMATCH'}
    Need ((Sha ([IO.File]::ReadAllBytes($Git))) -ceq $GitSha -and (Sha ([IO.File]::ReadAllBytes($pwsh))) -ceq $PwshSha) 'DEPENDENCY_POST_HASH_MISMATCH'
    $Result.BATCH02_GATE='DIAGNOSTIC_PASS_PENDING_FORMAT_REVIEW';$ExitCode=0
}catch{
    $PrimaryFailure=[ordered]@{stage=$Stage;code=(ErrorCode $_);type=$_.Exception.GetType().Name};$Result.BATCH02_GATE='BLOCKED';$ExitCode=1
}finally{
    # Preserve failures. Post-read checks only on bytes already attempted; never
    # open a new historical input after an earlier input blocks the gate.
    foreach($e in $Opened){
        try{
            if($e.read_attempted){
                $again=ReadLocked $e.handle $e.spec.size;$post=Sha $again
                $p=SafePath $e.path $Root $true
                $pHandle=[IO.File]::Open($p,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
                try{$pathHash=Sha (ReadLocked $pHandle $e.spec.size)}finally{$pHandle.Dispose()}
                $ok=($null -ne $e.hash -and $post -ceq $e.hash -and $pathHash -ceq $e.hash)
                $Posts.Add([ordered]@{key=$e.spec.key;pre=$e.hash;post_handle=$post;post_exact_path=$pathHash;expected=$e.spec.sha;unchanged=$ok;pin_match=($post -ceq $e.spec.sha)})
                if(-not $ok){$ExitCode=1;$Result.POSTCHECK_FAILURE='HISTORICAL_INTEGRITY_MISMATCH'}
            }
        }catch{$ExitCode=1;$Result.POSTCHECK_FAILURE='HISTORICAL_POSTCHECK_ERROR';$Posts.Add([ordered]@{key=$e.spec.key;unchanged=$false;error=(ErrorCode $_)})}
        finally{$e.handle.Dispose()}
    }
    $Result.POSTCHECKS=if($Posts.Count -eq 0){'NOT_EXECUTED'}elseif(@($Posts|Where-Object {-not $_.unchanged}).Count -eq 0){[string]$Posts.Count+'/6 UNCHANGED'}else{'FAIL'}
    if($null -ne $SourceCopy){try{Need ((Sha ([IO.File]::ReadAllBytes((SafePath $SourceCopy $Root $true)))) -ceq $SourceHash -and (Sha ([IO.File]::ReadAllBytes((SafePath $InputPath ([IO.Path]::GetDirectoryName($InputPath)) $true)))) -ceq $SourceHash) 'SOURCE_POST_HASH_MISMATCH';$Result.SOURCE_INTEGRITY='MATCH'}catch{$Result.SOURCE_INTEGRITY='FAIL';$ExitCode=1}}
    if($ExitCode -eq 0 -and $Posts.Count -eq 6 -and @($Posts|Where-Object {-not $_.unchanged -or -not $_.pin_match}).Count -eq 0){$Result.FINAL_GATE='BLOCKED_PENDING_REAL_FORMAT_AND_OWNER_EVIDENCE_REVIEW';$Result.NEXT_ACTION='REVIEW_REAL_STRUCTURE_AND_BUILD_EXACT_ADAPTER_IF_NEEDED'}else{$ExitCode=1;$Result.FINAL_GATE='BLOCKED';$Result.BATCH02_GATE='BLOCKED';$Result.NEXT_ACTION='REVIEW_FAILURE_NO_SEARCH_NO_RETRY'}
    $Result.PRIMARY_FAILURE=$PrimaryFailure;$Result.SOURCE_SHA256=$SourceHash;$Result.GIT_CALLS=$Calls.Count;$Result.TESTS_PLANNED=22;$Result.TESTS_EXECUTED=$Tests.Count;$Result.TESTS_FAILED=@($Tests|Where-Object {-not $_.passed}).Count;$Result.TESTS_NOT_EXECUTED=22-$Tests.Count;$Result.STRUCTURE_REPORTS=$Diag.Count;$Result.CROSS_EVIDENCE_DISPOSITION=$Analysis.disposition;$Result.STREAM_EVIDENCE='NEW_REDACTED_REPORTS_AND_GIT_STREAM_LENGTH_HASH_ONLY; ORIGINAL_HISTORICAL_STREAMS_UNCHANGED'
    if($null -ne $ReportDir){try{
        $Result.REPORT_DIRECTORY=$ReportDir;$Result.SCRIPT_DIRECTORY=$ScriptDir;$Result.RUN_DIRECTORY=$RunDir
        WriteJson ([IO.Path]::Combine($ReportDir,'EXACT_PATH_PINS.json')) $Paths.ToArray()
        WriteJson ([IO.Path]::Combine($ReportDir,'REAL_EXECUTION_STRUCTURE.json')) $Diag.ToArray()
        WriteJson ([IO.Path]::Combine($ReportDir,'CROSS_EVIDENCE.json')) $Analysis
        WriteJson ([IO.Path]::Combine($ReportDir,'TARGETED_TESTS.json')) $Tests.ToArray()
        WriteJson ([IO.Path]::Combine($ReportDir,'EXACT_READ_POSTCHECKS.json')) $Posts.ToArray()
        WriteJson ([IO.Path]::Combine($ReportDir,'GOVERNANCE_BLOBS.json')) $Gov.ToArray()
        WriteJson ([IO.Path]::Combine($RunDir,'GIT_CALLS.json')) $Calls.ToArray()
        $Result.SCRIPT_EXIT=$ExitCode
        WriteNew ([IO.Path]::Combine($RunDir,'REDACTED_RESULT.stdout')) ($Utf8.GetBytes((ConvertTo-Json -InputObject $Result -Depth 30)+"`n"))
        WriteJson ([IO.Path]::Combine($RunDir,'REDACTED_FAILURES.json')) ([ordered]@{primary=$PrimaryFailure;post_failure=$(if($Result.Contains('POSTCHECK_FAILURE')){$Result.POSTCHECK_FAILURE}else{$null});actual_stderr='NOT_CAPTURED_BY_INNER_SCRIPT'})
        WriteNew ([IO.Path]::Combine($RunDir,'INTENDED_SCRIPT_EXIT.txt')) ($Utf8.GetBytes([string]$ExitCode+"`n"))
        WriteJson ([IO.Path]::Combine($ReportDir,'FINAL_REPORT.json')) $Result
    }catch{$ExitCode=1;$Result.FINAL_GATE='BLOCKED';$Result.BATCH02_GATE='BLOCKED';$Result.REPORT_WRITE_OR_READBACK='FAIL';$Result.SCRIPT_EXIT=1}}
    $header='===== CJ A.5 BATCH02 SIX-FILE DIAGNOSTIC FINAL REPORT ====='
    if($Host.UI.SupportsVirtualTerminal -and -not [Console]::IsOutputRedirected){Write-Host ("`e[1;38;2;0;160;210m$header`e[0m")}else{Write-Host $header -ForegroundColor Cyan}
    Write-Output (ConvertTo-Json -InputObject $Result -Depth 30)
}
exit $ExitCode
