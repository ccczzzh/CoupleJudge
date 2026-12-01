"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
const jsx_runtime_1 = require("react/jsx-runtime");
const privacy_page_1 = require("../../components/privacy-page");
const react_1 = require("react");
const taro_1 = require("@tarojs/taro");
const components_1 = require("@tarojs/components");
const auth_session_1 = require("../../services/auth-session");
const couple_api_1 = require("../../services/couple-api");
const decision_api_1 = require("../../services/decision-api");
// 注意：后端的 completed 仅表示“结果已上报”，不代表双方已经同意。
// 只有 ReviewSummary.mutually_confirmed 才能表示双方共同认可。
// option_a / option_b 是数据库中固定的情侣角色，不一定是邀请发起人。
// 界面标签基于当前微信登录用户和真实情侣关系计算，不改变提交给后端的值。
const choices = [
    { value: 'option_a', label: '采用方案 A' },
    { value: 'option_b', label: '采用方案 B' },
    { value: 'other', label: '我们有一个新方案' },
    { value: 'undecided', label: '暂时不决定' }
];
function displayChoiceLabel(value, viewerSide) {
    var _a;
    if (value === 'option_a') {
        return viewerSide === 'A' ? '采用我的方案'
            : viewerSide === 'B' ? '采用另一半的方案' : '采用方案 A';
    }
    if (value === 'option_b') {
        return viewerSide === 'B' ? '采用我的方案'
            : viewerSide === 'A' ? '采用另一半的方案' : '采用方案 B';
    }
    return ((_a = choices.find(item => item.value === value)) === null || _a === void 0 ? void 0 : _a.label) || '当前结果';
}
function optionText(value, decision) {
    var _a, _b;
    if (value === 'option_a')
        return ((_a = decision.option_a) === null || _a === void 0 ? void 0 : _a.trim()) || '方案内容暂不可用';
    if (value === 'option_b')
        return ((_b = decision.option_b) === null || _b === void 0 ? void 0 : _b.trim()) || '方案内容暂不可用';
    return null;
}
function outcomeText(outcome) {
    if (outcome.final_choice === 'undecided') {
        return '暂时没有达成最终选择，准备继续讨论。';
    }
    return outcome.final_decision || '结果内容暂时不可用';
}
function statusText(review) {
    if (review.mutually_confirmed)
        return '双方已共同认可';
    if (review.disputed_count > 0)
        return '存在不同意见，需要继续讨论';
    return `等待双方确认（${review.confirmation_count}/2）`;
}
function DecisionOutcomePage({ guard }) {
    const router = (0, taro_1.useRouter)();
    const caseId = typeof router.params.caseId === 'string' ? router.params.caseId : '';
    const [decision, setDecision] = (0, react_1.useState)(null);
    const [viewerSide, setViewerSide] = (0, react_1.useState)(null);
    const [outcome, setOutcome] = (0, react_1.useState)(null);
    const [review, setReview] = (0, react_1.useState)(null);
    const [loading, setLoading] = (0, react_1.useState)(true);
    const [loadingError, setLoadingError] = (0, react_1.useState)('');
    // 不预选任何正式结果，尤其不能默认提交「暂时不决定」。
    const [choice, setChoice] = (0, react_1.useState)(null);
    const [otherDetail, setOtherDetail] = (0, react_1.useState)('');
    const [submittingOutcome, setSubmittingOutcome] = (0, react_1.useState)(false);
    const [confirmingOutcome, setConfirmingOutcome] = (0, react_1.useState)(false);
    const [submittingConfirmation, setSubmittingConfirmation] = (0, react_1.useState)(false);
    const [showRevisionForm, setShowRevisionForm] = (0, react_1.useState)(false);
    const [revisionChoice, setRevisionChoice] = (0, react_1.useState)(null);
    const [revisionDetail, setRevisionDetail] = (0, react_1.useState)('');
    const [revisionReason, setRevisionReason] = (0, react_1.useState)('');
    const [revising, setRevising] = (0, react_1.useState)(false);
    const [confirmingRevision, setConfirmingRevision] = (0, react_1.useState)(false);
    const [feedbackScore, setFeedbackScore] = (0, react_1.useState)(null);
    const [feedbackRepeat, setFeedbackRepeat] = (0, react_1.useState)(null);
    const [feedbackResolved, setFeedbackResolved] = (0, react_1.useState)(null);
    const [submittingFeedback, setSubmittingFeedback] = (0, react_1.useState)(false);
    const writeLock = (0, react_1.useRef)(false);
    const requestVersion = (0, react_1.useRef)(0);
    // 身份只能来自当前微信会话及服务器情侣记录，不能根据决策创建人推断。
    // 辅助标签加载失败时保留中性的 A/B 名称，绝不猜测谁是“我”。
    const loadViewerSide = async (version, expectedCoupleId) => {
        var _a;
        try {
            if (!guard.current())
                return;
            try {
                const couple = await guard.run(() => (0, couple_api_1.getMyCouple)());
                if (version !== requestVersion.current)
                    return;
                const userId = (_a = (0, auth_session_1.getAuthSession)()) === null || _a === void 0 ? void 0 : _a.userId.toLowerCase();
                if (!userId || couple.couple_id !== expectedCoupleId || couple.status !== 'active')
                    return;
                if (userId === couple.partner_a_id.toLowerCase())
                    setViewerSide('A');
                else if (userId === couple.partner_b_id.toLowerCase())
                    setViewerSide('B');
            }
            catch (_b) {
                if (!guard.current())
                    return;
                // 仅影响辅助文案，不影响结果查询、确认或反馈功能。
            }
        }
        catch (_c) {
            if (guard.current())
                guard.fire(() => taro_1.default.showToast({ title: '操作未确认，请刷新', icon: 'none' }));
            return;
        }
    };
    const readPage = async () => {
        try {
            if (!guard.current())
                return { kind: 'failed' };
            const version = ++requestVersion.current;
            setLoading(true);
            setLoadingError('');
            setDecision(null);
            setOutcome(null);
            setReview(null);
            setViewerSide(null);
            // 每次重新进入/刷新，要求用户重新主动选择；避免沿用上一次未提交的选项。
            setChoice(null);
            setOtherDetail('');
            if (!caseId) {
                setLoadingError('缺少决策编号，请从「我的决策」重新进入');
                setLoading(false);
                return { kind: 'failed' };
            }
            try {
                const detail = await guard.run(() => (0, decision_api_1.getDecisionDetail)(caseId));
                if (version !== requestVersion.current)
                    return { kind: 'failed' };
                setDecision(detail);
                // 不阻塞主要页面的读取；已登录的双方会得到各自正确的身份标签。
                void loadViewerSide(version, detail.couple_id);
                // 避免把“还没有上报结果”的 404 误当作网络错误。
                if (detail.status === 'completed') {
                    const savedOutcome = await guard.run(() => (0, decision_api_1.getDecisionOutcome)(caseId));
                    if (version !== requestVersion.current)
                        return { kind: 'failed' };
                    const savedReview = await guard.run(() => (0, decision_api_1.getOutcomeReviewSummary)(caseId));
                    if (version !== requestVersion.current)
                        return { kind: 'failed' };
                    setOutcome(savedOutcome);
                    setReview(savedReview);
                    return { kind: 'saved', outcome: savedOutcome, review: savedReview };
                }
                return { kind: 'not-submitted' };
            }
            catch (error) {
                if (!guard.current())
                    return { kind: 'failed' };
                if (version !== requestVersion.current)
                    return { kind: 'failed' };
                setLoadingError(error instanceof Error ? error.message : '读取最终决定失败，请稍后重试');
                return { kind: 'failed' };
            }
            finally {
                if (version === requestVersion.current)
                    setLoading(false);
            }
        }
        catch (_a) {
            if (guard.current())
                guard.fire(() => taro_1.default.showToast({ title: '操作未确认，请刷新', icon: 'none' }));
            return { kind: 'failed' };
        }
    };
    (0, react_1.useEffect)(() => {
        // 防止页面重新显示时的自动刷新清空正在提交的快照。
        if (!writeLock.current)
            void readPage();
    }, []);
    const canPropose = decision !== null &&
        (decision.status === 'recommended' || decision.status === 'awaiting_outcome') &&
        decision.invitation_status === 'accepted' &&
        !outcome;
    // 两种已有方案按当前用户视角排序：本人优先；未知身份时保留中性 A/B 顺序。
    // 只调整渲染顺序，不调整提交给 API 的 option_a / option_b 值。
    const displayedChoices = viewerSide === 'B'
        ? [choices[1], choices[0], choices[2], choices[3]]
        : choices;
    const proposeOutcome = async () => {
        try {
            if (!guard.current())
                return;
            if (!canPropose || !caseId || writeLock.current)
                return;
            if (choice === null) {
                guard.fire(() => taro_1.default.showToast({ title: '请先主动选择一个结果', icon: 'none' }));
                return;
            }
            // 把这次选择冻结为快照；弹窗前后均使用相同的结果，避免提交到其他选项。
            const selectedChoice = choice;
            const cleanDetail = otherDetail.trim();
            if (selectedChoice === 'other' && !cleanDetail) {
                guard.fire(() => taro_1.default.showToast({ title: '请填写共同提出的新方案', icon: 'none' }));
                return;
            }
            if (selectedChoice === 'other' && cleanDetail.length > 2000) {
                guard.fire(() => taro_1.default.showToast({ title: '新方案不能超过2000字', icon: 'none' }));
                return;
            }
            // 弹窗显示期间也锁住操作；取消时绝不发送任何写请求。
            writeLock.current = true;
            setConfirmingOutcome(true);
            let startedWrite = false;
            try {
                const confirmation = await guard.run(() => taro_1.default.showModal({
                    title: '确认提交最终选择？',
                    content: '请先核对页面上的选择及填写内容。提交后不能直接撤回，另一半仍需独立确认。',
                    confirmText: '确认提交',
                    cancelText: '再检查'
                }));
                if (!confirmation.confirm)
                    return;
                startedWrite = true;
                setSubmittingOutcome(true);
                // 第一步：只保存一次结果，失败时绝不自动重复 POST。
                const submittedOutcome = await guard.run(() => (0, decision_api_1.submitDecisionOutcome)(caseId, selectedChoice, selectedChoice === 'other' ? cleanDetail : ''));
                // 第二步：自动记录此次明确提交者的确认；不能代另一半表态。
                // 两次请求非同一事务；若第二步失败，使用已有的单独补记入口。
                await guard.run(() => (0, decision_api_1.submitMyOutcomeConfirmation)(caseId, 'confirmed', submittedOutcome.outcome_revision));
                guard.fire(() => taro_1.default.showToast({ title: '已记录你的选择（1/2）', icon: 'none' }));
                await guard.run(() => readPage());
            }
            catch (error) {
                if (!guard.current())
                    return;
                if (!startedWrite) {
                    guard.fire(() => taro_1.default.showToast({ title: '确认窗口暂时无法打开', icon: 'none' }));
                    return;
                }
                // 409 / 超时 / 响应丢失：只读取真实状态，绝不再次 POST。
                await guard.run(() => readPage());
                guard.fire(() => taro_1.default.showModal({ title: '请核对结果状态', content: '已尝试刷新，请以当前页面为准；若无法核实，恢复网络后先刷新，不要重复提交。', showCancel: false }));
            }
            finally {
                writeLock.current = false;
                setSubmittingOutcome(false);
                setConfirmingOutcome(false);
            }
        }
        catch (_a) {
            if (guard.current())
                guard.fire(() => taro_1.default.showToast({ title: '操作未确认，请刷新', icon: 'none' }));
            return;
        }
    };
    const confirmForMyself = async (answer) => {
        try {
            if (!guard.current())
                return;
            if (!caseId || !outcome || !review || review.my_confirmation !== null ||
                review.mutually_confirmed || writeLock.current)
                return;
            // 用户点击本人「认可」或「有异议」即视为明确表态，不再弹出第二次确认。
            const agreeing = answer === 'confirmed';
            const expectedRevision = outcome.outcome_revision;
            writeLock.current = true;
            setSubmittingConfirmation(true);
            try {
                const updated = await guard.run(() => (0, decision_api_1.submitMyOutcomeConfirmation)(caseId, answer, expectedRevision));
                setReview(updated);
                guard.fire(() => taro_1.default.showToast({ title: agreeing ? '已记录你的确认' : '已记录你的不同意见', icon: 'none' }));
            }
            catch (error) {
                if (!guard.current())
                    return;
                // 必须先 GET；如果 POST 成功但响应丢失，不允许诱导用户重新确认。
                await guard.run(() => readPage());
                guard.fire(() => taro_1.default.showModal({ title: '请核对确认状态', content: '请以当前页面为准；若无法核实，恢复网络后先刷新，不要重复提交。', showCancel: false }));
            }
            finally {
                writeLock.current = false;
                setSubmittingConfirmation(false);
            }
        }
        catch (_a) {
            if (guard.current())
                guard.fire(() => taro_1.default.showToast({ title: '操作未确认，请刷新', icon: 'none' }));
            return;
        }
    };
    // 异议修订仅允许原结果提出者操作。提交前先展示完整影响，取消则不写入。
    // 修订与本人确认是两个独立请求；失败时先读取服务器，不盲目重试。
    const submitRevision = async () => {
        try {
            if (!guard.current())
                return;
            if (!caseId || !outcome || !review || !isReporter ||
                review.disputed_count === 0 || review.mutually_confirmed ||
                !revisionChoice || writeLock.current)
                return;
            // 保存用户当前选择的快照，防止在确认期间意外改变实际提交内容。
            const selectedChoice = revisionChoice;
            const expectedRevision = outcome.outcome_revision;
            const reason = revisionReason.trim();
            const detail = revisionDetail.trim();
            if (!reason || reason.length > 1000) {
                guard.fire(() => taro_1.default.showToast({ title: '请填写1至1000字的修改原因', icon: 'none' }));
                return;
            }
            if (selectedChoice === 'other' && !detail) {
                guard.fire(() => taro_1.default.showToast({ title: '请填写新的共同方案', icon: 'none' }));
                return;
            }
            if (selectedChoice === 'other' && detail.length > 2000) {
                guard.fire(() => taro_1.default.showToast({ title: '新方案不能超过2000字', icon: 'none' }));
                return;
            }
            const candidate = selectedChoice === 'option_a' ? (decision ? decision.option_a : null)
                : selectedChoice === 'option_b' ? (decision ? decision.option_b : null)
                    : selectedChoice === 'other' ? detail : null;
            if (selectedChoice === outcome.final_choice &&
                candidate === outcome.final_decision) {
                guard.fire(() => taro_1.default.showToast({ title: '新结果必须与上一版不同', icon: 'none' }));
                return;
            }
            // 用户点击确认之前不调用任何写入接口，也不改变现有结果。
            // writeLock 在弹窗出现前锁定，避免连续点击打开多个确认框。
            writeLock.current = true;
            setConfirmingRevision(true);
            let startedWrite = false;
            try {
                const confirmation = await guard.run(() => taro_1.default.showModal({
                    title: '确认提交修订？',
                    content: '请核对页面上的新选择及修改原因。提交后将保存新版本，双方需要重新确认。',
                    confirmText: '确认修订',
                    cancelText: '再检查'
                }));
                if (!confirmation.confirm)
                    return;
                startedWrite = true;
                setRevising(true);
                // 后端依据 expected_revision 阻止旧页面覆盖更新后的结果。
                const revisedOutcome = await guard.run(() => (0, decision_api_1.reviseDecisionOutcome)(caseId, expectedRevision, selectedChoice, reason, selectedChoice === 'other' ? detail : ''));
                // 本人提交修订后，单独记录对新版本的确认；不能代替另一半确认。
                await guard.run(() => (0, decision_api_1.submitMyOutcomeConfirmation)(caseId, 'confirmed', revisedOutcome.outcome_revision));
                setShowRevisionForm(false);
                setRevisionChoice(null);
                setRevisionReason('');
                setRevisionDetail('');
                await guard.run(() => readPage());
                guard.fire(() => taro_1.default.showToast({ title: '新版本已保存，等待另一半回应', icon: 'none' }));
            }
            catch (error) {
                if (!guard.current())
                    return;
                if (!startedWrite) {
                    guard.fire(() => taro_1.default.showToast({ title: '确认窗口暂时无法打开', icon: 'none' }));
                    return;
                }
                // 修订响应丢失后先核实结果版本与确认状态；不重复 POST。
                await guard.run(() => readPage());
                setShowRevisionForm(false);
                guard.fire(() => taro_1.default.showModal({ title: '请核对修订状态', content: '请以当前页面为准；若无法核实，恢复网络后先刷新，不要重复提交。', showCancel: false }));
            }
            finally {
                writeLock.current = false;
                setRevising(false);
                setConfirmingRevision(false);
            }
        }
        catch (_a) {
            if (guard.current())
                guard.fire(() => taro_1.default.showToast({ title: '操作未确认，请刷新', icon: 'none' }));
            return;
        }
    };
    // 本人的主观反馈只在双方已共同认可后提交。
    // 发送失败时先读服务器状态，防止响应丢失而重复写入。
    const saveMyFeedback = async () => {
        try {
            if (!guard.current())
                return;
            if (!caseId || !outcome || !review || !review.mutually_confirmed ||
                review.my_feedback !== null || feedbackScore === null || writeLock.current)
                return;
            const expectedRevision = outcome.outcome_revision;
            writeLock.current = true;
            setSubmittingFeedback(true);
            try {
                const updated = await guard.run(() => (0, decision_api_1.submitMyOutcomeFeedback)(caseId, feedbackScore, feedbackRepeat, feedbackResolved, expectedRevision));
                setReview(updated);
                guard.fire(() => taro_1.default.showToast({ title: '个人反馈已保存', icon: 'success' }));
            }
            catch (error) {
                if (!guard.current())
                    return;
                await guard.run(() => readPage());
                guard.fire(() => taro_1.default.showModal({ title: '请核对反馈状态', content: '请以当前页面为准；若无法核实，恢复网络后先刷新，不要重复提交。', showCancel: false }));
            }
            finally {
                writeLock.current = false;
                setSubmittingFeedback(false);
            }
        }
        catch (_a) {
            if (guard.current())
                guard.fire(() => taro_1.default.showToast({ title: '操作未确认，请刷新', icon: 'none' }));
            return;
        }
    };
    // 老案例或短暂断网的情况：提交者的结果已保存但本人还未计入确认。
    const session = (0, auth_session_1.getAuthSession)();
    const isReporter = outcome !== null && session !== null &&
        session.userId.toLowerCase() === outcome.reported_by.toLowerCase();
    const pageBusy = confirmingOutcome || submittingOutcome || submittingConfirmation ||
        confirmingRevision || revising || submittingFeedback;
    const manualRefresh = () => {
        if (writeLock.current) {
            guard.fire(() => taro_1.default.showToast({ title: '正在处理当前操作，请稍候', icon: 'none' }));
            return;
        }
        void readPage();
    };
    const card = {
        backgroundColor: '#ffffff', borderRadius: '18px', padding: '22px 18px', marginBottom: '18px'
    };
    const muted = { display: 'block', color: '#77849d', fontSize: '13px', lineHeight: '23px' };
    const title = { display: 'block', color: '#34415e', fontSize: '17px', fontWeight: 'bold', marginBottom: '12px' };
    const primaryButton = { backgroundColor: '#7e9de7', color: '#ffffff', borderRadius: '14px', marginTop: '14px' };
    return ((0, jsx_runtime_1.jsxs)(components_1.View, { style: { minHeight: '100vh', backgroundColor: '#f7f8fc', padding: '28px 20px', boxSizing: 'border-box' }, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', color: '#8da0c0', letterSpacing: '2px', fontSize: '11px', marginBottom: '8px' }, children: "OUR OUTCOME" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', color: '#34415e', fontSize: '24px', fontWeight: 'bold', marginBottom: '8px' }, children: "\u6211\u4EEC\u7684\u6700\u7EC8\u51B3\u5B9A \u2661" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { marginBottom: '24px' }), children: "\u4E0D\u662F\u5224\u65AD\u8C01\u8D62\u8C01\u8F93\uFF0C\u800C\u662F\u8BB0\u5F55\u53CC\u65B9\u4E00\u8D77\u8BA4\u53EF\u7684\u9009\u62E9\u3002" }), loading ? ((0, jsx_runtime_1.jsx)(components_1.View, { style: card, children: (0, jsx_runtime_1.jsx)(components_1.Text, { style: muted, children: "\u6B63\u5728\u8BFB\u53D6\u51B3\u7B56\u7ED3\u679C\u2026" }) })) : loadingError ? ((0, jsx_runtime_1.jsxs)(components_1.View, { style: card, children: [(0, jsx_runtime_1.jsxs)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { color: '#b3566e', marginBottom: '12px' }), children: ["\u52A0\u8F7D\u5931\u8D25\uFF1A", loadingError] }), (0, jsx_runtime_1.jsx)(components_1.Button, { disabled: pageBusy, onClick: manualRefresh, children: "\u91CD\u65B0\u52A0\u8F7D" })] })) : decision ? ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsxs)(components_1.View, { style: card, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { marginBottom: '6px' }), children: "\u672C\u6B21\u5171\u540C\u51B3\u7B56" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, title), { fontSize: '20px' }), children: decision.title }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: muted, children: "\u63D0\u4EA4\u4E00\u6B21\u6700\u7EC8\u9009\u62E9\uFF0C\u5C31\u8BA1\u5165\u4F60\u672C\u4EBA\u7684\u786E\u8BA4\uFF1B\u53E6\u4E00\u534A\u9700\u8981\u72EC\u7ACB\u8868\u6001\u3002" })] }), canPropose ? ((0, jsx_runtime_1.jsxs)(components_1.View, { style: card, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: title, children: "\u8BB0\u5F55\u6211\u4EEC\u7684\u6700\u7EC8\u9009\u62E9" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { marginBottom: '12px' }), children: "\u8BF7\u5148\u4E0E\u53E6\u4E00\u534A\u8BA8\u8BBA\u597D\uFF0C\u518D\u4E3B\u52A8\u9009\u62E9\u4E00\u9879\u3002\u9ED8\u8BA4\u4E0D\u9009\u62E9\u4EFB\u4F55\u7ED3\u679C\uFF1B\u786E\u8BA4\u63D0\u4EA4\u540E\u624D\u4F1A\u8BA1\u5165\u4F60\u7684\u786E\u8BA4\uFF081/2\uFF09\u3002" }), displayedChoices.map(item => ((0, jsx_runtime_1.jsx)(components_1.Button, { disabled: confirmingOutcome || submittingOutcome, onClick: () => setChoice(item.value), style: {
                                    textAlign: 'left', margin: '0 0 10px', padding: '10px 14px',
                                    backgroundColor: choice === item.value ? '#e5eafb' : '#f7f8fc',
                                    color: '#34415e', borderRadius: '12px', fontSize: '14px',
                                    border: choice === item.value ? '1px solid #7e9de7' : '1px solid #edf0f6',
                                    lineHeight: '25px'
                                }, children: (0, jsx_runtime_1.jsxs)(components_1.View, { style: { display: 'flex', flexDirection: 'column', alignItems: 'flex-start' }, children: [(0, jsx_runtime_1.jsxs)(components_1.Text, { style: { display: 'block', fontWeight: 'bold' }, children: [choice === item.value ? '● ' : '○ ', displayChoiceLabel(item.value, viewerSide)] }), optionText(item.value, decision) !== null && ((0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', fontSize: '12px', color: '#687792', lineHeight: '20px', marginTop: '4px', whiteSpace: 'normal', wordBreak: 'break-word' }, children: optionText(item.value, decision) }))] }) }, item.value))), choice === 'other' && ((0, jsx_runtime_1.jsx)(components_1.Textarea, { disabled: confirmingOutcome || submittingOutcome, value: otherDetail, maxlength: 2000, onInput: event => setOtherDetail(event.detail.value), placeholder: '\u8BF7\u5199\u4E0B\u4F60\u4EEC\u5171\u540C\u8BA8\u8BBA\u51FA\u7684\u65B0\u65B9\u6848', style: { width: '100%', height: '125px', backgroundColor: '#f7f8fc', borderRadius: '12px', padding: '12px', boxSizing: 'border-box', fontSize: '14px', color: '#34415e' } })), (0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { marginTop: '12px' }), children: choice === null
                                    ? '请先主动选择一个结果。包括「暂时不决定」在内，任何选项都不会被自动提交。'
                                    : '点击提交后会再次展示确认弹窗；只有选择「确认提交」才会保存，并计入你的认可。另一半仍需独立表态。' }), (0, jsx_runtime_1.jsx)(components_1.Button, { loading: submittingOutcome, disabled: confirmingOutcome || submittingOutcome || choice === null, onClick: () => void proposeOutcome(), style: Object.assign(Object.assign({}, primaryButton), { backgroundColor: choice === null ? '#c4cde0' : '#7e9de7' }), children: submittingOutcome ? '正在保存我的选择…' : confirmingOutcome ? '请在弹窗中确认…' : choice === null ? '请先选择一个结果' : '提交选择并计入我的确认' })] })) : outcome && review ? ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsxs)(components_1.View, { style: card, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: title, children: "\u5DF2\u8BB0\u5F55\u7684\u6700\u7EC8\u9009\u62E9" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { marginBottom: '8px' }), children: displayChoiceLabel(outcome.final_choice, viewerSide) }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', fontSize: '15px', color: '#34415e', lineHeight: '26px' }, children: outcomeText(outcome) }), (0, jsx_runtime_1.jsxs)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { marginTop: '12px' }), children: ["\u7ED3\u679C\u7248\u672C\uFF1A", outcome.outcome_revision, " \u00B7 \u5DF2\u63D0\u51FA\u4E0D\u7B49\u4E8E\u53CC\u65B9\u540C\u610F"] })] }), (0, jsx_runtime_1.jsxs)(components_1.View, { style: Object.assign(Object.assign({}, card), { backgroundColor: '#f2eafa' }), children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: title, children: "\u53CC\u65B9\u786E\u8BA4\u8FDB\u5EA6" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { marginBottom: '10px' }), children: statusText(review) }), (0, jsx_runtime_1.jsxs)(components_1.Text, { style: muted, children: ["\u6211\u7684\u72B6\u6001\uFF1A", review.my_confirmation === 'confirmed'
                                                ? '我已认可'
                                                : review.my_confirmation === 'disputed'
                                                    ? '我已提出不同意见'
                                                    : '尚未回应'] }), (0, jsx_runtime_1.jsxs)(components_1.Text, { style: muted, children: ["\u5DF2\u786E\u8BA4\u4EBA\u6570\uFF1A", review.confirmation_count, "/2"] }), review.disputed_count > 0 && ((0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { color: '#a45373', marginTop: '10px' }), children: isReporter
                                            ? '另一半提出了不同意见。你可以在下方修改最终选择，说明原因，再次邀请双方确认。'
                                            : '你提出的不同意见已记录，请等待原结果提出者修改选择。新版本发布后你可以重新回应。' })), review.mutually_confirmed ? ((0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', color: '#348875', marginTop: '14px', fontWeight: 'bold' }, children: "\u2661 \u53CC\u65B9\u5DF2\u5171\u540C\u8BA4\u53EF\u8FD9\u4EFD\u7ED3\u679C" })) : review.my_confirmation === null ? ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { marginTop: '14px' }), children: isReporter
                                                    ? '你的选择已保存，但你本人的确认尚未记录。点击补记即可，不需要重新提交结果。'
                                                    : '这是另一半提交的选择。请只代表自己表态，点击后会直接保存，无需重复确认。' }), (0, jsx_runtime_1.jsx)(components_1.Button, { disabled: submittingConfirmation, loading: submittingConfirmation, onClick: () => void confirmForMyself('confirmed'), style: primaryButton, children: isReporter ? '补记我的认可' : '我认可这个结果' }), (0, jsx_runtime_1.jsx)(components_1.Button, { disabled: submittingConfirmation, onClick: () => void confirmForMyself('disputed'), style: { backgroundColor: '#edf0f8', color: '#59647f', borderRadius: '14px', marginTop: '12px' }, children: "\u6211\u6709\u4E0D\u540C\u610F\u89C1\uFF08\u76F4\u63A5\u63D0\u4EA4\uFF09" })] })) : ((0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { marginTop: '14px' }), children: "\u4F60\u7684\u56DE\u5E94\u5DF2\u7ECF\u4FDD\u5B58\uFF0C\u5F53\u524D\u7248\u672C\u4E0D\u80FD\u91CD\u590D\u8868\u6001\u3002" }))] }), review.disputed_count > 0 && isReporter && !review.mutually_confirmed && ((0, jsx_runtime_1.jsxs)(components_1.View, { style: card, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: title, children: "\u6839\u636E\u4E0D\u540C\u610F\u89C1\uFF0C\u4FEE\u8BA2\u6700\u7EC8\u9009\u62E9" }), (0, jsx_runtime_1.jsxs)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { marginBottom: '12px' }), children: ["\u5F53\u524D\u662F\u7B2C ", outcome.outcome_revision, " \u7248\u3002\u53EA\u6709\u6700\u521D\u63D0\u4EA4\u7ED3\u679C\u7684\u4EBA\u53EF\u4EE5\u4FEE\u6539\u3002 \u4FEE\u6539\u6210\u529F\u540E\uFF0C\u65E7\u7248\u786E\u8BA4\u4F1A\u5F52\u6863\uFF1B\u4F60\u63D0\u4EA4\u65B0\u65B9\u6848\u4F1A\u76F4\u63A5\u8BA1\u5165\u672C\u4EBA\u786E\u8BA4\uFF0C\u53E6\u4E00\u534A\u9700\u91CD\u65B0\u56DE\u5E94\u3002"] }), !showRevisionForm ? ((0, jsx_runtime_1.jsx)(components_1.Button, { disabled: revising || submittingConfirmation, onClick: () => {
                                            setShowRevisionForm(true);
                                            setRevisionChoice(null);
                                            setRevisionDetail('');
                                            setRevisionReason('');
                                        }, style: primaryButton, children: "\u4FEE\u6539\u6700\u7EC8\u9009\u62E9" })) : ((0, jsx_runtime_1.jsxs)(components_1.View, { children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { marginBottom: '10px' }), children: "\u9009\u62E9\u4FEE\u6539\u540E\u7684\u7ED3\u679C\uFF1A" }), displayedChoices.map(item => ((0, jsx_runtime_1.jsx)(components_1.Button, { disabled: confirmingRevision || revising, onClick: () => setRevisionChoice(item.value), style: {
                                                    textAlign: 'left', margin: '0 0 10px', padding: '10px 14px',
                                                    backgroundColor: revisionChoice === item.value ? '#e5eafb' : '#f7f8fc',
                                                    color: '#34415e', borderRadius: '12px', fontSize: '14px',
                                                    border: revisionChoice === item.value ? '1px solid #7e9de7' : '1px solid #edf0f6',
                                                    lineHeight: '25px'
                                                }, children: (0, jsx_runtime_1.jsxs)(components_1.View, { style: { display: 'flex', flexDirection: 'column', alignItems: 'flex-start' }, children: [(0, jsx_runtime_1.jsxs)(components_1.Text, { style: { display: 'block', fontWeight: 'bold' }, children: [revisionChoice === item.value ? '● ' : '○ ', displayChoiceLabel(item.value, viewerSide)] }), optionText(item.value, decision) !== null && ((0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', fontSize: '12px', color: '#687792', lineHeight: '20px', marginTop: '4px', whiteSpace: 'normal', wordBreak: 'break-word' }, children: optionText(item.value, decision) }))] }) }, item.value))), revisionChoice === 'other' && ((0, jsx_runtime_1.jsx)(components_1.Textarea, { disabled: confirmingRevision || revising, value: revisionDetail, maxlength: 2000, onInput: event => setRevisionDetail(event.detail.value), placeholder: '\u5199\u4E0B\u4F60\u4EEC\u5546\u91CF\u51FA\u7684\u65B0\u65B9\u6848', style: { width: '100%', height: '110px', backgroundColor: '#f7f8fc', borderRadius: '12px', padding: '12px', boxSizing: 'border-box', fontSize: '14px', color: '#34415e', marginBottom: '12px' } })), (0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { marginTop: '12px', marginBottom: '8px' }), children: "\u672C\u6B21\u4FEE\u6539\u7684\u539F\u56E0\uFF08\u5FC5\u586B\uFF09\uFF1A" }), (0, jsx_runtime_1.jsx)(components_1.Textarea, { disabled: confirmingRevision || revising, value: revisionReason, maxlength: 1000, onInput: event => setRevisionReason(event.detail.value), placeholder: '\u4F8B\u5982\uFF1A\u542C\u53D6\u53E6\u4E00\u534A\u7684\u610F\u89C1\u540E\uFF0C\u6211\u4EEC\u51B3\u5B9A\u8C03\u6574\u539F\u65B9\u6848\u3002', style: { width: '100%', height: '110px', backgroundColor: '#f7f8fc', borderRadius: '12px', padding: '12px', boxSizing: 'border-box', fontSize: '14px', color: '#34415e' } }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { marginTop: '12px' }), children: "\u63D0\u4EA4\u4F1A\u751F\u6210\u4E0B\u4E00\u7248\u7ED3\u679C\u5E76\u81EA\u52A8\u8BB0\u5F55\u4F60\u7684\u8BA4\u53EF\uFF0C\u4E0D\u4F1A\u66FF\u53E6\u4E00\u534A\u786E\u8BA4\uFF0C\u63D0\u4EA4\u540E\u4E0D\u80FD\u76F4\u63A5\u64A4\u56DE\u3002" }), (0, jsx_runtime_1.jsx)(components_1.Button, { loading: revising, disabled: confirmingRevision || revising || revisionChoice === null || !revisionReason.trim(), onClick: () => void submitRevision(), style: primaryButton, children: revising ? '正在保存新版本…' : confirmingRevision ? '请在弹窗中确认…' : '提交修订并计入我的确认' }), (0, jsx_runtime_1.jsx)(components_1.Button, { disabled: confirmingRevision || revising, onClick: () => setShowRevisionForm(false), style: { backgroundColor: '#edf0f8', color: '#59647f', borderRadius: '14px', marginTop: '12px' }, children: "\u6682\u4E0D\u4FEE\u6539" })] }))] })), review.mutually_confirmed && ((0, jsx_runtime_1.jsxs)(components_1.View, { style: card, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: title, children: "\u2661 \u6211\u7684\u51B3\u7B56\u611F\u53D7" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { marginBottom: '12px' }), children: "\u53CC\u65B9\u5DF2\u7ECF\u5171\u540C\u8BA4\u53EF\u8FD9\u4EFD\u9009\u62E9\u3002\u53EF\u4EE5\u8BB0\u5F55\u4F60\u81EA\u5DF1\u7684\u771F\u5B9E\u611F\u53D7\uFF1B\u53E6\u4E00\u534A\u770B\u4E0D\u5230\u4F60\u7684\u4E2A\u4EBA\u8BC4\u5206\u3002 \u53CD\u9988\u4E0D\u4F1A\u6539\u53D8\u53CC\u65B9\u786E\u8BA4\u7ED3\u679C\uFF0C\u4E5F\u4E0D\u4F1A\u6539\u53D8\u7231\u60C5\u94F6\u884C\u7EDF\u8BA1\u3002" }), review.my_feedback !== null ? ((0, jsx_runtime_1.jsxs)(components_1.View, { children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { color: '#348875', fontWeight: 'bold', marginBottom: '8px' }), children: "\u6211\u7684\u53CD\u9988\u5DF2\u4FDD\u5B58\uFF08\u5F53\u524D\u7248\u672C\u4E0D\u80FD\u91CD\u590D\u63D0\u4EA4\uFF09" }), (0, jsx_runtime_1.jsxs)(components_1.Text, { style: muted, children: ["\u6EE1\u610F\u5EA6\uFF1A", review.my_feedback.satisfaction_score, " / 5 \u5206"] }), (0, jsx_runtime_1.jsxs)(components_1.Text, { style: muted, children: ["\u4E0B\u6B21\u8FD8\u613F\u610F\u8FD9\u6837\u51B3\u5B9A\uFF1A", review.my_feedback.would_repeat === 'yes'
                                                        ? '愿意' : review.my_feedback.would_repeat === 'no'
                                                        ? '不愿意' : review.my_feedback.would_repeat === 'maybe'
                                                        ? '不确定' : '未填写'] }), (0, jsx_runtime_1.jsxs)(components_1.Text, { style: muted, children: ["\u8FD9\u4EF6\u4E8B\u89E3\u51B3\u4E86\u5417\uFF1A", review.my_feedback.resolved === true
                                                        ? '是' : review.my_feedback.resolved === false ? '否' : '未填写'] })] })) : ((0, jsx_runtime_1.jsxs)(components_1.View, { children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { marginBottom: '8px' }), children: "\u8FD9\u6B21\u51B3\u5B9A\uFF0C\u4F60\u6709\u591A\u6EE1\u610F\uFF1F\uFF08\u5FC5\u9009\uFF09" }), (0, jsx_runtime_1.jsx)(components_1.View, { style: { display: 'flex', flexDirection: 'row', flexWrap: 'wrap', marginBottom: '14px' }, children: [1, 2, 3, 4, 5].map(score => ((0, jsx_runtime_1.jsxs)(components_1.Button, { disabled: submittingFeedback, onClick: () => setFeedbackScore(score), style: {
                                                        flex: '1', minWidth: '40px', margin: '0 5px 7px 0', padding: '4px 0',
                                                        borderRadius: '10px', fontSize: '14px',
                                                        color: '#34415e',
                                                        backgroundColor: feedbackScore === score ? '#dce7ff' : '#f5f6fa',
                                                        border: feedbackScore === score ? '1px solid #7e9de7' : '1px solid #edf0f6'
                                                    }, children: [score, " \u5206"] }, score))) }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { marginBottom: '8px' }), children: "\u4E0B\u6B21\u8FD8\u613F\u610F\u91C7\u7528\u7C7B\u4F3C\u7684\u51B3\u5B9A\u65B9\u5F0F\u5417\uFF1F\uFF08\u53EF\u9009\uFF09" }), (0, jsx_runtime_1.jsx)(components_1.View, { style: { display: 'flex', flexDirection: 'row', flexWrap: 'wrap', marginBottom: '14px' }, children: ([
                                                    { value: 'yes', label: '愿意' },
                                                    { value: 'no', label: '不愿意' },
                                                    { value: 'maybe', label: '不确定' }
                                                ]).map(item => ((0, jsx_runtime_1.jsx)(components_1.Button, { disabled: submittingFeedback, onClick: () => setFeedbackRepeat(feedbackRepeat === item.value ? null : item.value), style: {
                                                        flex: '1', minWidth: '64px', margin: '0 6px 7px 0',
                                                        borderRadius: '10px', fontSize: '13px',
                                                        color: '#34415e',
                                                        backgroundColor: feedbackRepeat === item.value ? '#dce7ff' : '#f5f6fa'
                                                    }, children: item.label }, item.value))) }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { marginBottom: '8px' }), children: "\u8FD9\u4EF6\u4E8B\u60C5\u73B0\u5728\u89E3\u51B3\u4E86\u5417\uFF1F\uFF08\u53EF\u9009\uFF09" }), (0, jsx_runtime_1.jsx)(components_1.View, { style: { display: 'flex', flexDirection: 'row', marginBottom: '12px' }, children: ([
                                                    { value: true, label: '解决了' },
                                                    { value: false, label: '还没有' }
                                                ]).map(item => ((0, jsx_runtime_1.jsx)(components_1.Button, { disabled: submittingFeedback, onClick: () => setFeedbackResolved(feedbackResolved === item.value ? null : item.value), style: {
                                                        flex: '1', margin: '0 8px 0 0', borderRadius: '10px', fontSize: '14px',
                                                        color: '#34415e',
                                                        backgroundColor: feedbackResolved === item.value ? '#dce7ff' : '#f5f6fa'
                                                    }, children: item.label }, item.label))) }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, muted), { marginTop: '10px' }), children: "\u53CD\u9988\u53EA\u4EE3\u8868\u4F60\u7684\u611F\u53D7\uFF0C\u4E0D\u4F1A\u66FF\u53E6\u4E00\u534A\u586B\u5199\u3002\u63D0\u4EA4\u540E\u5F53\u524D\u7248\u672C\u4E0D\u80FD\u4FEE\u6539\u3002" }), (0, jsx_runtime_1.jsx)(components_1.Button, { disabled: submittingFeedback || feedbackScore === null, loading: submittingFeedback, onClick: () => void saveMyFeedback(), style: primaryButton, children: submittingFeedback ? '正在保存反馈…' : '保存我的反馈' })] }))] }))] })) : ((0, jsx_runtime_1.jsxs)(components_1.View, { style: card, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: title, children: "\u6682\u4E0D\u80FD\u63D0\u51FA\u6700\u7EC8\u7ED3\u679C" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: muted, children: "\u8BF7\u5148\u5B8C\u6210\u53CC\u65B9\u65B9\u6848\u586B\u5199\u548C\u5171\u540C\u5EFA\u8BAE\uFF1B\u5982\u5DF2\u63D0\u4EA4\u7ED3\u679C\uFF0C\u8BF7\u5237\u65B0\u9875\u9762\u67E5\u770B\u5F53\u524D\u72B6\u6001\u3002" })] })), (0, jsx_runtime_1.jsx)(components_1.Button, { disabled: pageBusy, onClick: manualRefresh, style: { backgroundColor: '#edf0f8', color: '#59647f', borderRadius: '14px', marginBottom: '12px' }, children: "\u5237\u65B0\u7ED3\u679C\u548C\u786E\u8BA4\u72B6\u6001" })] })) : null, (0, jsx_runtime_1.jsx)(components_1.Button, { onClick: () => void guard.fire(() => taro_1.default.navigateBack({ delta: 1 })), style: { borderRadius: '14px', backgroundColor: '#edf0f8', color: '#59647f' }, children: "\u8FD4\u56DE\u5171\u540C\u51B3\u7B56\u5EFA\u8BAE" })] }));
}
exports.default = (0, privacy_page_1.privacyPage)(DecisionOutcomePage);
