# CoupleJudge 第 18 步：结构化条件与规则引擎 V2

版本：`0006_decision_constraints`。适用于第 17 步已完成、数据库为 `0005_love_bank` 的本地开发环境。

## 目的与边界

- Partner A 只提交自己的 Option A / Reason A，以及自己关于该方案的估计成本、时长和条件。
- Partner B 只提交自己的 Option B / Reason B，以及自己的预算、可用时间、必需条件与方案估计。
- 每个情侣成员可查看双方提交的结构化条件，但不得代替另一人编辑。
- 只用当前决策提交的结构化条件计算。爱情银行、性别、私人满意度、过往让步完全不参与。
- 估计成本、时长和条件由用户自行声明；不经过第三方核实；推荐不是财务建议、关系裁决或自动执行决策。

## 安装步骤（Windows / PowerShell）

在 Cursor 打开 `E:\Code\Unity Hub\Code\CoupleJudge\backend` 作为终端当前目录。先按 Ctrl+C 停止运行中的 API，关闭可能占用 SQLite 的查看器。

1. 解压本阶段 zip 到临时目录。
2. 复制其中 `backend` 和 `docs` 文件夹到 `CoupleJudge` 项目根目录，选择合并并替换同名文件；保留 `.git`、`.venv` 和 `backend/instance`。
3. 在 `backend` 执行以下命令：

```powershell
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

预期：`Ran 129 tests` 及 `OK`。**测试通过后**再执行一次：

```powershell
..\.venv\Scripts\python.exe -m scripts.upgrade_step18
```

脚本会验证当前 SQLite 文件是 `0005_love_bank`，先在 `backend/instance/backups/` 创建备份，再迁移到 `0006_decision_constraints`。保留旧九张业务表、原决策、旧推荐文本和爱情银行数据。不得重跑旧数据库初始化或版本登记。升级脚本只运行一次。

迁移完成后：

```powershell
..\.venv\Scripts\python.exe -m alembic -c alembic.ini current
..\.venv\Scripts\python.exe -m alembic -c alembic.ini check
```

预期分别看到 `0006_decision_constraints (head)`、`No new upgrade operations detected.`。

## 新增接口

- `PATCH /api/v1/decisions/{case_id}/constraints`：仅修改登录伴侣自己的结构化条件，且仅在推荐生成前。
- `GET /api/v1/decisions/{case_id}/constraints`：只允许该情侣两人读取双方的条件，不包含私人评分。
- 原有 `POST /api/v1/decisions/{case_id}/recommendation`：未提交条件时保留 V1；任何一方开始提交 V2 条件后，必须双方均提交且信息足以比较，才允许生成 V2 建议。
- 原有 `GET /api/v1/decisions/{case_id}/recommendation`：读取原样保存的建议、策略和规则版本，不重新根据更新后的输入计算。

微信身份验证暂缓，未经身份验证的接口直接返回 HTTP 401；测试采用严格的模拟身份依赖，不能用客户端自报 user ID 代替正式认证。

### 填写示例（GBP）

Partner A 提议火锅：

```json
{
  "currency": "GBP",
  "budget_max_minor": 3000,
  "available_minutes": 60,
  "required_features": ["vegetarian"],
  "option_cost_minor": 1500,
  "option_minutes": 45,
  "offered_features": ["vegetarian"]
}
```

Partner B 提议烧烤：

```json
{
  "currency": "GBP",
  "budget_max_minor": 3000,
  "available_minutes": 60,
  "required_features": [],
  "option_cost_minor": 4000,
  "option_minutes": 60,
  "offered_features": []
}
```

`*_minor` 使用最小货币单位：GBP 是便士、CNY 是分、USD/EUR 是分。例如 `1500 GBP` 表示 **£15.00**，不是 £1500。金额必须非负，不能跨币种比较（未实现汇率换算）；不填写预算/费用时，金额和币种都可省略。

标签为明确的选项集合：`indoor`（室内）、`outdoor`（室外）、`quiet`（安静）、`vegetarian`（素食选项）、`wheelchair_accessible`（无障碍）、`public_transport`（公共交通可达）、`pet_friendly`（宠物友好）。`required_features` 是该伴侣不能缺少的条件，`offered_features` 是其为自己方案声明具备的条件。缺少所声明的条件会被标记为尚未满足，需要沟通核实，不代表现实中绝对无法做到。

### 判定原则

1. 出现明显风险关键词时优先返回安全提示，不做折中建议（仅关键词检出，并不构成事实认定）。
2. 双方均提交条件，预算比较要求双方方案都提供估计费用且采用同一币种；任何人限制了可用时间，双方方案都要填预计时长。缺失必要信息时 HTTP 409，**不保存推荐**，可先补充条件。
3. 分别对 A、B 方案与 **双方的**预算上限、时间限制、必要条件作比较。
4. A 可行而 B 尚不满足 → 建议优先讨论 A；B 可行而 A 尚不满足 → 优先讨论 B；两者均可行 → 不选赢家；两者均不满足 → 建议修改条件或考虑第三方案。
5. 系统不会自动选定最终结果，不会新增爱情银行记录。仅在后续用户真实上报并双方确认时，才遵循已有的结果确认流程。

## 注意

- 本阶段新增一个业务表 `decision_constraints`、三个可空的 `decisions` 字段；数据库升级后有十张业务表。
- 旧建议不强制重算，旧 `recommendation_*` 元数据留空并以 V1 兼容方式呈现。
- 若 `0006` 升级报错，立即停止，不删除数据库、不编辑 `alembic_version`，保留备份及终端输出用于排查。
- 不支持自动同步真实微信身份验证，不声称已上线小程序前端或真实生产环境。
