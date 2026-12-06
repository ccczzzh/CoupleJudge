"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.authGeneration = authGeneration;
exports.automaticLoginAllowed = automaticLoginAllowed;
exports.saveAuthSession = saveAuthSession;
exports.clearAuthSession = clearAuthSession;
exports.getAuthSession = getAuthSession;
const taro_1 = require("@tarojs/taro");
const relationship_privacy_1 = require("./relationship-privacy");
const STORAGE_KEY = 'couplejudge_auth_session_v1';
const EXPIRY_MARGIN_MS = 60000;
let generation = 0;
let identity = '';
let explicitLogout = false;
function syncIdentity(next) {
    if (identity !== next) {
        identity = next;
        generation += 1;
        relationship_privacy_1.relationshipPrivacy.setSession(next);
    }
}
function authGeneration() { return generation; }
function automaticLoginAllowed() { return !explicitLogout; }
function saveAuthSession(data, expectedGeneration = generation) {
    getAuthSession();
    if (expectedGeneration !== generation)
        throw new Error('登录状态已变化，请重新操作');
    if (!data.access_token || !data.user_id || !Number.isFinite(data.expires_in) || data.expires_in <= 0)
        throw new Error('登录会话数据无效');
    const session = { accessToken: data.access_token, userId: data.user_id, expiresAt: Date.now() + data.expires_in * 1000 };
    taro_1.default.setStorageSync(STORAGE_KEY, session);
    explicitLogout = false;
    syncIdentity(JSON.stringify([session.userId, session.accessToken]));
}
// Default is explicit logout (existing Profile caller). Credential failures do not sign out intentionally.
function clearAuthSession(explicit = true) {
    explicitLogout = explicitLogout || explicit;
    generation += 1;
    try {
        taro_1.default.removeStorageSync(STORAGE_KEY);
    }
    catch (_a) {
        explicitLogout = true;
    }
    syncIdentity('');
    relationship_privacy_1.relationshipPrivacy.invalidate();
}
function getAuthSession() {
    let value;
    try {
        value = taro_1.default.getStorageSync(STORAGE_KEY);
    }
    catch (_a) {
        syncIdentity('');
        return null;
    }
    if (!value || typeof value !== 'object') {
        syncIdentity('');
        return null;
    }
    const s = value;
    if (typeof s.accessToken !== 'string' || !s.accessToken || typeof s.userId !== 'string' || !s.userId || typeof s.expiresAt !== 'number' || !Number.isFinite(s.expiresAt) || Date.now() + EXPIRY_MARGIN_MS >= s.expiresAt) {
        clearAuthSession(false);
        return null;
    }
    if (explicitLogout)
        return null;
    syncIdentity(JSON.stringify([s.userId, s.accessToken]));
    return s;
}
