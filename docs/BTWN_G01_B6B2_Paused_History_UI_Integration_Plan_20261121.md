# BTWN / G01-B6B.2 — 暂停关系历史只读入口与前端状态集成方案

**日期：** 2026-11-21  
**性质：** DESIGN / SOURCE REVIEW ONLY / V1.0 NO-GO  
**最新用户确认的本机分支：** `review/g01-b1-recovery-20261121`，HEAD `5cacfca`，工作区 clean。  
**刚完成的测试：** B6B.1-R2 11/11 `PASS_SCOPED`；原始 B01 曾因 FastAPI 层级路由统计方法不兼容而 FAIL，R2 改用 OpenAPI 端点表统计，B02–B11 保持原始断言并全部复验通过。测试使用合成内存 SQLite、真实应用 Bearer 依赖和模拟微信交换；未修改本机仓库或现有数据库。证据路径由用户提供：`E:\CoupleJudge_G01_Recovery\G01_B6B1_R2_HTTP_Evidence_20261121_230843_6313d0280f.txt`。

## 1. 来源与基线

- 已批准的 G01 权限策略：`active` 正常；`paused` 可读取授权共同历史及本人私人反馈、不得写入/访问爱情银行；`unlinked` 旧 `case_id` / `couple_id` 直接访问撤销；重绑不得恢复旧访问。
- 已核实的 G01 独立恢复源码（历史备份）`backend/app/api/couples.py`：`GET /couples/me` 已调用 `current_couple_for_read`，但显式 `if current.status != "active": 404`。
- 已从 GitHub pinned main `527eb915b20258047a8a9d4bfec2f2ef3599db8d` 读取的前端文件：
  - `frontend/src/pages/profile/index.tsx`: 仅有 linked/unlinked/error/signed_out/loading 等视图；`getMyCouple()` 404 的“没有已绑定的情侣关系”直接映射 `unlinked`。
  - `frontend/src/pages/decisions/index.tsx`: 页面有“发起新的共同决策”、回应邀请、填写方案等按钮；是否可写主要根据决策状态判断，目前不显示“情侣关系暂停，历史只读”。
  - `frontend/src/pages/love-bank/index.tsx`: 请求 `getMyCouple()`，仅 active 才调用爱情银行；已做失败时清空汇总、历史、洞察，避免复显旧数据。
  - `frontend/src/services/couple-api.ts`: `CoupleResult.status` 当前为 `string`，只有 GET `/couples/me`、创建和接受邀请码；没有 G01 解绑 SDK。
  - `frontend/src/app.config.ts`: 9 个小程序页面，暂无解绑/历史独立页面。
- **注意**：GitHub 主分支前端是审查基线，并非已经核对用户 Windows 独立分支所有本地文件哈希；实际修改前必须再核对差异和 HEAD，不得覆盖本地已有变更。

## 2. 当前具体缺口

1. **P0 用户可达性和状态误判：** `paused` 有合法历史读取权限，但 `/couples/me` 返回 404；前端“我的”页把这个 404 当作未绑定，从而引导重新绑定，并缺少“暂停且只读”的状态提示。仅后端能读取历史不足以形成可用产品流程。
2. **P0 页面操作引导：** “决策”页在暂停时仍展示新建、回应邀请、填写方案等操作；后端安全拒绝是必要防线，但前端应明确只读并禁用入口，且禁止权限刷新之前显示旧敏感内容。
3. **P1 爱情银行提示：** 暂停期间不应请求或展示爱情银行数据；当前代码失败时清空显示，但应把“关系暂停，爱情银行不可用”与网络错误区分开。
4. **P0 解绑即时状态刷新：** 未来敏感操作成功后要清理本地旧关系状态、列表、详情与私人反馈视图；旧有效 Token 依然依赖服务端授权失效，前端清理不是安全边界。
5. **P0 发布边界：** G01 Draft 5 路由未注册、`0009` 公开迁移被禁用、普通 Alembic CLI 仍封锁；这轮前端工作不允许解除这些保护。

