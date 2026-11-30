# CoupleJudge / 之间 · BTWN — Daily Handover 2026-11-28 EOD

日期：2026-11-28（Europe/London）。**DAILY_CLOSEOUT=INCOMPLETE | V1_NO_GO | G02_S2_P0_OPEN | F5C2_READ_TIMING_RISK_OPEN**。  
当前：**RECOVERY-R1.2-D6.1-A-R2 PREPARED / NOT_VERIFIED**，D6.1 备份恢复未通过，R1.2 正式门禁 BLOCKED。停止开发不等于批准关机、停止 Docker 或数据库。

## 1. 明天第一件事（2026-11-29）

先读本文件与 [主 TODOLIST](../TODOLIST.md)，核对本机 Git 状态（不盲目 pull）、Docker desktop-linux、F 盘在线、源容器仍在运行且身份匹配。**继续 D6.1-A-R2，不重复已经通过的 D1。** 最后一条用户粘贴仍是同一 D1 报告（36.69s），没有新的 R2 实测证据。

先只读检查 R2 产物（不读敏感 SQL）：

```powershell
$p = 'F:\CoupleJudge_Backups\RECOVERY_R1_2_D6_1_A_20261128_220459_7cf5e0c0'
if (-not (Test-Path -LiteralPath $p -PathType Container)) { throw 'Backup directory unavailable; stop.' }
$names = @('business_database_R2.sql','mysql_system_database_R2.sql','BACKUP_MANIFEST_R2.json','BACKUP_MANIFEST_R2.sha256','D6_1_A_R2_FINAL_REPORT.json')
foreach ($n in $names) {
  $f = Join-Path $p $n
  if (Test-Path -LiteralPath $f -PathType Leaf) {
    Get-Item -LiteralPath $f | Select-Object Name,Length
  } else { Write-Host "$n : ABSENT" }
}
```

- 若 R2 最终报告已存在：读取脱敏 FINAL REPORT，核查 TEST=RECOVERY_R1_2_D6_1_A_R2、状态、manifest/哈希；不要重跑。
- 若存在部分产物或失败报告：保留所有文件，只做对应断点诊断，不覆盖或删除。
- 五项均不存在：核实源资源、前报告和 F 盘 ACL，使用今天对话中交付的 **D6.1-A-R2 七步完整 PowerShell 脚本**。修正 mysqldump 删除 --connect-timeout=5；先完成实际程序版本/完整参数自检。脚本尚未取得本机执行证据或独立 fixture 自测，本机保存路径/SHA 未验证；恢复时按 CJ-STD-001 保存到 Testing/Scripts，核验脚本及运行证据。若无法取得原脚本，按本文件重建并审查，不能用 D1 替代备份。
- A-R2 PASS 且 manifest、文件哈希及源受检状态复核通过后，进入已授权 D6.1-B：全新独立 Volume/Network/Container、固定镜像、无公开端口，不接源网络/卷；实际恢复业务 schema、配置和账户权限；不直接覆盖 mysql 系统表，先审核账户恢复机制。只有实测恢复通过才关闭 D6.1。
- D6.2–D6.8 替换/轮换、D7、R1.3 迁移仍未授权；不得停止源或旧容器。

## 2. 今日开发结果及失败证据

Windows/Docker/数据库结果来自用户实际提交报告，未独立连接本机。早期完整证据见 [今日 R0 closeout](../archive/handover/BTWN_V1_0_Daily_Handover_2026-11-28_R0_Closeout.md) 与 [昨日 EOD](../archive/handover/BTWN_V1_0_Daily_Handover_2026-11-27_EOD.md)。历史 FAIL 不因后续修正而覆盖。

