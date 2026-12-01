"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.ForegroundPrivacyMonitor = void 0;
const relationship_privacy_1 = require("./relationship-privacy");
const api_client_1 = require("./api-client");
const auth_session_1 = require("./auth-session");
const decision_api_1 = require("./decision-api");
const taro_1 = require("@tarojs/taro");
/** Foreground-only; relation check never waits for an invitation dialog. */
class ForegroundPrivacyMonitor {
    constructor() {
        this.active = false;
        this.generation = 0;
        this.busy = false;
        this.timer = null;
        this.seen = new Set();
        this.unsubscribe = null;
    }
    start() {
        if (this.active)
            return;
        this.active = true;
        this.generation += 1;
        this.unsubscribe = relationship_privacy_1.relationshipPrivacy.subscribe(() => { this.seen.clear(); this.generation += 1; });
        void this.tick();
        this.timer = setInterval(() => { void this.tick(); }, 15000);
    }
    stop() {
        var _a;
        this.active = false;
        this.generation += 1;
        this.seen.clear();
        (_a = this.unsubscribe) === null || _a === void 0 ? void 0 : _a.call(this);
        this.unsubscribe = null;
        if (this.timer !== null) {
            clearInterval(this.timer);
            this.timer = null;
        }
    }
    async tick() {
        var _a;
        if (!this.active || this.busy)
            return;
        const session = (0, auth_session_1.getAuthSession)();
        if (!session)
            return;
        this.busy = true;
        const start = this.generation;
        try {
            await (0, api_client_1.refreshRelationship)();
            // A state change during this probe is intentionally handled on the next tick.
            if (!this.active || start !== this.generation)
                return;
            const ticket = relationship_privacy_1.relationshipPrivacy.ticket();
            if (((_a = ticket.relation) === null || _a === void 0 ? void 0 : _a.status) !== 'active')
                return;
            const result = await (0, decision_api_1.getPendingDecisionInvitations)();
            if (!this.active || start !== this.generation || !relationship_privacy_1.relationshipPrivacy.current(ticket))
                return;
            const item = Array.isArray(result.invitations) && result.invitations.find(i => { var _a; return i.couple_id === ((_a = ticket.relation) === null || _a === void 0 ? void 0 : _a.coupleId) && i.created_by !== session.userId && i.invitation_status === 'pending' && !this.seen.has(i.case_id); });
            if (item) {
                this.seen.add(item.case_id);
                // No title, partner identifier, case id or native confirmation that can outlive a relationship.
                await taro_1.default.showToast({ title: '有新邀请，请进入决策页查看', icon: 'none' });
            }
        }
        catch ( /* fail closed in the request layer; no private errors shown */_b) { /* fail closed in the request layer; no private errors shown */ }
        finally {
            this.busy = false;
        }
    }
}
exports.ForegroundPrivacyMonitor = ForegroundPrivacyMonitor;
