# Reusable Tools and Code Files

自己的可复用开发工具、代码、算法、测试方法和工程规范。按**用途与方法**分类，而非将多个项目的源码混在一起。仓库为私有资产库，不是 CoupleJudge 正式部署仓库。

## 快速查找

**[完整文件总索引 INDEX.md](INDEX.md)** · **[收录规范 RDC-STD-001](CONTRIBUTING.md) · [版本管理标准 RDC-STD-002](STANDARD.md)** · [CoupleJudge 初始资产清单](CoupleJudge_Reusable_Development_Assets_v1.0.md)

| 分类 | 内容 | 当前 MAIN 参考数 |
|---|---|---:|
| [文件完整性与版本管理](categories/file-integrity/README.md) | SHA256、manifest、差异、隔离工作区与补丁；现阶段待提取通用工具。 | 0 |
| [启动器与环境预检](categories/environment/README.md) | PowerShell、开发环境检查、启动与安全路径。 | 2 |
| [数据库备份、恢复与迁移](categories/database/README.md) | SQLite 在线备份、定时备份、Alembic 迁移、MySQL 目标校验；真实数据不入库。 | 19 |
| [自动化测试与故障注入](categories/testing/README.md) | API、IDOR、并发、弱网、重试、数据库集成及客户端契约。 | 19 |
| [认证、授权与并发安全](categories/security/README.md) | Bearer、会话撤销、授权、幂等、Safe Send、进程监督；候选不等于生产通过。 | 4 |
| [前端与客户端框架](categories/client/README.md) | Taro、React、TypeScript、客户端 API、状态管理、生命周期与构建配置。 | 9 |
| [部署、网络与 HTTPS](categories/deployment/README.md) | Docker、Nginx、TLS、依赖配置；生产凭据不入库。 | 5 |
| [算法与随机选择](categories/algorithms/README.md) | 加权随机、推荐算法及规则测试。 | 3 |
| [业务状态机与事件记录](categories/workflows/README.md) | 决策、确认、修订、事件/统计；领域逻辑只作参考。 | 6 |
| [开发规范与项目管理](categories/project-management/README.md) | TODO、Handover、归档、发布标准、路线图。 | 16 |

## 资产状态

- **reference**：原项目代码，原样保留，需适配。
- **candidate**：隔离候选/实验，不能作为生产已验收工具；B4 候选已按下面的导入索引收录。
- **tools**：经过独立测试、通用化、附使用说明的工具；目前尚未声明任何独立工具通过。
- [sources/CoupleJudge/main](sources/CoupleJudge/main/)：83 个 GitHub 原始文件，已验证 Git blob 一致，按原目录保留；分类副本方便查找，不重复独立维护。

## 未来开发约定

每个项目开发结束或完成可复用里程碑时，将合适的资产按 [收录规范](CONTRIBUTING.md) 上传并更新索引。记录来源、版本、状态、依赖、适用范围及验收；禁止上传真实用户数据、数据库、密钥、未经审查的日志或依赖目录。原项目与历史快照保持不变。当前导入不代表所有代码已通用化，也不影响 CoupleJudge V1 的 NO-GO 状态。

<!-- CJ-B4-IMPORT-BEGIN -->
## B4 候选来源导入

