"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
const jsx_runtime_1 = require("react/jsx-runtime");
const privacy_page_1 = require("../../components/privacy-page");
const react_1 = require("react");
const taro_1 = require("@tarojs/taro");
const components_1 = require("@tarojs/components");
const api_client_1 = require("../../services/api-client");
const couple_api_1 = require("../../services/couple-api");
const decision_api_1 = require("../../services/decision-api");
// 本页面只读取后端已验证的记录，不会凭前端状态添加爱情银行次数。
// 后端目前只对双方共同认可且最终选择为 A / B 的决策记录一次支持事件。
async function loadLoveBank(coupleId, guard) {
    const root = `/api/v1/couples/${encodeURIComponent(coupleId)}/love-bank`;
    const [summary, history, insights] = await guard.run(() => Promise.all([
        (0, api_client_1.authenticatedRequest)(root, 'GET'),
        (0, api_client_1.authenticatedRequest)(`${root}/history?limit=10`, 'GET'),
        // 近期分析是补充信息：读取失败不能妨碍主记录展示。
        (0, api_client_1.authenticatedRequest)(`${root}/insights?days=30`, 'GET')
            .catch(() => null)
    ]));
    if (summary.couple_id !== coupleId ||
        history.couple_id !== coupleId ||
        !Number.isFinite(summary.verified_decisions) ||
        !Array.isArray(history.items)) {
        throw new Error('爱情银行返回的数据格式异常，请稍后重试');
    }
    // 历史接口不返回决策标题，逐条读取有权限访问的原决策作为标题。
    // 单条决策标题加载失败时仍保留这条已验证记录。
    const items = await guard.run(() => Promise.all(history.items.map(async (item) => {
        try {
            const detail = await guard.run(() => (0, decision_api_1.getDecisionDetail)(item.case_id));
            return Object.assign(Object.assign({}, item), { title: detail.title || '一次共同完成的决策' });
        }
        catch (_a) {
            return Object.assign(Object.assign({}, item), { title: '一次共同完成的决策' });
        }
    })));
    return { summary, items, insights };
}
const card = {
    backgroundColor: '#ffffff',
    borderRadius: '18px',
    padding: '20px 18px',
    marginBottom: '16px'
};
const muted = {
    display: 'block',
    color: '#77849d',
    fontSize: '13px',
    lineHeight: '23px'
};
const heading = {
    display: 'block',
    color: '#34415e',
    fontSize: '17px',
    fontWeight: 'bold',
    marginBottom: '12px'
};
function LoveBank({ guard }) {
    const [summary, setSummary] = (0, react_1.useState)(null);
    const [history, setHistory] = (0, react_1.useState)([]);
    const [insights, setInsights] = (0, react_1.useState)(null);
    const [loading, setLoading] = (0, react_1.useState)(true);
    const [errorText, setErrorText] = (0, react_1.useState)('');
    const requestVersion = (0, react_1.useRef)(0);
    const refresh = async () => {
        try {
            if (!guard.current())
                return;
            const version = ++requestVersion.current;
            setLoading(true);
            setErrorText('');
            try {
                const couple = await guard.run(() => (0, couple_api_1.getMyCouple)());
                if (couple.status !== 'active') {
                    throw new Error('请先完成情侣绑定，再查看爱情银行');
                }
                const data = await guard.run(() => loadLoveBank(couple.couple_id, guard));
                if (version !== requestVersion.current)
                    return;
                setSummary(data.summary);
                setHistory(data.items);
                setInsights(data.insights);
            }
            catch (error) {
                if (!guard.current())
                    return;
                if (version !== requestVersion.current)
                    return;
                setSummary(null);
                setHistory([]);
                setInsights(null);
                setErrorText(error instanceof Error ? error.message : '爱情银行加载失败，请稍后重试');
            }
            finally {
                if (version === requestVersion.current)
                    setLoading(false);
            }
        }
        catch (_a) {
            if (guard.current())
                guard.fire(() => taro_1.default.showToast({ title: '操作未确认，请刷新', icon: 'none' }));
            return;
        }
    };
    // 从其他 Tab 返回时读取后端最新数据，避免显示旧的计数。
    (0, react_1.useEffect)(() => {
        void refresh();
    }, []);
    const openDecision = async (caseId) => {
        try {
            if (!guard.current())
                return;
            try {
                await guard.run(() => taro_1.default.navigateTo({
                    url: `/pages/decision-outcome/index?caseId=${encodeURIComponent(caseId)}`
                }));
            }
            catch (_a) {
                if (!guard.current())
                    return;
                guard.fire(() => taro_1.default.showToast({ title: '暂时无法打开决策详情', icon: 'none' }));
            }
        }
        catch (_b) {
            if (guard.current())
                guard.fire(() => taro_1.default.showToast({ title: '操作未确认，请刷新', icon: 'none' }));
            return;
        }
    };
    return ((0, jsx_runtime_1.jsxs)(components_1.View, { style: { minHeight: '100vh', backgroundColor: '#f7f8fc', padding: '28px 20px 96px', boxSizing: 'border-box' }, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', fontSize: '11px', letterSpacing: '2px', color: '#8da0c0', marginBottom: '8px' }, children: "OUR LOVE BANK" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', color: '#34415e', fontWeight: 'bold', fontSize: '25px', marginBottom: '8px' }, children: "\u7231\u60C5\u94F6\u884C \u2661" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { marginBottom: '24px' }), children: "\u8BB0\u5F55\u5F7C\u6B64\u7684\u7406\u89E3\u4E0E\u652F\u6301\u3002\u6BCF\u4E00\u6B21\u771F\u6B63\u8FBE\u6210\u7684\u5171\u8BC6\uFF0C\u90FD\u503C\u5F97\u88AB\u8BB0\u4F4F\u3002" }), loading ? ((0, jsx_runtime_1.jsx)(components_1.View, { style: card, children: (0, jsx_runtime_1.jsx)(components_1.Text, { style: muted, children: "\u6B63\u5728\u8BFB\u53D6\u4F60\u4EEC\u7684\u5171\u540C\u8BB0\u5F55\u2026" }) })) : errorText ? ((0, jsx_runtime_1.jsxs)(components_1.View, { style: card, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, heading), { color: '#a45373' }), children: "\u6682\u65F6\u65E0\u6CD5\u8BFB\u53D6\u7231\u60C5\u94F6\u884C" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { marginBottom: '12px' }), children: errorText }), (0, jsx_runtime_1.jsx)(components_1.Button, { onClick: () => void refresh(), style: { backgroundColor: '#e9eefb', color: '#435c94', borderRadius: '12px' }, children: "\u91CD\u65B0\u52A0\u8F7D" })] })) : summary ? ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsxs)(components_1.View, { style: Object.assign(Object.assign({}, card), { backgroundColor: '#f0e9fb' }), children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, heading), { marginBottom: '4px' }), children: "\u2661 \u5DF2\u73CD\u85CF\u7684\u5171\u540C\u9009\u62E9" }), (0, jsx_runtime_1.jsxs)(components_1.Text, { style: { display: 'block', fontSize: '38px', fontWeight: 'bold', color: '#6f83c7', lineHeight: '56px' }, children: [summary.verified_decisions, (0, jsx_runtime_1.jsx)(components_1.Text, { style: { color: '#77849d', fontSize: '14px', fontWeight: 'normal' }, children: " \u6B21" })] }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: muted, children: "\u53CC\u65B9\u90FD\u8BA4\u53EF\u3001\u4E14\u6700\u7EC8\u91C7\u7528 A \u6216 B \u65B9\u6848\u7684\u51B3\u7B56" })] }), (0, jsx_runtime_1.jsxs)(components_1.View, { style: card, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: heading, children: "\u6211\u4EEC\u7684\u5171\u540C\u9009\u62E9" }), (0, jsx_runtime_1.jsxs)(components_1.View, { style: { display: 'flex', flexDirection: 'row', gap: '12px' }, children: [(0, jsx_runtime_1.jsxs)(components_1.View, { style: { flex: 1, backgroundColor: '#f6f8fe', padding: '14px 10px', borderRadius: '12px' }, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { fontSize: '12px' }), children: "\u91C7\u7528 A \u65B9\u65B9\u6848" }), (0, jsx_runtime_1.jsxs)(components_1.Text, { style: { display: 'block', fontSize: '25px', fontWeight: 'bold', color: '#5577b0', marginTop: '5px' }, children: [summary.partner_b_supported_a, " \u6B21"] })] }), (0, jsx_runtime_1.jsxs)(components_1.View, { style: { flex: 1, backgroundColor: '#fbf4fa', padding: '14px 10px', borderRadius: '12px' }, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { fontSize: '12px' }), children: "\u91C7\u7528 B \u65B9\u65B9\u6848" }), (0, jsx_runtime_1.jsxs)(components_1.Text, { style: { display: 'block', fontSize: '25px', fontWeight: 'bold', color: '#a1709c', marginTop: '5px' }, children: [summary.partner_a_supported_b, " \u6B21"] })] })] }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { marginTop: '12px', fontSize: '12px' }), children: "\u8FD9\u91CC\u7684 A\u3001B \u662F\u5404\u81EA\u63D0\u4EA4\u65B9\u6848\u7684\u89D2\u8272\uFF0C\u4E0D\u4EE3\u8868\u8C01\u8D62\u8C01\u8F93\uFF0C\u4E5F\u4E0D\u610F\u5473\u7740\u53E6\u4E00\u65B9\u5FC5\u987B\u8BA9\u6B65\u3002" })] }), (0, jsx_runtime_1.jsxs)(components_1.View, { style: card, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: heading, children: "\u6700\u8FD1 30 \u5929" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: muted, children: insights ? `共同认可的 A/B 方案：${insights.window_verified_decisions} 次` : '近期统计暂时不可用' }), insights && insights.insight_text ? ((0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { color: '#946083', marginTop: '8px' }), children: insights.insight_text })) : ((0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { marginTop: '6px', fontSize: '12px' }), children: "\u91CD\u8981\u7684\u4E0D\u662F\u6B21\u6570\u591A\u5C11\uFF0C\u800C\u662F\u4F60\u4EEC\u613F\u610F\u542C\u89C1\u5F7C\u6B64\u3002" }))] }), (0, jsx_runtime_1.jsxs)(components_1.View, { style: card, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: heading, children: "\u2661 \u5171\u540C\u51B3\u5B9A\u7684\u56DE\u5FC6" }), history.length === 0 ? ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { marginBottom: '8px' }), children: "\u8FD8\u6CA1\u6709\u7B26\u5408\u8BB0\u5F55\u6761\u4EF6\u7684\u5171\u540C\u9009\u62E9\u3002" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: muted, children: "\u5F53\u53CC\u65B9\u90FD\u8BA4\u53EF A \u6216 B \u7684\u6700\u7EC8\u65B9\u6848\u540E\uFF0C\u8FD9\u91CC\u4F1A\u51FA\u73B0\u7B2C\u4E00\u6761\u8BB0\u5F55\u3002" })] })) : (history.map((item, index) => ((0, jsx_runtime_1.jsxs)(components_1.View, { style: { padding: '14px 0', borderBottom: index === history.length - 1 ? 'none' : '1px solid #edf0f6' }, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', color: '#34415e', fontSize: '16px', fontWeight: 'bold', marginBottom: '6px' }, children: item.title }), (0, jsx_runtime_1.jsxs)(components_1.Text, { style: muted, children: ["\u5171\u540C\u91C7\u7528\u65B9\u6848 ", item.supported_partner, " \u00B7 \u7ED3\u679C\u7248\u672C ", item.confirmed_revision] }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { fontSize: '12px', marginBottom: '8px' }), children: item.recorded_at ? `记录日期：${item.recorded_at.slice(0, 10)}` : '已存入共同记录' }), (0, jsx_runtime_1.jsx)(components_1.Button, { size: 'mini', onClick: () => void openDecision(item.case_id), style: { marginLeft: 0, backgroundColor: '#edf0f9', color: '#556ba0', borderRadius: '10px' }, children: "\u67E5\u770B\u8FD9\u6B21\u51B3\u5B9A" })] }, `${item.case_id}-${item.confirmed_revision}`)))), summary.verified_decisions > history.length && ((0, jsx_runtime_1.jsxs)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { marginTop: '12px', fontSize: '12px' }), children: ["\u5F53\u524D\u5C55\u793A\u6700\u8FD1 ", history.length, " \u6761\u8BB0\u5F55\u3002"] }))] }), (0, jsx_runtime_1.jsx)(components_1.Button, { onClick: () => void refresh(), style: { backgroundColor: '#edf0f8', color: '#59647f', borderRadius: '14px' }, children: "\u5237\u65B0\u7231\u60C5\u94F6\u884C" })] })) : null] }));
}
exports.default = (0, privacy_page_1.privacyPage)(LoveBank);
