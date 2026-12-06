# B4.9B6D-B3-R3 / WeChat LAN probe — validation record

Date: 2026-11-26. User-reported Windows PowerShell 5.1 / two real phones. **PASS: B4_9B6D_B3_R3_LAN_CONNECTIVITY**, exit 0; both real WeChat mini-program pages displayed WX LAN PASS. Temporary firewall rule removed. This validates LAN HTTP GET to a diagnostic endpoint only, not HTTPS, live login, business data, device UI privacy cleanup, public domain, production deployment or a standalone reusable tool.

R1: firewall creation denied; misleading PASS, invalid. R2: PowerShell multiline cast parser failure, no execution. R3: independent principal construction, splatted firewall rule with explicit ErrorAction Stop, verification and finally cleanup; binding to selected IPv4, two phone IPs, specific Python executable, TCP port, interface and Public profile; application rejects all other peers and paths; no database or credentials. Browser and actual wx.request passed. Only redacted/adapted reference snippets are archived, not original private addresses or AppID. Parameterized adaptations require separate testing.

See [LAN server reference](lan-probe-r3-reference.ps1) and [WeChat probe reference](../../../../testing/candidate/CoupleJudge/B4_9B6D_WX_PROBE/README.md). No HTTP login or private data. G02_S2_P0_OPEN; V1_NO_GO.
