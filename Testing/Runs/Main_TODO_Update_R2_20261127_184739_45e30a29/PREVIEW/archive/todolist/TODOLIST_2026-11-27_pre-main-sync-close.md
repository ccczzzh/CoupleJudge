# BTWN / CoupleJudge - Development TODO

Updated: 2026-11-27 (Europe/London).

**B4 unified integration: 11/13 (84.6%).**
**Release: V1_NO_GO | G02_S2_P0_OPEN | F5C2_READ_TIMING_RISK_OPEN.**

The historical overall V1 estimate of approximately 86%
and F01-F12 estimate of approximately 93% are retained
only as historical estimates, not new measurements.

## 1. B4 unified integration

- [x] U01-U05: Environment, dependency and source integration.
- [x] U06: Frontend privacy and runtime validation.
- [x] U07: Backend and isolated MySQL regression.
- [x] U08: TypeScript noEmit, zero diagnostics in validated candidate.
- [x] U09: Frozen WeChat build and private HTTPS test stack.
- [x] U10: Business workflow acceptance.
- [x] U11: Two-device controlled persistence acceptance.
- [ ] U12: Candidate Git integration.
  - [x] U12A: Inventory.
  - [x] U12B-C: Separate candidate worktree and source integration.
  - [x] U12D: Git content verification; documented whitespace exception.
  - [ ] U12E: Handover documentation final review.
  - [ ] U12F: Authorized candidate commit and push.
- [ ] U13: Reusable asset and development-standard archival.

## 2. Next priorities

- Review and save the candidate branch. No main merge or deployment.
- Finish U13, preserving historical scripts and failed audit revisions.
- Investigate U10-BUG-001 simulator identity/role discrepancy.
- Review unbound-state repeated HTTP 404 requests.
- Complete remaining release-grade security and privacy acceptance.
- Maintain all G02-G05 and F5C2 release gates.

## 3. Evidence boundaries

- 89/89 earlier manual checkpoints were user-reported.
- R11 verified 14 completed-case checks and 9 post-exit checks.
- Five decision records and two Love Bank records were retained.
- Current relationship memberships were cleared.
- R11 recommendation digests matched before and after safety exit.
- Earlier reopen checks do not establish cross-run text identity.
- H5, production deployment and final release are outside this PASS.

## 4. 全局 P0 发布阻塞（继承旧 TODO，不因 B4 通过而删除）

### G02-S2 / F5C2 读取与解绑竞态、G01 和 F02 集成

- [ ] 在最终精确版本及正式部署候选独立审查 12 私密 GET、9 私密写、F02、G01 统一锁顺序、事务及响应边界；候选专项已通过，尚未正式安装。
- [ ] 真实传输层故障、断连、慢客户端、连接池、负载/多 worker（若采用）、Supervisor 自身失败及操作系统退出、反向代理/TLS 链路完整验证；明确单 worker 容量与运行约束。
- [ ] 验证真实微信近期身份（历史暂定 120 秒时效需审定）、终态幂等重试、ACK 丢失、撤销 Bearer、跨账户/重绑隔离、申请到期、安全退出；合成范围已经通过，不替代实机。
- [ ] 真机客户端已获知解绑后清理 UI、缓存与旧异步链；前台轮询不是实时跨设备保证，原生弹窗不包含私密标题。禁止把已复制数据描述为可撤回。
- [ ] 独立审核并正式关闭 G02_S2_P0_OPEN / F5C2；在此之前维持 OPEN。

### 正式 MySQL / 迁移 / 备份与恢复

- [ ] 审核最终 MySQL schema、约束、READ COMMITTED、依赖、迁移镜像/CLI 与正式部署方式；0009 启用需单独批准。
- [ ] 真实数据迁移计划（适用时 SQLite → MySQL）、容量、记录数及数据完整性核验、备份恢复、回滚、停写/流量隔离与故障演练；未经批准不访问或修改正式库。
- [ ] 补齐恢复测试覆盖及生产运维流程；现有隔离迁移/备份恢复证据不能替代。

### G02–G05 数据生命周期

- [ ] G02 账户注销（区别于退出登录及解除关系）：近期认证、会话撤销、数据权利、恢复/重登录限制。
- [ ] G03 本人数据导出：最小授权，不泄露伴侣私人评分、反馈或身份秘密。
- [ ] G04 删除/匿名化与留存：共同记录、历史归档、缓存、备份/恢复副本；解绑不等于物理删除。
- [ ] G05 隐私政策、用户协议及真实行为一致，明确保留期限、用途、第三方、微信平台要求及已发送信息不可撤回边界。

### 发行级功能、安全、弱网和运营

- [ ] F01–F12 全链真实双端 E2E，包含反馈保密、IDOR、限流、输入验证、异常及重新绑定。
- [ ] 已知 18766 弱网双 POST 问题：全产品检查 ACK 丢失、断网/重连、重复点击与写入幂等性；解绑专项通过不等于其他写入已关闭。
- [ ] 生产 HTTPS、域名、网络隔离、Secrets 管理、日志脱敏、监控告警、容量、成本及依赖版本锁定。
- [ ] 微信平台资质/备案（适用时）、真实审核、灰度内测、回滚演练、RC 精确哈希、CI、风险签核及最终 GO/NO-GO。全部 P0 闭环前不得发布。



## 5. Evidence and management

- [2026-11-27 handover](docs/BTWN_V1_0_Daily_Handover_2026-11-27.md)
- [2026-11-26 handover](docs/BTWN_V1_0_Daily_Handover_2026-11-26.md)
- [Previous TODO snapshot](archive/todolist/TODOLIST_2026-11-27_pre-B4-unified.md)
- [Archive index](archive/todolist/README.md)
- [CJ-STD-001](docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md)

All local test artifacts remain in their original directories.
Do not commit raw logs, credentials, user data, databases,
private configuration, node_modules or dist.

**Release gate: V1_NO_GO.**
