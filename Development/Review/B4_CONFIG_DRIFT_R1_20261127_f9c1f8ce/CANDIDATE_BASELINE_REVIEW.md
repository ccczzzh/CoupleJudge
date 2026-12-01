# B4 精确基线审查

建议源码基线（不是批准复用旧包）：
前端：E:\Code\Unity Hub\Code\CoupleJudge\Testing\Runs\B4_9B6D_WEAPP_REAL_R1_20261126_191944_db0b1619\frontend，以B4.9B5的37文件清单为业务来源，B4.9B6A R2的config/index.ts与tsconfig.json变更为构建适配；当前A-R2→D校验结果{'mismatches': []}。B5→D只差config/index.ts和tsconfig.json。R2脚本明确移除未使用参数，添加types及skipLibCheck；不能把此处类型检查PASS与主工作树96条诊断混淆。
后端：E:\Code\Unity Hub\Code\CoupleJudge\Development\Stage\B4_9B5_UNLINK_UI_R1_20261125_225009_f9078e24\backend，92项原清单；B4.9B6C实际镜像构建目录E:\Code\Unity Hub\Code\CoupleJudge\Testing\Runs\B4_9B6C_HTTPS_R1_20261126_170928_13e6f254\backend与其92项一致。部署模板来自B5 deployment清单（1项）。验证详情：{"frontend": {"entries": 37, "mismatches": []}, "backend": {"entries": 92, "mismatches": []}, "deployment": {"entries": 1, "mismatches": []}, "B5_to_C_backend": {"mismatches": []}, "B5_to_D_frontend": {"different": ["tsconfig.json", "config/index.ts"]}, "A_R2_to_D_frontend": {"mismatches": []}, "D_privacy": {"privacyPage": true, "guard.run": true, "guard.current": true, "guard.fire": true}}。

B5提供解绑UI与privacyPage组合候选；A脚本验证B5前端/后端/deployment清单并复制资源，R2记录构建配置修正；B验证该候选MySQL wire contract和客户端服务TCP；C脚本重新检查A/B gate及精确manifest，并构建监督后端镜像/TLS链；D保存真实设备前端构建结果和HTTPS配置，后端BUSINESS运行记录声明受控认证接入，但没有本次活容器/image逐字节核验，不能将运行状态记录视作新源码基线。D生成脚本未恢复，不能宣布整个部署链无缺口。

privacyPage与guard.run/current/fire在D推荐页全部存在，page-privacy以lease/epoch检查及关闭机制拒绝旧响应，包装器隐藏/卸载关闭lease。B5后端包含dependencies、auth_session及couple_unlink/couple_access/couple_business_write等认证撤销解绑模块；原清单校验全部通过。本次源码链核对，不是新安全行为验收；必须继续执行既定撤销、跨账号、解绑、并发旧响应及Safe Send回归。

结论：SOURCE_CHAIN_VERIFIED（上述有清单覆盖的范围）；FULL_B4_BASELINE_VERIFIED=NO。不得因时间最新认定基线，也不得将当前source manifest作为历史手机版本证明。获批后以此源码创建全新可追溯候选，并重新明确D的受控后端部署变体。
