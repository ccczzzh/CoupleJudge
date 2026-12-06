# B4.9B6D — private Tailscale HTTPS WeChat diagnostic validation

2026-11-26; user-reported real iPhone and OnePlus Android tests. Windows Tailscale 1.104.6, Running, online, Magic DNS enabled, one certificate domain. Original 443 proxy was already configured; it was not intentionally modified. Separate 8443 /health static diagnostic served tailnet-only. Browser PASS on both phones; foreground Serve stopped before some requests, causing timeouts. Background Serve solved service lifetime. WeChat iPhone initially rejected domain; exact HTTPS hostname and port accepted in mini-program request whitelist, DevTools synced, simulator PASS. User reports both real phones PASS after cache refresh and new preview. Validation assumes security checks remained enabled as instructed; no independent phone inspection. No real login, token, private data, public access, or production readiness validated.

Previous private CA: iPhone wx.request PASS, OnePlus rejected certificate_unknown; not a cross-platform solution. Publicly trusted certificates do not alone satisfy mini-program domain policy.

## Reuse procedure (reference, not a standalone tested tool)
1. Check `tailscale status`, `tailscale serve status`, `tailscale funnel status`; preserve all existing config. Verify access policy limits test devices appropriately; Serve is private to authorized tailnet clients, not necessarily only two devices.
2. Choose an unused HTTPS port, e.g. 8443. Confirm no existing listener/config on that port. `tailscale serve --bg --https=8443 --set-path=/health "text:BTWN HTTPS TEST PASS"`. Verify status is tailnet only, not Funnel. Background mode persists until explicitly stopped.
3. Verify both browsers without certificate bypass, configure exact hostname and port in the correct mini-program's request domain whitelist, refresh DevTools project domains. Keep URL/TLS checking on. Generate a fresh preview; if stale domain rejection persists, clear only the diagnostic mini-program cache if safe and rescan.
4. Test wx.request GET of the exact HTTPS health URL, compare HTTP status and synthetic response body. Do not send credentials to the static diagnostic.
5. On completion remove only the owned diagnostic route: `tailscale serve --bg --https=8443 --set-path=/health off`. Verify Serve/Funnel status and preservation of original routes. Cleanup not yet confirmed as of this record. Never reset all Serve configuration. Remove temporary private CA from both phones and retire server key after local tests. Remove test whitelist entry when no longer required. Certificate transparency may disclose device hostname.
6. Before business testing verify tailnet access policy, exact route ownership and non-public status; isolate new database and backend. No credentials, real hostnames, private IPs or raw logs archived here.

G02_S2_P0_OPEN; V1_NO_GO.
