"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.createCoupleInvite = createCoupleInvite;
exports.acceptCoupleInvite = acceptCoupleInvite;
exports.getMyCouple = getMyCouple;
const api_client_1 = require("./api-client");
// A：创建情侣邀请码
async function createCoupleInvite() {
    return (0, api_client_1.authenticatedRequest)('/api/v1/couples/invites', 'POST', { ttl_minutes: 30 });
}
// B：接受情侣邀请码
async function acceptCoupleInvite(code) {
    return (0, api_client_1.authenticatedRequest)('/api/v1/couples/invites/accept', 'POST', { code: code.trim().toUpperCase() });
}
// 查询当前微信用户的情侣关系
async function getMyCouple() {
    return (0, api_client_1.authenticatedRequest)('/api/v1/couples/me', 'GET');
}
