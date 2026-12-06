"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.UnlinkPanel = UnlinkPanel;
const jsx_runtime_1 = require("react/jsx-runtime");
const react_1 = require("react");
const components_1 = require("@tarojs/components");
const unlink_api_1 = require("../services/unlink-api");
const button = { marginTop: '12px', fontSize: '14px', borderRadius: '12px' };
const labels = { create: '发起解绑申请', accept: '接受解绑', reject: '拒绝申请', cancel: '撤销申请', safety: '立即安全退出' };
function UnlinkPanel({ guard }) {
    const [pending, setPending] = (0, react_1.useState)(null);
    const [known, setKnown] = (0, react_1.useState)(false);
    const [busy, setBusy] = (0, react_1.useState)(false);
    const [message, setMessage] = (0, react_1.useState)('');
    const lock = (0, react_1.useRef)(false);
    const key = (0, react_1.useRef)(null);
    const refresh = async () => {
        if (!guard.current() || lock.current)
            return;
        lock.current = true;
        setBusy(true);
        setKnown(false);
        try {
            const r = await (0, unlink_api_1.pendingUnlink)(guard);
            guard.assert();
            setPending(r);
            setKnown(true);
            setMessage('');
        }
        catch (_a) {
            if (guard.current()) {
                setPending(null);
                setKnown(false);
                setMessage('暂时无法确认申请状态，请刷新。');
            }
        }
        finally {
            lock.current = false;
            if (guard.current())
                setBusy(false);
        }
    };
    (0, react_1.useEffect)(() => { void refresh(); }, []);
    const act = async (action) => {
        var _a;
        if (!guard.current() || lock.current || (action !== 'safety' && !known) || !(0, unlink_api_1.allowedUnlink)(action, pending))
            return;
        lock.current = true;
        setBusy(true);
        setMessage('');
        const signature = action + ':' + (action === 'safety' ? '' : (pending === null || pending === void 0 ? void 0 : pending.request_id) || '');
        if (((_a = key.current) === null || _a === void 0 ? void 0 : _a.signature) !== signature)
            key.current = { signature, value: (0, unlink_api_1.newUnlinkKey)() };
        let reload = false;
        try {
            const done = await (0, unlink_api_1.executeUnlink)(guard, action, pending, key.current.value);
            if (!guard.current())
                return;
            if (done) {
                key.current = null;
                reload = true;
                setKnown(false);
                setPending(null);
            }
        }
        catch (_b) {
            if (guard.current()) {
                setKnown(false);
                setPending(null);
                setMessage('操作结果暂未确认，请先刷新当前状态。不要连续重复提交。');
            }
        }
        finally {
            lock.current = false;
            if (guard.current())
                setBusy(false);
        }
        if (reload && guard.current())
            await refresh();
    };
    const actionButton = (action) => (0, jsx_runtime_1.jsx)(components_1.Button, { style: Object.assign(Object.assign({}, button), (action === 'safety' ? { backgroundColor: '#fff0f4', color: '#a45373' } : {})), disabled: busy, onClick: () => void act(action), children: labels[action] }, action);
    return (0, jsx_runtime_1.jsxs)(components_1.View, { style: { marginTop: '20px' }, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', fontWeight: 'bold', color: '#34415e' }, children: "\u89E3\u9664\u60C5\u4FA3\u5173\u7CFB" }), (0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', fontSize: '13px', lineHeight: '22px', color: '#77849d' }, children: "\u666E\u901A\u89E3\u7ED1\u9700\u8981\u53CC\u65B9\u786E\u8BA4\u3002\u5B89\u5168\u9000\u51FA\u65E0\u9700\u5BF9\u65B9\u6279\u51C6\u3002\u6BCF\u6B21\u64CD\u4F5C\u90FD\u9700\u8981\u65B0\u7684\u5FAE\u4FE1\u8EAB\u4EFD\u9A8C\u8BC1\u3002" }), !known ? (0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', marginTop: '8px' }, children: busy ? '正在检查…' : '申请状态尚未确认' }) : pending ? (0, jsx_runtime_1.jsxs)(components_1.View, { children: [(0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', marginTop: '8px' }, children: pending.requester_is_me ? '你已发起申请，等待对方回应。' : '收到对方的解绑申请。' }), pending.requester_is_me ? actionButton('cancel') : pending.can_respond ? (0, jsx_runtime_1.jsxs)(components_1.View, { children: [actionButton('accept'), actionButton('reject')] }) : null] }) : actionButton('create'), message ? (0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', color: '#a45373' }, children: message }) : null, (0, jsx_runtime_1.jsx)(components_1.Button, { style: button, disabled: busy, onClick: () => void refresh(), children: "\u5237\u65B0\u89E3\u7ED1\u72B6\u6001" }), actionButton('safety'), (0, jsx_runtime_1.jsx)(components_1.Text, { style: { display: 'block', fontSize: '12px', lineHeight: '20px', color: '#77849d', marginTop: '10px' }, children: "\u89E3\u7ED1\u4E0D\u7B49\u4E8E\u5220\u9664\u8D26\u6237\u6216\u6240\u6709\u5386\u53F2\u6570\u636E\u3002\u5DF2\u88AB\u5BF9\u65B9\u4FDD\u5B58\u6216\u590D\u5236\u7684\u4FE1\u606F\u65E0\u6CD5\u64A4\u56DE\u3002" })] });
}
