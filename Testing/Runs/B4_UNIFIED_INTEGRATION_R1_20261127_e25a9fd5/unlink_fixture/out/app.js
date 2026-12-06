"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
const taro_1 = require("@tarojs/taro");
const auth_session_1 = require("./services/auth-session");
const wechat_login_1 = require("./services/wechat-login");
const relationship_privacy_1 = require("./services/relationship-privacy");
const foreground_privacy_1 = require("./services/foreground-privacy");
require("./app.scss");
const monitor = new foreground_privacy_1.ForegroundPrivacyMonitor();
function App({ children }) {
    (0, taro_1.useLaunch)(() => {
        if (taro_1.default.getEnv() !== taro_1.default.ENV_TYPE.WEAPP)
            return;
        if (!(0, auth_session_1.getAuthSession)() && (0, auth_session_1.automaticLoginAllowed)()) {
            void (0, wechat_login_1.loginWithWechat)().then(() => monitor.tick()).catch(() => undefined);
        }
    });
    (0, taro_1.useDidShow)(() => {
        if (taro_1.default.getEnv() === taro_1.default.ENV_TYPE.WEAPP)
            monitor.start();
    });
    (0, taro_1.useDidHide)(() => {
        monitor.stop();
        // No private page from the previous foreground interval may resume its work.
        relationship_privacy_1.relationshipPrivacy.invalidate();
    });
    return children;
}
exports.default = App;
