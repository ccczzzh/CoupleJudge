# 独立待办：主工作树 TypeScript 96 条诊断

状态 OPEN；不与本轮 Parser/Runtime 修复合并处理，不通过 skipLibCheck 或放宽配置伪造通过。

本轮 TypeScript Compiler API：HEAD 基线97，当前96，新增0。分类：TS1046=2, TS2300=2, TS2304=39, TS2305=1, TS2307=6, TS2314=1, TS2320=1, TS2344=5, TS2370=1, TS2371=2, TS2411=6, TS2417=1, TS2430=1, TS2503=1, TS2688=7, TS2694=19, TS2724=1。

后续：按依赖声明/缺失类型/应用源码分类，单独确认修复范围和回归；全量 tsc --noEmit 通过后才关闭。B4 skipLibCheck 基线与此处不可互换。
