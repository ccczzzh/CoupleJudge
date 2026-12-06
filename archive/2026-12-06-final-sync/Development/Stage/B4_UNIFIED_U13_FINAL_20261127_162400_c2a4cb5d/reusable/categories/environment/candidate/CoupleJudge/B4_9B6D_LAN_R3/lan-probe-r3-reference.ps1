# R3-derived reference. Parameterized adaptation, NOT independently tested.
param(
    [Parameter(Mandatory=$true)][string]$LocalIPv4,
    [Parameter(Mandatory=$true)][string]$PhoneA,
    [Parameter(Mandatory=$true)][string]$PhoneB,
    [Parameter(Mandatory=$true)][string]$Python,
    [ValidateRange(1024,65535)][int]$Port=18068
)
$ErrorActionPreference = "Stop"
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object Security.Principal.WindowsPrincipal($identity)
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw "STOP: administrator required" }
if (!(Test-Path -LiteralPath $Python -PathType Leaf)) { throw "STOP: Python missing" }
$Python = (Resolve-Path -LiteralPath $Python).Path
$adapter = Get-NetIPAddress -AddressFamily IPv4 -IPAddress $LocalIPv4 -ErrorAction Stop
if (@($adapter).Count -ne 1 -or $adapter.PrefixLength -ne 24) { throw "STOP: expected unique /24 adapter" }
$profile = Get-NetConnectionProfile -InterfaceIndex $adapter.InterfaceIndex -ErrorAction Stop
if ($profile.NetworkCategory -ne "Public") { throw "STOP: expected Public profile" }
$ips = @($LocalIPv4,$PhoneA,$PhoneB)
foreach ($s in $ips) {
    $parsed = [System.Net.IPAddress]::Parse($s)
    if ($parsed.AddressFamily -ne [System.Net.Sockets.AddressFamily]::InterNetwork -or $parsed.ToString() -ne $s) { throw "STOP: canonical IPv4 required" }
    $parts = $s.Split(".")
    if (($parts[0..2] -join ".") -ne ($LocalIPv4.Split(".")[0..2] -join ".") -or [int]$parts[3] -eq 0 -or [int]$parts[3] -eq 255) { throw "STOP: different subnet or invalid host" }
}
if (@($ips | Select-Object -Unique).Count -ne 3) { throw "STOP: unique addresses required" }
if (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue) { throw "STOP: existing listener" }
$rule = "BTWN-LAN-PROBE-" + [Guid]::NewGuid().ToString("N")
$code = @'
import sys
import time
from http.server import HTTPServer, BaseHTTPRequestHandler
ip, port, a, b = sys.argv[1:]
allowed = {a, b}
seen = set()
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass
    def setup(self):
        self.request.settimeout(3)
        super().setup()
    def do_GET(self):
        remote = self.client_address[0]
        if remote not in allowed or self.path != "/health":
            self.send_error(403)
            return
        body = b"BTWN LAN TEST PASS"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        self.wfile.flush()
        seen.add(remote)
        print("PASS: PHONE_" + ("A" if remote == a else "B") + "_LAN_CONNECTED", flush=True)
with HTTPServer((ip, int(port)), Handler) as server:
    server.timeout = 1
    deadline = time.monotonic() + 300
    print("READY: http://" + ip + ":" + port + "/health", flush=True)
    while time.monotonic() < deadline and seen != allowed:
        server.handle_request()
sys.exit(0 if seen == allowed else 1)
'@
$firewallParams = @{
    Name=$rule; DisplayName=$rule; Direction="Inbound"; Action="Allow"
    Protocol="TCP"; LocalAddress=$LocalIPv4; LocalPort=$Port
    RemoteAddress=@($PhoneA,$PhoneB); InterfaceAlias=$adapter.InterfaceAlias
    Program=$Python; Profile="Public"; EdgeTraversalPolicy="Block"; ErrorAction="Stop"
}
$exitCode=-1
try {
    New-NetFirewallRule @firewallParams | Out-Null
    $verified = Get-NetFirewallRule -Name $rule -ErrorAction Stop
    if ($verified.Enabled -ne "True" -or $verified.Action -ne "Allow") { throw "STOP: firewall verification failed" }
    $code | & $Python -I -B -u - $LocalIPv4 $Port $PhoneA $PhoneB
    $exitCode=$LASTEXITCODE
}
finally {
    $existing = Get-NetFirewallRule -Name $rule -ErrorAction SilentlyContinue
    if ($existing) { $existing | Remove-NetFirewallRule -ErrorAction Stop }
    if (Get-NetFirewallRule -Name $rule -ErrorAction SilentlyContinue) { throw "STOP: firewall cleanup failed" }
    Write-Host "PASS: TEMP_FIREWALL_RULE_REMOVED"
}
if ($exitCode -ne 0) { throw "STOP: LAN probe incomplete" }
Write-Host "PASS: LAN_CONNECTIVITY"
