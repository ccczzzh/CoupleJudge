"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.relationshipPrivacy = exports.RelationshipPrivacy = void 0;
exports.readRelation = readRelation;
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
function readRelation(headers) {
    const single = (name) => {
        const keys = Object.keys(headers).filter(key => key.toLowerCase() === name);
        if (keys.length !== 1 || typeof headers[keys[0]] !== 'string')
            throw new Error('Missing or duplicate relationship header');
        return headers[keys[0]];
    };
    const coupleId = single('x-cj-couple-id');
    const raw = single('x-cj-relationship-version');
    const status = single('x-cj-relationship-status');
    const version = Number(raw);
    if (!UUID.test(coupleId) || !/^(0|[1-9][0-9]*)$/.test(raw) || !Number.isSafeInteger(version) || (status !== 'active' && status !== 'paused'))
        throw new Error('Invalid relationship header');
    return Object.freeze({ coupleId, version, status });
}
function equal(a, b) {
    return a === b || (!!a && !!b && a.coupleId === b.coupleId && a.version === b.version && a.status === b.status);
}
class RelationshipPrivacy {
    constructor() {
        this.epoch = 0;
        this.session = '';
        this.relation = null;
        this.probe = 0;
        this.listeners = new Set();
    }
    subscribe(fn) { this.listeners.add(fn); return () => { this.listeners.delete(fn); }; }
    advance() {
        this.epoch += 1;
        this.probe += 1;
        // One failing cleanup handler must not prevent other pages being invalidated.
        this.listeners.forEach(fn => { try {
            fn();
        }
        catch ( /* no private payload logging */_a) { /* no private payload logging */ } });
    }
    setSession(session) {
        if (session === this.session)
            return;
        this.session = session;
        this.relation = null;
        this.advance();
    }
    invalidate() { this.relation = null; this.advance(); }
    ticket() { return Object.freeze({ epoch: this.epoch, session: this.session, relation: this.relation }); }
    current(ticket) { return !!this.session && ticket.epoch === this.epoch && ticket.session === this.session && equal(ticket.relation, this.relation); }
    beginProbe() {
        return Object.freeze({ ticket: this.ticket(), sequence: ++this.probe });
    }
    // Only the latest /me probe can establish or replace relationship state.
    observe(probe, relation) {
        if (!this.current(probe.ticket) || probe.sequence !== this.probe)
            return false;
        if (!equal(this.relation, relation)) {
            this.relation = relation;
            this.advance();
        }
        return true;
    }
    accept(ticket, relation) {
        return this.current(ticket) && !!ticket.relation && equal(ticket.relation, relation);
    }
    // Terminal receipt is evidence only for the request's still-current session/epoch.
    terminal(ticket) {
        if (!this.current(ticket))
            return false;
        this.invalidate();
        return true;
    }
}
exports.RelationshipPrivacy = RelationshipPrivacy;
exports.relationshipPrivacy = new RelationshipPrivacy();
