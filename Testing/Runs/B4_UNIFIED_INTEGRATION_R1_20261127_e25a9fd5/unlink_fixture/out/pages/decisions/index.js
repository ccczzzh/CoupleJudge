"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
const jsx_runtime_1 = require("react/jsx-runtime");
const privacy_page_1 = require("../../components/privacy-page");
const react_1 = require("react");
const taro_1 = require("@tarojs/taro");
const components_1 = require("@tarojs/components");
const decision_api_1 = require("../../services/decision-api");
require("./index.scss");
// completed 表示有人提交了结果，不代表双方共同认可。
// 仅使用本人有权读取的 reviews 判定认可与异议，不根据决策发起人推断 A/B。
function describeProgress(item, review) {
    if (item.status === 'completed') {
        if (review === undefined) {
            return { title: '已提交最终选择', explanation: '正在读取双方确认进度…', canWrite: false };
        }
        if (review === null) {
            return { title: '已提交最终选择', explanation: '暂时无法读取双方确认进度，请打开结果页或刷新。', canWrite: false };
        }
        if (review.mutually_confirmed) {
            return { title: '双方已共同认可', explanation: '双方均已认可这份结果，可以打开结果页回顾。', canWrite: false };
        }
        if (review.disputed_count > 0) {
            return { title: '存在不同意见', explanation: '双方尚未达成一致，请打开结果页查看异议与修订状态。', canWrite: false };
        }
        if (review.my_confirmation === null) {
            return { title: '等待我确认', explanation: `目前 ${review.confirmation_count}/2 人认可，请在结果页独立表态。`, canWrite: false };
        }
        return {
            title: '等待另一半确认',
            explanation: `你已回应，目前 ${review.confirmation_count}/2 人认可；等待另一半表态。`,
            canWrite: false
        };
    }
    if (item.invitation_status === null) {
        return { title: '历史决策', explanation: '旧记录没有邀请状态，请先核对后端数据。', canWrite: false };
    }
    if (item.invitation_status === 'declined') {
        return { title: '邀请已婉拒', explanation: '本次邀请没有进入方案填写阶段。', canWrite: false };
    }
    if (item.invitation_status === 'pending') {
        return item.created_by_me
            ? { title: '等待另一半接受', explanation: '邀请已发出；另一半接受后才能填写方案。', canWrite: false }
            : { title: '等待我回应', explanation: '这是另一半邀请你参与的决策，可以在下方接受或婉拒。', canWrite: false };
    }
    if (item.invitation_status !== 'accepted') {
        return { title: '邀请状态待确认', explanation: '请刷新后查看邀请状态，暂不允许填写。', canWrite: false };
    }
    if (item.status === 'recommended' || item.status === 'awaiting_outcome') {
        return {
            title: '建议已生成 · 等待最终选择',
            explanation: '建议已保存在服务器，可以进入建议页查看并讨论最终选择。',
            canWrite: false
        };
    }
    if (item.status !== 'created') {
        return { title: '决策状态待核对', explanation: '当前状态暂时无法识别，请刷新后再操作。', canWrite: false };
    }
    if (item.my_proposal_submitted && item.partner_proposal_submitted) {
        return { title: '双方已提交方案', explanation: '双方都已经填写，可以查看或生成共同决策建议。', canWrite: false };
    }
    if (item.my_proposal_submitted) {
        return { title: '我已填写 · 等待另一半', explanation: '你的方案已保存，正在等待另一半填写。', canWrite: false };
    }
    return {
        title: '轮到我表达想法',
        explanation: item.partner_proposal_submitted
            ? '另一半已经填写，现在可以提交自己的方案和理由。'
            : '邀请已接受，你可以先独立写下自己的想法。',
        canWrite: true
    };
}
// 列表必须保留完整业务状态；行内使用短标签，避免手机上挤成多行。
function compactStatus(item, progress) {
    if (item.status === 'completed') {
        const labels = {
            '双方已共同认可': '双方已认可',
            '等待另一半确认': '待对方确认',
            '等待我确认': '待我确认',
            '存在不同意见': '存在异议',
            '已提交最终选择': '结果已提交'
        };
        return labels[progress.title] || progress.title;
    }
    if (item.invitation_status === 'pending') {
        return item.created_by_me ? '等待对方接受' : '待我回应';
    }
    if (item.invitation_status === 'declined')
        return '邀请已婉拒';
    if (item.status === 'recommended' || item.status === 'awaiting_outcome')
        return '待最终选择';
    if (item.invitation_status !== 'accepted')
        return '状态待核对';
    if (item.my_proposal_submitted && item.partner_proposal_submitted)
        return '待生成建议';
    if (item.my_proposal_submitted)
        return '等另一半填写';
    return '待我填写';
}
// GET /decisions 的顺序由后端统一决定：
// 有创建时间的记录按时间从新到旧；旧 SQLite 空时间记录按插入顺序从新到旧。
// UUID 是随机标识，绝不能在前端拿来推断创建顺序；尤其不能在分页后再排序。
// 前端只原样接收第一批，后续分页按服务器顺序顺次拼接。
function displayDate(value) {
    // created_at 可能不带时区；仅显示服务器提供的日期，避免擅自进行时区转换。
    return value ? value.slice(0, 10) : '日期未知';
}
function Decisions({ guard }) {
    const [topic, setTopic] = (0, react_1.useState)('');
    const [submitting, setSubmitting] = (0, react_1.useState)(false);
    const [showCreateForm, setShowCreateForm] = (0, react_1.useState)(false);
    const [showDemo, setShowDemo] = (0, react_1.useState)(false);
    const [expandedCaseId, setExpandedCaseId] = (0, react_1.useState)(null);
    const [respondingCaseId, setRespondingCaseId] = (0, react_1.useState)(null);
    const respondingLock = (0, react_1.useRef)(false);
    const [checkingCaseId, setCheckingCaseId] = (0, react_1.useState)(null);
    const [myDecisions, setMyDecisions] = (0, react_1.useState)([]);
    const [loadingDecisions, setLoadingDecisions] = (0, react_1.useState)(true);
    const [decisionListError, setDecisionListError] = (0, react_1.useState)('');
    const [hasMoreDecisions, setHasMoreDecisions] = (0, react_1.useState)(false);
    const [nextOffset, setNextOffset] = (0, react_1.useState)(null);
    const [loadingMore, setLoadingMore] = (0, react_1.useState)(false);
    const listRequestVersion = (0, react_1.useRef)(0);
    // undefined：还在查询；null：读取失败；对象：服务端真实确认摘要。
    const [reviewByCase, setReviewByCase] = (0, react_1.useState)({});
    // 每批最多查询 4 条历史结果，全部为只读 GET；绝不重抽建议或写入确认。
    const loadCompletedReviews = async (items, version) => {
        try {
            if (!guard.current())
                return;
            const completed = items.filter(item => item.status === 'completed');
            for (let i = 0; i < completed.length; i += 4) {
                if (version !== listRequestVersion.current)
                    return;
                const group = completed.slice(i, i + 4);
                const results = await guard.run(() => Promise.all(group.map(async (item) => {
                    try {
                        const review = await guard.run(() => (0, decision_api_1.getOutcomeReviewSummary)(item.case_id));
                        return [item.case_id, review];
                    }
                    catch (_a) {
                        return [item.case_id, null];
                    }
                })));
                if (version !== listRequestVersion.current)
                    return;
                setReviewByCase(previous => {
                    const next = Object.assign({}, previous);
                    results.forEach(([caseId, review]) => { next[caseId] = review; });
                    return next;
                });
            }
        }
        catch (_a) {
            if (guard.current())
                guard.fire(() => taro_1.default.showToast({ title: '操作未确认，请刷新', icon: 'none' }));
            return;
        }
    };
    const loadMyDecisionList = async () => {
        try {
            if (!guard.current())
                return;
            const currentVersion = ++listRequestVersion.current;
            setLoadingDecisions(true);
            setDecisionListError('');
            setReviewByCase({});
            try {
                const response = await guard.run(() => (0, decision_api_1.getMyDecisions)(20, 0));
                if (!Array.isArray(response.decisions))
                    throw new Error('决策列表数据格式异常');
                if (currentVersion !== listRequestVersion.current)
                    return;
                setMyDecisions(response.decisions);
                setHasMoreDecisions(response.has_more === true);
                setNextOffset(typeof response.next_offset === 'number' ? response.next_offset : null);
                void loadCompletedReviews(response.decisions, currentVersion);
            }
            catch (error) {
                if (!guard.current())
                    return;
                if (currentVersion !== listRequestVersion.current)
                    return;
                setDecisionListError(error instanceof Error ? error.message : '决策列表加载失败');
                setMyDecisions([]);
                setHasMoreDecisions(false);
                setNextOffset(null);
            }
            finally {
                if (currentVersion === listRequestVersion.current)
                    setLoadingDecisions(false);
            }
        }
        catch (_a) {
            if (guard.current())
                guard.fire(() => taro_1.default.showToast({ title: '操作未确认，请刷新', icon: 'none' }));
            return;
        }
    };
    const loadMoreDecisions = async () => {
        try {
            if (!guard.current())
                return;
            if (loadingDecisions || loadingMore || !hasMoreDecisions || nextOffset === null)
                return;
            const currentVersion = listRequestVersion.current;
            setLoadingMore(true);
            try {
                const response = await guard.run(() => (0, decision_api_1.getMyDecisions)(20, nextOffset));
                if (!Array.isArray(response.decisions))
                    throw new Error('决策列表数据格式异常');
                if (currentVersion !== listRequestVersion.current)
                    return;
                setMyDecisions(previous => {
                    const seen = new Set(previous.map(item => item.case_id));
                    return [...previous, ...response.decisions.filter(item => !seen.has(item.case_id))];
                });
                setHasMoreDecisions(response.has_more === true);
                setNextOffset(typeof response.next_offset === 'number' ? response.next_offset : null);
                void loadCompletedReviews(response.decisions, currentVersion);
            }
            catch (error) {
                if (!guard.current())
                    return;
                guard.fire(() => taro_1.default.showToast({
                    title: (error instanceof Error ? error.message : '加载更多失败').slice(0, 18),
                    icon: 'none'
                }));
            }
            finally {
                setLoadingMore(false);
            }
        }
        catch (_a) {
            if (guard.current())
                guard.fire(() => taro_1.default.showToast({ title: '操作未确认，请刷新', icon: 'none' }));
            return;
        }
    };
    (0, react_1.useEffect)(() => {
        void loadMyDecisionList();
    }, []);
    const handleCreateDecisionInvite = async () => {
        try {
            if (!guard.current())
                return;
            if (submitting)
                return;
            const title = topic.trim();
            if (!title) {
                guard.fire(() => taro_1.default.showToast({ title: '请先填写决策主题', icon: 'none' }));
                return;
            }
            setSubmitting(true);
            try {
                await guard.run(() => (0, decision_api_1.createDecisionInvite)(title, guard));
                setTopic('');
                setShowCreateForm(false);
                setExpandedCaseId(null);
                guard.fire(() => taro_1.default.showToast({ title: '邀请已发出', icon: 'success' }));
                // 列表 GET 使用后端真实数据；最新创建的邀请将排到第一行。
                void loadMyDecisionList();
            }
            catch (error) {
                if (!guard.current())
                    return;
                const message = error instanceof Error ? error.message : '创建失败，请稍后重试';
                guard.fire(() => taro_1.default.showToast({ title: message.slice(0, 18), icon: 'none', duration: 2500 }));
            }
            finally {
                setSubmitting(false);
            }
        }
        catch (_a) {
            if (guard.current())
                guard.fire(() => taro_1.default.showToast({ title: '操作未确认，请刷新', icon: 'none' }));
            return;
        }
    };
    // 填写前先向后端核对邀请已经被接受；不根据前端按钮状态推断权限。
    const openRealProposal = async (caseId) => {
        try {
            if (!guard.current())
                return;
            if (checkingCaseId !== null)
                return;
            setCheckingCaseId(caseId);
            try {
                const detail = await guard.run(() => (0, decision_api_1.getDecisionDetail)(caseId));
                if (detail.invitation_status !== 'accepted') {
                    guard.fire(() => taro_1.default.showToast({
                        title: (detail.invitation_status === 'pending'
                            ? '等待另一半接受邀请'
                            : '当前决策暂不能填写').slice(0, 18),
                        icon: 'none'
                    }));
                    return;
                }
                await guard.run(() => taro_1.default.navigateTo({
                    url: `/pages/my-proposal/index?caseId=${encodeURIComponent(caseId)}`
                }));
            }
            catch (error) {
                if (!guard.current())
                    return;
                const message = error instanceof Error ? error.message : '无法读取决策，请稍后重试';
                guard.fire(() => taro_1.default.showToast({ title: message.slice(0, 18), icon: 'none', duration: 2500 }));
            }
            finally {
                setCheckingCaseId(null);
            }
        }
        catch (_a) {
            if (guard.current())
                guard.fire(() => taro_1.default.showToast({ title: '操作未确认，请刷新', icon: 'none' }));
            return;
        }
    };
    // 待我回应的邀请也在同一张时间排序列表内；不再在页面下方重复出现。
    const handleRespondToInvitation = async (caseId, action) => {
        try {
            if (!guard.current())
                return;
            if (respondingLock.current)
                return;
            respondingLock.current = true;
            try {
                if (action === 'decline') {
                    const confirmation = await guard.run(() => taro_1.default.showModal({
                        title: '暂不参与这次决策？',
                        content: '确认后，这份邀请将标记为已婉拒。',
                        confirmText: '确认',
                        cancelText: '返回'
                    }));
                    if (!confirmation.confirm)
                        return;
                }
                setRespondingCaseId(caseId);
                const result = await guard.run(() => (0, decision_api_1.respondToDecisionInvitation)(caseId, action));
                const expected = action === 'accept' ? 'accepted' : 'declined';
                if (result.invitation_status !== expected)
                    throw new Error('邀请状态异常，请刷新查看');
                void loadMyDecisionList();
                if (action === 'accept') {
                    await guard.run(() => taro_1.default.navigateTo({
                        url: `/pages/my-proposal/index?caseId=${encodeURIComponent(caseId)}`
                    }));
                }
                else {
                    guard.fire(() => taro_1.default.showToast({ title: '已选择暂不参与', icon: 'success' }));
                }
            }
            catch (error) {
                if (!guard.current())
                    return;
                const message = error instanceof Error ? error.message : '操作失败，请稍后重试';
                guard.fire(() => taro_1.default.showToast({ title: message.slice(0, 18), icon: 'none', duration: 2500 }));
                void loadMyDecisionList();
            }
            finally {
                setRespondingCaseId(null);
                respondingLock.current = false;
            }
        }
        catch (_a) {
            if (guard.current())
                guard.fire(() => taro_1.default.showToast({ title: '操作未确认，请刷新', icon: 'none' }));
            return;
        }
    };
    const openRecommendation = (caseId) => {
        void guard.fire(() => taro_1.default.navigateTo({
            url: `/pages/decision-recommendation/index?caseId=${encodeURIComponent(caseId)}`
        }));
    };
    const openOutcome = (caseId) => {
        void guard.fire(() => taro_1.default.navigateTo({
            url: `/pages/decision-outcome/index?caseId=${encodeURIComponent(caseId)}`
        }));
    };
    const subtleText = { display: 'block', color: '#8591a9', fontSize: '12px', lineHeight: '20px' };
    return ((0, jsx_runtime_1.jsx)(components_1.View, { className: 'decision-page', children: (0, jsx_runtime_1.jsxs)(components_1.View, { className: 'decision-content', children: [(0, jsx_runtime_1.jsx)(components_1.Text, { className: 'decision-tag', children: "OUR DECISION" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'decision-title', children: "\u6211\u4EEC\u7684\u5171\u540C\u51B3\u7B56" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'decision-subtitle', children: "\u6700\u8FD1\u53D1\u8D77\u7684\u9080\u8BF7\u548C\u51B3\u7B56\u6392\u5728\u6700\u524D\u9762\uFF0C\u70B9\u51FB\u300C\u67E5\u770B\u8BE6\u60C5\u300D\u7EE7\u7EED\u5904\u7406\u3002" }), (0, jsx_runtime_1.jsx)(components_1.Button, { className: 'decision-button', onClick: () => setShowCreateForm(previous => !previous), style: { marginBottom: '16px' }, children: showCreateForm ? '收起新决策表单' : '＋ 发起新的共同决策' }), showCreateForm && ((0, jsx_runtime_1.jsxs)(components_1.View, { className: 'decision-card', children: [(0, jsx_runtime_1.jsx)(components_1.Text, { className: 'partner-heading', children: "\u53D1\u8D77\u51B3\u7B56\u9080\u8BF7" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'field-label', children: "\u8FD9\u6B21\u60F3\u4E00\u8D77\u51B3\u5B9A\u4EC0\u4E48\uFF1F" }), (0, jsx_runtime_1.jsx)(components_1.Input, { className: 'decision-input', placeholder: '\u4F8B\u5982\uFF1A\u8FD9\u4E2A\u5468\u672B\u53BB\u54EA\u91CC\u7EA6\u4F1A\uFF1F', maxlength: 100, value: topic, onInput: event => setTopic(event.detail.value) }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'decision-subtitle', children: "\u53E6\u4E00\u534A\u63A5\u53D7\u540E\uFF0C\u4E24\u4E2A\u4EBA\u518D\u5206\u522B\u586B\u5199\u81EA\u5DF1\u7684\u65B9\u6848\u548C\u7406\u7531\u3002" }), (0, jsx_runtime_1.jsx)(components_1.Button, { className: 'decision-button', loading: submitting, disabled: submitting, onClick: () => void handleCreateDecisionInvite(), children: submitting ? '正在发送邀请…' : '邀请另一半共同决定' })] })), (0, jsx_runtime_1.jsxs)(components_1.View, { className: 'decision-card', children: [(0, jsx_runtime_1.jsx)(components_1.Text, { className: 'partner-heading', children: "\u2661 \u6211\u7684\u51B3\u7B56" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'waiting-note', children: "\u6309\u53D1\u8D77\u65F6\u95F4\u6392\u5E8F \u00B7 \u6700\u65B0\u5728\u524D\u3002\u70B9\u300C\u67E5\u770B\u8BE6\u60C5\u300D\u540E\u53EF\u586B\u5199\u3001\u56DE\u5E94\u9080\u8BF7\u6216\u67E5\u770B\u7ED3\u679C\u3002" }), loadingDecisions ? ((0, jsx_runtime_1.jsx)(components_1.Text, { className: 'waiting-note', children: "\u6B63\u5728\u52A0\u8F7D\u51B3\u7B56\u5217\u8868\u2026" })) : decisionListError ? ((0, jsx_runtime_1.jsxs)(components_1.View, { children: [(0, jsx_runtime_1.jsxs)(components_1.Text, { className: 'waiting-note', children: ["\u52A0\u8F7D\u5931\u8D25\uFF1A", decisionListError] }), (0, jsx_runtime_1.jsx)(components_1.Button, { className: 'decision-button', onClick: () => void loadMyDecisionList(), children: "\u91CD\u65B0\u52A0\u8F7D" })] })) : myDecisions.length === 0 ? ((0, jsx_runtime_1.jsxs)(components_1.View, { children: [(0, jsx_runtime_1.jsx)(components_1.Text, { className: 'waiting-text', children: "\u8FD8\u6CA1\u6709\u5171\u540C\u51B3\u7B56" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'waiting-note', children: "\u53EF\u4EE5\u4ECE\u4E0A\u65B9\u300C\u53D1\u8D77\u65B0\u7684\u5171\u540C\u51B3\u7B56\u300D\u5F00\u59CB\u3002" })] })) : ((0, jsx_runtime_1.jsxs)(components_1.View, { children: [(0, jsx_runtime_1.jsxs)(components_1.View, { style: {
                                        display: 'flex', flexDirection: 'row', alignItems: 'center',
                                        padding: '11px 6px', backgroundColor: '#f3f5fb', borderRadius: '10px'
                                    }, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: { flex: 1, minWidth: 0, color: '#7e8ba5', fontSize: '12px' }, children: "\u51B3\u7B56\u540D\u79F0" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: { width: '90px', color: '#7e8ba5', fontSize: '12px', textAlign: 'center' }, children: "\u5F53\u524D\u72B6\u6001" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: { width: '72px', color: '#7e8ba5', fontSize: '12px', textAlign: 'center' }, children: "\u64CD\u4F5C" })] }), myDecisions.map(item => {
                                    const progress = describeProgress(item, reviewByCase[item.case_id]);
                                    const expanded = expandedCaseId === item.case_id;
                                    const readyForRecommendation = item.invitation_status === 'accepted' &&
                                        item.my_proposal_submitted && item.partner_proposal_submitted &&
                                        (item.status === 'created' || item.status === 'recommended' || item.status === 'awaiting_outcome');
                                    const waitingForMyInvitationReply = item.invitation_status === 'pending' && !item.created_by_me;
                                    return ((0, jsx_runtime_1.jsxs)(components_1.View, { style: { borderBottom: '1px solid #edf0f6' }, children: [(0, jsx_runtime_1.jsxs)(components_1.View, { style: {
                                                    display: 'flex', flexDirection: 'row', alignItems: 'center',
                                                    padding: '12px 6px', minHeight: '50px'
                                                }, children: [(0, jsx_runtime_1.jsxs)(components_1.View, { style: { flex: 1, minWidth: 0, paddingRight: '5px' }, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: {
                                                                    display: 'block', color: '#34415e', fontSize: '14px',
                                                                    lineHeight: '21px', fontWeight: 'bold', wordBreak: 'break-word'
                                                                }, children: item.title }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, subtleText), { marginTop: '3px', fontSize: '11px' }), children: displayDate(item.created_at) })] }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: {
                                                            display: 'block', width: '90px', color: progress.title === '存在不同意见' || waitingForMyInvitationReply
                                                                ? '#ad5577' : '#647490',
                                                            fontSize: '12px', lineHeight: '18px', textAlign: 'center'
                                                        }, children: compactStatus(item, progress) }), (0, jsx_runtime_1.jsx)(components_1.View, { style: { width: '72px' }, children: (0, jsx_runtime_1.jsx)(components_1.Button, { size: 'mini', onClick: () => setExpandedCaseId(previous => previous === item.case_id ? null : item.case_id), style: {
                                                                margin: '0', padding: '5px 5px', width: '72px',
                                                                lineHeight: '23px', fontSize: '12px', borderRadius: '9px',
                                                                backgroundColor: expanded ? '#e9edf9' : '#edf2ff', color: '#587cc8'
                                                            }, children: expanded ? '收起' : '查看详情' }) })] }), expanded && ((0, jsx_runtime_1.jsxs)(components_1.View, { style: {
                                                    backgroundColor: '#f7f8fc', borderRadius: '12px',
                                                    padding: '14px 12px', margin: '0 2px 12px'
                                                }, children: [(0, jsx_runtime_1.jsxs)(components_1.Text, { style: Object.assign(Object.assign({}, subtleText), { color: '#65738c', marginBottom: '7px' }), children: [item.created_by_me ? '由我发起' : '由另一半发起', " \u00B7 ", progress.title] }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, subtleText), { marginBottom: '10px' }), children: progress.explanation }), item.invitation_status === 'accepted' && ((0, jsx_runtime_1.jsxs)(components_1.Text, { style: Object.assign(Object.assign({}, subtleText), { marginBottom: '12px' }), children: ["\u6211\u7684\u65B9\u6848\uFF1A", item.my_proposal_submitted ? '已填写' : '待填写', '  ', "\u53E6\u4E00\u534A\uFF1A", item.partner_proposal_submitted ? '已填写' : '待填写'] })), waitingForMyInvitationReply && ((0, jsx_runtime_1.jsxs)(components_1.View, { style: { display: 'flex', flexDirection: 'row', gap: '10px' }, children: [(0, jsx_runtime_1.jsx)(components_1.Button, { className: 'decision-button', style: { flex: 1, margin: '0', fontSize: '13px' }, loading: respondingCaseId === item.case_id, disabled: respondingCaseId !== null, onClick: () => void handleRespondToInvitation(item.case_id, 'accept'), children: "\u63A5\u53D7\u9080\u8BF7" }), (0, jsx_runtime_1.jsx)(components_1.Button, { style: {
                                                                    flex: 1, margin: '0', borderRadius: '12px',
                                                                    backgroundColor: '#edf0f8', color: '#59647f', fontSize: '13px'
                                                                }, disabled: respondingCaseId !== null, onClick: () => void handleRespondToInvitation(item.case_id, 'decline'), children: "\u6682\u4E0D\u53C2\u4E0E" })] })), progress.canWrite && ((0, jsx_runtime_1.jsx)(components_1.Button, { className: 'decision-button', loading: checkingCaseId === item.case_id, disabled: checkingCaseId !== null, onClick: () => void openRealProposal(item.case_id), children: "\u586B\u5199\u6211\u7684\u65B9\u6848\u548C\u7406\u7531" })), readyForRecommendation && ((0, jsx_runtime_1.jsx)(components_1.Button, { className: 'decision-button', onClick: () => openRecommendation(item.case_id), children: item.status === 'created' ? '生成共同决策建议' : '查看共同决策建议 / 记录最终选择' })), item.status === 'completed' && ((0, jsx_runtime_1.jsx)(components_1.Button, { className: 'decision-button', onClick: () => openOutcome(item.case_id), children: "\u67E5\u770B\u6700\u7EC8\u7ED3\u679C\u4E0E\u53CC\u65B9\u786E\u8BA4" }))] }))] }, item.case_id));
                                }), hasMoreDecisions && nextOffset !== null && ((0, jsx_runtime_1.jsx)(components_1.Button, { className: 'decision-button', loading: loadingMore, disabled: loadingMore || loadingDecisions, onClick: () => void loadMoreDecisions(), children: loadingMore ? '正在加载…' : '加载更多历史决策' }))] })), !loadingDecisions && !decisionListError && ((0, jsx_runtime_1.jsx)(components_1.Button, { onClick: () => void loadMyDecisionList(), style: {
                                marginTop: '16px', backgroundColor: '#edf0f8', color: '#59647f',
                                borderRadius: '12px'
                            }, children: "\u5237\u65B0\u6211\u7684\u51B3\u7B56" }))] }), (0, jsx_runtime_1.jsxs)(components_1.View, { className: 'decision-card', children: [(0, jsx_runtime_1.jsx)(components_1.Button, { onClick: () => setShowDemo(previous => !previous), style: { backgroundColor: '#edf0f8', color: '#59647f', borderRadius: '12px' }, children: showDemo ? '收起演示入口' : '开发演示与使用说明（可选）' }), showDemo && ((0, jsx_runtime_1.jsxs)(components_1.View, { children: [(0, jsx_runtime_1.jsxs)(components_1.View, { style: { padding: '14px 0' }, onClick: () => void guard.fire(() => taro_1.default.navigateTo({ url: '/pages/decision-invite/index' })), children: [(0, jsx_runtime_1.jsx)(components_1.Text, { className: 'field-label', children: "\u9884\u89C8\u6536\u5230\u7684\u9080\u8BF7\uFF08\u6F14\u793A\uFF09 \u2192" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: subtleText, children: "\u4EC5\u4F9B\u67E5\u770B\uFF0C\u4E0D\u80FD\u4EE3\u66FF\u53E6\u4E00\u534A\u63A5\u53D7\u771F\u5B9E\u9080\u8BF7\u3002" })] }), (0, jsx_runtime_1.jsxs)(components_1.View, { style: { padding: '14px 0' }, onClick: () => void guard.fire(() => taro_1.default.navigateTo({ url: '/pages/my-proposal/index' })), children: [(0, jsx_runtime_1.jsx)(components_1.Text, { className: 'field-label', children: "\u9884\u89C8\u586B\u5199\u6211\u7684\u65B9\u6848\u548C\u7406\u7531\uFF08\u6F14\u793A\uFF09 \u2192" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: subtleText, children: "\u6F14\u793A\u9875\u9762\u4E0D\u4F1A\u4FDD\u5B58\u771F\u5B9E\u65B9\u6848\u3002" })] }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: subtleText, children: "\u771F\u5B9E\u6D41\u7A0B\uFF1A\u53D1\u8D77\u9080\u8BF7 \u2192 \u53CC\u65B9\u72EC\u7ACB\u586B\u5199 \u2192 \u751F\u6210\u5EFA\u8BAE \u2192 \u53CC\u65B9\u786E\u8BA4 \u2192 \u7231\u60C5\u94F6\u884C\u3002" })] }))] })] }) }));
}
exports.default = (0, privacy_page_1.privacyPage)(Decisions);
