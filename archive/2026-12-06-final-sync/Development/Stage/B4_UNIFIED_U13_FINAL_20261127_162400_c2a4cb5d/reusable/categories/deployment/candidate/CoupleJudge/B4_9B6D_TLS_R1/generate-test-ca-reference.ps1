# Parameterized reference; NOT independently tested. Output directory must not exist.
param(
 [Parameter(Mandatory=$true)][string]$OpenSSL,
 [Parameter(Mandatory=$true)][string]$LocalIPv4,
 [Parameter(Mandatory=$true)][string]$OutputDirectory
)
$ErrorActionPreference="Stop"
$addr=[System.Net.IPAddress]::Parse($LocalIPv4)
if ($addr.AddressFamily -ne [System.Net.Sockets.AddressFamily]::InterNetwork -or $addr.ToString() -ne $LocalIPv4) { throw "Canonical IPv4 required" }
$OpenSSL=(Resolve-Path -LiteralPath $OpenSSL).Path
if (Test-Path -LiteralPath $OutputDirectory) { throw "New isolated directory required" }
# Caller must ensure the parent is private and outside Git, or explicitly ignored.
$dir=New-Item -ItemType Directory -Path $OutputDirectory
$nonce=[Guid]::NewGuid().ToString("N").Substring(0,8)
function Invoke-SSL {
 param([string[]]$Arguments)
 & $OpenSSL @Arguments
 if ($LASTEXITCODE -ne 0) { throw "OpenSSL failed" }
}
Push-Location $dir.FullName
try {
 @"
[req]
prompt = no
distinguished_name = dn
x509_extensions = v3_ca
[dn]
CN = Temporary LAN Test CA $nonce
[v3_ca]
basicConstraints = critical, CA:TRUE, pathlen:0
keyUsage = critical, keyCertSign, cRLSign
subjectKeyIdentifier = hash
"@ | Set-Content -LiteralPath ca.cnf -Encoding ASCII
 @"
[req]
prompt = no
distinguished_name = dn
[dn]
CN = $LocalIPv4
[v3_server]
basicConstraints = critical, CA:FALSE
keyUsage = critical, digitalSignature, keyEncipherment
extendedKeyUsage = serverAuth
subjectAltName = IP:$LocalIPv4
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid,issuer
"@ | Set-Content -LiteralPath server.cnf -Encoding ASCII
 Invoke-SSL -Arguments @("req","-x509","-newkey","rsa:3072","-nodes","-sha256","-days","2","-config","ca.cnf","-keyout","ca.key","-out","ca.crt")
 Invoke-SSL -Arguments @("req","-new","-newkey","rsa:2048","-nodes","-sha256","-config","server.cnf","-keyout","server.key","-out","server.csr")
 Invoke-SSL -Arguments @("x509","-req","-in","server.csr","-CA","ca.crt","-CAkey","ca.key","-CAcreateserial","-days","2","-sha256","-extfile","server.cnf","-extensions","v3_server","-out","server.crt")
 Invoke-SSL -Arguments @("verify","-CAfile","ca.crt","-purpose","sslserver","-verify_ip",$LocalIPv4,"server.crt")
 Invoke-SSL -Arguments @("x509","-in","ca.crt","-outform","DER","-out","Test-CA.cer")
 Invoke-SSL -Arguments @("x509","-in","ca.crt","-noout","-fingerprint","-sha256")
 Get-ChildItem -File | Where-Object {$_.Extension -in @(".crt",".cer",".cnf")} | Get-FileHash -Algorithm SHA256 | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath certificate_manifest.json -Encoding UTF8
}
finally {
 try { if (Test-Path -LiteralPath ca.key) { Remove-Item -LiteralPath ca.key -ErrorAction Stop } } finally { Pop-Location }
}
