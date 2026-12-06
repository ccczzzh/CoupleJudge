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
// 真实共同决策建议页：不在前端判断谁赢谁输。
// 所有风险识别、推荐类型、身份授权和重复生成保护均以 FastAPI 为准。
// 安全建议必须与普通共同决策分流，不能引导用户继续随机裁决或强制折中。
const ORDINARY_STRATEGIES = [
    'shared_choice',
    'guided_compromise',
    'option_a_feasible',
    'option_b_feasible',
    'both_feasible',
    'neither_feasible',
    'keyword_weighted_random'
];
function readSavedRandomDisplay(saved, detail) {
    var _a;
    const content = saved.recommendation.trim();
    const matched = /^本次(?:通过关键词加权)?随机抽中了方案\s*([AB])\s*[：:]\s*/.exec(content);
    if (!matched)
        return null;
    const side = matched[1];
    const optionText = (_a = (side === 'A' ? detail.option_a : detail.option_b)) === null || _a === void 0 ? void 0 : _a.trim();
    if (!optionText)
        return null;
    // 对照服务器的方案正文，防止因文案格式变化而错误展示抽签结果。
    if (!content.slice(matched[0].length).startsWith(optionText))
        return null;
    const remainder = content.slice(matched[0].length + optionText.length);
    // 必须确认完整方案的结束边界；新格式无法确认时回退显示原始推荐。
    if (remainder && !remainder.startsWith('。'))
        return null;
    // 正向条件提醒没有‘提醒：’前缀。保留全部尾文，避免新格式或多句提醒丢失。
    const reminder = remainder.slice(1).replace(/^提醒[：:]/, '').trim() || null;
    return { side, optionText, reminder };
}
function DecisionRecommendation({ guard }) {
    const router = (0, taro_1.useRouter)();
    const caseId = typeof router.params.caseId === 'string'
        ? router.params.caseId
        : '';
    const [decision, setDecision] = (0, react_1.useState)(null);
    const [recommendation, setRecommendation] = (0, react_1.useState)(null);
    const [loading, setLoading] = (0, react_1.useState)(true);
    const [loadingError, setLoadingError] = (0, react_1.useState)('');
    const [generating, setGenerating] = (0, react_1.useState)(false);
    // A/B 是情侣绑定角色，不是决策的邀请发起人。
    // 仅在已核实当前微信会话与情侣关系时，展示‘我的/另一半的方案’。
    const [viewerSide, setViewerSide] = (0, react_1.useState)(null);
    const generationLock = (0, react_1.useRef)(false);
    const requestVersion = (0, react_1.useRef)(0);
    const loadViewerSide = async (version, expectedCoupleId) => {
        try {
            if (!guard.current())
                return;
            try {
                const couple = await guard.run(() => (0, couple_api_1.getMyCouple)());
                if (version !== requestVersion.current)
                    return;
                const session = (0, auth_session_1.getAuthSession)();
                const userId = session === null || session === void 0 ? void 0 : session.userId.toLowerCase();
                if (!userId || couple.couple_id !== expectedCoupleId || couple.status !== 'active')
                    return;
                if (userId === couple.partner_a_id.toLowerCase()) {
                    setViewerSide('A');
                }
                else if (userId === couple.partner_b_id.toLowerCase()) {
                    setViewerSide('B');
                }
            }
            catch (_a) {
                if (!guard.current())
                    return;
                // 身份辅助标签查询失败不能阻断推荐数据读取。
            }
        }
        catch (_b) {
            if (guard.current())
                guard.fire(() => taro_1.default.showToast({ title: '操作未确认，请刷新', icon: 'none' }));
            return;
        }
    };
    const readPage = async () => {
        try {
            if (!guard.current())
                return;
            const version = ++requestVersion.current;
            setLoading(true);
            setLoadingError('');
            setRecommendation(null);
            setDecision(null);
            setViewerSide(null);
            if (!caseId) {
                setLoadingError('没有收到决策编号，请从「我的决策」重新进入');
                setLoading(false);
                return;
            }
            try {
                const detail = await guard.run(() => (0, decision_api_1.getDecisionDetail)(caseId));
                if (version !== requestVersion.current)
                    return;
                setDecision(detail);
                // 独立读取真实登录账号身份，不延迟推荐内容加载。
                // 如果无法确认身份，就只显示方案正文，不推断它属于谁。
                void loadViewerSide(version, detail.couple_id);
                // 已生成的建议必须从服务器读取，不得重复 POST 或在前端重新推断策略。
                if (detail.status === 'recommended' ||
                    detail.status === 'awaiting_outcome' ||
                    detail.status === 'completed') {
                    const saved = await guard.run(() => (0, decision_api_1.getDecisionRecommendation)(caseId));
                    if (version !== requestVersion.current)
                        return;
                    setRecommendation(saved);
                }
            }
            catch (error) {
                if (!guard.current())
                    return;
                if (version !== requestVersion.current)
                    return;
                const message = error instanceof Error
                    ? error.message
                    : '读取共同决策失败，请稍后再试';
                setLoadingError(message);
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
    (0, react_1.useEffect)(() => {
        void readPage();
    }, []);
    const bothSubmitted = decision !== null &&
        Boolean(decision.option_a && decision.option_a.trim()) &&
        Boolean(decision.reason_a && decision.reason_a.trim()) &&
        Boolean(decision.option_b && decision.option_b.trim()) &&
        Boolean(decision.reason_b && decision.reason_b.trim());
    const canGenerate = decision !== null &&
        decision.invitation_status === 'accepted' &&
        decision.status === 'created' &&
        bothSubmitted &&
        !recommendation;
    // 只使用后端持久化的 strategy，而不是在前端另写一套不一致的风险词典。
    const isSafetyRecommendation = (recommendation === null || recommendation === void 0 ? void 0 : recommendation.strategy) === 'safety_support';
    const isOrdinaryRecommendation = Boolean(recommendation && ORDINARY_STRATEGIES.includes(recommendation.strategy));
    const isUnsupportedRecommendation = Boolean(recommendation && !isSafetyRecommendation && !isOrdinaryRecommendation);
    // 只对真正抽出 A/B 的普通推荐做友好排版；旧版、共同选择和安全策略不冒充随机结果。
    const randomDisplay = recommendation && isOrdinaryRecommendation && decision
        ? readSavedRandomDisplay(recommendation, decision)
        : null;
    // 这里的‘我’指当前登录用户，不根据谁创建了本次邀请推断 A/B。
    const selectedSource = randomDisplay && viewerSide
        ? (randomDisplay.side === viewerSide ? '我的方案' : '另一半的方案')
        : null;
    const generate = async () => {
        try {
            if (!guard.current())
                return;
            if (!canGenerate || generating || generationLock.current || !caseId)
                return;
            const confirmation = await guard.run(() => taro_1.default.showModal({
                title: '生成共同决策建议？',
                content: '将根据双方的方案和理由生成一次讨论建议。遇到可能的安全风险会改为安全提示。每份决策只生成一次。',
                confirmText: '生成建议',
                cancelText: '再想想'
            }));
            if (!confirmation.confirm || generationLock.current)
                return;
            generationLock.current = true;
            setGenerating(true);
            try {
                const result = await guard.run(() => (0, decision_api_1.createDecisionRecommendation)(caseId));
                setRecommendation(result);
                setDecision(previous => previous
                    ? Object.assign(Object.assign({}, previous), { status: result.status }) : previous);
                guard.fire(() => taro_1.default.showToast({ title: '结果已生成', icon: 'success' }));
            }
            catch (error) {
                if (!guard.current())
                    return;
                const message = error instanceof Error ? error.message : '生成建议失败';
                // 另一部手机可能已经生成过。只尝试 GET，不会重复 POST。
                if (message.includes('已生成建议') || message.includes('重复推荐')) {
                    try {
                        const saved = await guard.run(() => (0, decision_api_1.getDecisionRecommendation)(caseId));
                        setRecommendation(saved);
                        setDecision(previous => previous
                            ? Object.assign(Object.assign({}, previous), { status: saved.status }) : previous);
                        return;
                    }
                    catch (_a) {
                        if (!guard.current())
                            return;
                        // 保留原来的具体业务错误，用户可选择刷新。
                    }
                }
                guard.fire(() => taro_1.default.showModal({
                    title: '暂时无法生成建议',
                    content: message,
                    showCancel: false
                }));
            }
            finally {
                generationLock.current = false;
                setGenerating(false);
            }
        }
        catch (_b) {
            if (guard.current())
                guard.fire(() => taro_1.default.showToast({ title: '操作未确认，请刷新', icon: 'none' }));
            return;
        }
    };
    return ((0, jsx_runtime_1.jsxs)(components_1.View, { style: { minHeight: '100vh', backgroundColor: '#f7f8fc', padding: '28px 20px', boxSizing: 'border-box' }, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', color: '#8da0c0', letterSpacing: '2px', fontSize: '11px', marginBottom: '8px' }, children: isSafetyRecommendation ? 'SAFETY FIRST' : 'OUR RECOMMENDATION' }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', color: '#34415e', fontWeight: 'bold', fontSize: '24px', marginBottom: '8px' }, children: isSafetyRecommendation ? '先照顾好自己的安全' : '一起寻找答案 ♡' }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', color: '#78849c', fontSize: '13px', lineHeight: '22px', marginBottom: '24px' }, children: isSafetyRecommendation
                    ? '当描述中可能涉及人身安全、威胁或胁迫时，安全比作出共同选择更重要。'
                    : '尊重双方的想法，寻找可行的共同选择，而不是评判谁对谁错。' }), (0, jsx_runtime_1.jsx)(components_1.View, { style: { borderRadius: '18px', backgroundColor: '#fff', padding: '24px 18px', marginBottom: '18px' }, children: loading ? ((0, jsx_runtime_1.jsx)(components_1.Text, { style: { color: '#77849d', fontSize: '14px' }, children: "\u6B63\u5728\u8BFB\u53D6\u5171\u540C\u51B3\u7B56\u2026" })) : loadingError ? ((0, jsx_runtime_1.jsxs)(components_1.View, { children: [(0, jsx_runtime_1.jsxs)(components_1.Text, { style: { display: 'block', color: '#b3566e', marginBottom: '16px' }, children: ["\u52A0\u8F7D\u5931\u8D25\uFF1A", loadingError] }), (0, jsx_runtime_1.jsx)(components_1.Button, { onClick: () => void readPage(), children: "\u91CD\u65B0\u52A0\u8F7D" })] })) : decision ? ((0, jsx_runtime_1.jsxs)(components_1.View, { children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', color: '#96a0b4', fontSize: '12px', marginBottom: '6px' }, children: "\u672C\u6B21\u5171\u540C\u51B3\u7B56" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', color: '#34415e', fontWeight: 'bold', fontSize: '20px', marginBottom: '16px' }, children: decision.title }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', color: '#768198', fontSize: '13px', lineHeight: '22px' }, children: bothSubmitted ? '双方已经填写方案和理由。' : '还需要双方分别填写完整的方案和理由。' })] })) : null }), !loading && !loadingError && decision && ((0, jsx_runtime_1.jsxs)(components_1.View, { style: {
                    borderRadius: '18px',
                    padding: '24px 18px',
                    backgroundColor: isSafetyRecommendation ? '#fff0f1' : '#f2eafa',
                    marginBottom: '18px'
                }, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: {
                            display: 'block',
                            fontWeight: 'bold',
                            color: isSafetyRecommendation ? '#854859' : '#434566',
                            fontSize: '17px',
                            marginBottom: '14px'
                        }, children: isSafetyRecommendation ? '安全支持提示' : '♡ 共同决策建议' }), recommendation ? ((0, jsx_runtime_1.jsxs)(components_1.View, { children: [randomDisplay ? ((0, jsx_runtime_1.jsxs)(components_1.View, { children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', color: '#34415e', fontSize: '18px', fontWeight: 'bold', lineHeight: '28px', marginBottom: '14px' }, children: "\u8FD9\u6B21\uFF0C\u6211\u4EEC\u8BD5\u8BD5\u8FD9\u4E2A\u9009\u62E9 \u2661" }), (0, jsx_runtime_1.jsxs)(components_1.View, { style: { backgroundColor: '#ffffff', borderRadius: '14px', padding: '18px 16px', marginBottom: '14px' }, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', color: '#8d97aa', fontSize: '12px', marginBottom: '8px' }, children: "\u672C\u6B21\u9009\u4E2D\u7684\u65B9\u6848" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', color: '#34415e', fontSize: '21px', fontWeight: 'bold', lineHeight: '31px', marginBottom: selectedSource ? '10px' : '0' }, children: randomDisplay.optionText }), selectedSource && ((0, jsx_runtime_1.jsxs)(components_1.Text, { style: { display: 'block', color: '#8794ad', fontSize: '12px' }, children: ["\u6765\u81EA", selectedSource] }))] }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', color: '#67738b', fontSize: '13px', lineHeight: '23px', marginBottom: randomDisplay.reminder ? '16px' : '4px' }, children: "\u8FD9\u662F\u4E00\u6B21\u52A0\u6743\u968F\u673A\u9009\u51FA\u7684\u8BA8\u8BBA\u5EFA\u8BAE\uFF0C\u4E0D\u4EE3\u8868\u8C01\u7684\u60F3\u6CD5\u66F4\u6B63\u786E\u3002\u6700\u540E\u4ECD\u7531\u4F60\u4EEC\u4E00\u8D77\u51B3\u5B9A\u3002" }), randomDisplay.reminder && ((0, jsx_runtime_1.jsxs)(components_1.View, { style: { padding: '14px', backgroundColor: '#ffffff', borderRadius: '12px', marginTop: '12px' }, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', color: '#596c89', fontWeight: 'bold', fontSize: '13px', marginBottom: '6px' }, children: "\u2661 \u5C0F\u63D0\u9192" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', color: '#67738b', fontSize: '13px', lineHeight: '22px' }, children: randomDisplay.reminder })] }))] })) : ((0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', fontSize: '15px', color: '#384360', lineHeight: '25px', marginBottom: '16px' }, children: recommendation.recommendation })), isSafetyRecommendation && ((0, jsx_runtime_1.jsxs)(components_1.View, { children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', fontWeight: 'bold', color: '#854859', marginBottom: '8px' }, children: "\u4E3A\u4EC0\u4E48\u51FA\u73B0\u5B89\u5168\u63D0\u9192\uFF1F" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', fontSize: '13px', color: '#67738b', lineHeight: '23px' }, children: recommendation.recommendation_reason })] })), isSafetyRecommendation && ((0, jsx_runtime_1.jsxs)(components_1.View, { style: { backgroundColor: '#fff', borderRadius: '12px', padding: '16px 14px', marginTop: '18px' }, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', color: '#854859', fontWeight: 'bold', fontSize: '14px', marginBottom: '8px' }, children: "\u4F60\u4E0D\u9700\u8981\u4E3A\u4E86\u8FBE\u6210\u4E00\u81F4\u800C\u5FFD\u7565\u81EA\u5DF1\u7684\u5B89\u5168" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', color: '#67738b', fontSize: '13px', lineHeight: '22px' }, children: "\u4F60\u53EF\u4EE5\u505C\u6B62\u8FD9\u6B21\u8BA8\u8BBA\uFF0C\u4E0D\u5FC5\u7EE7\u7EED\u63D0\u4EA4\u5171\u540C\u51B3\u5B9A\u6216\u8981\u6C42\u5BF9\u65B9\u540C\u610F\u3002\u5982\u6709\u73B0\u5B9E\u5371\u9669\uFF0C\u8BF7\u4F18\u5148\u524D\u5F80\u5B89\u5168\u5730\u70B9\uFF0C\u5E76\u8054\u7CFB\u5F53\u5730\u7D27\u6025\u670D\u52A1\u6216\u53EF\u4FE1\u8D56\u7684\u4E13\u4E1A\u652F\u6301\u3002" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', color: '#9099aa', fontSize: '12px', lineHeight: '20px', marginTop: '10px' }, children: "\u63D0\u9192\uFF1A\u5F53\u524D\u4EC5\u4F7F\u7528\u6709\u9650\u7684\u6587\u5B57\u89C4\u5219\u8BC6\u522B\u98CE\u9669\uFF0C\u53EF\u80FD\u8BEF\u62A5\u6216\u6F0F\u62A5\uFF0C\u4E0D\u80FD\u4F5C\u4E3A\u4E8B\u5B9E\u5224\u65AD\uFF0C\u4E5F\u4E0D\u80FD\u66FF\u4EE3\u4E13\u4E1A\u63F4\u52A9\u3002" })] })), isUnsupportedRecommendation && ((0, jsx_runtime_1.jsx)(components_1.View, { style: { backgroundColor: '#fff', borderRadius: '12px', padding: '14px', marginTop: '18px' }, children: (0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', color: '#854859', fontSize: '13px', lineHeight: '22px' }, children: "\u5F53\u524D\u5EFA\u8BAE\u7C7B\u578B\u6682\u4E0D\u53D7\u6B64\u7248\u672C\u9875\u9762\u652F\u6301\uFF0C\u4E3A\u907F\u514D\u9519\u8BEF\u8DF3\u8F6C\uFF0C\u8BF7\u5148\u5237\u65B0\u9875\u9762\u6216\u8054\u7CFB\u7EF4\u62A4\u4EBA\u5458\u3002" }) })), isOrdinaryRecommendation && ((0, jsx_runtime_1.jsx)(components_1.Button, { onClick: () => void guard.fire(() => taro_1.default.navigateTo({
                                    url: `/pages/decision-outcome/index?caseId=${encodeURIComponent(caseId)}`
                                })), style: { backgroundColor: '#7e9de7', color: '#ffffff', borderRadius: '14px', marginTop: '18px' }, children: "\u7EE7\u7EED\uFF1A\u8BB0\u5F55\u6211\u4EEC\u7684\u6700\u7EC8\u51B3\u5B9A" }))] })) : canGenerate ? ((0, jsx_runtime_1.jsxs)(components_1.View, { children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', fontSize: '13px', color: '#67738b', lineHeight: '23px', marginBottom: '16px' }, children: "\u53CC\u65B9\u5DF2\u586B\u5199\uFF0C\u53EF\u4EE5\u751F\u6210\u4E00\u4EFD\u4F9B\u4F60\u4EEC\u8BA8\u8BBA\u7684\u5EFA\u8BAE\u3002\u7CFB\u7EDF\u4E0D\u4F1A\u6839\u636E\u5386\u53F2\u8BA9\u6B65\u8BC4\u5224\u8C01\u5BF9\u8C01\u9519\uFF0C\u9047\u5230\u53EF\u80FD\u7684\u5B89\u5168\u98CE\u9669\u65F6\u4F1A\u663E\u793A\u5B89\u5168\u63D0\u793A\u3002" }), (0, jsx_runtime_1.jsx)(components_1.Button, { loading: generating, disabled: generating, onClick: () => void generate(), style: { backgroundColor: '#7e9de7', color: '#fff', borderRadius: '14px' }, children: generating ? '正在生成…' : '生成共同决策建议' })] })) : ((0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', color: '#67738b', lineHeight: '23px', fontSize: '13px' }, children: decision.invitation_status !== 'accepted'
                            ? '另一半尚未接受本次决策邀请。'
                            : !bothSubmitted
                                ? '双方都提交完整的方案与理由后，才能生成建议。'
                                : '当前状态暂不能生成新建议，请刷新查看已有结果。' }))] })), (0, jsx_runtime_1.jsx)(components_1.Button, { onClick: () => void guard.fire(() => taro_1.default.navigateBack({ delta: 1 })), style: { borderRadius: '14px', backgroundColor: '#edf0f8', color: '#55647f' }, children: "\u8FD4\u56DE\u6211\u7684\u51B3\u7B56" })] }));
}
exports.default = (0, privacy_page_1.privacyPage)(DecisionRecommendation);
