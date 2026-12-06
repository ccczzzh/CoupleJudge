// Diagnostic candidate: replace URL locally with exact approved private HTTPS endpoint.
// No credentials or private data. Keep domain and TLS checks enabled.
Page({
 data: { result: "Ready" },
 probe() {
   this.setData({result:"Testing..."})
   wx.request({
     url: "https://REPLACE_WITH_AUTHORIZED_HOST:8443/health",
     method: "GET", dataType: "text", timeout: 8000,
     success: r => this.setData({result: r.statusCode === 200 && r.data === "BTWN HTTPS TEST PASS" ? "WX TAILSCALE PASS" : "FAIL: HTTP "+r.statusCode}),
     fail: e => this.setData({result:"FAIL: "+e.errMsg})
   })
 }
})
