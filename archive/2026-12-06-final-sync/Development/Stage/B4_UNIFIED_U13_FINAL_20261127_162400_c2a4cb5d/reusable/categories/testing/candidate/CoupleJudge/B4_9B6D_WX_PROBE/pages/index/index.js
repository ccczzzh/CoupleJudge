// Redacted R3 probe reference; replace placeholder with authorized LAN endpoint.
// Diagnostic only. Never send credentials or private data over HTTP.
Page({
  data: { result: "Ready" },
  probe() {
    this.setData({ result: "Testing..." })
    wx.request({
      url: "http://REPLACE_WITH_LAN_IPV4:18068/health",
      method: "GET",
      dataType: "text",
      timeout: 8000,
      success: (res) => {
        const ok = res.statusCode === 200 && res.data === "BTWN LAN TEST PASS"
        this.setData({ result: ok ? "WX LAN PASS" : "FAIL: HTTP " + res.statusCode })
      },
      fail: (err) => { this.setData({ result: "FAIL: " + err.errMsg }) }
    })
  }
})
