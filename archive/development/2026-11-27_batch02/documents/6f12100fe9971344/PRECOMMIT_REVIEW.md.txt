# BTWN / CoupleJudge 提交前审核 — 2026-11-27

审核编号：POST_DEVICE_REVIEW_20261127_R1_af2cd450。范围：Parser/Runtime 五文件；只读审核与新增证据归档。未暂存、提交、推送、部署、重建；未访问数据库、重抽历史推荐或修改业务规则。

结论：五文件专项代码与回归审核通过；等待用户确认提交范围。历史真机包与当前源码精确一致性 UNVERIFIED，B4 安全候选整合 PENDING，不签发发布 GO。昨日交接要求候选整合和安全回归后才批准业务提交；如拟先独立保存 main 修复，需用户明确确认这一范围，不能表述为B4完成。

## 1. Git 与范围
- 本地 main / HEAD：`48831852e3b9c7e29384fa10092e366910ae5317`。
- 远端 main：`1dc533f86e8a5fd5a0bb6ab7ef500b8ad3227e77`；本地为其祖先，落后9个提交；13个文件变化全部为文档，无五文件交集。未修改本地refs、index或工作树来同步；远端核查在临时裸仓库完成。
- 暂存区为空。已跟踪改动仅 config/index.ts 和推荐页（+13/-2）；新增 frontend 文件仅预期脚本和两个测试，共212行。
- 既有 Development/、Testing/ 为未跟踪本地资料，本次新增审核目录也位于其中；不是可整体暂存的内容。没有发现其他非预期已跟踪源码改动。
- 五文件审核前后SHA一致。构建manifest再次逐文件复核通过，57个文件未变化。git diff --check PASS。

## 2. 建议提交的精确五文件及当前 SHA256
- `frontend/src/pages/decision-recommendation/index.tsx` — SHA256 `929d1daaa7ff13db898154bc2887fbb5d8c1945ad8a397ce616ad8b9420b68ec`
- `frontend/tests/test_saved_random_display.cjs` — SHA256 `b41691d00fe3d10275ebc2efac874d4a2875281a5ffb1c45b1b210944c41c218`
- `frontend/config/index.ts` — SHA256 `3ffeff39adeee0cf08e91c72294907593ac8fb3197bb398bb3ced3e0bc91ac8b`
- `frontend/scripts/build-weapp-isolated.cjs` — SHA256 `3852dffaf264b7ed9389619609ed5d826ff8863d4568be2dbbed949a0b04cae1`
- `frontend/tests/test_build_environment.cjs` — SHA256 `633306cc3a62d2432c7fcab38a72ed9f4e8ca4ee1905a1b4547026796304964b`

不要 git add .；不要暂存 dist、.env、Development/、Testing/ 的整目录、依赖、日志、数据库或本地配置。本次新增证据默认本地保留，若需提交脱敏验收文档，应另审明确文件。

建议 commit message：`fix(frontend): preserve saved recommendation notices and validate build environment`

## 3. 代码审核
- Parser校验服务端选中方和方案正文，确认正文边界；保留所有提醒尾文，未知边界回退原推荐。不按可行性推断胜方，不随机，不改身份或安全分流。
- config沿用Taro env / DefinePlugin机制，缺少API地址时阻止build；未注入全局process。移除未使用mode参数，未改tsconfig或依赖。
- 独立构建脚本强制development/production，每次mkdtemp生成目录；未覆盖历史。局限：依赖Taro 4.3内部Config初始化接口，升级时需回归；不自动生成构建源码manifest（本次追溯缺口应独立改进）。
- VM测试模拟hooks，不等同完整React生命周期/E2E；环境测试使用真实Webpack/Taro插件、无实际业务网络。脚本负例的CLI回归和完整安全并发测试不包含在本次20项中。

## 4. 执行的验证
| 项目 | 结果 |
|---|---|
| Parser | 15/15 PASS |
| 原有前端合同测试 | PASS（Node统计为1项，内部合同断言全部通过） |
| 环境测试 | 4/4 PASS |
| 前端合计 | 20/20 PASS，0 FAIL |
| 后端结构化专项 | 8/8 PASS |
| 后端安全专项 | 23/23 PASS |
| 后端合计 | 31/31 PASS，全部Mock，无真实数据库 |
| TypeScript Compiler API 全量诊断 | 基线97，当前96，新增0；整体仍FAIL |
| git diff --check | PASS |
| 当前dist完整性 | 57文件SHA复核PASS；无重新构建 |
| 用户真机验收 | iPhone14/14、Android14/14，总28/28 PASS（用户报告） |
| 本轮独立真机复验/完整后端/B4集成安全回归 | NOT EXECUTED |

命令：frontend下 `node --test tests/test_saved_random_display.cjs tests/test_step28d_version_contract.cjs tests/test_build_environment.cjs`；项目根目录设置PYTHONPATH=backend及PYTHONDONTWRITEBYTECODE=1，使用.venv Python分别执行 `-m unittest discover -s backend/tests -p test_structured_random_advice.py -v` 和 `-p test_decision_recommendations_safety.py -v`。完整日志与退出码在 Testing/Runs/POST_DEVICE_REVIEW_20261127_R1_af2cd450/。TypeScript独立待办见 TYPECHECK_FOLLOWUP.md，保持OPEN，不与B4 skipLibCheck候选混淆。