| 阶段 | 实际结果 / 限制 |
|---|---|
| E5D.6A | 首次 FAIL，inherited R2 在 D5B ownership/private routes 失败，DB witness 0。旧 B5 tmpfs 重初始化，1非系统 schema、0业务表，旧 volatile 数据丢失；无已验证旧 B5 backup。E5D.6A BLOCKED；E5D.6B 未授权。 |
| R0 资产保护 | 限定 PASS：R3 259377 文件/33426目录及1内部 junction 恢复核验；61/61 脚本保护，9 reviewed/52未审；140源码对比、7实质差异；Plan A checkpoint 9/9；R2 增量6/6实际恢复、离线 Git 9/9。旧DB未备份。 |
| R1-PREFLIGHT/R1.0 | 四根限定扫描54343文件/13606目录、36 ZIP（13唯一SHA）、28直接DB候选，未发现验证通过的旧 B5 backup；用户确认无其他已知来源，停止主动重复搜索；权限/跳过范围保留，不宣称全盘穷尽。 |
| R1.1 | 限定 PASS：140/140冻结源码、9/9迁移链、8/8依赖、14/14历史容器、98/98字段、3/3引用镜像。 |
| R1.2-A/D1/D2 | 首次 LIVE_PREFLIGHT FAIL，无创建。诊断163项中152 PASS、11组合FAIL、126单项PASS；缺省 HostConfig.Tmpfs 属性处理故障，D2修正。 |
| R1.2-B rev02 | 首次密码输入校验失败无创建；第二次创建新内网、Named Volume、MySQL容器，TCP readiness timeout；保留资源。资源14/0/9→15/1/10。 |
| R1.2-D3/C | Socket root SELECT 1 PASS，TCP ERROR1130；C 15/15 PASS，MySQL8.0.46、utf8mb4/utf8mb4_0900_bin、READ COMMITTED、strict SQL mode、root@localhost only、无宿主端口、0业务表；旧受检资源不变。重启持久性未验证。 |
| R1.2-D4 | 7/7取证完成，3/3 labels、global/session FK=1、8警告分类（3 deprecated、2 CA、2 PID目录、1 init empty password）/0 error；Docker虚拟文件系统952.04GiB可用，C盘67.89GiB（用户报告位置）；VHDX映射未独立确认、创建前容量未查。Docker Env 凭据偏差需整改；密码安全保存为用户确认。 |
| R1.2-D5/R2 | 用户批准方案B。原无密码测试exit2 FAIL，R2证明--no-login-paths不支持；修正后 ERROR1045/using password NO，负向PASS。15/15容器挂载检查，只有源引用Volume。F USB独立物理盘255.75GiB，C/E同Disk0，F Disk1。 |
| R1.2-D5-R3/GATE | 固定Entrypoint源码420行、Bash -n PASS；静态审查确认已有库分支跳过初始化及root设置，仍可能 mkdir/chown/修复socket、正常MySQL写入。用户批准D5限定PASS，D6.1独立备份与隔离恢复；secret-free startup runtime未执行。 |
| D6.1-A R1 | FAIL_STOPPED at BUSINESS_DATABASE_BACKUP，前四步源身份/独占、F容量/ACL/实际读写、配置与账户取证PASS；源0.1961GiB，规划2GiB；mysqldump exit7，0字节SQL；源Docker清单不变，SQL最终复核未执行。 |
| D6.1-A-D1 | DIAGNOSTIC_COMPLETE：mysqldump8.0.46；基础help exit0，connect-timeout单项及原完整组合exit7，修正组合exit0；UNSUPPORTED_CONNECT_TIMEOUT_CONFIRMED，未连接DB或实际备份，源运行状态及清单不变。 |
| D6.1-A-R2 | PREPARED / NOT_VERIFIED；修正版已交付，无实测报告。最后收到重复D1。原失败空SQL和报告保留，不纳入有效恢复清单。 |

## 3. 固定恢复资源及授权边界

| 项目 | 当前固定值 |
|---|---|
| Docker context | desktop-linux |
| Epoch | c8be371179f1 |
| 源容器 | btwn-r1-c8be371179f1-db |
| ID | a9e21e31e37099aa281625901f645315cfe4a673b2fbad02fa8bacab187f8c68 |
| 固定镜像 | sha256:7dcddc01f13bab2f15cde676d44d01f61fc9f99fe7785e86196dfc07d358ae2b |
| Volume | btwn-r1-c8be371179f1-mysql-data → /var/lib/mysql RW |
| Network | btwn-r1-c8be371179f1-net；d5c0c4e3244b72a009efe9e9fad1561d9c5e0061ba6e1152c99bb65062f11ee9；internal |
| Schema | cj_r1_c8be371179f1；0业务表/例程/事件/触发器 |
| Inventory | 15 containers / 1 volume / 10 networks；14历史容器保留 |
| 旧 B5 running tmpfs DB | btwn-b5-93c11eba6002-db；严禁停止、重启、删除或查询其内容 |

仅允许源 R1 只读检查/备份、独立F盘文件写入、创建隔离恢复测试资源及仅向隔离库恢复。禁止源/历史库变更、停机、容器替换、密码轮换、迁移、业务写入、生产/真实微信接入、自动清理。**不要关闭 Docker Desktop 或重启电脑**，旧tmpfs有风险且新库实际恢复尚未验证。凭据整改目标：已有库无需在替代运行容器设置初始化密码；显式 root localhost，禁止空密码/随机初始化、禁止人为伪造 DATABASE_ALREADY_EXISTS；先备份恢复，再另批替换/轮换，旧容器保留，不得双实例共享同一卷。Docker管理员仍有系统控制能力。

## 4. 证据定位与保留

