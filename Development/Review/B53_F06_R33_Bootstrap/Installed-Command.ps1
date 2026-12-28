# Installation contract: store this literal command in the existing protected
# host configuration outside the candidate. Use the registered absolute pwsh.exe
# in a clean environment with -NoProfile -NonInteractive -EncodedCommand
# (UTF-16LE base64 of this text). Never load this command from a build output.
# R33Trust/approved.json comes from trusted provisioning: BuilderSpki (DER SPKI
# base64), Candidate, Tree, Recipe, Toolchain and ManifestHash (upper SHA-256).
# The trust directory and its ancestors must be controlled by the installer.
# Production start is this command, not -File Start-VerifiedIssuer.ps1.
$ErrorActionPreference='Stop'
$installRoot='C:\Program Files\BTWN'
$verifier=[IO.File]::ReadAllBytes([IO.Path]::Combine($installRoot,'R33Trust','Verify-Launcher.ps1'))
if([Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($verifier)) -cne 'C39AD2CC3CCBDF4C8D2D2A18B3D1ED44ABB4915A07DAC7076932D714C9F3C3B9'){
    throw 'external bootstrap digest rejected'
}
$verify=[scriptblock]::Create([Text.UTF8Encoding]::new($false,$true).GetString($verifier))
$approvedLauncher=& $verify $installRoot
if($approvedLauncher -isnot [scriptblock]){throw 'invalid bootstrap result'}
& $approvedLauncher
exit $LASTEXITCODE
