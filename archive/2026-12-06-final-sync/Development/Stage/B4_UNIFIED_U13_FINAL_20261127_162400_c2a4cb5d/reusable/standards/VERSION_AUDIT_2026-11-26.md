# 2026-11-26 首次版本整理审计

基线 main：`7103db5b19ecbd6c1ddcb3140a5bf8df8735f582`，完整递归 Git tree（未截断），437 个原始 blob 路径；筛查分类文件名及显式 R/rev/v 版本标记，针对同目录匹配的两组读取全文并比较行内容。未逐一语义审查所有 437 个文件，也未执行历史代码。保守处理未明确的替代关系。

| 资产 | 版本结论 | 操作 |
|---|---|---|
| B4.3C2A backup/restore | 初版→R2 组件诊断→R3 精细 MySQL DDL 等价及有效元数据检查；同一合成备份恢复目标 | 归档初版与 R2；R3 留在 patches |
| B4.9B3A protocol | R2 修正 R1 的 proxy runner SHA 常量，并改 R2 输出标识 | 归档 R1；R2 留在 patches |
| B4.9B6A Taro build / resume | R2 恢复脚本显式校验、加载 R1 构建脚本，非替代 | 两个保留 |
| C3.8 OPEN 与后续本地 Parser 修复 | 不同环境、版本和验收范围；旧双真机失败未关闭 | 保留历史失败证据 |
| MySQL/SQLite migration revisions、阶段测试、不同用途模块 | 互补或序列 | 保留 |
| sources 原始快照及分类 reference | 来源证据，非活动版本重复 | 保持原样 |
| 最新 Parser/Runtime 通用候选 | 没有确认的旧版替代关系 | 保留 |

计划移动 3 个分类候选文件，内容不变，不删除任何原始资产。R3/R2 的功能通过与否不由本次归档重新认定。未识别出的异名语义重复或跨兼容分支待未来按标准人工核对。见 [归档映射](ARCHIVE_REGISTRY.md)。