已收录 100 项历史文件（含源码、补丁、历史包与说明），按用途分类；详见 [候选总索引](INDEX.md#couplejudge-b4-候选资产2026-11-25) 与 [SHA256 清单](sources/CoupleJudge/stage/IMPORT_MANIFEST.json)。这些不是已验收独立工具。
<!-- CJ-B4-IMPORT-END -->

## 最新候选验收记录（2026-11-26）

- [B4.9B6C-R1 本地 HTTPS 联合验收 PASS](categories/deployment/candidate/CoupleJudge/B4_20261125/VALIDATION_B4_9B6C_R1_20261126.md)：Docker/Linux/MySQL/Nginx/TLS 隔离实测；真机、外网和生产未验收，仍为 candidate。

## 双设备局域网诊断（2026-11-26）

- [R3 验收及脱敏 PowerShell 参考](categories/environment/candidate/CoupleJudge/B4_9B6D_LAN_R3/VALIDATION.md)：两台手机真实微信 HTTP GET PASS，清理通过；参数化参考尚未独立验收。
- [微信 wx.request 诊断项目](categories/testing/candidate/CoupleJudge/B4_9B6D_WX_PROBE/README.md)：无身份或私密数据；HTTPS、真实登录和生产仍未验收。

- [B4.9B6D 临时 CA 与双设备 HTTPS 诊断候选](categories/deployment/candidate/CoupleJudge/B4_9B6D_TLS_R1/VALIDATION.md)（2026-11-26）：证书及双手机 TLS 请求通过；Android 有证书拒绝记录，微信 HTTPS 未验收。参数化参考未独立验证。

- [B4.9B6D Tailscale 私有 HTTPS 双真机微信诊断](categories/deployment/candidate/CoupleJudge/B4_9B6D_TAILSCALE/VALIDATION.md)（2026-11-26）：双真机 PASS（用户报告），保留合法域名及 TLS 校验要求；后台诊断清理、访问策略与真实登录待验收。脱敏参考，非独立正式工具。

- [B4.9B6D 内部网络临时 MySQL 初始化](categories/database/candidate/CoupleJudge/B4_9B6D_INTERNAL_MYSQL/VALIDATION.md)：用户实测空库、应用账号、无发布端口 PASS；数据库继续运行，迁移和清理待验收，方法参考非独立工具。

- [B4.9B6D-B6.3 内部 MySQL 迁移验收](categories/database/candidate/CoupleJudge/B4_9B6D_INTERNAL_MYSQL/VALIDATION_B6_3.md)：九项候选迁移通过、15 张空表、辅助容器清理；非生产或正式 CLI 登记，数据库保留运行。

- [B4.9B6D-B6.4 本机双网络业务栈验收](categories/deployment/candidate/CoupleJudge/B4_9B6D_BUSINESS_LOCAL/VALIDATION_B6_4.md)：精确镜像、15 张空表、监督进程、loopback Nginx、未认证拒绝与隔离通过；真实身份及远程业务接入未验收，方法参考非独立工具。

- [B4.9B6D-B6.5 Tailscale 真实健康接口验收](categories/deployment/candidate/CoupleJudge/B4_9B6D_TAILSCALE/VALIDATION_B6_5.md)：后台私有 HTTPS、Windows 与双手机返回实际 Backend JSON、未配置业务路径 404；完整路由与共享范围审查、真实认证待验收。

- [B4.9B6D 微信认证网络及凭证预检](categories/security/candidate/CoupleJudge/B4_9B6D_WECHAT_PREFLIGHT/VALIDATION.md)：官方 HTTPS、凭证格式、Git 忽略及 AppID 一致性用户实测通过；未注入或真实认证，设备共享仍待确认。

- [B4.9B6D-B6.8 微信凭证安全注入与 Backend 受控替换](categories/security/candidate/CoupleJudge/B4_9B6D_WECHAT_PREFLIGHT/VALIDATION_B6_8.md)：用户实测替换成功、健康检查及业务路径拒绝通过，旧容器保留停止；回退分支、真实登录及设备共享未验收。

- [B4.9B6D-B6.8 Backend 凭证注入验收](categories/security/candidate/CoupleJudge/B4_9B6D_WECHAT_PREFLIGHT/VALIDATION_B6_8.md)：用户实测替换、健康检查及隔离通过；回退路径未执行，真实登录和访问范围待确认。

- [B4.9B6D-B7.1 独立微信真机候选构建验收](categories/client/candidate/CoupleJudge/B4_9B6D_REAL_DEVICE_BUILD/VALIDATION.md)：用户实测 TypeScript、Taro、9 页及 HTTPS 配置通过，历史候选未修改；真实登录、设备权限及业务验收待完成。脱敏方法参考。

- [B4.9B6D-B7.2 受控微信认证接口验收](categories/deployment/candidate/CoupleJudge/B4_9B6D_TAILSCALE/VALIDATION_B7_2.md)：私有网络授权确认、有限路径及拒绝探测通过；真实认证、完整业务、回退故障实测尚未完成。

- [C1 双真机真实微信登录及只读审计](categories/testing/candidate/CoupleJudge/C1_REAL_WECHAT_LOGIN/VALIDATION.md)：两个独立身份、三个有效会话、零情侣关系，用户实测；附参数化审计参考，包装版本尚未独立实测。

- [C2.1 情侣邀请接口受控接入验收](categories/deployment/candidate/CoupleJudge/B4_9B6D_TAILSCALE/VALIDATION_C2_1.md)：三个邀请路径授权拦截及未开放路径探测用户实测通过，真实绑定和故障回退待验收。

- [C2 真实情侣绑定前后审计](categories/testing/candidate/CoupleJudge/C2_REAL_COUPLE_BINDING/VALIDATION.md)：两用户、一有效情侣关系、两成员记录、一已接受邀请；用户实测通过，附参数化只读审计参考，包装版本未独立实测。

- [C3.1 动态决策路径与授权检查](categories/deployment/candidate/CoupleJudge/B4_9B6D_TAILSCALE/VALIDATION_C3_1.md)：用户实测 16 项本地及远程授权探测、动态转发与范围外拒绝通过；真实业务及故障回退待验收。

- [C2.4/C3.2 双真机绑定状态与决策邀请验收](categories/testing/candidate/CoupleJudge/C3_REAL_DECISION_WORKFLOW/VALIDATION_C3_2.md)：用户确认九项 UI 检查通过；数据库决策核对、刷新延迟、异常流程待测。

- [C3.3 双真机独立方案提交验收](categories/testing/candidate/CoupleJudge/C3_REAL_DECISION_WORKFLOW/VALIDATION_C3_3.md)：用户确认九项 UI 检查通过，双方提交及待生成状态一致；数据库专项及推荐验收待完成。

- [C3.4 双真机快速决策推荐验收](categories/testing/candidate/CoupleJudge/C3_REAL_DECISION_WORKFLOW/VALIDATION_C3_4.md)：用户确认十项 UI 检查通过；双端读取一致、重进结果不变，数据库元数据及并发保护待测。

- [C3.5 双真机最终选择与独立确认](categories/testing/candidate/CoupleJudge/C3_REAL_DECISION_WORKFLOW/VALIDATION_C3_5.md)：用户确认十三项 UI 检查通过，从 1/2 独立确认到 2/2 共同认可；数据库专项、异议及修订待测。

- [C3.6 双真机个人反馈 UI 隔离验收](categories/testing/candidate/CoupleJudge/C3_REAL_DECISION_WORKFLOW/VALIDATION_C3_6.md)：用户确认十二项检查通过，独立测试评分保持，最终结果不变；API 隐私及数据库专项待验收。

- [C3.7 双真机高级条件输入与保存验收](categories/testing/candidate/CoupleJudge/C3_REAL_DECISION_WORKFLOW/VALIDATION_C3_7.md)：用户确认十五项 UI 检查通过；结构化推荐与数据库字段专项核对待完成。

- [C3.8 结构化推荐部分验收与待排查缺陷](categories/testing/candidate/CoupleJudge/C3_REAL_DECISION_WORKFLOW/VALIDATION_C3_8_OPEN.md)：10 PASS、1 N/A、1 FAIL；条件提醒一致性未通过，源代码提取规则存在兼容性风险，实际根因待核对。

## 最新可复用方法（2026-11-26 晚间）
[Parser 兼容](categories/client/candidate/CoupleJudge/20261126_PARSER_RUNTIME/PARSER_COMPATIBILITY.md) · [构建预检](categories/environment/candidate/CoupleJudge/20261126_PARSER_RUNTIME/BUILD_AND_RUNTIME_PREFLIGHT.md) · [Windows 网络排错](categories/environment/candidate/CoupleJudge/20261126_PARSER_RUNTIME/NETWORK_DIAGNOSTIC_README.md) · [分层验收](categories/testing/candidate/CoupleJudge/20261126_PARSER_RUNTIME/LAYERED_ACCEPTANCE.md) · [交接归档](categories/project-management/candidate/CoupleJudge/20261126_PARSER_RUNTIME/DAILY_HANDOVER_TEMPLATE.md)。适用软件及游戏，均为 candidate；通用脚本尚未独立测试，原始快照未改变。

## 版本管理
[STANDARD.md](STANDARD.md) · [旧版归档映射](standards/ARCHIVE_REGISTRY.md) · [首次版本审计](standards/VERSION_AUDIT_2026-11-26.md)。同一资产只保留最新有效版本在正常目录，旧版本无损移动至原目录 archive/，不永久删除。

## B4_UNIFIED_20261127 — reviewed candidate and provenance

- [Import manifest](sources/CoupleJudge/B4_UNIFIED_20261127/IMPORT_MANIFEST.json): 73 technical assets (50 identical, 8 EOL-only, 15 new/updated); 16 original historical runner texts.
- [Review and acceptance boundaries](categories/project-management/candidate/CoupleJudge/B4_UNIFIED_20261127/REVIEW.md)
- [RDC-STD-003 test runner standard](standards/TEST_RUNNER_STANDARD.md)
- Source: `2629a28217bb3ff14bc64809ac3908a7afe1f718`; previous B4 baselines retained for historical reproduction. No active duplicate for the 58 reused assets. No independent tool or release approval.

- [client](categories/client/candidate/CoupleJudge/B4_UNIFIED_20261127/README.md)
- [database](categories/database/candidate/CoupleJudge/B4_UNIFIED_20261127/README.md)
- [deployment](categories/deployment/candidate/CoupleJudge/B4_UNIFIED_20261127/README.md)
- [environment](categories/environment/candidate/CoupleJudge/B4_UNIFIED_20261127/README.md)
- [file-integrity](categories/file-integrity/candidate/CoupleJudge/B4_UNIFIED_20261127/README.md)
- [project-management](categories/project-management/candidate/CoupleJudge/B4_UNIFIED_20261127/README.md)
- [testing](categories/testing/candidate/CoupleJudge/B4_UNIFIED_20261127/README.md)
