"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.privacyPage = privacyPage;
const jsx_runtime_1 = require("react/jsx-runtime");
const react_1 = require("react");
const taro_1 = require("@tarojs/taro");
const components_1 = require("@tarojs/components");
const relationship_privacy_1 = require("../services/relationship-privacy");
const page_privacy_1 = require("../services/page-privacy");
/** Every old component instance is discarded, not merely visually hidden. */
function privacyPage(Content) {
    return function ProtectedPage() {
        const visible = (0, react_1.useRef)(true);
        const initial = (0, react_1.useRef)(null);
        if (!initial.current)
            initial.current = new page_privacy_1.PagePrivacyLease();
        const active = (0, react_1.useRef)(initial.current);
        const [lease, setLease] = (0, react_1.useState)(initial.current);
        const replace = (allow) => {
            var _a;
            (_a = active.current) === null || _a === void 0 ? void 0 : _a.close();
            active.current = allow ? new page_privacy_1.PagePrivacyLease() : null;
            setLease(active.current);
        };
        (0, react_1.useLayoutEffect)(() => {
            let previous = relationship_privacy_1.relationshipPrivacy.ticket();
            const invalidate = () => {
                const next = relationship_privacy_1.relationshipPrivacy.ticket();
                // Do not auto-loop if an already unknown relationship probe failed again.
                const changed = previous.session !== next.session || previous.relation !== null || next.relation !== null;
                previous = next;
                replace(visible.current && changed);
            };
            const unsubscribe = relationship_privacy_1.relationshipPrivacy.subscribe(invalidate);
            if (active.current && !active.current.current())
                invalidate();
            return () => { var _a; unsubscribe(); (_a = active.current) === null || _a === void 0 ? void 0 : _a.close(); };
        }, []);
        (0, taro_1.useDidHide)(() => { visible.current = false; replace(false); });
        (0, taro_1.useDidShow)(() => { var _a; visible.current = true; if (!((_a = active.current) === null || _a === void 0 ? void 0 : _a.current()))
            replace(true); });
        if (!lease || !lease.current())
            return (0, jsx_runtime_1.jsxs)(components_1.View, { style: { padding: '24px' }, children: [(0, jsx_runtime_1.jsx)(components_1.Text, { children: "\u9875\u9762\u5DF2\u6E05\u7406\uFF0C\u8BF7\u91CD\u65B0\u8BFB\u53D6\u5F53\u524D\u72B6\u6001\u3002" }), (0, jsx_runtime_1.jsx)(components_1.Button, { onClick: () => { if (visible.current)
                            replace(true); }, children: "\u91CD\u65B0\u67E5\u770B" })] });
        // Unique epoch or fresh lease on every remount, including hide/show at same epoch.
        return (0, jsx_runtime_1.jsx)(Content, { guard: lease }, lease.epoch + ':' + leaseId(lease));
    };
}
let nextId = 0;
const ids = new WeakMap();
function leaseId(lease) {
    let id = ids.get(lease);
    if (id === undefined) {
        id = ++nextId;
        ids.set(lease, id);
    }
    return id;
}
