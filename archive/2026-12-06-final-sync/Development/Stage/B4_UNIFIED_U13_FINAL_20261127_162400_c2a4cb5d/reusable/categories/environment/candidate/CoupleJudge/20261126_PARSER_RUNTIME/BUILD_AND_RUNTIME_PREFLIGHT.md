# 显式构建模式与运行时预检（v0.1 candidate）
来源：2026-11-26 CoupleJudge 本地 Runtime 修复报告与用户 3.18.1 模拟器实测。适用 Taro/Webpack、Web、移动 App、Unity 构建管线；通用参考未独立验收，不是本机 26 行脚本的复制。无外部依赖代码；许可沿目标项目审核。

## 根因模式
构建成功不等于可运行。Node 的 process 不存在于部分客户端运行环境；未定义 env 导致引用残留，初始化失败使页面未注册。Unity 对应风险：Editor 专用 API、错误平台 define、缺失资源/服务配置在 Player 构建才暴露。

## 复用流程
1. 明确 development/staging/production 或 Unity build target；禁止隐式生产回退。
2. 检查必需配置存在、非空、格式正确；客户端地址只能是公开配置，不可放服务端密钥。生产要求 HTTPS/合法域名；验证失败在写产物前退出非零。
3. Taro env / Webpack define 以静态字面量注入；遵循项目版本配置语义，避免临时全局 process polyfill。Unity 使用适用平台的构建配置/资源验证，不将服务密钥打包。
4. 每次构建新目录、记录源 SHA/依赖锁/模式/目标/工具版本/产物 hash；不覆盖旧可用版本，不手改生成 JS。
5. 静态检查残余不兼容引用（不能只靠 grep 排除全部动态调用），运行入口 smoke test，再真机/Player、网络/身份、业务回归。
6. 负例：缺失配置非零退出且不生成新目录；模式错误拒绝；正确模式启动；旧产物不变。
7. 不输出 env 值、凭证或完整配置；不要把本地跳过 TLS 校验当发行方案。

伪代码：
```js
if (!allowedModes.includes(mode)) throw Error('Invalid mode');
if (!publicApiBaseUrl?.trim()) throw Error('Missing public API base URL');
// validate URL and production transport policy before build;
// set framework-specific compile-time environment;
// build to a unique directory, verify and smoke test.
```
原项目实测：4 项环境测试、20 前端测试全部通过；3.18.0 隔离与 3.18.1 开发模拟器启动；原真实 production 配置及修复后双真机未验收。
