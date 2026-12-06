# 旧版归档映射 / Archive registry

规范：[RDC-STD-002](../STANDARD.md)。原始来源快照和导入 manifest 不变；下表记录活动分类路径的变更。每项旧路径等于 archive 路径去除最后一级 archive/；原名保持。后续新增记录，不覆盖旧行。

## 2026-11-26

| 归档文件（链接为新路径） | 最新候选 | 旧 blob SHA | 最新 blob SHA | 依据 |
|---|---|---|---|---|
| [b4_3c2a_backup_restore.py](../categories/database/candidate/CoupleJudge/B4_20261125/patches/archive/b4_3c2a_backup_restore.py) | [b4_3c2a_backup_restore_r3.py](../categories/database/candidate/CoupleJudge/B4_20261125/patches/b4_3c2a_backup_restore_r3.py) | `4c9426f6d8d42d78f3d8b9fca85723a9132647a9` | `f6e18341b16b2f4c234b7e9c3e6c8a698da31d13` | R3 retains synthetic restore purpose and adds effective MySQL metadata / narrow DDL equivalence |
| [b4_3c2a_backup_restore_r2.py](../categories/database/candidate/CoupleJudge/B4_20261125/patches/archive/b4_3c2a_backup_restore_r2.py) | [b4_3c2a_backup_restore_r3.py](../categories/database/candidate/CoupleJudge/B4_20261125/patches/b4_3c2a_backup_restore_r3.py) | `97b4313e236788b3f51488d6446a1f2beb44a2c7` | `f6e18341b16b2f4c234b7e9c3e6c8a698da31d13` | R3 extends R2 diagnostics with effective metadata and DDL equivalence |
| [b4_9b3a_protocol_r1.py](../categories/security/candidate/CoupleJudge/B4_20261125/patches/archive/b4_9b3a_protocol_r1.py) | [b4_9b3a_protocol_r2.py](../categories/security/candidate/CoupleJudge/B4_20261125/patches/b4_9b3a_protocol_r2.py) | `17feb28e1135f97bd9202968c87600790a0402c8` | `840654329b4335acc9ca1f7f21350d7695739bf8` | R2 corrects proxy runner SHA constant and identifies R2 outputs |

归档前基线：`7103db5b19ecbd6c1ddcb3140a5bf8df8735f582`。所有资产仍为 candidate，非独立工具验收。
