param(
    [Parameter(Mandatory)]
    [string]$Root
)

$ErrorActionPreference = 'Stop'
$Build = Join-Path $Root 'Testing\Runs\pr75-isolated-fba4cd9c4a2d474b\build-a'
$Dotnet = 'C:\Program Files\dotnet'

$Artifacts = [ordered]@{
    'statement.json' = 'D9B0275B260FF428E9464EAD09CE2D7DCEB9BF76AF75BD4B2DBD641A77A29A3F'
    'toolchain.json' = '1FEF8F8CE49B9721B4A6DC02E6B858B5009FE031448A56349C96C8BBACC31737'
    'Start-VerifiedIssuer.ps1' = '56C89A3750F3A3A609745DA73157B871D1E0CF276D684953CE46EE606E32F094'
    'issuer/issuer.exe' = '888B468517B0244F6D0C410D45C0264376E19AA81E86D241D5C573BF1C01F000'
    'observer/observer.exe' = '205E1CDF1BCA80C98A2A9C2AE6587355FFE5319B159DBA3209A13DF654244B39'
    'controller/controller.exe' = '5F1E6D5477124005DF0EDB1CA1EC7C6FD0184E7371357B3774BC1318C671C421'
}

$Tools = [ordered]@{
    'dotnet.exe' = '21A46F1E5235CF4E844B9DE5429F0E198B9C97A41F0503A66442F1D639CA3EE6'
    'sdk/10.0.401/Roslyn/bincore/csc.dll' = '89C788F615634094CC441593D167D9FBA9A9F049A5D1DDEA87D4FDE222D6F42C'
    'sdk/10.0.401/Roslyn/bincore/Microsoft.CodeAnalysis.CSharp.dll' = '12B0428203FAAE6555858D2FF856CEF7450D2764CF00C57E7516587A04885870'
    'sdk/10.0.401/Roslyn/bincore/Microsoft.CodeAnalysis.dll' = '03B3AB9D73D477D259FBC0AE167DD8CAF4775C3C8688F1FDC5E0D3603255C3F4'
    'sdk/10.0.401/MSBuild.dll' = '22F7B95C5CC1E7287A9D561A0E88719C4D545C5F3892E3E6501051F5ABCBE147'
    'sdk/10.0.401/Microsoft.NET.HostModel.dll' = '12D47F9D197D8671854C031649690A75FA4823F201F88528C62F7200B6653E8A'
    'packs/Microsoft.NETCore.App.Host.win-x64/10.0.12/runtimes/win-x64/native/apphost.exe' = '0649F1BEBACEF4F17B6694201ABC6DDE152C333468D2314B4F7104D34D70C7AA'
}

function Check-Bytes {
    param($Base, $Entries, $Category)

    foreach ($Entry in $Entries.GetEnumerator()) {
        $Path = Join-Path $Base $Entry.Key
        $Actual = ''
        $State = 'MISSING'

        try {
            $Item = Get-Item -LiteralPath $Path -Force

            if ($Item.PSIsContainer) {
                throw 'NOT_A_FILE'
            }

            $Node = $Item
            while ($null -ne $Node) {
                if ($Node.Attributes -band [IO.FileAttributes]::ReparsePoint) {
                    throw 'REPARSE_POINT'
                }
                $Node = if ($Node.PSIsContainer) {
                    $Node.Parent
                } else {
                    $Node.Directory
                }
            }

            $Actual = (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash

            $State = if ($Actual -ceq $Entry.Value) {
                'MATCH'
            } else {
                'MISMATCH'
            }
        }
        catch {
            $State = 'UNAVAILABLE_OR_UNSAFE'
        }

        [pscustomobject]@{
            Category = $Category
            File = $Entry.Key
            Expected = $Entry.Value
            Actual = $Actual
            Status = $State
        }
    }
}

$Results = @(
    Check-Bytes $Build $Artifacts 'ARTIFACT'
    Check-Bytes $Dotnet $Tools 'TOOLCHAIN'
)

$Matches = @($Results | Where-Object Status -eq 'MATCH').Count
$Gate = if ($Matches -eq 13 -and $Results.Count -eq 13) {
    'PASS_SCOPED'
} else {
    'BLOCKED'
}

[ordered]@{
    Candidate = '0aba977789a7cc1e876374dd772050cd325e9daa'
    ArtifactMatches = @($Results | Where-Object {
        $_.Category -eq 'ARTIFACT' -and $_.Status -eq 'MATCH'
    }).Count
    ToolchainMatches = @($Results | Where-Object {
        $_.Category -eq 'TOOLCHAIN' -and $_.Status -eq 'MATCH'
    }).Count
    TotalMatches = $Matches
    TotalChecks = $Results.Count
    Status = $Gate
    Checks = $Results
} | ConvertTo-Json -Depth 6

if ($Gate -ne 'PASS_SCOPED') {
    exit 1
}

exit 0