# 之间 · BTWN / CoupleJudge — 2026-11-25 收工交接

日期：2026-11-25（Europe/London，晚间收工）  
仓库：ccczzzh/CoupleJudge · main  
最新实测：**B4.9B6B-R1 PASS**  
下一步：**B4.9B6C-R1 PENDING（脚本已交付，未收到执行结果）**  
正式发行：**G02_S2_P0_OPEN | F5C2_READ_TIMING_RISK_OPEN（正式关闭待审核） | V1_NO_GO**  
整体工程开发估算：**约 86%**（含本地候选成果，非 main 合并率或上线概率）。详见 [最新 TODO](../TODOLIST.md)。

## 1. 今日成果（按技术里程碑）

证据来自用户当天 Windows PowerShell 运行输出及对应候选测试；本次仅将交接与任务文档写入 main，不是业务源码合并，不是独立复跑或生产验收。

| 阶段 | 已完成的候选工作及实测证据 | 剩余边界 |
|---|---|---|
| B4.1–3 | 源码恢复及审查；SQLite/MySQL Alembic 0001–0009、MySQL 历史迁移修正、隔离备份恢复、受控 0009 CLI | 正式库迁移未执行；故障注入恢复覆盖有限 |
| B4.4 | F02 绑定统一锁、9 类业务写入、G01 申请/拒绝/撤销/接受/安全退出、首次及终态重试认证 | 合成微信证明；生产未接入 |
| B4.5–6 | Safe Send worker bridge、真实 Main 默认拒绝、12 私密 GET + 9 私密业务写入 + 5 账户/邀请 + 4 解绑写入 = 30 路由；读锁持有至 ASGI 发送、提交后重检、撤销/重绑后抑制旧响应 | 不代表客户端实际接收截止 |
| B4.7-R1 | 实际 Main 全 30 路由连续业务链 PASS；并发首次解绑/重试 exactly-once；双方竞争单赢家；终态回执持锁阻止重绑 | 合成用户及微信；非穷尽调度测试 |
| B4.8A/B | 独立 Supervisor 发送租约、忽略取消/事件循环卡死强制终止；真实 MySQL start/第二 body 持锁 1205、子进程死亡后解绑/404；受监督 Uvicorn、禁止直接 Main、父进程死亡保护 | 生产 Supervisor 未安装；正式 Docker/TLS 待验收；单 Worker 候选 |
| B4.9A | 真实 TCP 诊断：解绑后新请求 404；复现解绑前已缓存的响应在解绑后抵达客户端 | 诊断完成，不是安全门禁 PASS；不能撤回已发出的数据 |
| B4.9B1/2 | origin 全局 no-store 实际 MySQL/TCP PASS；Nginx 禁缓存、缓冲、自动重试及鉴权/幂等键转发通过独立容器 fixture | 正式代理及完整部署链未验证 |
| B4.9B3A-R2 | 锁内关系标识 ID/version/status；客户端 Privacy Manager、严格 Header、代数及旧查询保护；真实 MySQL TCP 初步协议 PASS | R1 前置 SHA 常量笔误，R2 修复，不降低安全断言 |
| B4.9B3B | API Client/Session/微信登录接入；关系探测、旧 401 不清除新会话、禁止跨会话重试、暂停限制、幂等键、旧终态回执保护 | 模拟 Taro 接口 |
| B4.9B4 | 8 个实际页面接入生命周期/隐私代数、卸载旧页面、旧确认/后续写入拦截；前台独立 15 秒关系轮询、通用邀请提示 | 模拟 React/Taro；真实设备未测试 |
| B4.9B5 | Profile 自助解绑 UI；五种操作、fresh wx.login、幂等键、最终页面有效性检查；模拟组件及 API 回归 PASS | 真机及真实微信未测试 |
| B4.9B6A-R2 | 真实 TypeScript 5.9.3 项目检查退出 0、Taro 4.3.0 构建退出 0、9 页及本地测试 endpoint 验证；显式 types / skipLibCheck、删除未用配置参数；复用依赖 | 第三方声明内部检查跳过；touristappid/127.0.0.1 测试包不可发布 |
| **B4.9B6B-R1** | **实际 TS Service + Node TCP adapter + 受监督 Uvicorn + MySQL：非终态、终态、重试及重绑拒绝 Header；五种解绑真实 HTTP；获知解绑后延迟 TCP 响应丢弃，退出 0** | 模拟 Taro/微信/存储；真实 UI 清理、真实微信、外部网络均 false |
| B4.9B6C-R1 | HTTPS 联合部署测试脚本已交付 | **未运行；Docker 镜像、完整 MySQL/Nginx/TLS 链路不可提前记 PASS** |

## 2. 用户确认的安全原则（B4.9A 后）

解绑成功后服务器不得再授权旧情侣关系的新私密读取、写入或新的私密响应发送；正常客户端获知解绑后清除旧关系数据并拒绝过时响应。不承诺撤回解绑前已经离开服务器控制范围的数据，也不保证擦除恶意客户端、用户已复制内容或外部网络缓存。15 秒前台轮询不是即时跨设备通知。该标准已在聊天确认，仍需 B4.9B7 归档及正式审核关闭 P0；不是放宽到允许新的未授权访问。

## 3. 明天开机第一步（2026-11-26）

**执行 B4.9B6C-R1，不重跑 B4.9B6A/B，不重新复制 node_modules。**

