# B4 Configuration Drift Audit R1 — 2026-11-27

历史清单56项：55匹配，1不匹配：['project.config.json']。额外文件：['project.private.config.json']。原件未覆盖。

历史目标SHA256：dad77d3218428ad469d179dff944681a6ecf2adb174863d9f888d94ff9ffa044。当前SHA256：c439968b829173f584d9973f4fc3d7858d975775f45625372ef6696092268cde。
搜索项目与相关Temp目录104个配置候选，未找到哈希匹配副本；另检查29个ZIP、63个配置成员，匹配=[]。错误详情见CONFIG_DIFF.json。没有重建、没有用模板推算文件冒充原件。历史语义差异UNKNOWN，不能定为FORMAT_ONLY或无害。

当前源模板与dist公共配置appid一致（值脱敏），compileType=miniprogram；源miniprogramRoot=dist/、输出=./，解析后指向同一构建目录。公共配置多出编译/编辑器/插件设置，形态类似DevTools生成，但不能证明变更主体。private指定libVersion=3.18.1、compileHotReLoad=true、useApiHook=true、useLanDebug=false；无appid/root覆写；公共和private urlCheck均true。私有同名开发设置按覆盖规则分析，但本次未启动工具确认实时有效状态，也未断言所有编译字段均可被private覆盖。官方说明地址：https://developers.weixin.qq.com/miniprogram/dev/devtools/projectconfig.html（本次网页读取失败，覆盖语义按已有配置约定作静态推断）。

实际.env.production中的API值为HTTPS，且完整值在编译JS中存在；未残留process.env.TARO_APP_API_BASE_URL。未输出地址。project.config.json不能代替该检查。编译模式根据.env.production与历史构建记录推断为生产配置路径，原B6D生成脚本未找到，完整命令及实际环境优先级未独立证实。urlCheck=true和HTTPS URL不等于证书、域名或线上访问已实测通过。

分类详见CONFIG_DIFF.json：历史变化整体UNKNOWN；当前private的基础库/热重载属功能或本地调试设置；urlCheck/HTTPS属安全相关项，当前未见关闭但历史变化不能排除。不能授权将漂移后的旧产物当作已完整验证基线。

方案：原产物、private、历史清单原样冻结；获批后从已验证源码链复制新候选到全新E盘Stage/Run，明确公共与private允许字段、模式、HTTPS/AppID及工具版本，先记录source/config/dependency manifest，再重建、记录dist manifest并做安全回归和双端验收。此次只提方案，不执行重建或整合。