## 5. 真机版本、源码和产物
- 用户指定待核对目录：frontend/dist/runtime-fix-zg69xV；未提供体验版编号或验收时SHA。
- 11月27日两个IDE日志中分别有19次和1次此目录引用，部分邻近compile记录；已查相关片段无可绑定两台手机的preview/upload/remoteDebug包hash。原始日志不复制、不输出私人值，仅保存统计。
- 当前common.js SHA256：`e01beb2f83230ead4c16a5fe6dbd6119c6c099471b6452438defa41dc3c92674`。
- 当前app.js SHA256：`e70cc58ab18db7c52bb94f2887fb4072fd704e6967da7f5093e9380e3b36ff2f`。
- source_sha256.json与build_sha256.json均明确POST_ACCEPTANCE_BACKFILL（验收后补录）。没有历史源码manifest或包标识，不能用当前哈希、mtime、日志目录引用证明11月27日双端字节一致，也不能在不重建条件下证明完整源码→产物映射。
- 功能验收仍记录用户28/28，不因追溯缺口作废；历史包一致性单列UNVERIFIED。

## 6. B4关系及提交风险
- 比较复用库精确HEAD `30f5940b1de4f8a2103dc8bbc4610c654b149d68` 的B4 extracted_latest_patch_definitions推荐页；其SHA为 `4ffe5d770981dc9ad33b602a7b98d189f7661650966a6c84308eebb44ee8dfd6`。
- B4有privacyPage包装及guard.run/current/fire保护；本地主工作树使用useDidShow直接读写。它们既非相同字节，也非仅Parser差异。当前修复没有从main删除这些保护；main原本未包含该B4实现。
- 不允许整页覆盖B4。应在精确B4候选上移植Parser及环境修复，保留安全封装并执行该候选回归。归档旧C3.8 FAIL/OPEN证据不得改写为PASS。
- B4.9B6D构建验证是隔离HTTPS候选，声明skipLibCheck，与当前本地development分支不能互换。G02_S2_P0_OPEN、F5C2_READ_TIMING_RISK_OPEN、V1_NO_GO保持。

## 7. 敏感信息与产物检查
五文件逐项阅读并扫描私钥、AppSecret/secret赋值、GitHub token、JWT、数据库URI等：0命中；未发现真实用户数据。mock用户标识、loopback测试URL为模拟fixture；TARO_APP_API_BASE_URL仅变量名，无实际地址值。dist和.env.development已被Git忽略，暂存区为空。本结论仅批准五文件，不代表历史目录/ZIP/数据库/日志全部可公开。敏感扫描规则不可能证明不存在所有隐蔽秘密，结论包含人工上下文审阅。

## 8. RDC-STD-001/002 实际资产比较与收录建议
已读取远端CONTRIBUTING、STANDARD、INDEX路径清单及ARCHIVE_REGISTRY，标准HEAD为30f5940；本地复用库副本落后，因此以远端精确版本为准。实际内容/版本/hash比较保存在reuse_comparison.json。

| 实际源码/测试 | 现有资产与差异 | 建议 |
|---|---|---|
| frontend/src/pages/decision-recommendation/index.tsx + tests/test_saved_random_display.cjs | 已有20261126_PARSER_RUNTIME/parse-saved-result.cjs及test-parse-saved-result.cjs v0.1：英文Selected协议、纯函数；本次是中文旧协议+Taro页面集成、身份及持久化测试 | 互补，非直接新版。新增原项目reference/candidate来源与15项集成测试；通用化应拆可配置协议/正文边界及无损回退模块，不能重复复制整个业务页面为tool |
| frontend/config/index.ts + tests/test_build_environment.cjs | 已有MAIN config reference和BUILD_AND_RUNTIME_PREFLIGHT.md方法文档；本次增加实际fail-fast/env实现和真实Webpack执行测试 | 记录新候选分支，旧稳定reference先保留；确认同一兼容分支及引用依赖后，才制定旧分类文件→同目录archive→替代文件映射。sources原始快照不移动 |
| frontend/scripts/build-weapp-isolated.cjs | 已有预检说明；未发现同名/同内容脚本。现有B4构建方法还包含HTTPS/AppID/manifest等不同安全门禁 | 可新增environment candidate，参数化输出根、显式模式、构建器及校验，补manifest和脚本自测后再评估tools。不能宣布替代B4构建链 |
| frontend/tests/test_step28d_version_contract.cjs（既有，非本轮提交） | 已有reference及sources副本 | 引用既有资产，避免重复收录 |

本轮不导入、不移动、不删除、不提交复用库。没有确认完整替代关系的旧资产保持原位；不因日期/文件名/哈希不同就归档。不将项目内20项PASS等同独立通用工具验收；所有拟收录资产仍candidate/reference，许可及独立适配验证待做。

## 9. 后续确认
1. 用户确认是否将五文件作为独立main修复checkpoint提交，或先完成B4安全候选移植再提交；不自动执行。
2. 批准后先保护未跟踪资料并安全同步9个docs-only提交，重新核对远端HEAD；本轮未merge/rebase。
3. 历史真机包hash若无法取得，保留UNVERIFIED；未来验证先冻结源码/配置/产物manifest，再关联双端包编号，不追填虚假历史证据。
4. 96条TS诊断保持独立OPEN任务；不以本次专项通过解除发布门禁。
