# BTWN / G01-B6B.2d — 小程序 UI 交互验收清单（待执行）

日期：2026-11-21（Europe/London）
当前状态：**PLAN / NOT RUN / NO-GO**。B6B.2c 编译与 15 项静态检查通过；**B6B.2d 尚未通过**。

## 已固定的证据与现场

- 隔离工作区 `E:\Code\Unity Hub\Code\CoupleJudge_G01_B1_Review`，分支 `review/g01-b1-recovery-20261121`，基线提交 `3c1be99`。
- 前端候选仅四个未提交文件：`frontend/src/services/couple-api.ts`、`frontend/src/pages/profile/index.tsx`、`frontend/src/pages/decisions/index.tsx`、`frontend/src/pages/love-bank/index.tsx`。
- 候选 SHA256：`403BAE84A4DF55BDA288844969F0C1A0DCB92D632AC9F9438A08BAB5407F0728`、`31F1F884D42EB563E54D2F557A0222277FC32CDAE3897CE9D40E47F5D5C9A702`、`34954797B62E65ABA9D415DC71F4C09CFD3C1C8343E341078D68198CFCC9B908`、`CB5B3D88AEA854FF8D27A0B4CF08F93D99C49D24E9526C3C61753873CE98B7EA`，按上述路径顺序。
- B6B.2c 已由用户在 Windows 验证：15/15 静态检查、Taro 4.3.0 编译 exit=0，目标三个页面的编译产物存在，Git 状态未变。
- 仓库外构建：`E:\CoupleJudge_G01_Recovery\G01_B6B2C_Stage_20261121_234323_8512474ea1`。
- **重要**：这个构建把 `TARO_APP_API_BASE_URL` 设置为 `https://example.invalid`，因此不具备真实交互后端。**不能用它直接验证 active/paused/unlinked HTTP 交互，更不能将它发版。**
- 构建目录中的 `frontend/node_modules` 为指向现有依赖的 Windows junction。不要未经检查递归删除这个目录。

## 执行前置条件（全部满足才开始 UI 交互）

1. 创建独立、可销毁的**合成测试后端**和对应微信开发者工具专用构建，API 地址仅允许专门测试主机/loopback，禁止指向生产、真实开发数据库、E/F 备份路径或微信真实凭证。
2. 测试数据须具备 A/B 当前情侣、C/D 另一情侣；各自至少一条共同决策、已保存建议和结果、各自私人反馈，并包含历史 `case_id`/`couple_id`；可切换 `active`、`paused`、`unlinked` 和重新绑定。
3. 合成服务可验证 Bearer 权限及期满/撤销，不得把仅由前端隐藏按钮作为安全控制；测试可控的假微信 code 交换必须有明确隔离标识。
4. 允许从开发者工具读取合成接口时，必须有明确的本地测试域名/调试豁免配置；不得改动线上微信合法域名、平台审核配置或生产服务。
5. 每次切换关系前后，抓取页面状态、可见操作、HTTP 状态及合成 DB 指纹；截图/日志脱敏，不包含完整 Token、真实微信 code 或私人反馈内容。

## B6B.2d 人工验收矩阵（计划，未执行）

| ID | 步骤 | 预期结果 | 验收 |
|---|---|---|---|
| U01 | A 登录，`active`，进入「我的」 | 显示已连接；正常关系入口；没有暂停提示 | PENDING |
| U02 | A 在 `active` 创建一份测试决策，B 正常响应 | 既有业务流程仍可使用；已授权用户可读取 | PENDING |
| U03 | 把合成关系切成 `paused`，返回「我的」刷新 | 明确显示“暂停”；不误显示“未绑定”；只读历史入口可用；爱情银行入口不再作为可用功能 | PENDING |
| U04 | `paused` 进入「决策」列表并展开已存历史 | 有权限的既有历史可读；只调用 GET；无新建、邀请响应、填写、提交或生成建议按钮 | PENDING |
| U05 | `paused` 进入「爱情银行」，从 `active` 缓存切换 | 上一次的统计及历史被清空；明确提示暂停不可用；不进行爱情银行 GET | PENDING |
| U06 | 页面处于前台/后台或缓存中时，把合成关系切为 `unlinked`，重新进入三个 Tab | 不再展示原共同数据；老 `case_id`/`couple_id` 直接 GET 被服务端拒绝；不得通过返回页面复活旧数据 | PENDING |
| U07 | A 与新用户 C 重新绑定，再查询原 A/B 决策 | 只显示新关系允许的数据；原 A/B 历史无法直接读取 | PENDING |
| U08 | B 或非成员 D 用原记录 ID 访问；本人和他人反馈分别测试 | 旧/跨情侣资源拒绝；对方私人反馈永不暴露 | PENDING |
| U09 | 持仍有效的旧 Token 在解绑后深链进入结果或推荐页 | 不能提交；无旧缓存泄漏；安全的无权限/重定向表现 | PENDING |
| U10 | 取消网络请求、令牌过期、刷新及返回；旧请求延迟返回 | 不以旧结果覆盖新状态；没有危险的自动 POST 重试；服务端拒绝后 DB 不变 | PENDING |

## 已识别的剩余风险和后续独立验收

- 旧 `decision-outcome`、`decision-recommendation`、`my-proposal` 子页面含编辑/提交功能，本次四文件补丁**未全面修改**它们。入口隐藏不等于直接深链及已打开页面安全；若 U09/U10 失败，应单独做 B6B.2e 子页面防写入和缓存清除修复。
- 本轮仅是前端 UI，G01 Draft 路由仍未注册、公开 `0009` 仍禁用；实际解绑/暂停状态变化只能在获得授权的**合成后端**内演练。
- 微信真实双账号、真实网络丢 ACK、正式 MySQL 8.0 和线上迁移仍各自未验收。

## 判定及下一动作

- **目前：B6B.2c PASS_SCOPED；B6B.2d NOT RUN；V1.0 NO-GO。**
- 下一工程步骤：准备独立合成后端 + 专用预览构建；先执行 U01–U05，再 U06–U10；逐项记录 PASS/FAIL/NOT_RUN，失败时仅在隔离分支修复，不回避旧页面深链。
- 在 UI 交互验收前，保留四个候选文件未提交；不执行 `git reset --hard`、`git clean`、Alembic CLI、生产注册或发布。