## 3. 推荐最小实施切片（B6B.2a）

**仅在 G01 隔离开发分支形成候选补丁；不激活正式解绑。**

A. **后端**：将 `GET /api/v1/couples/me` 改为使用已经存在的 `current_couple_for_read` 授权结果返回 `active` 或 `paused` 的当前关系；`unlinked`、非成员、映射冲突仍返回不泄露存在性的 404。不得仅凭历史 `couples.partner_a_id/partner_b_id` 判断权限，也不得返回其他情侣或已解绑关系。复用 `CoupleResult`；缺失匹配行时 fail-closed。

B. **前端数据层**：把 `CoupleResult.status` 收紧为业务合法枚举并显式处理新状态；若必须保持兼容旧状态/旧客户端，先在类型审查中明确安全默认，未知状态不可被当作 active。

C. **“我的”页**：加入 `paused` 状态，显示“关系已暂停、可查看授权历史、不能编辑/使用爱情银行”，保留历史入口；未绑定与暂停必须严格区分。解绑后继续显示无当前关系状态，不显示旧共享历史。

D. **“决策”页**：在每次进入/刷新时从服务端取得当前授权状态。`paused` 显示只读标签并关闭新建/提交/邀请/修订等动作；现有只读历史详情和本人反馈仍可达，且需检查子页面也不能在暂停时误触发写入。未知、异常或已解绑时清空旧列表/详情并禁止一切历史展示。

E. **“爱情银行”页**：`paused` 显示安全空态，不发起汇总、历史、洞察请求；进入页面先清空旧缓存，等待后端状态确定。

## 4. 必须保持的安全不变式及最低验收

| 场景 | 期待行为 |
|---|---|
| A/B active | `/couples/me` 200 active；旧业务功能/页面正常，B6B.1 11 项仍 PASS |
| A/B paused | `/couples/me` 200 paused；历史列表及详情只读、本人反馈只读；所有业务写入拒绝且 DB 不变；爱情银行拒绝及前端清空 |
| C/D 外部账号 | 无权访问 A/B 当前/过去 couple，`/couples/me` 404 或仅返回其自身合法当前关系，不能泄露他人旧 ID |
| A/B unlinked（旧有效 Token） | `/couples/me` 404（若无其他当前关系）；旧 `case_id`/`couple_id` 拒绝、页面清缓存；不会误恢复为 paused |
| A 与新伴侣重新绑定 | `/couples/me` 只返回新关系；旧共同历史不泄露 |
| ORM/成员映射冲突 | 404/安全错误，不回退到基于旧 partner 字段的授权 |
| 网络失败/未登录 | 不把缺少认证推断为暂停；不显示已缓存的旧私人数据 |
| 真机导航 | 从“我的”进入暂停历史，不依赖手输旧 UUID；所有写入操作禁用；登录切换后状态刷新 |

## 5. 实施和验证顺序

1. B6B.2a **只在独立分支**实现最小后端 `/couples/me` active/paused 授权状态修正，补 404/冲突/重绑独立测试；不改迁移入口。
2. B6B.2b 修改 `profile` / `decisions` / `love-bank` 的暂停只读导航、状态和缓存处理，并做 TypeScript/Taro 测试；前端敏感操作仍由后端强制守卫。
3. B6B.2c 运行原 11 项 HTTP 权限集成回归 + 指定受影响旧业务测试 + Taro 编译/导航测试，再保留检查点和证据。
4. 后续 B6C 才设计真正的 G01 用户可触达解绑 UI、微信最近认证流程、通知/状态刷新，并进行双端测试；绝不可把 UI 展示或内存测试当作正式 API 已激活。

**状态：** B6B.1-R2 11/11 PASS_SCOPED；B6B.2 计划形成，尚未在用户 Windows 上应用任何补丁；生产迁移 / 正式解绑依然 DISABLED；V1.0 NO-GO。
