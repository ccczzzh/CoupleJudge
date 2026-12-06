# RDC-STD-002 v1.0 — 可复用资产版本管理与无损归档标准
Version management & non-destructive archival standard

生效：2026-11-26（Europe/London）  
适用仓库：ccczzzh/Reusable-tools-and-code-files；适用于软件、游戏、App、自动化工具、测试、配置、文档等资产。与 [RDC-STD-001](CONTRIBUTING.md) 配套；原收录、安全及独立验收规范继续生效。

## 1. 核心原则
- **同一资产、同一用途、同一兼容分支，仅最新有效版本留在正常使用目录。**
- 所有被替代的旧版本必须完整移入该文件原所在目录的 `archive/`，禁止永久删除、覆盖、清理历史、改写 Git 历史或强推。
- “最新”不等于“已通过测试”或“最稳定”。最新候选仍是 candidate；如果旧稳定版还在使用、或新版本未证明替代旧版，则分开标注 latest candidate / supported stable，暂不归档旧稳定版。
- 不因文件名相似、上传时间较晚、SHA 不同或相同，就推定版本替代关系。

## 2. 上传或更新前强制比较
1. 查询现有 INDEX、分类 README、同一用途目录、来源清单、现有文件及 Git 历史；记录当前 HEAD、路径、blob SHA、版本、来源、用途、平台、依赖及测试状态。
2. 确定 asset ID（稳定逻辑名称）和兼容分支。对比文件实际内容、接口、输入输出、依赖、版本声明、变更记录、验证证据；同内容以 SHA 校验，不重复制造活动副本。
3. 版本优先采用明确的语义版本 vMAJOR.MINOR.PATCH、R1/R2/R3 或项目修订号，按数值而非字符串排序；日期只作辅助。新旧证据冲突时标记 REVIEW_REQUIRED，保留两者，不猜测、不移动。
4. 判断新版是否完整替代旧版，以及旧版是否仍被其他脚本、历史复现、测试、配置或文档引用。依赖旧脚本的 resume/patch/adapter 不是完整新版；必需文件仍在有效目录，记录依赖。不同平台、互补模块、迁移序列、增量补丁、不同阶段的测试报告，不视为重复版本。
5. 更新前先形成 old path → archive path → replacement path 的清单；记录原始与替代 SHA、理由、兼容性和验收边界。不能确认则留待审核。

## 3. 目录规则
示例：
```text
categories/<category>/candidate/<project>/<asset-folder>/
  Tool_v1.2.py
  README.md
  archive/
    Tool_v1.0.py
    Tool_v1.1.py
    README.md
```
旧文件名保留；若目标路径已存在且 SHA 不同，采用原名加日期或短 SHA 的唯一名称，绝不覆盖。版本化目录若整套被替代，移动整套至同级 archive，并保持内部相对结构；先验证依赖。没有旧版本的目录无需创建空 archive。

## 4. 原始证据、稳定分支与例外
- `sources/<project>/<baseline>/` 及原始导入 manifest 是不可变取证快照，不移动、不编辑；分类目录是正常查找与复用入口。历史快照与分类副本即使相同也是有意保存的来源关系，不算两个活动版本。
- `reference`、`candidate`、`tools` 状态不混用；没有独立验收不得晋升 tools。旧报告保留实际 PASS/FAIL/N/A/NOT EXECUTED，后续不同场景 PASS 不覆盖原失败。历史 migration/SQL revisions 及依赖链全部保留。
- 已有 archive 不再次嵌套归档。历史清单保留原路径，查询当前位置使用 [归档映射](standards/ARCHIVE_REGISTRY.md)。
- 对同一资产不同兼容分支或仍被依赖的旧版本，在 README/INDEX 写明原因；禁止通过改名掩盖状态。

## 5. 安全提交与验收
- 在目标 main 的精确 HEAD 上准备单一原子提交：以原 blob SHA 创建归档路径，再在同一 tree 中移除原活动路径（这是移动，不是内容删除）；保留最新文件原样，添加归档 README 与映射，更新 README/INDEX/分类链接及适用依赖说明。
- 更新分支前验证新 tree：每个旧文件归档 SHA 与原 SHA 完全一致，原路径不再出现，替代路径存在且未被篡改；未计划的文件不变，原始快照不变，无路径碰撞、无丢失资产。无强推；HEAD 变化则重新审查。
- 提交后重新读取 main HEAD、tree 与差异，记录移动数量、保持数量、未确定项和验证结果。归档过程不执行历史代码、不读取密钥、不修改原业务仓库。
- 未执行独立功能回归必须明确记录；归档完整性 PASS 不是工具运行 PASS。

## 6. 每次开发结束的操作要求
先查已有资产，再决定新增还是升级；确认替代后按本标准归档旧版，更新入口及来源/测试说明。此标准适用于后续所有项目的收录，不是后台自动清理任务。新对话应先读 README、INDEX、CONTRIBUTING 和本 STANDARD。

## 7. 首次实施
见 [2026-11-26 版本审计](standards/VERSION_AUDIT_2026-11-26.md) 及 [归档映射](standards/ARCHIVE_REGISTRY.md)。
