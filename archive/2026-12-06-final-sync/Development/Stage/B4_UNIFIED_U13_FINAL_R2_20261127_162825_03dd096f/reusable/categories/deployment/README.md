# 部署、网络与 HTTPS

Docker、Nginx、TLS、依赖配置；生产凭据不入库。

**状态：** reference 为历史项目原始实现，尚未单独通用化。candidate 为隔离候选/未完成或未独立验收的实验；tools 为未来经过独立验收的通用工具。不得将 reference/candidate 当成生产批准。

## 原始参考文件（CoupleJudge）

- [backend/.dockerignore](reference/CoupleJudge/backend/.dockerignore) — MAIN reference
- [backend/.env.example](reference/CoupleJudge/backend/.env.example) — MAIN reference
- [backend/Dockerfile](reference/CoupleJudge/backend/Dockerfile) — MAIN reference
- [backend/requirements-mysql.txt](reference/CoupleJudge/backend/requirements-mysql.txt) — MAIN reference
- [backend/requirements.txt](reference/CoupleJudge/backend/requirements.txt) — MAIN reference

## 候选资产

[候选收录清单](../../sources/CoupleJudge/stage/README.md)（已收录历史候选，见下方文件链接）。

## 新工具收录

按 [收录规范](../../CONTRIBUTING.md) 使用 `tools/<tool-name>/<version>/`，维护本分类索引与根 [INDEX](../../INDEX.md)。

<!-- CJ-B4-IMPORT-BEGIN -->
## CoupleJudge B4 候选资产（2026-11-25）

共 8 个分类文件；均为历史候选/参考，不是独立通用工具，不执行、不声明生产批准。

- [patches/b4_8b_entry_r1.py](candidate/CoupleJudge/B4_20261125/patches/b4_8b_entry_r1.py) · candidate · `6a0f5747f5e3`
- [patches/b4_9b1_cache_r1.py](candidate/CoupleJudge/B4_20261125/patches/b4_9b1_cache_r1.py) · candidate · `091a8a05695a`
- [patches/b4_9b2_proxy_r1.py](candidate/CoupleJudge/B4_20261125/patches/b4_9b2_proxy_r1.py) · candidate · `a323d929f907`
- [patches/b4_9b6c_https_r1.py](candidate/CoupleJudge/B4_20261125/patches/b4_9b6c_https_r1.py) · candidate · `cdf7e286e4b3`
- [extracted_latest_patch_definitions/backend/Dockerfile.supervised-candidate](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/Dockerfile.supervised-candidate) · candidate · `d5600a634110`
- [extracted_latest_patch_definitions/backend/app/main.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/main.py) · candidate · `712147ee381a`
- [extracted_latest_patch_definitions/backend/app/supervised_entry.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/supervised_entry.py) · candidate · `bbbabe88862b`
- [extracted_latest_patch_definitions/deployment/nginx.conf](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/deployment/nginx.conf) · candidate · `f17dae99ba7b`
<!-- CJ-B4-IMPORT-END -->

## 最新候选验收记录（2026-11-26）

- [B4.9B6C-R1 本地 HTTPS 联合验收 PASS](candidate/CoupleJudge/B4_20261125/VALIDATION_B4_9B6C_R1_20261126.md)：Docker/Linux/MySQL/Nginx/TLS 隔离实测；真机、外网和生产未验收，仍为 candidate。

- [B4.9B6D 临时 CA 与双设备 HTTPS 诊断候选](candidate/CoupleJudge/B4_9B6D_TLS_R1/VALIDATION.md)（2026-11-26）：证书及双手机 TLS 请求通过；Android 有证书拒绝记录，微信 HTTPS 未验收。参数化参考未独立验证。

- [B4.9B6D Tailscale 私有 HTTPS 双真机微信诊断](candidate/CoupleJudge/B4_9B6D_TAILSCALE/VALIDATION.md)（2026-11-26）：双真机 PASS（用户报告），保留合法域名及 TLS 校验要求；后台诊断清理、访问策略与真实登录待验收。脱敏参考，非独立正式工具。

- [B4.9B6D-B6.4 本机双网络业务栈验收](candidate/CoupleJudge/B4_9B6D_BUSINESS_LOCAL/VALIDATION_B6_4.md)：精确镜像、15 张空表、监督进程、loopback Nginx、未认证拒绝与隔离通过；真实身份及远程业务接入未验收，方法参考非独立工具。

- [B4.9B6D-B6.5 Tailscale 真实健康接口验收](candidate/CoupleJudge/B4_9B6D_TAILSCALE/VALIDATION_B6_5.md)：后台私有 HTTPS、Windows 与双手机返回实际 Backend JSON、未配置业务路径 404；完整路由与共享范围审查、真实认证待验收。

- [B4.9B6D-B7.2 受控微信认证接口验收](candidate/CoupleJudge/B4_9B6D_TAILSCALE/VALIDATION_B7_2.md)：私有网络授权确认、有限路径及拒绝探测通过；真实认证、完整业务、回退故障实测尚未完成。

- [C2.1 情侣邀请接口受控接入验收](candidate/CoupleJudge/B4_9B6D_TAILSCALE/VALIDATION_C2_1.md)：三个邀请路径授权拦截及未开放路径探测用户实测通过，真实绑定和故障回退待验收。

- [C3.1 动态决策路径与授权检查](candidate/CoupleJudge/B4_9B6D_TAILSCALE/VALIDATION_C3_1.md)：用户实测 16 项本地及远程授权探测、动态转发与范围外拒绝通过；真实业务及故障回退待验收。

## B4_UNIFIED_20261127

- [Candidate assets and historical reference runners](candidate/CoupleJudge/B4_UNIFIED_20261127/README.md) — no production or independent-tool approval.
