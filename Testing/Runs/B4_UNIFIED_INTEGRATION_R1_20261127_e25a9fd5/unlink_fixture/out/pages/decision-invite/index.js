"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.default = DecisionInvite;
const jsx_runtime_1 = require("react/jsx-runtime");
const taro_1 = require("@tarojs/taro");
const components_1 = require("@tarojs/components");
require("./index.scss");
function DecisionInvite() {
    const showUnavailable = () => {
        taro_1.default.showToast({
            title: '登录接入后才能处理真实邀请',
            icon: 'none',
            duration: 2500
        });
    };
    return ((0, jsx_runtime_1.jsx)(components_1.View, { className: 'invite-page', children: (0, jsx_runtime_1.jsxs)(components_1.View, { className: 'invite-content', children: [(0, jsx_runtime_1.jsx)(components_1.Text, { className: 'invite-tag', children: "OUR DECISION" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'invite-heading', children: "\u6536\u5230\u5171\u540C\u51B3\u7B56\u9080\u8BF7 \u2661" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'invite-subtitle', children: "\u6709\u4E00\u4EF6\u4E8B\u60C5\uFF0C\u4F60\u4EEC\u53EF\u4EE5\u4E00\u8D77\u5546\u91CF\u3002" }), (0, jsx_runtime_1.jsxs)(components_1.View, { className: 'invite-card', children: [(0, jsx_runtime_1.jsx)(components_1.Text, { className: 'invite-demo-label', children: "\u9875\u9762\u6F14\u793A \u00B7 \u975E\u771F\u5B9E\u9080\u8BF7" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'invite-caption', children: "\u51B3\u7B56\u4E3B\u9898" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'invite-topic', children: "\u4E00\u8D77\u770B\u7535\u5F71" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'invite-description', children: "\u4F60\u7684\u53E6\u4E00\u534A\u5E0C\u671B\u548C\u4F60\u4E00\u8D77\u51B3\u5B9A\u8FD9\u4EF6\u4E8B\u3002 \u63A5\u53D7\u540E\uFF0C\u4F60\u4EEC\u53EF\u4EE5\u5206\u522B\u8868\u8FBE\u81EA\u5DF1\u7684\u65B9\u6848\u548C\u7406\u7531\u3002" }), (0, jsx_runtime_1.jsx)(components_1.Button, { className: 'invite-accept', onClick: showUnavailable, children: "\u63A5\u53D7\u9080\u8BF7" }), (0, jsx_runtime_1.jsx)(components_1.Button, { className: 'invite-decline', onClick: showUnavailable, children: "\u6682\u4E0D\u53C2\u4E0E" })] }), (0, jsx_runtime_1.jsxs)(components_1.View, { className: 'invite-explanation', children: [(0, jsx_runtime_1.jsx)(components_1.Text, { className: 'explanation-title', children: "\u63A5\u53D7\u9080\u8BF7\u540E\u4F1A\u53D1\u751F\u4EC0\u4E48\uFF1F" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'explanation-text', children: "\u2460 \u4F60\u586B\u5199\u81EA\u5DF1\u7684\u65B9\u6848\u548C\u7406\u7531\u3002" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'explanation-text', children: "\u2461 \u53E6\u4E00\u534A\u72EC\u7ACB\u586B\u5199\u81EA\u5DF1\u7684\u65B9\u6848\u548C\u7406\u7531\u3002" }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'explanation-text', children: "\u2462 \u53CC\u65B9\u63D0\u4EA4\u540E\uFF0C\u7CFB\u7EDF\u63D0\u4F9B\u5171\u540C\u51B3\u7B56\u5EFA\u8BAE\u3002" })] }), (0, jsx_runtime_1.jsx)(components_1.Text, { className: 'invite-footer', children: "\u5F53\u524D\u4EC5\u4E3A\u754C\u9762\u9884\u89C8\uFF0C\u4E0D\u4F1A\u63A5\u53D7\u6216\u62D2\u7EDD\u771F\u5B9E\u9080\u8BF7\u3002" })] }) }));
}
