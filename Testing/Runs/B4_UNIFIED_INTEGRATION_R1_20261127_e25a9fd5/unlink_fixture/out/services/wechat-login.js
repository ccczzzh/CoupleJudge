"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.loginWithWechat = loginWithWechat;
const taro_1 = require("@tarojs/taro");
const auth_session_1 = require("./auth-session");
const api_config_1 = require("./api-config");
// 避免多个页面同时重复发起微信登录
let pendingLogin = null;
async function performWechatLogin() {
    (0, auth_session_1.getAuthSession)();
    const generation = (0, auth_session_1.authGeneration)();
    const loginResult = await taro_1.default.login();
    if (generation !== (0, auth_session_1.authGeneration)())
        throw new Error('登录状态已变化');
    if (!loginResult.code) {
        throw new Error('未能获取微信登录凭证');
    }
    const response = await taro_1.default.request({
        url: `${api_config_1.API_BASE_URL}/api/v1/auth/wechat/login`,
        method: 'POST',
        header: {
            'content-type': 'application/json'
        },
        data: {
            code: loginResult.code
        }
    });
    const data = response.data;
    if (response.statusCode !== 200 ||
        !data ||
        typeof data.access_token !== 'string' ||
        !data.access_token ||
        typeof data.user_id !== 'string' ||
        !data.user_id ||
        typeof data.expires_in !== 'number' ||
        !Number.isFinite(data.expires_in) ||
        data.expires_in <= 0) {
        throw new Error(`微信登录失败（HTTP ${response.statusCode}）`);
    }
    (0, auth_session_1.saveAuthSession)({
        access_token: data.access_token,
        user_id: data.user_id,
        expires_in: data.expires_in
    }, generation);
}
// 供应用启动、首页重试等场景调用
function loginWithWechat() {
    if (!pendingLogin) {
        pendingLogin = performWechatLogin().then(() => { pendingLogin = null; }, error => { pendingLogin = null; throw error; });
    }
    return pendingLogin;
}
