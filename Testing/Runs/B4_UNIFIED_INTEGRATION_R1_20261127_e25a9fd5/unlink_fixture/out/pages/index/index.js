"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
const jsx_runtime_1 = require("react/jsx-runtime");
const privacy_page_1 = require("../../components/privacy-page");
const react_1 = require("react");
const taro_1 = require("@tarojs/taro");
const components_1 = require("@tarojs/components");
const couple_api_1 = require("../../services/couple-api");
const couplejudge_logo_png_1 = require("../../assets/couplejudge-logo.png");
require("./index.scss");
function Index({ guard }) {
    const [coupleStatus, setCoupleStatus] = (0, react_1.useState)('loading');
    const [statusError, setStatusError] = (0, react_1.useState)('');
    // 查询当前用户的真实情侣关系
    const loadCoupleStatus = async () => {
        try {
            if (!guard.current())
                return;
            setCoupleStatus('loading');
            setStatusError('');
            try {
                // 由统一 API 模块处理：
                // 1. 检查已有登录会话
                // 2. 必要时自动微信登录
                // 3. 请求情侣关系
                // 4. HTTP 401 时重新登录并重试 GET
                const couple = await guard.run(() => (0, couple_api_1.getMyCouple)());
                if (couple.status === 'active') {
                    setCoupleStatus('linked');
                }
                else {
                    setCoupleStatus('error');
                    setStatusError('情侣关系状态异常，请稍后重试');
                }
            }
            catch (error) {
                if (!guard.current())
                    return;
                const message = error instanceof Error
                    ? error.message
                    : '查询失败，请稍后重试';
                // HTTP 404：后端明确表示没有情侣关系
                if (message === '没有已绑定的情侣关系') {
                    setCoupleStatus('unlinked');
                    return;
                }
                // 网络错误、认证失败等均不能视为未绑定
                setCoupleStatus('error');
                setStatusError(message);
            }
        }
        catch (_a) {
            if (guard.current())
                guard.fire(() => taro_1.default.showToast({ title: '操作未确认，请刷新', icon: 'none' }));
            return;
        }
    };
    // 每次进入首页或从其他页面返回时重新查询
    (0, react_1.useEffect)(() => {
        void loadCoupleStatus();
    }, []);
    // 重试情侣状态查询
    const retryCoupleStatus = () => {
        if (coupleStatus === 'loading') {
            return;
        }
        // getMyCouple 内部会自动处理登录恢复
        void loadCoupleStatus();
    };
    // 打开情侣连接页面
    const openCoupleLink = () => {
        guard.fire(() => taro_1.default.navigateTo({
            url: '/pages/couple-link/index'
        }));
    };
    // 进入共同决策页面及其历史记录列表
    const openDecisions = () => {
        guard.fire(() => taro_1.default.switchTab({
            url: '/pages/decisions/index'
        }));
    };
    // 进入已经实现的爱情银行 Tab
    const openLoveBank = () => {
        guard.fire(() => taro_1.default.switchTab({
            url: '/pages/love-bank/index'
        }));
    };
    return ((0, jsx_runtime_1.jsx)(components_1.View, { className: 'home', children: (0, jsx_runtime_1.jsxs)(components_1.View, { className: 'home-content', children: [(0, jsx_runtime_1.jsxs)(components_1.View, { className: 'header', children: [(0, jsx_runtime_1.jsx)(components_1.View, { className: 'brand-icon', children: (0, jsx_runtime_1.jsx)(components_1.Image, { className: 'brand-logo', src: couplejudge_logo_png_1.default, mode: 'aspectFill' }) }), (0, jsx_runtime_1.jsxs)(components_1.View, { style: {
                                display: 'flex',
                                flexDirection: 'column',
                                alignItems: 'flex-start',
                                justifyContent: 'center',
                                textAlign: 'left',
                                padding: 0,
                                margin: 0
                            }, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { className: 'brand-name', children: "\u4E4B\u95F4" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'brand-en', children: "BTWN" })] })] }), (0, jsx_runtime_1.jsxs)(components_1.View, { className: 'hero', children: [(0, jsx_runtime_1.jsx)(components_1.Text, { className: 'hero-label', children: "WELCOME TO OUR SPACE" }), (0, jsx_runtime_1.jsxs)(components_1.Text, { className: 'hero-title', children: ["\u8BA9\u7406\u89E3\u6BD4\u8F93\u8D62", '\n', "\u66F4\u91CD\u8981"] }), (0, jsx_runtime_1.jsxs)(components_1.Text, { className: 'hero-desc', children: ["\u4E0D\u662F\u4E3A\u4E86\u5206\u51FA\u8F93\u8D62\uFF0C", '\n', "\u800C\u662F\u4E3A\u4E86\u66F4\u61C2\u5F7C\u6B64\u3002"] }), (0, jsx_runtime_1.jsx)(components_1.View, { className: 'hero-heart', children: (0, jsx_runtime_1.jsx)(components_1.Text, { children: "\u2661" }) })] }), (0, jsx_runtime_1.jsxs)(components_1.View, { className: 'couple-status', children: [(0, jsx_runtime_1.jsx)(components_1.View, { className: 'status-dot' }), coupleStatus === 'loading' && ((0, jsx_runtime_1.jsx)(components_1.Text, { children: "\u6B63\u5728\u68C0\u67E5\u60C5\u4FA3\u72B6\u6001\u2026" })), coupleStatus === 'unlinked' && ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsx)(components_1.Text, { children: "\u5C1A\u672A\u7ED1\u5B9A\u4F34\u4FA3" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'status-link', onClick: openCoupleLink, children: "\u53BB\u8FDE\u63A5 \u2192" })] })), coupleStatus === 'linked' && ((0, jsx_runtime_1.jsx)(components_1.Text, { children: "\u5DF2\u8FDE\u63A5\u53E6\u4E00\u534A \u2661" })), coupleStatus === 'error' && ((0, jsx_runtime_1.jsxs)(jsx_runtime_1.Fragment, { children: [(0, jsx_runtime_1.jsx)(components_1.Text, { children: "\u60C5\u4FA3\u72B6\u6001\u67E5\u8BE2\u5931\u8D25" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'status-link', onClick: retryCoupleStatus, children: "\u91CD\u8BD5 \u2192" })] }))] }), coupleStatus === 'error' && ((0, jsx_runtime_1.jsx)(components_1.Text, { style: {
                        display: 'block',
                        textAlign: 'center',
                        color: '#9094a7',
                        fontSize: '12px',
                        marginTop: '8px'
                    }, children: statusError })), (0, jsx_runtime_1.jsx)(components_1.View, { className: 'section-heading', children: (0, jsx_runtime_1.jsx)(components_1.Text, { children: "\u4ECA\u5929\uFF0C\u6211\u4EEC\u4E00\u8D77\u51B3\u5B9A" }) }), (0, jsx_runtime_1.jsxs)(components_1.View, { className: 'primary-button', onClick: openDecisions, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { className: 'primary-icon', children: "\uFF0B" }), (0, jsx_runtime_1.jsxs)(components_1.View, { children: [(0, jsx_runtime_1.jsx)(components_1.Text, { className: 'primary-title', children: "\u53D1\u8D77\u5171\u540C\u51B3\u7B56" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'primary-desc', children: "\u8BF4\u51FA\u60F3\u6CD5\uFF0C\u4E00\u8D77\u5BFB\u627E\u7B54\u6848" })] }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'primary-arrow', children: "\u2192" })] }), (0, jsx_runtime_1.jsxs)(components_1.View, { className: 'feature-row', children: [(0, jsx_runtime_1.jsxs)(components_1.View, { className: 'feature-card love-card', onClick: openLoveBank, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { className: 'feature-icon', children: "\u2661" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'feature-title', children: "\u7231\u60C5\u94F6\u884C" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'feature-desc', children: "\u770B\u89C1\u5F7C\u6B64\u7684\u652F\u6301" })] }), (0, jsx_runtime_1.jsxs)(components_1.View, { className: 'feature-card history-card', onClick: openDecisions, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { className: 'feature-icon', children: "\u25F7" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'feature-title', children: "\u51B3\u7B56\u8BB0\u5F55" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'feature-desc', children: "\u73CD\u85CF\u5171\u540C\u7684\u9009\u62E9" })] })] }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'footer', children: "\u4E4B\u95F4 BTWN \u00B7 \u8BA9\u7406\u89E3\u6BD4\u8F93\u8D62\u66F4\u91CD\u8981" })] }) }));
}
exports.default = (0, privacy_page_1.privacyPage)(Index);