| 文件/报告 | 指纹/状态（用户报告） |
|---|---|
| Testing/Reports/RECOVERY_R1_1_INSPECT_FIELDS_20261128_205012_a8b75ff2.json | 01a646e0caea61ea266261b3948e25f99e958cb1fc36e064f04ec4f618e784c8 |
| Testing/Reports/RECOVERY_R1_2_D4_20261128_213908_44bf1186.json | d1eae0686eca2da937b7533fe110f739ec8a254b544cb011ce53989a5d483062 |
| D5-R1/R2 | 20261128_214709_8e7849ca FAIL / 20261128_215156_94297cf2 RESUME_EVIDENCE_COLLECTED；console-only |
| D5-R3 | /usr/local/bin/docker-entrypoint.sh SHA256 deb978cfaf04f14f3afce6a6cf835f8a5c611fd90108c796e11d9d080a29d2ca（容器报告）；本次文档操作未重新计算本机脚本 SHA |
| D6.1-A R1 | F:/CoupleJudge_Backups/RECOVERY_R1_2_D6_1_A_20261128_220459_7cf5e0c0/D6_1_A_FINAL_REPORT.json；c580afb9b589ec16767a52af211084193ebddd31cb27a3312e2e75ba85bedd86 |
| D6.1-A-D1 | console-only，36.69s；原报告 pin PASS；重复粘贴不是新执行 |

原F目录7文件：write_read_probe.txt 40 B；source_database_configuration.json 805 B；source_account_inventory.tsv 190 B；source_root_grants.txt 1219 B；source_root_auth_verifier.tsv 178 B；business_database.sql **0 B**；D6_1_A_FINAL_REPORT.json 3569 B。五份原取证复核后复用，不是完整备份。R2新文件列表见第一节。禁止发送或上传真实凭据、认证信息、SQL、原始日志；F盘本地不加密（用户此前批准），ACL不等于加密，限制物理访问。

## 5. 新开发规范与可复用资产

今日确认：① 日终生成唯一最新Handover，旧版原文无损归档，记录下次首项；② 先主TODO再实施，逐步更新、依赖及授权检查，新想法纳入相应步骤，未测不标PASS；③ 复用资产按 [Reusable-tools-and-code-files](https://github.com/ccczzzh/Reusable-tools-and-code-files) RDC-STD-001/002/003 查重、脱敏、分类、归档、独立测试及更新索引。继续执行 CJ-STD-001 v1.2 五项日终要求。

RA-001–036 为对话候选登记：Docker可选字段/快照/ownership、MySQL socket/TCP、参数兼容性/无密码负测、Entrypoint静态审查、USB/ACL、字节流、逻辑备份、断点恢复、manifest等。RA-016/019/020/021、RA-027/028/033 有项目范围实测；RA-029 R1 FAIL/R2未验证。独立通用测试、脱敏、上传及索引尚未完成；不晋升 tools。拟新增执行器规范：实际程序版本及完整参数预检、区分 option/auth/connection/DB/filesystem、help不等于功能PASS、失败空文件不得进入有效恢复manifest；尚未提交公共库。

## 6. CJ-STD-001 v1.2 五项日终验收

| 项 | 结果 |
|---|---|
| 1 主 TODO | 本次文档更新，远端提交回读结果见交接最终回复 |
| 2 Handover | 本文件；旧版原文归档和跳转，回读结果见交接最终回复 |
| 3 新源码/脚本 checkpoint | R0已批准范围9/9远端PASS：checkpoint/recovery-r0-20261128_194755_6a1009c0，52d694849384cc740f868f6a16a3930a21b33e3e；R1新增本机盘点/安全审核/checkpoint PENDING |
| 4 独立备份 | R0文件/Git PASS（R3 full、R2 incremental）；R1 D6.1-A FAIL，F盘及ACL PASS但有效SQL未生成；今日后续证据尚未增量备份 |
| 5 SHA256及实际恢复 | R0指定文件/Git恢复PASS；R1 manifest/实际DB恢复 NOT_EXECUTED |

DAILY_CLOSEOUT INCOMPLETE。不能以文档提交、备份目录存在或哈希替代实际数据库恢复。未核验本地 Git 同步、后续脚本存盘、最新增量备份；禁止覆盖本地未提交成果。

## 7. 进度及下一阶段

R1.1 限定PASS → R1.2（C、D4、D5取证，D6.1-A-R2当前）→ D6.1-B隔离恢复 → 单独批准D6.2–D6.8替换/轮换 → D7 → R1.2-GATE → R1.3迁移 → R1.4持久性 → R1.5正式备份/恢复 → R1.6安全回归 → R1.7新业务基线 → E5D.6A → E5D.6B另行批准。R1正式阶段1/7（等权阶段计数，不是整体开发完成率），不重新计算V1总体百分比。历史E5D.1–5限定证据保留。

[历史Handover归档](../archive/handover/README.md) · [原主TODO快照](../archive/todolist/TODOLIST_2026-11-28_pre-R1-D6-1-EOD.md) · [CJ-STD-001](standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md)。本次日终仅文档，不修改业务源码、数据库、Docker、部署或发布状态。
