param([Parameter(Mandatory)][string]$InstallRoot)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'

# Executed from bytes pinned in the installed command. R33Trust is provisioned
# independently of R33 (role package) and R33Build (generated launcher).
function Read-Snapshot([string]$path,[int]$limit) {
    $f=[IO.File]::Open($path,'Open','Read','Read')
    try {
        if($f.Length -lt 1 -or $f.Length -gt $limit){throw "invalid size: $path"}
        $bytes=[byte[]]::new([int]$f.Length)
        $f.ReadExactly($bytes)
        return ,$bytes
    } finally {$f.Dispose()}
}
function Digest([byte[]]$bytes) {
    [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes))
}
function Field([Text.Json.JsonElement]$obj,[string]$name) {
    $found=$false
    foreach($pair in $obj.EnumerateObject()){
        if($pair.Name -ceq $name){
            if($found){throw "duplicate field: $name"}
            $value=$pair.Value
            $found=$true
        }
    }
    if(!$found){throw "missing field: $name"}
    return $value
}
function Pin([Text.Json.JsonElement]$obj,[string]$name,[string]$pattern) {
    $value=(Field $obj $name).GetString()
    if($null -eq $value -or $value -cnotmatch $pattern){throw "invalid pin: $name"}
    return $value
}
$utf8=[Text.UTF8Encoding]::new($false,$true)
$hashPattern='\A[0-9A-F]{64}\z'
$oidPattern='\A[0-9a-f]{40}\z'
$anchorBytes=Read-Snapshot (Join-Path $InstallRoot 'R33Trust/approved.json') 16384
$manifestBytes=Read-Snapshot (Join-Path $InstallRoot 'R33/manifest.json') 4194304
$anchorDoc=[Text.Json.JsonDocument]::Parse($utf8.GetString($anchorBytes))
try {
    $anchor=$anchorDoc.RootElement
    if((Digest $manifestBytes) -cne (Pin $anchor 'ManifestHash' $hashPattern)){throw 'unapproved manifest'}
    $manifestDoc=[Text.Json.JsonDocument]::Parse($utf8.GetString($manifestBytes))
    try {
        $manifest=$manifestDoc.RootElement
        $proof=Field $manifest 'Build'
        $statement=(Field $proof 'Statement').GetBytesFromBase64()
        $signature=(Field $proof 'Signature').GetBytesFromBase64()
        $key=(Field $anchor 'BuilderSpki').GetBytesFromBase64()
        $signer=[Security.Cryptography.ECDsa]::Create()
        try {
            $used=0
            $signer.ImportSubjectPublicKeyInfo($key,[ref]$used)
            if($used -ne $key.Length -or $signer.ExportParameters($false).Curve.Oid.Value -cne '1.2.840.10045.3.1.7' -or
                !$signer.VerifyData($statement,$signature,[Security.Cryptography.HashAlgorithmName]::SHA256)){
                throw 'builder signature rejected'
            }
        } finally {$signer.Dispose()}
        $buildDoc=[Text.Json.JsonDocument]::Parse($utf8.GetString($statement))
        try {
            $build=$buildDoc.RootElement
            foreach($name in @('Candidate','Tree','Recipe','Toolchain')){
                $format=if($name -in @('Candidate','Tree')){$oidPattern}else{$hashPattern}
                if((Pin $build $name $format) -cne (Pin $anchor $name $format)){throw "unapproved build: $name"}
            }
            if((Field $build 'Sdk').GetString() -cne '10.0.401' -or
                (Field $build 'Runtime').GetString() -cne '10.0.12' -or
                (Field $build 'Target').GetString() -cne 'win-x64'){throw 'unsupported build tools or target'}
            $sources=Field $manifest 'SourceHashes'
            if((Field $manifest 'Candidate').GetString() -cne (Field $build 'Candidate').GetString() -or
                (Field $manifest 'CandidateTree').GetString() -cne (Field $build 'Tree').GetString() -or
                (Field $sources 'Development/Review/B53_F06_R33/Build-Roles.ps1').GetString() -cne (Field $build 'Recipe').GetString()){
                throw 'manifest source binding'
            }
            $images=Field $build 'Images'
            $releaseImages=Field $manifest 'Images'
            if(@($images.EnumerateObject()).Count -ne 3 -or @($releaseImages.EnumerateObject()).Count -ne 3){throw 'role set'}
            foreach($role in @('issuer.exe','observer.exe','controller.exe')){
                if((Pin $images $role $hashPattern) -cne (Pin $releaseImages $role $hashPattern)){throw 'role build binding'}
            }
            $launcher=Read-Snapshot (Join-Path $InstallRoot 'R33Build/Start-VerifiedIssuer.ps1') 4194304
            if((Digest $launcher) -cne (Pin $build 'Launcher' $hashPattern)){throw 'launcher digest rejected'}
            # Return code parsed from this exact snapshot. The entry never
            # resolves the candidate path again, including after replacement.
            return [scriptblock]::Create($utf8.GetString($launcher))
        } finally {$buildDoc.Dispose()}
    } finally {$manifestDoc.Dispose()}
} finally {$anchorDoc.Dispose()}