- 先打开 [CJ-STD-001](standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md) 和 [TODO](../TODOLIST.md)。Windows 根目录为 `E:\Code\Unity Hub\Code\CoupleJudge`。确认 Docker Desktop Linux engine 已运行，旧测试容器无残留，候选及脚本 hash 一致，无正式数据库环境变量。若有不一致，STOP，不强制清理、不 reset。
- 从今日聊天最后一条 B4.9B6C 回复下载（如尚未下载）`b4_9b6c_https_r1.py`，存到 `Development\Patches`。预期 SHA256：`CDF7E286E4B37C9D31BFBEBCE8BC826028FA2056DDEF8AF67341AB392BE9CA97`。若文件缺失，先恢复原脚本并核验，不根据文件名猜内容。
- 执行此前交付的完整 B4.9B6C PowerShell。该步骤构建隔离 Linux Backend 镜像，复用已验证候选 Nginx，使用一次性 MySQL/测试迁移及短期本地证书；不访问生产库、不修改正式源码。
- 期待 `PASS: B4_9B6C_LOCAL_HTTPS_DEPLOYMENT_GATE`、`PASS: B4_9B6C_R1_LOCAL_RUNTIME_GATE`、退出码 0、测试容器和网络清理。失败保存日志与结果 JSON，定位问题后再重试；不放宽证书验证/权限断言。
- 本地自签证书仅用于验证本地 HTTPS；公网正式域名、真实微信、双设备均仍未验收。

## 4. 可恢复的本地检查点（相对上述根目录）

| 类别 | 路径/标识 |
|---|---|
| Backend/前端协议候选 | Development/Stage/B4_9B3A_PROTOCOL_R2_20261125_223731_1860ad59 |
| 最终候选前端及 Backend | Development/Stage/B4_9B5_UNLINK_UI_R1_20261125_225009_f9078e24 |
| B4.9B5 fixture 证据 | Testing/Runs/B4_9B5_UNLINK_UI_R1_20261125_225009_f9078e24 |
| 真实前端构建目录 | Testing/Runs/B4_9B6A_TARO_BUILD_R1_20261125_225159_e49c392f/frontend |
| R2 构建证据 | Testing/Runs/B4_9B6A_TARO_BUILD_R1_20261125_225159_e49c392f/Resume_R2_20261125_231350_d17c13c2 |
| 最新 TCP 联合验收 | Testing/Runs/B4_9B6B_WIRE_R1_20261125_231645_83916462 |
| Nginx 候选 | Development/Stage/B4_9B2_PROXY_R1_20261125_222951_768c337f |
| 原前端源码审查包 | Development/Review/B4_9B345_FRONTEND_REVIEW_20261125_223127.zip；31 文件；SHA256 BA740FB28DA0C75FEED62D0B968B397E36BC181A1AA91DA4BB7591280966507E |
| Nginx 测试镜像 | sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3 |

最新 B4.9B6B 标记：`PASS: MYSQL_REAL_TCP_NONTERMINAL_UNLINK_HEADERS_CREATE_REJECT_CANCEL_PENDING`；`PASS: MYSQL_REAL_TCP_TERMINAL_UNBOUND_HEADERS_REPLAY_AND_REBIND_DENIAL`；`PASS: REAL_CLIENT_SERVICE_ALL_FIVE_UNLINK_ACTIONS_OVER_TCP`；`PASS: REAL_CLIENT_SERVICE_DELAYED_TCP_RESPONSE_REJECTED_AFTER_OBSERVED_UNLINK`；`PASS: B4_9B6B_REAL_TCP_WIRE_GATE`；`PASS: B4_9B6B_R1_LOCAL_RUNTIME_GATE`；退出 0。result JSON 中 container_removed/source_unchanged/candidate_unchanged/build_unchanged 为 true，client_ui_cleanup_tested/live_wechat_tested/external_network_tested/production_migration_applied 为 false。

原有 Python 3.11、Temp venv site-packages 与 MySQL driver vendor 仍是测试依赖，不要删除或搬迁。新证据/补丁保存在 E 盘；本次未读取或修改本机文件系统。GitHub 文档同步不等于本机 git pull。保留旧报告、哈希和构建产物，不提交用户数据、凭证、私钥或 node_modules。

## 5. 明天后续优先级

1. B4.9B6C 完整本地 Docker/Nginx/HTTPS 验收。
2. B4.9B6D 真机双账号（Android/iOS 如可用）及真实微信身份交换：合法测试 AppID/测试域名与 HTTPS；解绑双方、拒绝/撤销、暂停、安全退出、ACK 丢失、过时响应、隐藏/恢复、退出/重绑和全部八页数据清理，证明获知解绑后的行为。注意测试包不能直接发布。
3. B4.9B7 隐私边界及证据归档；独立复审 P0，不自动关闭。B4.10 最终候选整体回归、全量安全与部署/迁移审核、依赖锁定、单 worker/负载/故障/代理路径检查；获批准后才可合并业务源码。
4. 保留 G02 账户注销、G03 本人导出、G04 删除/匿名化/留存、G05 政策告知、18766 弱网双 POST、生产迁移备份恢复、运维、微信审核和 RC/GO-NO-GO 等全局 V1 发布工作。

## 6. 新对话开场白

> 继续 CoupleJudge。先读 main 的 TODOLIST.md 和 docs/BTWN_V1_0_Daily_Handover_2026-11-25.md。最新 B4.9B6B-R1 实测 PASS，B4.9B6C-R1 已交付未执行，先运行它；不要重复 Taro 构建/复制依赖。E 盘按 CJ-STD-001，保留候选与证据，禁止生产 DB/未经批准的业务合并或部署。G02_S2_P0_OPEN、V1_NO_GO。

**结论：候选 Backend 与前端协议/构建有显著进展，正式 main 代码和生产环境未安装候选。下次从 B4.9B6C-R1 开始。**
