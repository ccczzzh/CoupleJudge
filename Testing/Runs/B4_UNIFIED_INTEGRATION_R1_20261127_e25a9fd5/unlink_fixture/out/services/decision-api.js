"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.createDecisionInvite = createDecisionInvite;
exports.getPendingDecisionInvitations = getPendingDecisionInvitations;
exports.respondToDecisionInvitation = respondToDecisionInvitation;
exports.getDecisionDetail = getDecisionDetail;
exports.submitMyProposal = submitMyProposal;
exports.getMyDecisions = getMyDecisions;
exports.createDecisionRecommendation = createDecisionRecommendation;
exports.getDecisionRecommendation = getDecisionRecommendation;
exports.submitDecisionOutcome = submitDecisionOutcome;
exports.getDecisionOutcome = getDecisionOutcome;
exports.getOutcomeReviewSummary = getOutcomeReviewSummary;
exports.submitMyOutcomeConfirmation = submitMyOutcomeConfirmation;
exports.reviseDecisionOutcome = reviseDecisionOutcome;
exports.submitMyOutcomeFeedback = submitMyOutcomeFeedback;
const api_client_1 = require("./api-client");
const couple_api_1 = require("./couple-api");
const relationship_privacy_1 = require("./relationship-privacy");
// 检查决策 ID 格式
function validateCaseId(caseId) {
    if (!/^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$/.test(caseId)) {
        throw new Error('决策编号格式无效');
    }
}
// 1. 创建真实共同决策邀请
async function createDecisionInvite(topic, guard) {
    const title = topic.trim();
    if (!title) {
        throw new Error('请先填写决策主题');
    }
    const ticket = relationship_privacy_1.relationshipPrivacy.ticket();
    const couple = await guard.run(() => (0, couple_api_1.getMyCouple)());
    guard.assert();
    if (!relationship_privacy_1.relationshipPrivacy.current(ticket))
        throw new Error('关系已变化，请重新操作');
    if (couple.status !== 'active') {
        throw new Error('请先完成情侣绑定');
    }
    return (0, api_client_1.authenticatedRequest)('/api/v1/decisions', 'POST', {
        couple_id: couple.couple_id,
        title
    });
}
// 2. 查询另一半发来的待处理邀请
async function getPendingDecisionInvitations() {
    return (0, api_client_1.authenticatedRequest)('/api/v1/decisions/invitations/pending', 'GET');
}
// 3. 接受或拒绝真实决策邀请
async function respondToDecisionInvitation(caseId, action) {
    validateCaseId(caseId);
    return (0, api_client_1.authenticatedRequest)(`/api/v1/decisions/${caseId}/invitation/respond`, 'POST', { action });
}
// 4. 获取一份真实决策的详细信息
async function getDecisionDetail(caseId) {
    validateCaseId(caseId);
    return (0, api_client_1.authenticatedRequest)(`/api/v1/decisions/${caseId}`, 'GET');
}
// 5. 提交我自己的方案和理由
async function submitMyProposal(caseId, option, reason) {
    validateCaseId(caseId);
    const cleanedOption = option.trim();
    const cleanedReason = reason.trim();
    if (!cleanedOption || !cleanedReason) {
        throw new Error('请填写方案和理由');
    }
    // 后端根据登录身份决定属于 A 还是 B
    // 前端不传 side，也不能修改另一半的内容
    return (0, api_client_1.authenticatedRequest)(`/api/v1/decisions/${caseId}/proposal`, 'PATCH', {
        option: cleanedOption,
        reason: cleanedReason
    });
}
// 使用已有登录会话查询，可在小程序重新打开后再次调用
async function getMyDecisions(limit = 20, offset = 0) {
    if (!Number.isInteger(limit) || limit < 1 || limit > 100) {
        throw new Error('每页数量必须在 1 到 100 之间');
    }
    if (!Number.isInteger(offset) || offset < 0) {
        throw new Error('列表起始位置无效');
    }
    return (0, api_client_1.authenticatedRequest)(`/api/v1/decisions?limit=${limit}&offset=${offset}`, 'GET');
}
// 首次生成并保存建议；后端拒绝重复生成，不要自动重发 POST
async function createDecisionRecommendation(caseId) {
    validateCaseId(caseId);
    return (0, api_client_1.authenticatedRequest)(`/api/v1/decisions/${caseId}/recommendation`, 'POST');
}
// 读取已保存的建议；尚未生成时后端返回 404
async function getDecisionRecommendation(caseId) {
    validateCaseId(caseId);
    return (0, api_client_1.authenticatedRequest)(`/api/v1/decisions/${caseId}/recommendation`, 'GET');
}
// 只提交结果选择；个人满意度在之后的独立反馈步骤处理。
// 后端虽将状态置为 completed，但这不等于双方已同意。
async function submitDecisionOutcome(caseId, choice, otherDetail = '') {
    validateCaseId(caseId);
    const detail = otherDetail.trim();
    if (choice === 'other' && !detail) {
        throw new Error('请填写共同提出的新方案');
    }
    if (choice === 'other' && detail.length > 2000) {
        throw new Error('新方案不能超过 2000 字');
    }
    if (choice !== 'other' && detail) {
        throw new Error('只有选择新方案时才能填写方案内容');
    }
    const payload = { final_choice: choice };
    if (choice === 'other') {
        payload.other_detail = detail;
    }
    // POST 只执行一次，禁止在网络超时后无提示地自动重试。
    return (0, api_client_1.authenticatedRequest)(`/api/v1/decisions/${caseId}/outcome`, 'POST', payload);
}
// 未有人提交结果时，后端返回 404「尚未提交结果」。
async function getDecisionOutcome(caseId) {
    validateCaseId(caseId);
    return (0, api_client_1.authenticatedRequest)(`/api/v1/decisions/${caseId}/outcome`, 'GET');
}
// 只返回本人确认状态和聚合人数，不泄露另一半的私人反馈。
async function getOutcomeReviewSummary(caseId) {
    validateCaseId(caseId);
    return (0, api_client_1.authenticatedRequest)(`/api/v1/decisions/${caseId}/outcome/reviews`, 'GET');
}
// 不传 user_id；后端根据当前微信会话识别是谁确认。
// 每人每个结果版本仅能提交一次，选择前应在界面二次确认。
async function submitMyOutcomeConfirmation(caseId, confirmation, expectedRevision) {
    validateCaseId(caseId);
    if (!Number.isInteger(expectedRevision) || expectedRevision < 1) {
        throw new Error('结果版本无效，请刷新后重试');
    }
    return (0, api_client_1.authenticatedRequest)(`/api/v1/decisions/${caseId}/outcome/confirmation`, 'POST', { confirmation, expected_revision: expectedRevision });
}
// 10. 结果修订：仅原结果提出者，在另一半明确提出异议后可以更正。
// 后端验证发起人、异议来源与版本号，并归档上一版结果/评价。
async function reviseDecisionOutcome(caseId, expectedRevision, choice, reason, otherDetail = '') {
    validateCaseId(caseId);
    if (!Number.isInteger(expectedRevision) || expectedRevision < 1) {
        throw new Error('结果版本无效，请刷新后重试');
    }
    const cleanReason = reason.trim();
    if (!cleanReason || cleanReason.length > 1000) {
        throw new Error('请填写 1 至 1000 字的修订原因');
    }
    const cleanDetail = otherDetail.trim();
    if (choice === 'other' && !cleanDetail) {
        throw new Error('请填写共同提出的新方案');
    }
    if (cleanDetail.length > 2000) {
        throw new Error('新方案不能超过 2000 字');
    }
    if (choice !== 'other' && cleanDetail) {
        throw new Error('只有选择新方案时才能填写方案内容');
    }
    const payload = {
        expected_revision: expectedRevision,
        final_choice: choice,
        reason: cleanReason
    };
    if (choice === 'other') {
        payload.other_detail = cleanDetail;
    }
    // 此 POST 会产生新结果版本，不可在网络超时后盲目重发；先 GET 核查。
    // 修订完成后两个用户的确认需要重新计算，不能沿用旧版 1/2。
    return (0, api_client_1.authenticatedRequest)(`/api/v1/decisions/${caseId}/outcome/revision`, 'POST', payload);
}
// 11. 提交本人对最终结果的个人反馈。
// 每人每个当前结果版本只能提交一次。
// 不公开另一半的个人评分。
async function submitMyOutcomeFeedback(caseId, satisfactionScore, wouldRepeat, resolved, expectedRevision) {
    validateCaseId(caseId);
    if (!Number.isInteger(expectedRevision) || expectedRevision < 1) {
        throw new Error('结果版本无效，请刷新后重试');
    }
    if (!Number.isInteger(satisfactionScore) ||
        satisfactionScore < 1 ||
        satisfactionScore > 5) {
        throw new Error('满意度必须为 1 到 5 分');
    }
    return (0, api_client_1.authenticatedRequest)(`/api/v1/decisions/${caseId}/outcome/feedback`, 'POST', {
        satisfaction_score: satisfactionScore,
        would_repeat: wouldRepeat,
        resolved,
        expected_revision: expectedRevision
    });
}
