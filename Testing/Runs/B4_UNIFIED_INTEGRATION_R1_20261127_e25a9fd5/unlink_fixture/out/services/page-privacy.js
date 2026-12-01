"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.PagePrivacyLease = void 0;
const relationship_privacy_1 = require("./relationship-privacy");
/** A lease belongs to one mounted/visible page and one privacy epoch. */
class PagePrivacyLease {
    constructor() {
        this.epoch = relationship_privacy_1.relationshipPrivacy.ticket().epoch;
        this.open = true;
    }
    close() { this.open = false; }
    current() { return this.open && this.epoch === relationship_privacy_1.relationshipPrivacy.ticket().epoch; }
    assert() { if (!this.current())
        throw new Error('页面状态已失效，请重新查看'); }
    async run(work) {
        this.assert();
        const result = await work();
        this.assert();
        return result;
    }
    // UI actions must not run after the page is hidden or its relationship changes.
    fire(work) {
        if (!this.current())
            return;
        try {
            void Promise.resolve(work()).catch(() => undefined);
        }
        catch ( /* no private logging */_a) { /* no private logging */ }
    }
}
exports.PagePrivacyLease = PagePrivacyLease;
