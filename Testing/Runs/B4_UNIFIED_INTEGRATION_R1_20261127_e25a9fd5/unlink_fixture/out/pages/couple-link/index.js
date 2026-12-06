"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
const jsx_runtime_1 = require("react/jsx-runtime");
const privacy_page_1 = require("../../components/privacy-page");
const react_1 = require("react");
const taro_1 = require("@tarojs/taro");
const components_1 = require("@tarojs/components");
const couple_api_1 = require("../../services/couple-api");
require("./index.scss");
function CoupleLink({ guard }) {
    const [inviteCode, setInviteCode] = (0, react_1.useState)('');
    const [createdCode, setCreatedCode] = (0, react_1.useState)('');
    const [expiresIn, setExpiresIn] = (0, react_1.useState)(30);
    const [creating, setCreating] = (0, react_1.useState)(false);
    const [accepting, setAccepting] = (0, react_1.useState)(false);
    const [connected, setConnected] = (0, react_1.useState)(false);
    // 创建情侣邀请码
    const createInvite = async () => {
        try {
            if (!guard.current())
                return;
            if (creating || connected)
                return;
            setCreating(true);
            setCreatedCode('');
            try {
                const result = await guard.run(() => (0, couple_api_1.createCoupleInvite)());
                setCreatedCode(result.code);
                setExpiresIn(result.expires_in_minutes);
                guard.fire(() => taro_1.default.showToast({
                    title: '邀请码创建成功',
                    icon: 'success'
                }));
            }
            catch (error) {
                if (!guard.current())
                    return;
                const message = error instanceof Error
                    ? error.message
                    : '创建失败，请稍后重试';
                guard.fire(() => taro_1.default.showToast({
                    title: message.slice(0, 16),
                    icon: 'none'
                }));
            }
            finally {
                setCreating(false);
            }
        }
        catch (_a) {
            if (guard.current())
                guard.fire(() => taro_1.default.showToast({ title: '操作未确认，请刷新', icon: 'none' }));
            return;
        }
    };
    // 复制邀请码
    const copyInvite = async () => {
        try {
            if (!guard.current())
                return;
            if (!createdCode)
                return;
            try {
                await guard.run(() => taro_1.default.setClipboardData({
                    data: createdCode
                }));
                guard.fire(() => taro_1.default.showToast({
                    title: '邀请码已复制',
                    icon: 'success'
                }));
            }
            catch (_a) {
                if (!guard.current())
                    return;
                guard.fire(() => taro_1.default.showToast({
                    title: '复制失败，请重试',
                    icon: 'none'
                }));
            }
        }
        catch (_b) {
            if (guard.current())
                guard.fire(() => taro_1.default.showToast({ title: '操作未确认，请刷新', icon: 'none' }));
            return;
        }
    };
    // 接受另一半的情侣邀请
    const acceptInvite = async () => {
        try {
            if (!guard.current())
                return;
            if (accepting || connected)
                return;
            const code = inviteCode.trim().toUpperCase();
            if (code.length !== 12) {
                guard.fire(() => taro_1.default.showToast({
                    title: '请输入完整的12位邀请码',
                    icon: 'none'
                }));
                return;
            }
            // 排除易混淆的 O、0、I、1
            if (!/^[A-HJ-NP-Z2-9]{12}$/.test(code)) {
                guard.fire(() => taro_1.default.showToast({
                    title: '邀请码包含无效字符',
                    icon: 'none'
                }));
                return;
            }
            setAccepting(true);
            try {
                const result = await guard.run(() => (0, couple_api_1.acceptCoupleInvite)(code));
                if (result.status === 'active') {
                    setConnected(true);
                    setCreatedCode('');
                    guard.fire(() => taro_1.default.showToast({
                        title: '情侣连接成功',
                        icon: 'success'
                    }));
                }
                else {
                    guard.fire(() => taro_1.default.showToast({
                        title: '连接状态异常，请重试',
                        icon: 'none'
                    }));
                }
            }
            catch (error) {
                if (!guard.current())
                    return;
                const message = error instanceof Error
                    ? error.message
                    : '连接失败，请稍后重试';
                guard.fire(() => taro_1.default.showToast({
                    title: message.slice(0, 16),
                    icon: 'none'
                }));
            }
            finally {
                setAccepting(false);
            }
        }
        catch (_a) {
            if (guard.current())
                guard.fire(() => taro_1.default.showToast({ title: '操作未确认，请刷新', icon: 'none' }));
            return;
        }
    };
    return ((0, jsx_runtime_1.jsx)(components_1.View, { className: 'link-page', children: (0, jsx_runtime_1.jsxs)(components_1.View, { className: 'link-content', children: [(0, jsx_runtime_1.jsxs)(components_1.View, { className: 'link-heading', children: [(0, jsx_runtime_1.jsx)(components_1.Text, { className: 'link-tag', children: "OUR CONNECTION" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'link-title', children: "\u8FDE\u63A5\u5F7C\u6B64\uFF0C\u4ECE\u8FD9\u91CC\u5F00\u59CB \u2661" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'link-subtitle', children: "\u4E24\u4E2A\u4EBA\u7684\u60F3\u6CD5\uFF0C\u90FD\u503C\u5F97\u88AB\u8BA4\u771F\u503E\u542C\u3002" })] }), (0, jsx_runtime_1.jsxs)(components_1.View, { className: 'link-card invite-card', children: [(0, jsx_runtime_1.jsx)(components_1.Text, { className: 'card-symbol', children: "\u2661" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'card-title', children: "\u9080\u8BF7\u4F60\u7684\u53E6\u4E00\u534A" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'card-description', children: "\u521B\u5EFA\u4E00\u4EFD\u4E13\u5C5E\u9080\u8BF7\uFF0C\u8BA9\u4F60\u4EEC\u62E5\u6709\u5171\u540C\u7684\u51B3\u7B56\u7A7A\u95F4\u3002" }), (0, jsx_runtime_1.jsx)(components_1.Button, { className: 'invite-button', loading: creating, disabled: creating || connected, onClick: createInvite, children: creating ? '正在创建...' : '创建邀请' }), createdCode ? ((0, jsx_runtime_1.jsxs)(components_1.View, { style: {
                                marginTop: '24px',
                                padding: '20px',
                                borderRadius: '16px',
                                backgroundColor: '#f4f3ff'
                            }, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: {
                                        display: 'block',
                                        textAlign: 'center',
                                        color: '#34345c',
                                        fontSize: '26px',
                                        fontWeight: 'bold',
                                        letterSpacing: '3px'
                                    }, children: createdCode }), (0, jsx_runtime_1.jsxs)(components_1.Text, { style: {
                                        display: 'block',
                                        textAlign: 'center',
                                        marginTop: '12px',
                                        color: '#777891',
                                        fontSize: '12px'
                                    }, children: ["\u9080\u8BF7\u7801\u6709\u6548\u671F\uFF1A", expiresIn, " \u5206\u949F"] }), (0, jsx_runtime_1.jsx)(components_1.Button, { className: 'invite-button', onClick: copyInvite, children: "\u590D\u5236\u9080\u8BF7\u7801" })] })) : null] }), (0, jsx_runtime_1.jsxs)(components_1.View, { className: 'link-divider', children: [(0, jsx_runtime_1.jsx)(components_1.View, { className: 'divider-line' }), (0, jsx_runtime_1.jsx)(components_1.Text, { children: "\u6216\u8005" }), (0, jsx_runtime_1.jsx)(components_1.View, { className: 'divider-line' })] }), (0, jsx_runtime_1.jsxs)(components_1.View, { className: 'link-card accept-card', children: [(0, jsx_runtime_1.jsx)(components_1.Text, { className: 'card-title', children: "\u5DF2\u6709\u9080\u8BF7\u7801\uFF1F" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'card-description', children: "\u8F93\u5165\u4F34\u4FA3\u5206\u4EAB\u768412\u4F4D\u9080\u8BF7\u7801\u3002" }), (0, jsx_runtime_1.jsx)(components_1.Input, { className: 'invite-input', type: 'text', maxlength: 12, placeholder: '\u8F93\u5165\u9080\u8BF7\u7801', value: inviteCode, disabled: connected, onInput: (event) => {
                                const value = event.detail.value
                                    .toUpperCase()
                                    .replace(/[^A-Z0-9]/g, '')
                                    .slice(0, 12);
                                setInviteCode(value);
                            } }), (0, jsx_runtime_1.jsx)(components_1.Button, { className: 'accept-button', loading: accepting, disabled: accepting || connected, onClick: acceptInvite, children: connected
                                ? '已连接'
                                : accepting
                                    ? '正在连接...'
                                    : '确认连接' }), connected ? ((0, jsx_runtime_1.jsx)(components_1.Text, { style: {
                                display: 'block',
                                marginTop: '20px',
                                textAlign: 'center',
                                color: '#398b72'
                            }, children: "\u2661 \u4F60\u4EEC\u5DF2\u7ECF\u5EFA\u7ACB\u60C5\u4FA3\u5173\u7CFB" })) : null] }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'link-footer', children: "\u8FDE\u63A5\u4E0D\u662F\u675F\u7F1A\uFF0C\u800C\u662F\u8BA9\u5F7C\u6B64\u66F4\u4E86\u89E3\u3002" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'link-notice', children: connected
                        ? '连接成功！首页状态将在后续步骤同步。'
                        : '邀请码仅供你信任的另一半使用。' })] }) }));
}
exports.default = (0, privacy_page_1.privacyPage)(CoupleLink);
