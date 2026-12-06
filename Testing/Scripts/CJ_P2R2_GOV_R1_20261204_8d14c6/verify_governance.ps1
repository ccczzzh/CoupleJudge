$ErrorActionPreference='Stop'
$root='E:\Code\Unity Hub\Code\CoupleJudge'
$run='Testing/Runs/CJ_P2R2_GOV_R1_20261204_8d14c6'
function Check-Path([string]$relative) {
 if($relative -match '[:\\]' -or $relative.StartsWith('/') -or $relative -match '(^|/)\.\.?(/|$)' -or $relative -match '[*?]'){throw 'UNSAFE_RELATIVE_PATH'}
 $cur=Get-Item -LiteralPath $root
 while($null -ne $cur){if($cur.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'REPARSE_ROOT'};$cur=$cur.Parent}
 $current=$root
 foreach($part in $relative.Split('/')){
  if([string]::IsNullOrEmpty($part) -or $part.EndsWith('.') -or $part.EndsWith(' ')){throw 'UNSAFE_SEGMENT'}
  $current=Join-Path $current $part
  if(Test-Path -LiteralPath $current){if((Get-Item -LiteralPath $current).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'REPARSE_PATH'}}
 }
 if(-not [IO.Path]::GetFullPath($current).StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'OUTSIDE_ROOT'}
 return $current
}
function Hash([byte[]]$bytes){$sha=[Security.Cryptography.SHA256]::Create();try{return ([BitConverter]::ToString($sha.ComputeHash($bytes))).Replace('-','').ToLowerInvariant()}finally{$sha.Dispose()}}
function Save-New([string]$relative,[string]$text){
 $dest=Check-Path $relative
 $bytes=[Text.UTF8Encoding]::new($false).GetBytes($text)
 $f=[IO.File]::Open($dest,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
 try{$f.Write($bytes,0,$bytes.Length)}finally{$f.Dispose()}
 if([IO.File]::ReadAllText($dest)-cne $text){throw 'WRITE_READBACK_MISMATCH'}
}
$allow=@(
 @{key='CJ_L3_P2_R2_PREFLIGHT_REPORT';path='Testing/Reports/CJ_L3P2_R2_PREFLIGHT_f66dedf02149409284fa22f6a57a1255/FINAL_REPORT.json';hash='ea408916937504aa179f4a3b7e8929c0faaabd9a041e9819f3378d23094623c9'},
 @{key='CJ_L3_P2_R2_PREFLIGHT_LL_DRAFT';path='Testing/Reports/CJ_L3P2_R2_PREFLIGHT_f66dedf02149409284fa22f6a57a1255/LL_ENTRY_DRAFT.txt';hash='ca12278c1f2f3e029b3180e8aeb85fa2dc89758d4d75c38630cd87c7c0f1d23a'},
 @{key='CJ_L3_P2_R2_SYNC_REPORT';path='Testing/Reports/CJ_L3P2_R2_SYNC_2c9f88c421824f28b777995e8d8f436f/FINAL_REPORT.json';hash='7c4cf2a3fa0d760cc7ca40928ed8d45713d66f8209b04a496c7f957d81191035'}
)
$runPath=Check-Path $run
if(Test-Path -LiteralPath $runPath){throw 'RUN_EXISTS'}
[IO.Directory]::CreateDirectory($runPath)|Out-Null
Save-New ($run+'/ALLOWLIST.json') ($allow|ConvertTo-Json -Depth 5)
$rows=@()
foreach($entry in $allow){
 $path=Check-Path $entry.path
 $first=[IO.File]::ReadAllBytes($path)
 $firstHash=Hash $first
 $path=Check-Path $entry.path
 $second=[IO.File]::ReadAllBytes($path)
 $secondHash=Hash $second
 if($firstHash -cne $entry.hash -or $secondHash -cne $entry.hash -or $first.Length -ne $second.Length){throw ('EVIDENCE_MISMATCH:'+ $entry.key)}
 $rows+= [ordered]@{key=$entry.key;path=$entry.path;size=$first.Length;sha256=$firstHash;second_sha256=$secondHash;readback='MATCH';provenance='Owner explicitly named files; expected hashes from preserved prior chat/report references';reparse_check='PASS_SCOPED'}
}
$result=[ordered]@{status='PASS_SCOPED_THREE_FILES';original_reviewed_main='1d3dbb63d88f4ce8c2c559178567f785d558199c';governance_main='4cd0bf4866561021882f3c8f5a651b97ad7a50e0';script=$PSCommandPath;source_sha256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLowerInvariant();method='CJ-P2R2-GOV-EVIDENCE-1';powershell=$PSVersionTable.PSVersion.ToString();records=$rows;limitations='Finite point-in-time path checks; no historical traversal audit or candidate test acceptance';tests_executed=0;release_gate='V1_NO_GO'}
Save-New ($run+'/EVIDENCE_VERIFICATION.json') ($result|ConvertTo-Json -Depth 8)
$result|ConvertTo-Json -Depth 8
exit 0
