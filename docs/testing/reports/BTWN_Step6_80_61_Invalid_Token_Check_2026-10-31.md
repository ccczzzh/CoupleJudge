# BTWN Step 6.80.61 — 非 ASCII 凭证请求样例

日期：2026-10-31（Europe/London）。结果依据用户贴回的隔离执行输出。

## 场景与结果

- 当前仓库 app 及 test_http_idor.py 只读挂载，Docker --network none、--read-only、Python -B。
- 仅复用 fixture 的虚构用户、内存 SQLite 和数据库依赖替换，不运行原测试方法，不连接 MySQL 或真实 SQLite。
- TestClient 以原始 header bytes 提交 Authorization：Bearer 前缀加 43 个 0xe9 字节，请求 GET /api/v1/decisions。
- 实际返回 HTTP 401，正文为“登录凭证无效”。输出 INVALID_TOKEN_REJECTED_OK 和 ISOLATED_FIXTURE_CLEANED。
- 此请求样例符合拒绝非法凭证的预期；没有复现静态盘点中怀疑的 HTTP 500，不据此修改认证代码。

## 结论边界

- 未检查经过 HTTP 客户端/ASGI header 解码后依赖函数实际收到的字符串，不能断言它与直接构造的 43 个 Unicode 字符相同。
- 此结果不证明所有非 ASCII 凭证均被正确处理，也不证实此前 isalnum 与 ASCII 编码疑点可通过真实 HTTP 利用。
- 如继续检查，应区分纯依赖函数输入与 HTTP 传输编码，只新增有价值的边界用例。
- 旧评分隐私修复及 10/10 回归结果不受此结果影响。未提交、推送、合并、部署或启动原 MySQL 容器。
