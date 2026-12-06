"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
const jsx_runtime_1 = require("react/jsx-runtime");
const privacy_page_1 = require("../../components/privacy-page");
const react_1 = require("react");
const taro_1 = require("@tarojs/taro");
const components_1 = require("@tarojs/components");
const decision_api_1 = require("../../services/decision-api");
const couple_api_1 = require("../../services/couple-api");
const auth_session_1 = require("../../services/auth-session");
const api_client_1 = require("../../services/api-client");
require("./index.scss");
const FEATURE_OPTIONS = [
    { key: 'indoor', label: '室内' },
    { key: 'outdoor', label: '户外' },
    { key: 'quiet', label: '安静' },
    { key: 'vegetarian', label: '素食友好' },
    { key: 'wheelchair_accessible', label: '无障碍' },
    { key: 'public_transport', label: '公共交通方便' },
    { key: 'pet_friendly', label: '允许宠物' }
];
const CURRENCIES = [
    { key: 'CNY', label: '¥ 人民币' },
    { key: 'GBP', label: '£ 英镑' },
    { key: 'USD', label: '$ 美元' },
    { key: 'EUR', label: '€ 欧元' }
];
const cardText = '#34445e';
const mutedText = '#8193ae';
const smallTextStyle = { display: 'block', fontSize: '13px', lineHeight: '1.55', color: mutedText };
const itemLabelStyle = { display: 'block', marginTop: '18px', marginBottom: '9px', fontSize: '15px', fontWeight: '600', color: cardText };
const itemInputStyle = { width: '100%', height: '46px', backgroundColor: '#ffffff', border: '1px solid #e5eaf4', borderRadius: '12px', padding: '0 14px', fontSize: '15px', color: cardText, boxSizing: 'border-box' };
function parseMoney(raw, label) {
    const value = raw.trim();
    if (!value)
        return null;
    if (!/^\d+(?:\.\d{1,2})?$/.test(value)) {
        throw new Error(`${label}请输入非负金额，最多两位小数`);
    }
    const [whole, fraction = ''] = value.split('.');
    const minor = Number(whole) * 100 + Number(fraction.padEnd(2, '0'));
    if (!Number.isSafeInteger(minor) || minor > 1000000000) {
        throw new Error(`${label}超出允许范围`);
    }
    return minor;
}
function parseMinutes(raw, label) {
    const value = raw.trim();
    if (!value)
        return null;
    if (!/^\d+$/.test(value)) {
        throw new Error(`${label}请输入整数分钟`);
    }
    const minutes = Number(value);
    if (!Number.isSafeInteger(minutes) || minutes < 1 || minutes > 10080) {
        throw new Error(`${label}必须在 1 至 10080 分钟之间`);
    }
    return minutes;
}
function moneyText(value) {
    return value === null ? '' : String(value / 100);
}
function includesExactly(a, b) {
    return a.length === b.length && a.every(value => b.includes(value));
}
function matchesConditions(saved, expected) {
    return saved.budget_max_minor === expected.budget_max_minor &&
        saved.available_minutes === expected.available_minutes &&
        saved.option_cost_minor === expected.option_cost_minor &&
        saved.option_minutes === expected.option_minutes &&
        saved.currency === expected.currency &&
        includesExactly(saved.required_features, expected.required_features) &&
        includesExactly(saved.offered_features, expected.offered_features);
}
async function readConditions(caseId) {
    return (0, api_client_1.authenticatedRequest)(`/api/v1/decisions/${caseId}/constraints`, 'GET');
}
async function saveConditions(caseId, payload) {
    // 数组属于后端约定的 JSON 数据类型。仅做 TS 类型适配，数据不转换为字符串。
    const data = payload;
    return (0, api_client_1.authenticatedRequest)(`/api/v1/decisions/${caseId}/constraints`, 'PATCH', data);
}
function MyProposal({ guard }) {
    var _a;
    const router = (0, taro_1.useRouter)();
    const caseId = typeof ((_a = router.params) === null || _a === void 0 ? void 0 : _a.caseId) === 'string' ? router.params.caseId : '';
    const isDemo = !caseId;
    const [option, setOption] = (0, react_1.useState)('');
    const [reason, setReason] = (0, react_1.useState)('');
    const [decision, setDecision] = (0, react_1.useState)(null);
    const [mySide, setMySide] = (0, react_1.useState)(null);
    const [loading, setLoading] = (0, react_1.useState)(false);
    const [error, setError] = (0, react_1.useState)('');
    const [submitting, setSubmitting] = (0, react_1.useState)(false);
    const [submittedSide, setSubmittedSide] = (0, react_1.useState)(null);
    const requestVersion = (0, react_1.useRef)(0);
    const writeLock = (0, react_1.useRef)(false);
    const confirmationLock = (0, react_1.useRef)(false);
    const [expanded, setExpanded] = (0, react_1.useState)(false);
    const [structuredEnabled, setStructuredEnabled] = (0, react_1.useState)(false);
    const [myConditionsSaved, setMyConditionsSaved] = (0, react_1.useState)(false);
    const [partnerConditionsSaved, setPartnerConditionsSaved] = (0, react_1.useState)(false);
    const [conditionsLoaded, setConditionsLoaded] = (0, react_1.useState)(false);
    const [conditionsError, setConditionsError] = (0, react_1.useState)('');
    const [conditionsEditable, setConditionsEditable] = (0, react_1.useState)(false);
    const [budget, setBudget] = (0, react_1.useState)('');
    const [timeAvailable, setTimeAvailable] = (0, react_1.useState)('');
    const [optionCost, setOptionCost] = (0, react_1.useState)('');
    const [optionTime, setOptionTime] = (0, react_1.useState)('');
    const [currency, setCurrency] = (0, react_1.useState)('');
    const [requiredFeatures, setRequiredFeatures] = (0, react_1.useState)([]);
    const [offeredFeatures, setOfferedFeatures] = (0, react_1.useState)([]);
    const [saveNotice, setSaveNotice] = (0, react_1.useState)('');
    const loadDecision = async () => {
        var _a, _b, _c;
        try {
            if (!guard.current())
                return;
            if (isDemo)
                return;
            const version = ++requestVersion.current;
            setLoading(true);
            setError('');
            setConditionsLoaded(false);
            setConditionsError('');
            setSaveNotice('');
            try {
                // 独立登录身份确定 A/B，绝不能用“谁发起邀请”推断归属。
                const detail = await guard.run(() => (0, decision_api_1.getDecisionDetail)(caseId));
                const couple = await guard.run(() => (0, couple_api_1.getMyCouple)());
                if (version !== requestVersion.current)
                    return;
                const userId = (_a = (0, auth_session_1.getAuthSession)()) === null || _a === void 0 ? void 0 : _a.userId;
                const side = userId === couple.partner_a_id ? 'A'
                    : userId === couple.partner_b_id ? 'B' : null;
                if (!side)
                    throw new Error('无法确认当前账户的情侣身份，请重新登录');
                setMySide(side);
                setDecision(detail);
                const myOption = side === 'A' ? detail.option_a : detail.option_b;
                const myReason = side === 'A' ? detail.reason_a : detail.reason_b;
                setOption(myOption || '');
                setReason(myReason || '');
                setSubmittedSide((myOption === null || myOption === void 0 ? void 0 : myOption.trim()) && (myReason === null || myReason === void 0 ? void 0 : myReason.trim()) ? side : null);
                // 条件读取失败不阻断“普通文字方案”，但不可盲目覆盖未知条件。
                try {
                    const overview = await guard.run(() => readConditions(caseId));
                    if (version !== requestVersion.current)
                        return;
                    const ownRow = side === 'A' ? overview.partner_a : overview.partner_b;
                    const partnerRow = side === 'A' ? overview.partner_b : overview.partner_a;
                    setMyConditionsSaved(Boolean(ownRow));
                    setPartnerConditionsSaved(Boolean(partnerRow));
                    setConditionsEditable(overview.editable);
                    setConditionsLoaded(true);
                    setStructuredEnabled(Boolean(ownRow));
                    // 再次进入页面也保持快速填写的简洁布局；已保存条件不会丢失。
                    setExpanded(false);
                    setBudget(moneyText((_b = ownRow === null || ownRow === void 0 ? void 0 : ownRow.budget_max_minor) !== null && _b !== void 0 ? _b : null));
                    setTimeAvailable((ownRow === null || ownRow === void 0 ? void 0 : ownRow.available_minutes) === null || (ownRow === null || ownRow === void 0 ? void 0 : ownRow.available_minutes) === undefined ? '' : String(ownRow.available_minutes));
                    setOptionCost(moneyText((_c = ownRow === null || ownRow === void 0 ? void 0 : ownRow.option_cost_minor) !== null && _c !== void 0 ? _c : null));
                    setOptionTime((ownRow === null || ownRow === void 0 ? void 0 : ownRow.option_minutes) === null || (ownRow === null || ownRow === void 0 ? void 0 : ownRow.option_minutes) === undefined ? '' : String(ownRow.option_minutes));
                    setCurrency((ownRow === null || ownRow === void 0 ? void 0 : ownRow.currency) || '');
                    setRequiredFeatures((ownRow === null || ownRow === void 0 ? void 0 : ownRow.required_features) || []);
                    setOfferedFeatures((ownRow === null || ownRow === void 0 ? void 0 : ownRow.offered_features) || []);
                }
                catch (caught) {
                    if (!guard.current())
                        return;
                    if (version !== requestVersion.current)
                        return;
                    setConditionsError(caught instanceof Error ? caught.message : '暂时无法读取附加条件');
                    setConditionsLoaded(false);
                }
            }
            catch (caught) {
                if (!guard.current())
                    return;
                if (version !== requestVersion.current)
                    return;
                setDecision(null);
                setMySide(null);
                setError(caught instanceof Error ? caught.message : '无法读取决策信息');
            }
            finally {
                if (version === requestVersion.current)
                    setLoading(false);
            }
        }
        catch (_d) {
            if (guard.current())
                guard.fire(() => taro_1.default.showToast({ title: '操作未确认，请刷新', icon: 'none' }));
            return;
        }
    };
    (0, react_1.useEffect)(() => {
        if (!isDemo)
            void loadDecision();
    }, []);
    const canSubmit = isDemo || (!!decision && !!mySide && decision.invitation_status === 'accepted' &&
        decision.status === 'created');
    const inputsEnabled = !submitting && canSubmit;
    const structuredInputsEnabled = inputsEnabled && (isDemo || conditionsEditable);
    const toggleFeature = (feature, kind) => {
        if (!structuredInputsEnabled)
            return;
        if (kind === 'required') {
            setRequiredFeatures(previous => previous.includes(feature)
                ? previous.filter(item => item !== feature) : [...previous, feature]);
        }
        else {
            setOfferedFeatures(previous => previous.includes(feature)
                ? previous.filter(item => item !== feature) : [...previous, feature]);
        }
    };
    const handleSubmit = async () => {
        try {
            if (!guard.current())
                return;
            if (submitting || writeLock.current || confirmationLock.current)
                return;
            const cleanedOption = option.trim();
            const cleanedReason = reason.trim();
            if (!cleanedOption || !cleanedReason) {
                guard.fire(() => taro_1.default.showToast({ title: '请填写方案和理由', icon: 'none' }));
                return;
            }
            if (isDemo) {
                guard.fire(() => taro_1.default.showToast({ title: '演示模式，不会保存', icon: 'none', duration: 2500 }));
                return;
            }
            if (!canSubmit) {
                guard.fire(() => taro_1.default.showToast({ title: '邀请未接受或已进入推荐阶段', icon: 'none' }));
                return;
            }
            let conditionPayload = null;
            if (structuredEnabled) {
                if (!conditionsLoaded) {
                    guard.fire(() => taro_1.default.showToast({ title: '请先确认已有条件', icon: 'none' }));
                    return;
                }
                try {
                    const budgetValue = parseMoney(budget, '预算上限');
                    const costValue = parseMoney(optionCost, '预计费用');
                    conditionPayload = {
                        budget_max_minor: budgetValue,
                        available_minutes: parseMinutes(timeAvailable, '可用时间'),
                        required_features: requiredFeatures,
                        option_cost_minor: costValue,
                        option_minutes: parseMinutes(optionTime, '方案预计耗时'),
                        offered_features: offeredFeatures,
                        currency: budgetValue !== null || costValue !== null ? currency : null
                    };
                    if ((budgetValue !== null || costValue !== null) && !currency) {
                        throw new Error('填写金额时请选择币种');
                    }
                    if (budgetValue !== null && costValue === null) {
                        throw new Error('填写预算时，请同时填写自己方案的预计费用');
                    }
                    if (conditionPayload.available_minutes !== null && conditionPayload.option_minutes === null) {
                        throw new Error('填写可用时间时，请同时填写自己方案的预计耗时');
                    }
                }
                catch (caught) {
                    if (!guard.current())
                        return;
                    guard.fire(() => taro_1.default.showModal({
                        title: '附加条件需要检查',
                        content: caught instanceof Error ? caught.message : '请检查附加条件',
                        showCancel: false
                    }));
                    return;
                }
                if (!myConditionsSaved) {
                    confirmationLock.current = true;
                    let agreed = false;
                    try {
                        const answer = await guard.run(() => taro_1.default.showModal({
                            title: '启用条件比较？',
                            content: '启用后，另一半也必须保存自己的条件记录，才能生成结构化建议。当前版本没有撤销条件模式的入口。',
                            confirmText: '确认启用', cancelText: '再想想'
                        }));
                        agreed = answer.confirm;
                    }
                    finally {
                        confirmationLock.current = false;
                    }
                    if (!agreed)
                        return;
                }
            }
            writeLock.current = true;
            setSubmitting(true);
            setSaveNotice('');
            try {
                const result = await guard.run(() => (0, decision_api_1.submitMyProposal)(caseId, cleanedOption, cleanedReason));
                setSubmittedSide(result.side);
                setDecision(result.decision);
                if (!conditionPayload) {
                    setSaveNotice(partnerConditionsSaved
                        ? '方案已保存。另一半已启用条件比较；你也需要参与条件填写才能生成 V2 建议。'
                        : '方案和理由已保存。');
                    guard.fire(() => taro_1.default.showToast({ title: '我的想法已保存', icon: 'success' }));
                    return;
                }
                // 第二次写入只发生在用户主动启用结构化条件时。
                // 两次 PATCH 不是同一个事务，必须区分“方案已保存”和“条件已确认”。
                try {
                    await guard.run(() => saveConditions(caseId, conditionPayload));
                    setMyConditionsSaved(true);
                    setConditionsLoaded(true);
                    setSaveNotice('方案及结构化条件均已由服务器确认保存。请等待另一半填写条件。');
                    guard.fire(() => taro_1.default.showToast({ title: '方案与条件已保存', icon: 'success' }));
                }
                catch (caught) {
                    if (!guard.current())
                        return;
                    // 只使用 GET 核查是否已保存；绝不因超时自动重发 PATCH。
                    let confirmed = false;
                    try {
                        const overview = await guard.run(() => readConditions(caseId));
                        const own = result.side === 'A' ? overview.partner_a : overview.partner_b;
                        confirmed = !!own && matchesConditions(own, conditionPayload);
                        if (confirmed) {
                            setMyConditionsSaved(true);
                            setConditionsLoaded(true);
                        }
                    }
                    catch (_a) {
                        if (!guard.current())
                            return;
                        // 保留不确定状态，交由用户后续刷新确认。
                    }
                    if (confirmed) {
                        setSaveNotice('方案和条件均已保存，已从服务器重新核对。');
                        guard.fire(() => taro_1.default.showToast({ title: '方案与条件已保存', icon: 'success' }));
                    }
                    else {
                        setSaveNotice('文字方案已保存；附加条件是否成功尚未确认。请刷新核对，勿连续重复提交。');
                        await guard.run(() => taro_1.default.showModal({
                            title: '文字方案已保存',
                            content: '附加条件未获得成功确认。请返回或刷新本页查看状态，确认后再决定是否手动重试。\n\n详情：' +
                                (caught instanceof Error ? caught.message : '网络异常'),
                            showCancel: false
                        }));
                    }
                }
            }
            catch (caught) {
                if (!guard.current())
                    return;
                // 文字方案 PATCH 未获得成功响应时，不自动重发写入。
                setSaveNotice('方案提交未获得成功确认，请重新进入本页核对服务器状态后再操作。');
                await guard.run(() => taro_1.default.showModal({
                    title: '请检查方案状态',
                    content: caught instanceof Error ? caught.message : '提交失败，请刷新确认',
                    showCancel: false
                }));
            }
            finally {
                writeLock.current = false;
                setSubmitting(false);
            }
        }
        catch (_b) {
            if (guard.current())
                guard.fire(() => taro_1.default.showToast({ title: '操作未确认，请刷新', icon: 'none' }));
            return;
        }
    };
    return ((0, jsx_runtime_1.jsx)(components_1.View, { className: 'proposal-page', children: (0, jsx_runtime_1.jsxs)(components_1.View, { className: 'proposal-content', children: [(0, jsx_runtime_1.jsx)(components_1.Text, { className: 'proposal-tag', children: "MY PROPOSAL" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'proposal-title', children: "\u8BF4\u8BF4\u4F60\u7684\u60F3\u6CD5 \u2661" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'proposal-subtitle', children: "\u8BA4\u771F\u8868\u8FBE\u81EA\u5DF1\u7684\u671F\u5F85\uFF0C\u4E5F\u662F\u7406\u89E3\u5F7C\u6B64\u7684\u7B2C\u4E00\u6B65\u3002" }), (0, jsx_runtime_1.jsxs)(components_1.View, { className: 'proposal-topic-card', children: [(0, jsx_runtime_1.jsx)(components_1.Text, { className: 'proposal-topic-label', children: isDemo ? '决策主题 · 演示数据' : '真实共同决策' }), isDemo ? ((0, jsx_runtime_1.jsx)(components_1.Text, { className: 'proposal-topic', children: "\u4E00\u8D77\u770B\u7535\u5F71" })) : loading ? ((0, jsx_runtime_1.jsx)(components_1.Text, { className: 'proposal-topic', children: "\u6B63\u5728\u8BFB\u53D6\u51B3\u7B56\u2026" })) : error ? ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsxs)(components_1.Text, { className: 'proposal-partner-status', children: ["\u52A0\u8F7D\u5931\u8D25\uFF1A", error] }), (0, jsx_runtime_1.jsx)(components_1.Button, { onClick: () => void loadDecision(), children: "\u91CD\u65B0\u52A0\u8F7D" })] })) : ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsx)(components_1.Text, { className: 'proposal-topic', children: (decision === null || decision === void 0 ? void 0 : decision.title) || '等待决策信息' }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'proposal-partner-status', children: (decision === null || decision === void 0 ? void 0 : decision.invitation_status) === 'accepted'
                                        ? decision.status === 'created' ? '双方已进入独立填写阶段' : '当前决策已进入后续阶段，只能查看已保存的内容'
                                        : (decision === null || decision === void 0 ? void 0 : decision.invitation_status) === 'pending' ? '等待另一半接受邀请' : '当前邀请尚不可提交方案' })] }))] }), (0, jsx_runtime_1.jsxs)(components_1.View, { className: 'proposal-form', children: [(0, jsx_runtime_1.jsx)(components_1.Text, { className: 'proposal-heading', style: { marginBottom: '8px' }, children: "\u6211\u7684\u60F3\u6CD5" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, smallTextStyle), { marginBottom: '24px' }), children: "\u5FEB\u901F\u51B3\u7B56\u53EA\u9700\u586B\u5199\u65B9\u6848\u548C\u7406\u7531\uFF0C\u5176\u4ED6\u6761\u4EF6\u5747\u53EF\u9009\u3002" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'proposal-label', children: "\u6211\u7684\u65B9\u6848" }), (0, jsx_runtime_1.jsx)(components_1.Input, { className: 'proposal-input', placeholder: '\u4F8B\u5982\uFF1A\u53BB\u7535\u5F71\u9662\u770B\u65B0\u4E0A\u6620\u7684\u7535\u5F71', maxlength: 200, value: option, disabled: !inputsEnabled, onInput: e => setOption(e.detail.value) }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'proposal-label', children: "\u6211\u7684\u7406\u7531" }), (0, jsx_runtime_1.jsx)(components_1.Textarea, { className: 'proposal-textarea', placeholder: '\u4E3A\u4EC0\u4E48\u4F60\u503E\u5411\u8FD9\u4E2A\u65B9\u6848\uFF1F\u8BF4\u8BF4\u4F60\u7684\u60F3\u6CD5\u548C\u671F\u5F85\u2026\u2026', maxlength: 500, value: reason, disabled: !inputsEnabled, onInput: e => setReason(e.detail.value) }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'proposal-hint', children: "\u4E0D\u7528\u62C5\u5FC3\u8C01\u7684\u65B9\u6848\u66F4\u597D\uFF0C\u91CD\u8981\u7684\u662F\u8BA9\u53E6\u4E00\u534A\u7406\u89E3\u4F60\u7684\u60F3\u6CD5\u3002" })] }), (0, jsx_runtime_1.jsxs)(components_1.View, { style: { marginBottom: '24px' }, children: [partnerConditionsSaved && !myConditionsSaved && ((0, jsx_runtime_1.jsx)(components_1.View, { style: { backgroundColor: '#fff6e8', borderRadius: '12px', padding: '12px 14px', marginBottom: '10px' }, children: (0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, smallTextStyle), { color: '#996b35' }), children: "\u53E6\u4E00\u534A\u5DF2\u542F\u7528\u6761\u4EF6\u6BD4\u8F83\u3002\u8981\u751F\u6210\u7ED3\u6784\u5316\u5EFA\u8BAE\uFF0C\u4F60\u4E5F\u9700\u8981\u4FDD\u5B58\u81EA\u5DF1\u7684\u6761\u4EF6\u8BB0\u5F55\u3002" }) })), (0, jsx_runtime_1.jsxs)(components_1.View, { onClick: () => setExpanded(previous => !previous), style: {
                                backgroundColor: '#f2f0ff', borderRadius: '14px', padding: '14px 16px',
                                border: '1px solid #e8e8f6'
                            }, children: [(0, jsx_runtime_1.jsxs)(components_1.View, { style: { display: 'flex', alignItems: 'center', justifyContent: 'space-between' }, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: { fontSize: '15px', fontWeight: '600', color: cardText }, children: myConditionsSaved ? '✓ 已保存高级条件' : structuredEnabled ? '✓ 已选择高级条件' : '＋ 高级条件（可选）' }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: { fontSize: '13px', color: '#7d86a0' }, children: expanded ? '收起 ⌃' : '展开 ⌄' })] }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, smallTextStyle), { marginTop: '5px' }), children: "\u9884\u7B97 \u00B7 \u65F6\u95F4 \u00B7 \u5FC5\u8981\u6761\u4EF6\u3002\u65E5\u5E38\u51B3\u5B9A\u53EF\u76F4\u63A5\u8DF3\u8FC7\u3002" })] }), conditionsError && !isDemo && ((0, jsx_runtime_1.jsxs)(components_1.View, { style: { marginTop: '10px' }, children: [(0, jsx_runtime_1.jsxs)(components_1.Text, { style: Object.assign(Object.assign({}, smallTextStyle), { color: '#b3566e' }), children: ["\u9644\u52A0\u6761\u4EF6\u8BFB\u53D6\u5931\u8D25\uFF1A", conditionsError] }), (0, jsx_runtime_1.jsx)(components_1.Button, { onClick: () => void loadDecision(), style: { marginTop: '8px' }, children: "\u5237\u65B0\u6761\u4EF6\u72B6\u6001" })] })), expanded && ((0, jsx_runtime_1.jsxs)(components_1.View, { className: 'proposal-form', style: { backgroundColor: '#f2f0ff', marginTop: '10px', marginBottom: '0' }, children: [(0, jsx_runtime_1.jsxs)(components_1.View, { onClick: () => {
                                        if (!structuredInputsEnabled || (!isDemo && !conditionsLoaded))
                                            return;
                                        if (myConditionsSaved && structuredEnabled) {
                                            guard.fire(() => taro_1.default.showToast({ title: '已保存的条件模式暂不可撤销', icon: 'none' }));
                                            return;
                                        }
                                        setStructuredEnabled(previous => !previous);
                                    }, style: {
                                        border: '1px solid #dfe5f4', borderRadius: '12px',
                                        padding: '14px', backgroundColor: structuredEnabled ? '#e5f1ff' : '#fff'
                                    }, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', fontSize: '15px', fontWeight: '600', color: cardText }, children: structuredEnabled ? '☑ 我参与条件比较' : '□ 我想参与条件比较' }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, smallTextStyle), { marginTop: '5px' }), children: "\u53EA\u6709\u52FE\u9009\u5E76\u4FDD\u5B58\u540E\u624D\u4F1A\u542F\u7528\uFF1B\u53CC\u65B9\u90FD\u9700\u8981\u63D0\u4EA4\u6761\u4EF6\u8BB0\u5F55\u3002" })] }), structuredEnabled && ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: itemLabelStyle, children: "\u5E01\u79CD\uFF08\u586B\u5199\u91D1\u989D\u65F6\u5FC5\u9009\uFF09" }), (0, jsx_runtime_1.jsx)(components_1.View, { style: { display: 'flex', flexWrap: 'wrap', gap: '8px' }, children: CURRENCIES.map(item => ((0, jsx_runtime_1.jsx)(components_1.View, { onClick: () => { if (structuredInputsEnabled)
                                                    setCurrency(item.key); }, style: { backgroundColor: currency === item.key ? '#dceaff' : '#ffffff',
                                                    border: currency === item.key ? '1px solid #759bdf' : '1px solid #e5eaf4',
                                                    borderRadius: '10px', padding: '8px 12px' }, children: (0, jsx_runtime_1.jsx)(components_1.Text, { style: { fontSize: '14px', color: cardText }, children: item.label }) }, item.key))) }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: itemLabelStyle, children: "\u6211\u7684\u9884\u7B97\u4E0A\u9650" }), (0, jsx_runtime_1.jsx)(components_1.Input, { type: 'digit', value: budget, disabled: !structuredInputsEnabled, onInput: e => setBudget(e.detail.value), placeholder: '\u4F8B\u5982\uFF1A30.00', style: itemInputStyle }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: itemLabelStyle, children: "\u6211\u7684\u53EF\u7528\u65F6\u95F4\uFF08\u5206\u949F\uFF09" }), (0, jsx_runtime_1.jsx)(components_1.Input, { type: 'number', value: timeAvailable, disabled: !structuredInputsEnabled, onInput: e => setTimeAvailable(e.detail.value), placeholder: '\u4F8B\u5982\uFF1A180', style: itemInputStyle }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: itemLabelStyle, children: "\u6211\u7684\u65B9\u6848\u9884\u8BA1\u8D39\u7528" }), (0, jsx_runtime_1.jsx)(components_1.Input, { type: 'digit', value: optionCost, disabled: !structuredInputsEnabled, onInput: e => setOptionCost(e.detail.value), placeholder: '\u4F8B\u5982\uFF1A25.00', style: itemInputStyle }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: itemLabelStyle, children: "\u6211\u7684\u65B9\u6848\u9884\u8BA1\u8017\u65F6\uFF08\u5206\u949F\uFF09" }), (0, jsx_runtime_1.jsx)(components_1.Input, { type: 'number', value: optionTime, disabled: !structuredInputsEnabled, onInput: e => setOptionTime(e.detail.value), placeholder: '\u4F8B\u5982\uFF1A120', style: itemInputStyle }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: itemLabelStyle, children: "\u6211\u7684\u5FC5\u8981\u6761\u4EF6\uFF08\u53EF\u591A\u9009\uFF09" }), (0, jsx_runtime_1.jsx)(components_1.View, { style: { display: 'flex', flexWrap: 'wrap', gap: '8px' }, children: FEATURE_OPTIONS.map(item => {
                                                const selected = requiredFeatures.includes(item.key);
                                                return ((0, jsx_runtime_1.jsx)(components_1.View, { onClick: () => toggleFeature(item.key, 'required'), style: { backgroundColor: selected ? '#dceaff' : '#ffffff',
                                                        border: selected ? '1px solid #759bdf' : '1px solid #e5eaf4',
                                                        borderRadius: '10px', padding: '8px 12px' }, children: (0, jsx_runtime_1.jsxs)(components_1.Text, { style: { fontSize: '14px', color: cardText }, children: [selected ? '✓ ' : '', item.label] }) }, item.key));
                                            }) }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: itemLabelStyle, children: "\u6211\u7684\u65B9\u6848\u5B9E\u9645\u5177\u5907\u7684\u6761\u4EF6\uFF08\u53EF\u591A\u9009\uFF09" }), (0, jsx_runtime_1.jsx)(components_1.View, { style: { display: 'flex', flexWrap: 'wrap', gap: '8px' }, children: FEATURE_OPTIONS.map(item => {
                                                const selected = offeredFeatures.includes(item.key);
                                                return ((0, jsx_runtime_1.jsx)(components_1.View, { onClick: () => toggleFeature(item.key, 'offered'), style: { backgroundColor: selected ? '#dceaff' : '#ffffff',
                                                        border: selected ? '1px solid #759bdf' : '1px solid #e5eaf4',
                                                        borderRadius: '10px', padding: '8px 12px' }, children: (0, jsx_runtime_1.jsxs)(components_1.Text, { style: { fontSize: '14px', color: cardText }, children: [selected ? '✓ ' : '', item.label] }) }, item.key));
                                            }) }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, smallTextStyle), { marginTop: '18px' }), children: "\u91D1\u989D\u4EE5\u6240\u9009\u5E01\u79CD\u586B\u5199\uFF08\u5982 \u00A330 \u586B 30\uFF09\u3002\u6709\u9884\u7B97\u8981\u6C42\u65F6\uFF0C\u53CC\u65B9\u90FD\u9700\u586B\u9884\u8BA1\u8D39\u7528\u5E76\u7EDF\u4E00\u5E01\u79CD\uFF1B \u6709\u53EF\u7528\u65F6\u95F4\u9650\u5236\u65F6\uFF0C\u53CC\u65B9\u90FD\u9700\u586B\u9884\u8BA1\u8017\u65F6\u3002\u7CFB\u7EDF\u4E0D\u4F1A\u6838\u5B9E\u4EF7\u683C\u6216\u5B9E\u9645\u5B89\u6392\u3002" }), myConditionsSaved && ((0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, smallTextStyle), { color: '#488774', marginTop: '16px' }), children: "\u2713 \u5DF2\u6709\u672C\u4EBA\u6761\u4EF6\u8BB0\u5F55\u3002\u4EC5\u5728\u751F\u6210\u5EFA\u8BAE\u524D\u53EF\u4FEE\u6539\u3002" }))] }))] }))] }), (0, jsx_runtime_1.jsxs)(components_1.View, { className: 'proposal-partner-card', children: [(0, jsx_runtime_1.jsx)(components_1.Text, { className: 'proposal-partner-title', children: "\u53E6\u4E00\u534A\u7684\u60F3\u6CD5" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'proposal-partner-status', children: "\u7531\u53E6\u4E00\u534A\u5728\u81EA\u5DF1\u7684\u8D26\u53F7\u4E2D\u72EC\u7ACB\u586B\u5199" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'proposal-partner-description', children: "\u6BCF\u4E2A\u4EBA\u53EA\u80FD\u63D0\u4EA4\u81EA\u5DF1\u7684\u65B9\u6848\u548C\u7406\u7531\u3002\u82E5\u542F\u7528\u6761\u4EF6\u6BD4\u8F83\uFF0C\u4E5F\u9700\u8981\u53E6\u4E00\u534A\u5355\u72EC\u63D0\u4EA4\u6761\u4EF6\u3002" })] }), submittedSide && !isDemo && ((0, jsx_runtime_1.jsxs)(components_1.View, { className: 'proposal-partner-card', children: [(0, jsx_runtime_1.jsx)(components_1.Text, { className: 'proposal-partner-title', children: "\u2661 \u6211\u7684\u60F3\u6CD5\u5DF2\u4FDD\u5B58" }), (0, jsx_runtime_1.jsxs)(components_1.Text, { className: 'proposal-partner-description', children: ["\u670D\u52A1\u5668\u5DF2\u786E\u8BA4\u4FDD\u5B58\u4F60\u7684\u65B9\u6848\u548C\u7406\u7531\u3002", myConditionsSaved ? '你的结构化条件也已保存。' : ''] })] })), saveNotice !== '' && ((0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', color: '#567491', fontSize: '13px', lineHeight: '1.55', marginBottom: '14px' }, children: saveNotice })), (0, jsx_runtime_1.jsx)(components_1.Button, { className: 'proposal-button', loading: submitting, disabled: submitting || loading || (!isDemo && !canSubmit), onClick: () => void handleSubmit(), children: submitting ? '正在保存…' : isDemo ? '检查我的填写' : structuredEnabled ? '保存方案与附加条件' : '保存我的方案和理由' }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'proposal-notice', children: isDemo ? '当前仅为前端演示，不会保存或提交真实方案。'
                        : '真实方案通过微信登录身份提交；预算与条件仅在你主动启用时保存。' })] }) }));
}
exports.default = (0, privacy_page_1.privacyPage)(MyProposal);
