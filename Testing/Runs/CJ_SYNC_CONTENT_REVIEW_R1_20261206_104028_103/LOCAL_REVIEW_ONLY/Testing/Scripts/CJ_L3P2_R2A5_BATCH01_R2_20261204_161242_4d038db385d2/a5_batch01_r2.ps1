# CoupleJudge L3-P2 R2-A5 Batch01 R2 -- bounded candidate, owner Windows only.
# No historical script execution. No raw historical data emitted. No R3 rerun.
# D4 exact historical structure is not independently available: unsupported
# shapes remain UNKNOWN and cannot be promoted to historical acceptance.
# Run this file with the previously measured PowerShell 7.6.10 executable.
[CmdletBinding()]
param()
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$WarningPreference = 'SilentlyContinue'
$Root = 'E:\Code\Unity Hub\Code\CoupleJudge'
$OldMain = 'ec0504a0ee6895cc3e6d6d5d140dbcc14eeb2ee8'
$Main = 'b745bff7c49a179c1078562f01db29447d17055f'
$Technical = '1d3dbb63d88f4ce8c2c559178567f785d558199c'
$Git = 'D:\Program Files\Git\cmd\git.exe'
$GitSha = 'c470d205517c7a53ceca321df16a6e4549fcd52b576ab4d09536d36f26fda5a9'
$PwshSha = 'e94166ed9f376559c1359bafb08bc49e463a494c330f67644ec1d9f1ffeb5ee5'
$PriorRun = 'CJ_L3P2_R2A5_BATCH01_R1_20261204_155225_9e383064009e'
$PriorProjection = "Testing/Reports/$PriorRun/HISTORICAL_EVIDENCE_REVIEW.json"
$PriorProjectionSha = '1c539d2de543e0ce7d492a8cf94be866fed23808165722ee69788fcb895dac52'
$RunId = 'CJ_L3P2_R2A5_BATCH01_R2_' + (Get-Date -Format yyyyMMdd_HHmmss) + '_' + [guid]::NewGuid().ToString('N').Substring(0,12)
$Pins = [ordered]@{
    'AGENTS.md' = 'f416254d4d8add025fd9965a28a6bc423b480381'
    'TODOLIST.md' = 'c0103066e607e7b17d3361e1fb3e3e7d1c56f87e'
    'docs/LESSONS_LEARNED.md' = '1c008095919682e8883c421fded949e89a0551fc'
    'docs/BASELINE_REGISTRY.json' = '7ffed106305a012d6a84a9cc41e51f2da01ba06b'
    'docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md' = 'ebbeaccf263826656178f5c85b8854c5325d5138'
    'docs/standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md' = '41b7377a435d3cbf95fc3c3251b7a5955c3e7e76'
    'docs/standards/WINDOWS_DOCKER_DAILY_OPERATING_PROCEDURE.md' = 'ed854d226d7c014ee4145483c6e9f5e32db4686f'
    'docs/BTWN_V1_0_Daily_Handover_2026-12-01_FINAL.md' = '6317e4c3723002a6fcf7e069c34fc250c37a9391'
    'docs/INDEX.md' = 'a30bf6e08cd66d5d6e925960e1bb27b5e0f2a98c'
    'docs/BTWN_Docker_Collector_V1_1_Layered_Baseline_Contract.md' = '1e84db578908f5cbaee0cb9179a7b22b01a27e55'
}
$Allow = @(
    [ordered]@{key='R1_1_INSPECT_FIELDS_REPORT'; path='Testing/Reports/RECOVERY_R1_1_INSPECT_FIELDS_20261128_205012_a8b75ff2.json'; size=9322; sha='01a646e0caea61ea266261b3948e25f99e958cb1fc36e064f04ec4f618e784c8'},
    [ordered]@{key='R1_D4_REPORT'; path='Testing/Reports/RECOVERY_R1_2_D4_20261128_213908_44bf1186.json'; size=8409; sha='d1eae0686eca2da937b7533fe110f739ec8a254b544cb011ce53989a5d483062'}
)
$Roles = @(
    [ordered]@{role='SOURCE'; key='R1_SOURCE_CONTAINER'; id='a9e21e31e37099aa281625901f645315cfe4a673b2fbad02fa8bacab187f8c68'; name='btwn-r1-c8be371179f1-db'},
    [ordered]@{role='FAILED_FIXTURE'; key='R1_FAILED_FIXTURE_CONTAINER'; id='9fd9e6f48607e16f78f8b2b73434653896abdd941164889134f0e08c2b9e0ce8'; name='btwn-r1-c8be371179f1-cold-fixture-20261130_213035_f289dcc3'},
    [ordered]@{role='DEPENDENCY_HELPER'; key='R1_D4_DEPENDENCY_HELPER'; id='4767e5ca16627ee208604f66f8ce2b61aaac5b9bd05761d9c2daa01f6676ca67'; name='btwn-cold-dependency-20261130_221911_a7561718'}
)
$Utf8 = [Text.UTF8Encoding]::new($false,$true)
$Calls = [Collections.Generic.List[object]]::new()
$Tests = [Collections.Generic.List[object]]::new()
$Gov = [Collections.Generic.List[object]]::new()
$Evidence = [Collections.Generic.List[object]]::new()
$ReadPins = [Collections.Generic.List[object]]::new()
$ReportDir = $null; $RunDir = $null; $ScriptDir = $null; $SourceCopy = $null; $SourceHash = $null; $HookDir = $null; $PwshPath = $null
$Stage = 'INITIAL'; $ExitCode = 1
$Result = [ordered]@{RUN_ID=$RunId; FINAL_GATE='BLOCKED'; GOVERNANCE_MAIN=$Main; ORIGINAL_TECHNICAL_BASELINE=$Technical; LL_VERSION='3.70'; REGISTRY_VERSION='1.88'; REGISTRY_RECORDS=674; STANDARD_VERSION='1.9'; R1_FINAL_GATE='BLOCKED'; R1_SAFETY_TESTS='10/10 INHERITED'; R1_PROJECTION_ROWS=94; R1_PROJECTION_SHA256=$PriorProjectionSha; R3_TESTS='19/19 INHERITED_NOT_RERUN'; R3_SYNC='54/54 INHERITED_NOT_RERUN'; LL_RETEST='NOT_EXECUTED'; HISTORICAL_SEMANTICS='0/8 INHERITED'; HISTORICAL_SEMANTICS_NEWLY_ACCEPTED=0; SIX_HISTORICAL_GATES='OPEN'; HISTORICAL_OTHER_14='NOT_ACCESSED'; P2_D_APPROVAL_READY='NO'; OPERATIONAL_BASELINE_APPROVED='NO'; RELEASE_GATE='V1_NO_GO'; DOCKER_CALLS=0; DATABASE_CALLS=0; F_DRIVE_DIRECT_OPERATIONS=0; RECURSIVE_FILESYSTEM_SEARCH=0; HISTORICAL_SOURCE_EXECUTIONS=0; HISTORICAL_FILE_WRITES=0; BUSINESS_SOURCE_MERGE='NO'; OUTER_PROCESS_EXIT='NOT_MEASURED_BY_SCRIPT'; CANDIDATE_LIMIT='D4_RAW_SCHEMA_NOT_INDEPENDENTLY_INSPECTED'; R2_TECHNICAL_OFFLINE_TESTS=0}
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
function ReadExact([string]$Relative,[string]$Expected,[int]$Size) {
    Need ($Expected -cmatch '^[0-9a-f]{64}$' -and $Size -gt 0 -and $Size -le 1048576) 'INVALID_READ_CONTRACT'
    $p=SafePath (LocalPath $Relative) $Root $true
    Need (([IO.FileInfo]::new($p)).Length -eq $Size) 'HISTORICAL_SIZE_MISMATCH'
    $b=[IO.File]::ReadAllBytes($p); $h=Sha $b
    Need ($b.Length -eq $Size -and $h -ceq $Expected) 'HISTORICAL_RAW_HASH_MISMATCH'
    $ReadPins.Add([ordered]@{path=$Relative; sha256=$h; size=$Size; post='PENDING'})
    return ,$b
}
function StrictJson([byte[]]$Raw) {
    Need ($Raw.Length -gt 0 -and $Raw.Length -le 1048576) 'JSON_SIZE_LIMIT'
    $offset=0
    if($Raw.Length -ge 3 -and $Raw[0] -eq 239 -and $Raw[1] -eq 187 -and $Raw[2] -eq 191){$offset=3}
    Need ($Raw.Length -gt $offset) 'JSON_EMPTY_AFTER_BOM'
    # Throwing decoder: no replacement characters, no write-back.
    $text=$Utf8.GetString($Raw,$offset,$Raw.Length-$offset)
    Need ($text.Length -gt 0 -and $text[0] -ne [char]0xFEFF) 'REPEATED_BOM'
    $opts=[System.Text.Json.JsonDocumentOptions]::new();$opts.MaxDepth=64;$opts.AllowTrailingCommas=$false
    $opts.CommentHandling=[System.Text.Json.JsonCommentHandling]::Disallow
    $doc=[System.Text.Json.JsonDocument]::Parse($text,$opts)
    try {
        $stack=[Collections.Generic.Stack[System.Text.Json.JsonElement]]::new();$stack.Push($doc.RootElement);$n=0
        while($stack.Count -gt 0){
            $e=$stack.Pop();$n++;Need ($n -le 100000) 'JSON_NODE_LIMIT'
            if($e.ValueKind -eq [System.Text.Json.JsonValueKind]::Object){
                $seen=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
                foreach($p in $e.EnumerateObject()){Need ($seen.Add($p.Name)) 'DUPLICATE_JSON_KEY';$stack.Push($p.Value)}
            }elseif($e.ValueKind -eq [System.Text.Json.JsonValueKind]::Array){foreach($v in $e.EnumerateArray()){$stack.Push($v)}}
        }
        return [pscustomobject]@{Document=$doc;Bom=($offset -eq 3);Nodes=$n}
    } catch {$doc.Dispose();throw}
}
function Field($Obj,[string[]]$Names) {
    if($null -eq $Obj -or $Obj.ValueKind -ne [System.Text.Json.JsonValueKind]::Object){return $null}
    $found=$null;$count=0
    foreach($name in $Names){[System.Text.Json.JsonElement]$v=[System.Text.Json.JsonElement]::new();if($Obj.TryGetProperty($name,[ref]$v)){$found=$v;$count++}}
    Need ($count -le 1) 'AMBIGUOUS_SCHEMA_ALIAS'
    return $found
}
function JString($E){if($null -ne $E -and $E.ValueKind -eq [System.Text.Json.JsonValueKind]::String){return $E.GetString()};return $null}
function RoleOf($Obj) {
    $id=JString (Field $Obj @('id','Id','ID'));$name=JString (Field $Obj @('name','Name'))
    if($null -eq $id -or $null -eq $name -or $id -cnotmatch '^[0-9a-f]{64}$'){return 'UNBOUND'}
    foreach($r in $Roles){if($id -ceq $r.id -and ($name -ceq $r.name -or $name -ceq ('/'+$r.name))){return $r.role}}
    return 'UNBOUND'
}
function Observe($Obj,[string[]]$Names,[string]$Label,[string]$Role,[string]$Locator) {
    $v=Field $Obj $Names;$type='MISSING';$disposition='MISSING';$value=$null
    if($null -ne $v){
        $type=$v.ValueKind.ToString()
        switch($type){
            'Null' {$disposition='NULL'}
            'True' {$disposition='TYPED_BOOLEAN';$value=$true}
            'False' {$disposition='TYPED_BOOLEAN';$value=$false}
            'Array' {$disposition='ARRAY_LENGTH_ONLY';$value=$v.GetArrayLength()}
            'Object' {$disposition='OBJECT_PRESENT'}
            'String' {
                $s=$v.GetString()
                if($s.Length -eq 0){$disposition='EMPTY_STRING'}
                elseif($Label -ceq 'state' -and $s -cmatch '^(created|running|paused|restarting|removing|exited|dead)$'){$disposition='ALLOWLIST_STATE';$value=$s}
                else {$disposition='PRESENT_REDACTED'}
            }
            default {$disposition='PRESENT_REDACTED'}
        }
        if($Label -in @('id','name','image','cmd','env','labels','hostport','source','destination','networkid','imageid','mounts','tmpfs','capadd','portbindings') -and $type -in @('True','False')){$value=$null;$disposition='PRESENT_REDACTED'}
    }
    return [ordered]@{locator=$Locator;field=$Label;role_context=$Role;json_type=$type;observation=$disposition;value=$value;semantic_disposition='UNKNOWN_HISTORICAL'}
}
function ProjectRecord($Obj,[string]$Role,[string]$Loc) {
    $rows=[Collections.Generic.List[object]]::new()
    $fields=[ordered]@{id=@('id','Id','ID');name=@('name','Name');image=@('image','Image');state=@('state','State');mysqltmpfs=@('mysqltmpfs','MysqlTmpfs','MySQLTmpfs');cmd=@('cmd','Cmd');capadd=@('capadd','CapAdd');tmpfs=@('tmpfs','Tmpfs');mounts=@('mounts','Mounts');portbindings=@('portbindings','PortBindings');networkmode=@('networkmode','NetworkMode');privileged=@('privileged','Privileged');readonlyrootfs=@('readonlyrootfs','ReadonlyRootfs')}
    foreach($k in $fields.Keys){$rows.Add((Observe $Obj $fields[$k] $k $Role "$Loc/$k"))}
    # Explicit Docker-shaped subobjects only; no arbitrary field-name inference.
    foreach($section in @(@{name='config';aliases=@('config','Config');fields=[ordered]@{cmd=@('cmd','Cmd');image=@('image','Image');env=@('env','Env');labels=@('labels','Labels')}},@{name='hostconfig';aliases=@('hostconfig','HostConfig');fields=[ordered]@{capadd=@('capadd','CapAdd');tmpfs=@('tmpfs','Tmpfs');portbindings=@('portbindings','PortBindings');networkmode=@('networkmode','NetworkMode');privileged=@('privileged','Privileged');readonlyrootfs=@('readonlyrootfs','ReadonlyRootfs')}})){
        $sub=Field $Obj $section.aliases
        foreach($k in $section.fields.Keys){$rows.Add((Observe $sub $section.fields[$k] $k $Role "$Loc/$($section.name)/$k"))}
    }
    # HostPort evidence in explicitly named port mappings only. Do not expose keys.
    $hc=Field $Obj @('hostconfig','HostConfig');$ports=Field $Obj @('portbindings','PortBindings')
    if($null -eq $ports){$ports=Field $hc @('portbindings','PortBindings')}
    if($null -ne $ports -and $ports.ValueKind -eq [System.Text.Json.JsonValueKind]::Object){
        $i=0;foreach($p in $ports.EnumerateObject()){
            if($p.Value.ValueKind -eq [System.Text.Json.JsonValueKind]::Array){$j=0;foreach($a in $p.Value.EnumerateArray()){$rows.Add((Observe $a @('hostport','HostPort') 'hostport' $Role "$Loc/portbindings/property_$i/$j/hostport"));$j++}};$i++
        }
    }
    return ,$rows.ToArray()
}
function ProjectR11($RootElement,[bool]$Actual) {
    $c=Field $RootElement @('containers','Containers');Need ($null -ne $c -and $c.ValueKind -eq [System.Text.Json.JsonValueKind]::Array) 'R11_CONTAINERS_SHAPE_UNSUPPORTED'
    if($Actual){Need ($c.GetArrayLength() -eq 14) 'R11_CONTAINER_COUNT_DRIFT'}
    $rows=[Collections.Generic.List[object]]::new();$bindings=[Collections.Generic.List[object]]::new();$seen=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal);$i=0;$yes=0;$no=0;$portEmpty=0;$portRedacted=0
    foreach($obj in $c.EnumerateArray()){
        Need ($obj.ValueKind -eq [System.Text.Json.JsonValueKind]::Object) 'R11_CONTAINER_NOT_OBJECT'
        $role=RoleOf $obj;if($role -cne 'UNBOUND'){Need ($seen.Add($role)) 'DUPLICATE_ROLE_BINDING'}
        $bindings.Add([ordered]@{locator="$/containers/$i";role_context=$role})
        foreach($row in (ProjectRecord $obj $role "$/containers/$i")){$rows.Add($row)}
        # R1.1 evidence showed HostPort in direct per-container array children.
        # Inspect this exact structural form, but do not disclose parent property
        # names or infer a port number/protocol from the redacted locator.
        $pi=0;foreach($prop in $obj.EnumerateObject()){
            if($prop.Value.ValueKind -eq [System.Text.Json.JsonValueKind]::Array){
                $j=0;foreach($item in $prop.Value.EnumerateArray()){
                    $hp=Field $item @('hostport','HostPort')
                    if($null -ne $hp){$o=Observe $item @('hostport','HostPort') 'hostport' $role "$/containers/$i/property_$pi/$j/hostport";$rows.Add($o);if($o.observation -ceq 'EMPTY_STRING'){$portEmpty++}elseif($o.observation -ceq 'PRESENT_REDACTED' -and $o.json_type -ceq 'String'){$portRedacted++}}
                    $j++
                }
            };$pi++
        }
        $m=Field $obj @('mysqltmpfs','MysqlTmpfs','MySQLTmpfs');if($null -ne $m){if($m.ValueKind.ToString() -ceq 'True'){$yes++}elseif($m.ValueKind.ToString() -ceq 'False'){$no++}}
        $i++
    }
    if($Actual){Need ($yes -eq 3 -and $no -eq 11) 'R11_TYPED_BOOLEAN_REGRESSION';Need ($portEmpty -eq 1 -and $portRedacted -eq 4) 'R11_HISTORICAL_HOSTPORT_REGRESSION'}
    return [ordered]@{adapter='R11_EXPLICIT_CONTAINERS';shape='CONTAINERS_ARRAY';container_count=$i;mysqltmpfs_true=$yes;mysqltmpfs_false=$no;direct_hostport_empty=$portEmpty;direct_hostport_redacted=$portRedacted;bindings=$bindings.ToArray();rows=$rows.ToArray();complete_historical_schema_verified=$false}
}
function ProjectD4($RootElement) {
    Need ($RootElement.ValueKind -eq [System.Text.Json.JsonValueKind]::Object) 'D4_ROOT_SHAPE_UNSUPPORTED'
    $rows=[Collections.Generic.List[object]]::new();$bindings=[Collections.Generic.List[object]]::new();$recognized=0
    # Candidate adapters are finite, explicit and conservative. Actual D4 schema
    # was unavailable for independent inspection. Never bind from role label alone.
    foreach($r in $Roles){
        $lower=$r.role.ToLowerInvariant();$named=Field $RootElement @($r.role,$lower)
        $found=[Collections.Generic.List[object]]::new();$pathList=[Collections.Generic.List[string]]::new()
        if($null -ne $named){$recognized++;$found.Add($named);$pathList.Add('$/'+$r.role)}
        foreach($group in @('containers','checks','results')){
            $g=Field $RootElement @($group,($group.Substring(0,1).ToUpperInvariant()+$group.Substring(1)))
            if($null -ne $g -and $g.ValueKind -eq [System.Text.Json.JsonValueKind]::Array){
                $recognized++;$i=0;foreach($item in $g.EnumerateArray()){
                    if($item.ValueKind -eq [System.Text.Json.JsonValueKind]::Object){
                        if((RoleOf $item) -ceq $r.role){$found.Add($item);$pathList.Add("$/$group/$i")}
                        $roleLabel=JString (Field $item @('role','Role','key','Key'))
                        if($roleLabel -ceq $r.role){$found.Add($item);$pathList.Add("$/$group/$i/role_block")}
                    };$i++
                }
            } elseif($null -ne $g -and $g.ValueKind -eq [System.Text.Json.JsonValueKind]::Object){
                $v=Field $g @($r.role,$lower);if($null -ne $v){$recognized++;$found.Add($v);$pathList.Add("$/$group/$($r.role)")}
            }
        }
        $bound=[Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
        for($i=0;$i -lt $found.Count;$i++){
            $obj=$found[$i];$loc=$pathList[$i];$identity=RoleOf $obj
            if($identity -ceq $r.role){[void]$bound.Add($loc);foreach($x in (ProjectRecord $obj $identity $loc)){$rows.Add($x)}}
            else{
                foreach($subName in @('container','identity','inspect','details')){
                    $sub=Field $obj @($subName,($subName.Substring(0,1).ToUpperInvariant()+$subName.Substring(1)))
                    if($null -ne $sub -and (RoleOf $sub) -ceq $r.role){$sl="$loc/$subName";[void]$bound.Add($sl);foreach($x in (ProjectRecord $sub $r.role $sl)){$rows.Add($x)}}
                }
            }
        }
        $disp='UNKNOWN_HISTORICAL';if($bound.Count -eq 1){$disp='EXACT_ID_NAME_PAIR_OBSERVED'}elseif($bound.Count -gt 1){$disp='AMBIGUOUS_MULTIPLE_LOCATORS_NO_PROMOTION'}
        $bindings.Add([ordered]@{role=$r.role;disposition=$disp;exact_locator_count=$bound.Count})
    }
    $shape=[Collections.Generic.List[object]]::new();$pIndex=0
    $safeNames=@('status','Status','checks','Checks','results','Results','containers','Containers','SOURCE','source','FAILED_FIXTURE','failed_fixture','DEPENDENCY_HELPER','dependency_helper','identity','Identity','container','Container','inspect','Inspect','details','Details','id','Id','ID','name','Name','state','State','config','Config','hostconfig','HostConfig','mounts','Mounts')
    foreach($p in $RootElement.EnumerateObject()){
        $label='property_'+$pIndex;if($p.Name -cin $safeNames){$label=$p.Name}
        $children=$null;if($p.Value.ValueKind.ToString() -ceq 'Array'){$children=$p.Value.GetArrayLength()}elseif($p.Value.ValueKind.ToString() -ceq 'Object'){$children=0;foreach($c in $p.Value.EnumerateObject()){$children++}}
        $shape.Add([ordered]@{locator=('$/'+$label);type=$p.Value.ValueKind.ToString();child_count=$children});$pIndex++
    }
    return [ordered]@{adapter='D4_FINITE_CANDIDATE_ADAPTER';root_shape=$shape.ToArray();recognized_structure_count=$recognized;bindings=$bindings.ToArray();rows=$rows.ToArray();complete_historical_schema_verified=$false;schema_review='REQUIRED';semantic_disposition='UNKNOWN_HISTORICAL'}
}
function TestCase([string]$Id,[scriptblock]$Action){$ok=$false;try{& $Action;$ok=$true}catch{};$Tests.Add([ordered]@{id=$Id;passed=$ok});Need $ok ('TEST_FAILED_'+$Id)}
function Reject([byte[]]$B){$bad=$false;try{$z=StrictJson $B;$z.Document.Dispose()}catch{$bad=$true};Need $bad 'EXPECTED_REJECTION_MISSING'}
function TestJson([string]$S){StrictJson ($Utf8.GetBytes($S))}
function RunTests {
    TestCase R01 { $z=TestJson '{"x":1}';try{Need (-not $z.Bom) 'R01_BOM'}finally{$z.Document.Dispose()} }
    TestCase R02 { [byte[]]$b=@(239,187,191)+$Utf8.GetBytes('{"x":true}');$h=Sha $b;$z=StrictJson $b;try{Need ($z.Bom -and (Sha $b) -ceq $h) 'R02_HASH'}finally{$z.Document.Dispose()} }
    TestCase R03 { Reject ([byte[]]@(239,187));Reject ([byte[]]@(239));Reject ([byte[]]@(239,187,191)) }
    TestCase R04 { Reject ([byte[]](@(239,187,191,239,187,191)+$Utf8.GetBytes('{}'))) }
    TestCase R05 { Reject ([byte[]]@(123,34,120,34,58,34,192,175,34,125)) }
    TestCase R06 { Reject ($Utf8.GetBytes('{"x":1,"x":2}'));Reject ($Utf8.GetBytes('{"a":{"x":1,"x":2}}')) }
    TestCase R07 { Reject ($Utf8.GetBytes('{"x":1,}'));Reject ($Utf8.GetBytes('{/*x*/"x":1}')) }
    TestCase R08 { $z=TestJson ('{"id":"'+$Roles[0].id+'","name":"'+$Roles[0].name+'"}');try{Need ((RoleOf $z.Document.RootElement) -ceq 'SOURCE') 'R08_ID'}finally{$z.Document.Dispose()} }
    TestCase R09 { foreach($s in @(('{"id":"'+$Roles[0].id.Substring(0,12)+'","name":"'+$Roles[0].name+'"}'),('{"id":"'+$Roles[0].id+'","name":"wrong"}'))){$z=TestJson $s;try{Need ((RoleOf $z.Document.RootElement) -ceq 'UNBOUND') 'R09_FALSE_BIND'}finally{$z.Document.Dispose()}} }
    TestCase R10 { $z=TestJson ('{"containers":[{"id":"'+$Roles[0].id+'","name":"'+$Roles[0].name+'","mysqltmpfs":true,"state":"exited"}]}');try{$p=ProjectR11 $z.Document.RootElement $false;Need ($p.container_count -eq 1 -and $p.mysqltmpfs_true -eq 1 -and $p.bindings[0].role_context -ceq 'SOURCE') 'R10_PROJECTION'}finally{$z.Document.Dispose()} }
    TestCase R11 { $z=TestJson ('{"DEPENDENCY_HELPER":{"id":"'+$Roles[2].id+'","name":"'+$Roles[2].name+'","state":"exited"},"SOURCE":{"name":"'+$Roles[0].name+'"}}');try{$p=ProjectD4 $z.Document.RootElement;Need ($p.bindings[2].disposition -ceq 'EXACT_ID_NAME_PAIR_OBSERVED' -and $p.bindings[0].disposition -ceq 'UNKNOWN_HISTORICAL') 'R11_ROLE_BINDING'}finally{$z.Document.Dispose()} }
    TestCase R12 { $z=TestJson '{"state":"private-text","env":["private-text"],"cmd":"private-text"}';try{$p=ProjectRecord $z.Document.RootElement 'UNBOUND' '$';$s=ConvertTo-Json -InputObject $p -Depth 20;Need (-not $s.Contains('private-text') -and $s.Contains('MISSING') -and $s.Contains('UNKNOWN_HISTORICAL')) 'R12_REDACTION'}finally{$z.Document.Dispose()} }
}
function GitCall([string]$Tag,[string[]]$Argv){
    $psi=[Diagnostics.ProcessStartInfo]::new();$psi.FileName=$Git;$psi.WorkingDirectory=$Root;$psi.UseShellExecute=$false;$psi.RedirectStandardOutput=$true;$psi.RedirectStandardError=$true;$psi.CreateNoWindow=$true
    $psi.Environment['GIT_TERMINAL_PROMPT']='0';$psi.Environment['GCM_INTERACTIVE']='Never'
    foreach($a in @('-c','gc.auto=0','-c','maintenance.auto=false','-c','core.fsmonitor=false','-c','core.untrackedCache=false','-c',('core.hooksPath='+$HookDir),'-c','submodule.recurse=false')+$Argv){$psi.ArgumentList.Add($a)}
    $p=[Diagnostics.Process]::new();$p.StartInfo=$psi;$started=$false;$exit=$null;$timeout=$false;$out='';$err=''
    try{
        $started=$p.Start();Need $started 'GIT_START_FAILED';$o=$p.StandardOutput.ReadToEndAsync();$e=$p.StandardError.ReadToEndAsync()
        if(-not $p.WaitForExit(60000)){$timeout=$true;$p.Kill($true);[void]$p.WaitForExit(10000);throw 'GIT_TIMEOUT'}
        $exit=$p.ExitCode;$out=$o.GetAwaiter().GetResult();$err=$e.GetAwaiter().GetResult()
        Need ($exit -eq 0 -and $err.Length -eq 0) ('GIT_CALL_FAILED_'+$Tag)
        return $out.TrimEnd("`r","`n")
    }finally{$Calls.Add([ordered]@{tag=$Tag;started=$started;exit=$exit;timeout=$timeout;stdout_chars=$out.Length;stderr_chars=$err.Length});$p.Dispose()}
}
function GitBlob([byte[]]$Bytes){$prefix=[Text.Encoding]::ASCII.GetBytes(('blob '+$Bytes.Length)+[char]0);[byte[]]$combined=$prefix+$Bytes;return [Convert]::ToHexString([Security.Cryptography.SHA1]::HashData($combined)).ToLowerInvariant()}
function VerifyGov {
    foreach($rel in $Pins.Keys){
        $head=GitCall 'GOV_BLOB' @('rev-parse',($Main+':'+$rel));Need ($head -ceq $Pins[$rel]) 'GOV_COMMIT_BLOB_MISMATCH'
        $p=SafePath (LocalPath $rel) $Root $true;Need (([IO.FileInfo]::new($p)).Length -le 2097152) 'GOV_FILE_SIZE_LIMIT'
        $b=[IO.File]::ReadAllBytes($p);$blob=GitBlob $b
        if($blob -cne $head){$normalized=$Utf8.GetBytes($Utf8.GetString($b).Replace("`r`n","`n"));$blob=GitBlob $normalized}
        Need ($blob -ceq $head) 'GOV_WORKTREE_BLOB_MISMATCH';$Gov.Add([ordered]@{path=$rel;blob=$blob;raw_sha256=(Sha $b);status='MATCH'})
    }
}
function VerifyRegistry {
    $raw=[IO.File]::ReadAllBytes((SafePath (LocalPath 'docs/BASELINE_REGISTRY.json') $Root $true));$z=StrictJson $raw
    try{
        $r=$z.Document.RootElement;Need ((JString (Field $r @('version'))) -ceq '1.88') 'REGISTRY_VERSION_MISMATCH'
        $records=Field $r @('records');Need ($null -ne $records -and $records.ValueKind.ToString() -ceq 'Object') 'REGISTRY_RECORDS_SHAPE'
        $n=0;foreach($p in $records.EnumerateObject()){$n++};Need ($n -eq 674) 'REGISTRY_COUNT_MISMATCH'
        foreach($a in $Allow){$v=Field $records @($a.key);Need ((JString (Field $v @('value'))) -ceq $a.sha -and (JString (Field $v @('object'))) -ceq $a.path -and (JString (Field $v @('type'))) -ceq 'REPORT_SHA256' -and (JString (Field $v @('status'))) -ceq 'REFERENCE_CURRENT_RECHECK_REQUIRED') 'REPORT_REGISTRY_BINDING_MISMATCH'}
        foreach($a in $Roles){$v=Field $records @($a.key);Need ((JString (Field $v @('value'))) -ceq $a.id -and (JString (Field $v @('object'))) -ceq $a.name -and (JString (Field $v @('type'))) -ceq 'CONTAINER_ID') 'ROLE_REGISTRY_BINDING_MISMATCH'}
    }finally{$z.Document.Dispose()}
}
try{
    $Stage='HOST_AND_PATH';Need ($IsWindows -and $PSVersionTable.PSVersion.ToString() -ceq '7.6.10') 'POWERSHELL_VERSION_MISMATCH'
    $PwshPath=[Diagnostics.Process]::GetCurrentProcess().MainModule.FileName
    Need ($PwshPath -match '^[CE]:\\' -and [IO.Path]::GetFileName($PwshPath) -ieq 'pwsh.exe') 'POWERSHELL_PATH_UNAPPROVED'
    $PwshPath=SafePath $PwshPath ([IO.Path]::GetDirectoryName($PwshPath)) $true
    Need ((Sha ([IO.File]::ReadAllBytes($PwshPath))) -ceq $PwshSha) 'POWERSHELL_HASH_MISMATCH'
    [void](SafePath $Root $Root $false);[void](SafePath $Git 'D:\Program Files\Git\cmd' $true)
    Need ((Sha ([IO.File]::ReadAllBytes($Git))) -ceq $GitSha) 'GIT_HASH_MISMATCH'
    foreach($key in @('GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_COMMON_DIR','GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_CONFIG','GIT_CONFIG_COUNT','GIT_CONFIG_PARAMETERS','GIT_CONFIG_GLOBAL','GIT_CONFIG_SYSTEM','GIT_SSL_NO_VERIFY','GIT_NAMESPACE')){Need ([string]::IsNullOrEmpty([Environment]::GetEnvironmentVariable($key))) 'GIT_ENV_OVERRIDE'}
    [void](SafePath (LocalPath '.git') $Root $false)
    $ScriptDir=NewDir (LocalPath 'Testing/Scripts') $RunId;$RunDir=NewDir (LocalPath 'Testing/Runs') $RunId;$ReportDir=NewDir (LocalPath 'Testing/Reports') $RunId;$HookDir=NewDir $RunDir 'empty_hooks'
    $Stage='SOURCE_SAVE';Need (-not [string]::IsNullOrWhiteSpace($PSCommandPath) -and $PSCommandPath -match '^[CE]:\\') 'RUN_FROM_SAVED_SCRIPT_REQUIRED'
    $inputPath=SafePath $PSCommandPath ([IO.Path]::GetDirectoryName($PSCommandPath)) $true
    $src=[IO.File]::ReadAllBytes($inputPath);$SourceHash=Sha $src;$SourceCopy=[IO.Path]::Combine($ScriptDir,'a5_batch01_r2.ps1');WriteNew $SourceCopy $src
    $tokens=$null;$errors=$null;[void][Management.Automation.Language.Parser]::ParseFile($SourceCopy,[ref]$tokens,[ref]$errors);Need ($errors.Count -eq 0) 'SAVED_SOURCE_SYNTAX_ERROR'
    WriteJson ([IO.Path]::Combine($ScriptDir,'SOURCE_MANIFEST.json')) ([ordered]@{run_id=$RunId;source_sha256=$SourceHash;source_bytes=$src.Length;governance_main=$Main;original_technical_main=$Technical;prior_run=$PriorRun;candidate_limit=$Result.CANDIDATE_LIMIT;pwsh_sha256=$PwshSha;git_sha256=$GitSha})
    $Stage='TARGETED_R2_TESTS';RunTests;Need ($Tests.Count -eq 12 -and @($Tests|Where-Object {-not $_.passed}).Count -eq 0) 'R2_SYNTHETIC_GATE';$Result.LL_RETEST='SYNTHETIC_CANDIDATE_ONLY'
    $Stage='GOVERNANCE_SYNC';Need ((GitCall 'GIT_VERSION' @('--version')) -ceq 'git version 2.55.0.windows.4') 'GIT_VERSION_MISMATCH'
    Need ((GitCall 'ROOT' @('rev-parse','--show-toplevel')).Replace('/','\') -ieq $Root) 'GIT_ROOT_MISMATCH'
    Need ((GitCall 'BRANCH' @('branch','--show-current')) -ceq 'main') 'LOCAL_BRANCH_NOT_MAIN'
    $origin=GitCall 'ORIGIN' @('remote','get-url','origin');$configured=GitCall 'ORIGIN_CONFIG' @('config','--local','--get','remote.origin.url');Need ($origin -ceq $configured -and $origin -cin @('https://github.com/ccczzzh/CoupleJudge.git','https://github.com/ccczzzh/CoupleJudge')) 'ORIGIN_MISMATCH'
    Need ((GitCall 'TRACKED_CLEAN' @('status','--porcelain','--untracked-files=no')) -ceq '') 'TRACKED_WORKTREE_DIRTY'
    $before=GitCall 'HEAD_BEFORE' @('rev-parse','HEAD');$Result.LOCAL_HEAD_BEFORE=$before;Need ($before -cin @($OldMain,$Main)) 'LOCAL_HEAD_OUTSIDE_APPROVED_PAIR'
    Need ((GitCall 'REMOTE_BEFORE' @('ls-remote','--exit-code','origin','refs/heads/main')) -ceq ($Main+"`trefs/heads/main")) 'REMOTE_MAIN_MISMATCH'
    if($before -cne $Main){
        [void](GitCall 'FETCH_MAIN' @('fetch','--quiet','--no-tags','--no-recurse-submodules','--no-auto-maintenance','origin','refs/heads/main:refs/remotes/origin/main'))
        Need ((GitCall 'FETCHED_REF' @('rev-parse','refs/remotes/origin/main')) -ceq $Main) 'FETCHED_REF_MISMATCH'
        [void](GitCall 'ANCESTOR' @('merge-base','--is-ancestor',$OldMain,$Main))
        $diff=GitCall 'DIFF_SCOPE' @('diff','--name-only','--no-renames',$OldMain,$Main,'--');$names=@($diff -split "`r?`n"|Sort-Object);Need (($names -join '|') -ceq 'docs/LESSONS_LEARNED.md|TODOLIST.md' -or ($names -join '|') -ceq 'TODOLIST.md|docs/LESSONS_LEARNED.md') 'GOV_DIFF_SCOPE_MISMATCH'
        [void](GitCall 'FF_ONLY' @('merge','--quiet','--ff-only','--no-overwrite-ignore',$Main))
    }
    Need ((GitCall 'HEAD_AFTER' @('rev-parse','HEAD')) -ceq $Main) 'LOCAL_HEAD_MISMATCH';$Result.LOCAL_HEAD_AFTER=$Main
    Need ((GitCall 'POST_CLEAN' @('status','--porcelain','--untracked-files=no')) -ceq '') 'POST_SYNC_TRACKED_DIRTY'
    [void](GitCall 'TECHNICAL_ANCESTOR' @('merge-base','--is-ancestor',$Technical,$Main))
    VerifyGov;VerifyRegistry;$Result.GOVERNANCE_BLOBS='10/10 MATCH';$Result.LOCAL_SYNC='PASS_SCOPED';$Result.BASELINE_UPDATE='NO_CHANGE'
    $Stage='PRIOR_R1_EVIDENCE_PIN';$oldBytes=ReadExact $PriorProjection $PriorProjectionSha 26159;$old=StrictJson $oldBytes
    try{$oe=Field $old.Document.RootElement @('evidence');Need ((JString (Field $old.Document.RootElement @('run_id'))) -ceq $PriorRun -and $null -ne $oe -and $oe.GetArrayLength() -eq 2) 'R1_EVIDENCE_IDENTITY_MISMATCH';$oldRows=Field (Field $oe[0] @('projection')) @('rows');Need ($null -ne $oldRows -and $oldRows.GetArrayLength() -eq 94) 'R1_PROJECTION_ROW_COUNT_MISMATCH'}finally{$old.Document.Dispose()}
    $Result.R1_PROJECTION_INTEGRITY='PIN_MATCH_94_ROWS'
    $Stage='HISTORICAL_TWO_REPORTS';foreach($a in $Allow){
        $row=[ordered]@{key=$a.key;raw_sha256=$a.sha;size=$a.size;status='ATTEMPTED';bom=$null;projection=$null}
        $Evidence.Add($row)
        try{
            $bytes=ReadExact $a.path $a.sha $a.size;$row.status='RAW_HASH_MATCH';$z=StrictJson $bytes
            try{
                $row.bom=$z.Bom;$row.json_nodes=$z.Nodes;$row.status='STRICT_JSON_ACCEPTED'
                if($a.key -ceq 'R1_1_INSPECT_FIELDS_REPORT'){$row.projection=ProjectR11 $z.Document.RootElement $true}else{$row.projection=ProjectD4 $z.Document.RootElement}
                $row.status='CANDIDATE_PROJECTION_PREPARED'
            }finally{$z.Document.Dispose()}
        }catch{$row.status='BLOCKED';$row.error_type=$_.Exception.GetType().Name;throw}
    }
    Need ($Evidence.Count -eq 2 -and @($Evidence|Where-Object {$_.status -ceq 'CANDIDATE_PROJECTION_PREPARED'}).Count -eq 2) 'REPORT_PROJECTION_GATE'
    # Actual D4 schema has not been independently inspected. Even a recognized
    # candidate shape is not enough for acceptance; retain explicit review gate.
    $Result.FINAL_GATE='BLOCKED_PENDING_D4_SCHEMA_REVIEW';$Result.LL_RETEST='ACTUAL_CANDIDATE_PROJECTION_PENDING_REVIEW';$Result.NEXT_ACTION='INDEPENDENT_REVIEW_OF_REDACTED_D4_STRUCTURE';$ExitCode=1
}catch{
    $Result.FINAL_GATE='BLOCKED';$Result.FAILURE_STAGE=$Stage;$Result.ERROR_TYPE=$_.Exception.GetType().Name
    $m=$_.Exception.Message;if($m -cmatch '^[A-Z][A-Z0-9_]{2,100}$'){$Result.ERROR_CODE=$m}else{$Result.ERROR_CODE='REDACTED_EXCEPTION'}
    $Result.NEXT_ACTION='REVIEW_FAILURE_BEFORE_RETRY';$ExitCode=1
}finally{
    # Recheck every actually read exact path even after parsing failure.
    try{foreach($r in $ReadPins){$p=SafePath (LocalPath $r.path) $Root $true;$b=[IO.File]::ReadAllBytes($p);if($b.Length -eq $r.size -and (Sha $b) -ceq $r.sha256){$r.post='MATCH'}else{$r.post='MISMATCH';throw 'HISTORICAL_POST_HASH_MISMATCH'}}
        if($null -ne $SourceCopy){Need ((Sha ([IO.File]::ReadAllBytes((SafePath $SourceCopy $Root $true)))) -ceq $SourceHash) 'SOURCE_POST_HASH_MISMATCH';$Result.SOURCE_INTEGRITY='MATCH'}
        if($null -ne $PwshPath){Need ((Sha ([IO.File]::ReadAllBytes((SafePath $PwshPath ([IO.Path]::GetDirectoryName($PwshPath)) $true)))) -ceq $PwshSha) 'POWERSHELL_POST_HASH_MISMATCH'}
        if($Calls.Count -gt 0){Need ((Sha ([IO.File]::ReadAllBytes((SafePath $Git 'D:\Program Files\Git\cmd' $true)))) -ceq $GitSha) 'GIT_POST_HASH_MISMATCH';Need ((GitCall 'REMOTE_FINAL' @('ls-remote','--exit-code','origin','refs/heads/main')) -ceq ($Main+"`trefs/heads/main")) 'REMOTE_MAIN_DRIFT'}
    }catch{$Result.FINAL_GATE='BLOCKED';$Result.INTEGRITY_ERROR='POSTCHECK_FAILED';$Result.NEXT_ACTION='REVIEW_FAILURE_BEFORE_RETRY';$ExitCode=1}
    $Result.NEW_TESTS_PLANNED=12;$Result.NEW_TESTS_EXECUTED=$Tests.Count;$Result.NEW_TESTS_PASSED=@($Tests|Where-Object {$_.passed}).Count;$Result.NEW_TESTS_FAILED=$Tests.Count-$Result.NEW_TESTS_PASSED;$Result.NEW_TESTS_NOT_EXECUTED=12-$Tests.Count
    $Result.GIT_CALLS=$Calls.Count;$Result.HISTORICAL_REPORTS_ATTEMPTED=$Evidence.Count;$Result.HISTORICAL_POSTCHECKS=@($ReadPins|Where-Object {$_.post -ceq 'MATCH'}).Count;$Result.SOURCE_SHA256=$SourceHash
    if($null -ne $ReportDir){try{
        WriteJson ([IO.Path]::Combine($ReportDir,'R2_TARGETED_TESTS.json')) $Tests.ToArray()
        WriteJson ([IO.Path]::Combine($ReportDir,'GOVERNANCE_BLOBS.json')) $Gov.ToArray()
        WriteJson ([IO.Path]::Combine($ReportDir,'GIT_CALLS.json')) $Calls.ToArray()
        WriteJson ([IO.Path]::Combine($ReportDir,'EXACT_READ_POSTCHECKS.json')) $ReadPins.ToArray()
        WriteJson ([IO.Path]::Combine($ReportDir,'HISTORICAL_EVIDENCE_REVIEW_R2_CANDIDATE.json')) ([ordered]@{run_id=$RunId;prior_projection_sha256=$PriorProjectionSha;prior_rows=94;prior_evidence_not_overwritten=$true;evidence=$Evidence.ToArray();historical_semantics_newly_accepted=0;other_14_accessed=$false;full_configuration_established=$false;historical_equivalence_established=$false;release_gate='V1_NO_GO'})
        $Result.FINAL_REPORT_PATH=[IO.Path]::Combine($ReportDir,'FINAL_REPORT.json');WriteJson $Result.FINAL_REPORT_PATH $Result
    }catch{$Result.FINAL_GATE='BLOCKED';$Result.REPORT_WRITE_OR_READBACK='FAIL';$ExitCode=1}}
    $esc=[char]27;$header='===== CJ A.5 BATCH01 R2 CANDIDATE FINAL REPORT ====='
    if($Host.UI.SupportsVirtualTerminal -and -not [Console]::IsOutputRedirected){Write-Host ($esc.ToString()+'[1;38;2;0;160;210m'+$header+$esc.ToString()+'[0m')}else{Write-Host $header -ForegroundColor Cyan}
    Write-Output (ConvertTo-Json -InputObject $Result -Depth 20)
}
exit $ExitCode
