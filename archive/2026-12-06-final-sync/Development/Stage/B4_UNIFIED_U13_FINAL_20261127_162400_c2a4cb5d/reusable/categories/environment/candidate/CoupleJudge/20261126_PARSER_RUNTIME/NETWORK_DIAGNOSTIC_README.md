# Windows 局域网服务只读预检（v0.1 candidate）
[Test-LocalService.ps1](Test-LocalService.ps1) 由当晚已执行的 PowerShell 排查命令参数化而来，包装脚本未独立运行验证。Windows PowerShell 5.1+ / NetTCPIP；无需安装依赖，视本机权限而定。许可随目标项目审核。
```powershell
.\Test-LocalService.ps1 -Port 8000 -TargetHost 192.0.2.10 -HealthUri 'http://127.0.0.1:8000/health'
```
示例 IP 为文档占位，替换为自己的测试机器地址。脚本列本机 IP/监听 PID，检查 TCP 与可选只读健康 GET，仅输出 HTTP 状态、不输出响应正文；不启动服务、不修改防火墙、配置、数据库，不跳过 TLS。仅对有授权的目标执行；日志含网络拓扑，分享前脱敏。命令成功结束不等于各项 PASS。
诊断顺序：域名策略拒绝→IP/监听端口→TCP→HTTP health→真实认证→业务数据。两 TCP 失败且无监听，优先恢复已有启动器；localhost 成功但 LAN 失败，核对绑定及防火墙；health OK 不证明登录或 DB 业务正常。
适用本地 API、游戏服务器、多人联机调试及开发设备。原命令实测定位 8000 未监听，恢复后双 health 200、登录及业务恢复；包装版未测试。测试建议：本地临时服务监听/停止、仅 loopback 与 LAN 两种绑定、HTTPS 证书错误和无效 URL。
