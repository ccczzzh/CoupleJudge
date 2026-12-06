"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
const jsx_runtime_1 = require("react/jsx-runtime");
const unlink_panel_1 = require("../../components/unlink-panel");
const api_client_1 = require("../../services/api-client");
const privacy_page_1 = require("../../components/privacy-page");
const react_1 = require("react");
const taro_1 = require("@tarojs/taro");
const components_1 = require("@tarojs/components");
const couple_api_1 = require("../../services/couple-api");
const auth_session_1 = require("../../services/auth-session");
const wechat_login_1 = require("../../services/wechat-login");
const api_config_1 = require("../../services/api-config");
const couplejudge_logo_png_1 = require("../../assets/couplejudge-logo.png");
const pageStyle = {
    minHeight: '100vh',
    backgroundColor: '#f7f8fc',
    padding: '28px 20px 96px',
    boxSizing: 'border-box'
};
const cardStyle = {
    backgroundColor: '#ffffff',
    borderRadius: '18px',
    padding: '20px 18px',
    marginBottom: '16px'
};
const mutedStyle = {
    display: 'block',
    color: '#77849d',
    fontSize: '13px',
    lineHeight: '22px'
};
const sectionTitleStyle = {
    display: 'block',
    color: '#34415e',
    fontSize: '17px',
    fontWeight: 'bold',
    marginBottom: '12px'
};
const secondaryButtonStyle = {
    backgroundColor: '#edf0fa',
    color: '#536ca6',
    borderRadius: '12px',
    marginTop: '12px',
    fontSize: '14px'
};
function Profile({ guard }) {
    const [status, setStatus] = (0, react_1.useState)('loading');
    const [userId, setUserId] = (0, react_1.useState)('');
    const [coupleId, setCoupleId] = (0, react_1.useState)('');
    const [errorText, setErrorText] = (0, react_1.useState)('');
    const [loggingOut, setLoggingOut] = (0, react_1.useState)(false);
    const requestVersion = (0, react_1.useRef)(0);
    const logoutLock = (0, react_1.useRef)(false);
    // 读取现有微信会话及服务端情侣关系，不在前端猜测绑定状态。
    const refresh = async () => {
        var _a, _b;
        try {
            if (!guard.current())
                return;
            if (logoutLock.current)
                return;
            const version = ++requestVersion.current;
            setStatus('loading');
            setErrorText('');
            setCoupleId('');
            try {
                // 统一 API 客户端会在需要时通过微信登录恢复本应用的会话。
                if (!(0, auth_session_1.getAuthSession)()) {
                    setStatus('signed_out');
                    return;
                }
                const couple = await guard.run(() => (0, couple_api_1.getMyCouple)());
                if (version !== requestVersion.current)
                    return;
                setUserId(((_a = (0, auth_session_1.getAuthSession)()) === null || _a === void 0 ? void 0 : _a.userId) || '');
                if (couple.status === 'active') {
                    setCoupleId(couple.couple_id);
                    setStatus('linked');
                }
                else {
                    setStatus('error');
                    setErrorText('情侣关系状态异常，请稍后刷新');
                }
            }
            catch (error) {
                if (!guard.current())
                    return;
                if (version !== requestVersion.current)
                    return;
                const message = error instanceof Error ? error.message : '读取账户状态失败';
                setUserId(((_b = (0, auth_session_1.getAuthSession)()) === null || _b === void 0 ? void 0 : _b.userId) || '');
                // 尚未绑定是正常业务状态，不是网络故障。
                if (error instanceof api_client_1.ApiError && error.statusCode === 409) {
                    setStatus('paused');
                }
                else if (error instanceof api_client_1.ApiError && error.statusCode === 404) {
                    setStatus('unlinked');
                }
                else {
                    setErrorText(message);
                    setStatus('error');
                }
            }
        }
        catch (_c) {
            if (guard.current())
                guard.fire(() => taro_1.default.showToast({ title: '操作未确认，请刷新', icon: 'none' }));
            return;
        }
    };
    (0, react_1.useEffect)(() => {
        void refresh();
    }, []);
    const openCoupleLink = () => {
        void guard.fire(() => taro_1.default.navigateTo({ url: '/pages/couple-link/index' }));
    };
    const openLoveBank = () => {
        void guard.fire(() => taro_1.default.switchTab({ url: '/pages/love-bank/index' }));
    };
    const openDecisions = () => {
        void guard.fire(() => taro_1.default.switchTab({ url: '/pages/decisions/index' }));
    };
    // 退出的是 CoupleJudge 服务器会话，不会退出手机微信账号。
    // 不调用 authenticatedRequest：它会在无会话 / 401 时自动重新登录。
    const logout = async () => {
        try {
            if (!guard.current())
                return;
            if (logoutLock.current)
                return;
            const session = (0, auth_session_1.getAuthSession)();
            if (!session) {
                setUserId('');
                setCoupleId('');
                setStatus('signed_out');
                await guard.run(() => taro_1.default.showModal({
                    title: '当前没有有效会话',
                    content: '本地登录状态已经失效。请在我的页面主动重新登录。',
                    showCancel: false
                }));
                return;
            }
            const confirmation = await guard.run(() => taro_1.default.showModal({
                title: '退出当前登录？',
                content: '这会使当前 CoupleJudge 登录会话失效，不会解绑伴侣或删除记录，也不会退出微信。再次使用时请主动重新登录。',
                confirmText: '退出登录',
                cancelText: '取消'
            }));
            if (!confirmation.confirm || logoutLock.current)
                return;
            logoutLock.current = true;
            setLoggingOut(true);
            ++requestVersion.current; // 避免旧的读取请求覆盖退出后的页面状态。
            let shouldRefresh = false;
            try {
                const response = await guard.run(() => taro_1.default.request({
                    url: `${api_config_1.API_BASE_URL}/api/v1/auth/logout`,
                    method: 'POST',
                    header: { Authorization: `Bearer ${session.accessToken}` }
                }));
                // 204：服务端已撤销该会话；401：原令牌已不可用。
                if (response.statusCode !== 204 && response.statusCode !== 401) {
                    throw new Error(`退出未成功（HTTP ${response.statusCode}）`);
                }
                // 防止清掉并发操作中新生成的其他会话。
                const current = (0, auth_session_1.getAuthSession)();
                if (current && current.accessToken === session.accessToken) {
                    (0, auth_session_1.clearAuthSession)();
                }
                setUserId('');
                setCoupleId('');
                setStatus('signed_out');
                setErrorText('');
                await guard.run(() => taro_1.default.showModal({
                    title: response.statusCode === 204 ? '已退出当前会话' : '原登录已失效',
                    content: '不会删除情侣关系或历史决策。请在我的页面主动重新登录。',
                    showCancel: false
                }));
            }
            catch (error) {
                if (!guard.current())
                    return;
                const message = error instanceof Error ? error.message : '网络异常';
                // 服务器撤销结果不明时不假装“退出成功”，保留本地状态以便核对。
                await guard.run(() => taro_1.default.showModal({
                    title: '退出状态尚未确认',
                    content: `${message}。请检查网络后再试。`,
                    showCancel: false
                }));
                shouldRefresh = true;
            }
            finally {
                logoutLock.current = false;
                setLoggingOut(false);
                if (shouldRefresh) {
                    void refresh();
                }
            }
        }
        catch (_a) {
            if (guard.current())
                guard.fire(() => taro_1.default.showToast({ title: '操作未确认，请刷新', icon: 'none' }));
            return;
        }
    };
    return ((0, jsx_runtime_1.jsxs)(components_1.View, { style: pageStyle, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, mutedStyle), { letterSpacing: '2px', color: '#8da0c0', fontSize: '11px', marginBottom: '8px' }), children: "OUR SPACE" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', fontSize: '25px', fontWeight: 'bold', color: '#34415e', marginBottom: '8px' }, children: "\u6211\u7684 \u2661" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, mutedStyle), { marginBottom: '22px' }), children: "\u4E00\u8D77\u505A\u51B3\u5B9A\uFF0C\u4E5F\u4FDD\u7559\u5404\u81EA\u7684\u8868\u8FBE\u4E0E\u9009\u62E9\u3002" }), (0, jsx_runtime_1.jsx)(components_1.View, { style: Object.assign(Object.assign({}, cardStyle), { backgroundColor: '#f0e9fb' }), children: (0, jsx_runtime_1.jsxs)(components_1.View, { style: { display: 'flex', alignItems: 'center', flexDirection: 'row' }, children: [(0, jsx_runtime_1.jsx)(components_1.Image, { src: couplejudge_logo_png_1.default, mode: 'aspectFill', style: { width: '56px', height: '56px', borderRadius: '16px', marginRight: '14px' } }), (0, jsx_runtime_1.jsxs)(components_1.View, { style: { flex: 1 }, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, sectionTitleStyle), { marginBottom: '4px' }), children: "\u66F4\u8FDE\u63A5\u7528\u6237" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: mutedStyle, children: status === 'loading' ? '正在检查账户状态…' :
                                        status === 'signed_out' ? '当前会话已退出' :
                                            userId ? '当前微信账号已建立应用会话' : '登录状态暂时不可用' }), userId ? ((0, jsx_runtime_1.jsxs)(components_1.Text, { style: Object.assign(Object.assign({}, mutedStyle), { fontSize: '11px', marginTop: '4px' }), children: ["\u8D26\u6237\u7F16\u53F7\uFF1A", userId.slice(0, 8), "\u2026"] })) : null] })] }) }), (0, jsx_runtime_1.jsxs)(components_1.View, { style: cardStyle, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: sectionTitleStyle, children: "\u2661 \u60C5\u4FA3\u5173\u7CFB" }), status === 'loading' ? ((0, jsx_runtime_1.jsx)(components_1.Text, { style: mutedStyle, children: "\u6B63\u5728\u8BFB\u53D6\u670D\u52A1\u5668\u4E0A\u7684\u7ED1\u5B9A\u72B6\u6001\u2026" })) : status === 'linked' ? ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', color: '#398b72', fontSize: '15px', fontWeight: 'bold', marginBottom: '6px' }, children: "\u5DF2\u8FDE\u63A5\u53E6\u4E00\u534A" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: mutedStyle, children: "\u4F60\u4EEC\u7684\u5173\u7CFB\u5DF2\u5728\u670D\u52A1\u7AEF\u786E\u8BA4\uFF0C\u53EF\u4EE5\u67E5\u770B\u5171\u540C\u51B3\u7B56\u4E0E\u7231\u60C5\u94F6\u884C\u3002" }), coupleId ? ((0, jsx_runtime_1.jsxs)(components_1.Text, { style: Object.assign(Object.assign({}, mutedStyle), { fontSize: '11px', marginTop: '6px' }), children: ["\u5173\u7CFB\u7F16\u53F7\uFF1A", coupleId.slice(0, 8), "\u2026"] })) : null, (0, jsx_runtime_1.jsx)(components_1.Button, { style: secondaryButtonStyle, onClick: openLoveBank, children: "\u67E5\u770B\u7231\u60C5\u94F6\u884C" })] })) : status === 'paused' ? ((0, jsx_runtime_1.jsx)(components_1.Text, { style: mutedStyle, children: "\u5F53\u524D\u5173\u7CFB\u5DF2\u6682\u505C\uFF0C\u666E\u901A\u5171\u540C\u6570\u636E\u4E0D\u53EF\u8BBF\u95EE\uFF0C\u4F46\u4ECD\u53EF\u5904\u7406\u89E3\u7ED1\u6216\u5B89\u5168\u9000\u51FA\u3002" })) : status === 'unlinked' ? ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: mutedStyle, children: "\u76EE\u524D\u5C1A\u672A\u7ED1\u5B9A\u4F34\u4FA3\uFF0C\u53EF\u4EE5\u901A\u8FC7\u9080\u8BF7\u7801\u5EFA\u7ACB\u8FDE\u63A5\u3002" }), (0, jsx_runtime_1.jsx)(components_1.Button, { style: secondaryButtonStyle, onClick: openCoupleLink, children: "\u53BB\u8FDE\u63A5\u53E6\u4E00\u534A" })] })) : status === 'signed_out' ? ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: mutedStyle, children: "\u672C\u5E94\u7528\u4F1A\u8BDD\u5DF2\u9000\u51FA\uFF1B\u9700\u8981\u65F6\u53EF\u91CD\u65B0\u767B\u5F55\u3002" }), (0, jsx_runtime_1.jsx)(components_1.Button, { style: secondaryButtonStyle, onClick: () => guard.fire(async () => { try {
                                    await (0, wechat_login_1.loginWithWechat)();
                                }
                                catch (_a) {
                                    guard.fire(() => taro_1.default.showToast({ title: '登录失败，请重试', icon: 'none' }));
                                } }), children: "\u91CD\u65B0\u767B\u5F55\u5E76\u67E5\u770B" })] })) : ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsxs)(components_1.Text, { style: Object.assign(Object.assign({}, mutedStyle), { color: '#a45373' }), children: ["\u67E5\u8BE2\u5931\u8D25\uFF1A", errorText || '请稍后重试'] }), (0, jsx_runtime_1.jsx)(components_1.Button, { style: secondaryButtonStyle, onClick: () => void refresh(), children: "\u91CD\u65B0\u68C0\u67E5" })] })), (status === 'linked' || status === 'paused') && (0, jsx_runtime_1.jsx)(unlink_panel_1.UnlinkPanel, { guard: guard })] }), (0, jsx_runtime_1.jsxs)(components_1.View, { style: cardStyle, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: sectionTitleStyle, children: "\u5E38\u7528\u529F\u80FD" }), (0, jsx_runtime_1.jsx)(components_1.Button, { style: secondaryButtonStyle, onClick: openDecisions, children: "\u6211\u7684\u5171\u540C\u51B3\u7B56" }), (0, jsx_runtime_1.jsx)(components_1.Button, { style: secondaryButtonStyle, onClick: openLoveBank, children: "\u7231\u60C5\u94F6\u884C\u4E0E\u8BB0\u5F55" })] }), (0, jsx_runtime_1.jsxs)(components_1.View, { style: cardStyle, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: sectionTitleStyle, children: "\u9690\u79C1\u4E0E\u6570\u636E\u8BF4\u660E" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: mutedStyle, children: "\u53CC\u65B9\u65B9\u6848\u4E0E\u7406\u7531\u5C5E\u4E8E\u79C1\u4EBA\u51B3\u7B56\u8BB0\u5F55\uFF1B\u53EA\u6709\u53CC\u65B9\u5171\u540C\u8BA4\u53EF\u540E\uFF0C\u7B26\u5408\u6761\u4EF6\u7684\u9009\u62E9\u624D\u4F1A\u8BA1\u5165\u7231\u60C5\u94F6\u884C\u3002" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, mutedStyle), { marginTop: '10px' }), children: "\u4E2A\u4EBA\u53CD\u9988\u5E94\u4EC5\u5BF9\u672C\u4EBA\u53EF\u89C1\u3002\u81EA\u52A9\u89E3\u7ED1\u53EF\u5728\u60C5\u4FA3\u5173\u7CFB\u4E2D\u64CD\u4F5C\u3002\u8D26\u6237\u5220\u9664\u4E0E\u6570\u636E\u5BFC\u51FA\u4ECD\u5F85\u5F00\u53D1\u548C\u9A8C\u6536\u3002" })] }), (0, jsx_runtime_1.jsxs)(components_1.View, { style: cardStyle, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: sectionTitleStyle, children: "\u5173\u4E8E\u66F4\u8FDE\u63A5" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: mutedStyle, children: "\u66F4\u8FDE\u63A5 \u00B7 CoupleJudge\uFF08\u5F00\u53D1\u6D4B\u8BD5\u7248\uFF09" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, mutedStyle), { marginTop: '8px' }), children: "\u6BCF\u4E00\u6B21\u9009\u62E9\uFF0C\u90FD\u8BA9\u6211\u4EEC\u66F4\u9760\u8FD1\u3002\u5E94\u7528\u63D0\u4F9B\u8BA8\u8BBA\u8F85\u52A9\u5EFA\u8BAE\uFF0C\u800C\u4E0D\u662F\u66FF\u4EFB\u4F55\u4E00\u65B9\u5224\u65AD\u8F93\u8D62\u3002" })] }), (0, jsx_runtime_1.jsxs)(components_1.View, { style: cardStyle, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: sectionTitleStyle, children: "\u8D26\u6237\u64CD\u4F5C" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: mutedStyle, children: "\u9000\u51FA\u53EA\u64A4\u9500\u5F53\u524D\u5E94\u7528\u4F1A\u8BDD\uFF0C\u4E0D\u4F1A\u89E3\u9664\u60C5\u4FA3\u5173\u7CFB\uFF0C\u4E5F\u4E0D\u4F1A\u5220\u9664\u5DF2\u6709\u8BB0\u5F55\u3002" }), (0, jsx_runtime_1.jsx)(components_1.Button, { loading: loggingOut, disabled: loggingOut || status === 'loading' || status === 'signed_out', onClick: () => void logout(), style: { backgroundColor: '#fff0f4', color: '#a45373', borderRadius: '12px', marginTop: '14px', fontSize: '14px' }, children: loggingOut ? '正在退出…' : '退出当前登录' })] }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: Object.assign(Object.assign({}, mutedStyle), { textAlign: 'center', color: '#a3aaba', marginTop: '14px' }), children: "\u66F4\u8FDE\u63A5 \u00B7 \u8BA9\u7406\u89E3\u6BD4\u8F93\u8D62\u66F4\u91CD\u8981" })] }));
}
exports.default = (0, privacy_page_1.privacyPage)(Profile);
