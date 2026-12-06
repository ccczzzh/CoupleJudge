# 通用开发资产收录规范（RDC-STD-001 v1.0）

生效：2026-11-26。用户要求：以后开发产生可反复利用的工具、代码、测试、方法、配置和文档，应上传至私有仓库 `ccczzzh/Reusable-tools-and-code-files`，按用途/方法分类，保持主页和总索引可检索。适用于 CoupleJudge、iOS 以及其他项目；不改变原项目开发、测试、发布门禁。

## 1. 目录与状态

- `sources/<project>/<baseline>/`：不可变来源快照、原始项目路径、版本、SHA/来源清单。原样复制，不能当作通用工具；旧版不覆盖。
- `categories/<category>/reference/<project>/<original-path>`：有分类的 MAIN 参考副本；与来源 blob 一致。若来源变更，应建立新版本而非静默覆盖旧快照。不要同时手改两份。
- `categories/<category>/candidate/<project>/<baseline-or-version>/`：隔离候选、补丁、实验与未通过独立验收的代码，明确当前状态、依赖和风险，不直接发布或运行。
- `categories/<category>/tools/<tool-name>/<version>/`：独立、已参数化、无项目硬编码、经适用测试的工具。必须附 README（用途、平台、安装/运行、参数、示例、副作用、安全、来源、验收结果、许可），以及自测/fixture（如适用）。不同用途、语言或方法应拆目录，不因来自同一项目混放。
- 现行十类目录：`file-integrity`、`environment`、`database`、`testing`、`security`、`client`、`deployment`、`algorithms`、`workflows`、`project-management`。出现全新用途可增加分类，并更新主页和 INDEX；不按日期或项目名作为唯一分类。

## 2. 每次开发阶段结束的收录流程

1. 判断是否真正可复用：文件哈希、自动化测试、数据备份/迁移、认证、算法、平台工具、规范等优先；一次性业务草稿和普通日志不自动上传。
2. 保留原项目和候选版本不变；记录来源仓库/commit 或本机版本、相对路径、SHA256 或 Git blob、用途、依赖和已知限制。
3. 检查内容与依赖许可，禁止真实数据、真实 .env、凭据、私钥、token、数据库/备份、未脱敏日志、第三方无授权代码、node_modules、虚拟环境；压缩包必须检查成员，不因后缀安全而默认可信。原始项目安全门禁仍遵守。新文件出现未知敏感性时先隔离审查。
4. 按用途选择分类；独立验收前只放 reference 或 candidate；独立通用模块通过测试后才放 tools。版本升级保留历史，不自动推送生产。
5. 同一提交中更新分类 README、根 INDEX（文件名、用途、来源、状态、语言/平台及路径；主页新增类别/入口）。通过 SHA 去重，原始副本可由分类目录引用，禁止多处独立维护同一源码。
6. 核对目标仓库是正确私有仓库、分支/HEAD、暂存文件、差异；只提交已审查文件、不强推、不提交无关变更。推送后重新读取目录/commit 并核验。未能连接本机时明确列出未扫描/未上传内容，不虚构 PASS。

## 3. 资产记录模板

| 字段 | 内容 |
|---|---|
| ID / 名称 | 分类内唯一 slug |
| 用途 / 方法 | 可搜索关键词及适用项目 |
| 版本 / 状态 | reference / candidate / tool；具体版本 |
| 语言 / 平台 | Python、PowerShell、TS、Swift 等；OS |
| 源项目 / commit | 可追溯 |
| 路径 / SHA | 相对路径和 Git blob/SHA256 |
| 依赖 / 输入输出 | 参数、配置、权限、资源、异常 |
| 验收 / 已知限制 | 实测范围及未完成事项 |
| 许可 / 安全 | 审查记录，禁止秘密和真实数据 |

这是一项持续开发约定，而非后台自动扫描任务；后续 ChatGPT/开发者在执行相关开发工作且有权限时按规范收录，无法直接访问本机时提供安全的导入步骤。所有后续项目的 Handover 应记录新增/更新资产及该仓库链接。不得把候选的 PASS 数量直接换算为生产安全等级。

## 版本管理补充（RDC-STD-002）
每次收录前执行 [STANDARD.md](STANDARD.md) 的版本比较、依赖核查及同目录 archive 无损归档。原始来源快照保持不变；活动分类副本的历史路径变更见 [归档映射](standards/ARCHIVE_REGISTRY.md)。

## B4_UNIFIED_20261127 — test-runner standard

See [RDC-STD-003](standards/TEST_RUNNER_STANDARD.md) for test self-check, state transitions, recovery, evidence and Git gates; use alongside RDC-STD-001/002.
