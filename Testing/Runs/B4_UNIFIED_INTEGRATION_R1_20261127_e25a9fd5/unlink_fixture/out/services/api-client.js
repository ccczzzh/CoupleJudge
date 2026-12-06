"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.ApiError = void 0;
exports.refreshRelationship = refreshRelationship;
exports.authenticatedRequest = authenticatedRequest;
const taro_1 = require("@tarojs/taro");
const auth_session_1 = require("./auth-session");
const wechat_login_1 = require("./wechat-login");
const api_config_1 = require("./api-config");
const relationship_privacy_1 = require("./relationship-privacy");
const ME = '/api/v1/couples/me';
const INVITES = '/api/v1/couples/invites';
const UNLINK = '/api/v1/couples/unlink';
class ApiError extends Error {
    constructor(statusCode, message) {
        super(message);
        this.statusCode = statusCode;
        this.name = 'ApiError';
    }
}
exports.ApiError = ApiError;
const stale = () => new Error('关系或登录状态已变化，请刷新后重试');
function currentSession(session) {
    const now = (0, auth_session_1.getAuthSession)();
    return !!now && now.userId === session.userId && now.accessToken === session.accessToken;
}
function requireCurrent(session, ticket) {
    if (!currentSession(session) || !relationship_privacy_1.relationshipPrivacy.current(ticket))
        throw stale();
}
async function sessionForRequest(method) {
    let session = (0, auth_session_1.getAuthSession)();
    if (!session && method === 'GET' && (0, auth_session_1.automaticLoginAllowed)()) {
        await (0, wechat_login_1.loginWithWechat)();
        session = (0, auth_session_1.getAuthSession)();
    }
    if (!session)
        throw new Error('请先登录');
    return session;
}
async function send(path, method, session, data, options) {
    const key = options === null || options === void 0 ? void 0 : options.idempotencyKey;
    if (key !== undefined && !/^[A-Za-z0-9_-]{16,128}$/.test(key))
        throw new Error('操作编号无效');
    const header = { 'content-type': 'application/json', Authorization: `Bearer ${session.accessToken}` };
    if (key !== undefined)
        header['Idempotency-Key'] = key;
    try {
        const response = await taro_1.default.request(Object.assign({ url: `${api_config_1.API_BASE_URL}${path}`, method, header }, (data !== undefined ? { data } : {})));
        return { statusCode: response.statusCode, data: response.data, header: response.header || {} };
    }
    catch (_a) {
        throw new Error('无法连接服务器，请检查网络；写入结果可能尚未确认');
    }
}
function check(response, session) {
    if (response.statusCode === 401) {
        if (currentSession(session))
            (0, auth_session_1.clearAuthSession)(false);
        throw new ApiError(401, '登录已失效，请重新进入页面');
    }
    if (response.statusCode < 200 || response.statusCode >= 300) {
        // Never surface raw private/error payloads from an obsolete relationship.
        throw new ApiError(response.statusCode, `请求失败（${response.statusCode}）`);
    }
    return response.data;
}
function noRelationMetadata(headers) {
    return !Object.keys(headers).some(k => k.toLowerCase().startsWith('x-cj-'));
}
function unboundHeader(headers) {
    const keys = Object.keys(headers).filter(k => k.toLowerCase().startsWith('x-cj-'));
    return keys.length === 1 && keys[0].toLowerCase() === 'x-cj-relationship-status' && headers[keys[0]] === 'unbound';
}
function verifyMe(data, relation) {
    const row = data;
    if (!row || row.couple_id !== relation.coupleId || row.status !== relation.status)
        throw new Error('情侣关系响应不一致');
}
let inFlight = null;
async function probe(session) {
    if (!currentSession(session))
        throw stale();
    const initial = relationship_privacy_1.relationshipPrivacy.ticket();
    if (inFlight && relationship_privacy_1.relationshipPrivacy.current(inFlight.ticket))
        return inFlight.promise;
    const marker = relationship_privacy_1.relationshipPrivacy.beginProbe();
    const promise = (async () => {
        try {
            const r = await send(ME, 'GET', session);
            requireCurrent(session, initial);
            let relation = null;
            let me = null;
            if (r.statusCode === 404 && noRelationMetadata(r.header)) {
                const pending = await send(UNLINK + '/requests/pending', 'GET', session);
                requireCurrent(session, initial);
                if (!(pending.statusCode === 404 && noRelationMetadata(pending.header))) {
                    check(pending, session);
                    relation = (0, relationship_privacy_1.readRelation)(pending.header);
                    if (relation.status !== 'paused')
                        throw stale();
                }
            }
            else {
                me = check(r, session);
                relation = (0, relationship_privacy_1.readRelation)(r.header);
                verifyMe(me, relation);
            }
            if (!relationship_privacy_1.relationshipPrivacy.observe(marker, relation))
                throw stale();
            return { me, relation, ticket: relationship_privacy_1.relationshipPrivacy.ticket() };
        }
        catch (e) {
            // A failed probe is not proof of unbinding; stop access until a fresh probe succeeds.
            if (currentSession(session) && relationship_privacy_1.relationshipPrivacy.current(initial))
                relationship_privacy_1.relationshipPrivacy.invalidate();
            throw e;
        }
    })();
    const entry = { ticket: initial, promise };
    inFlight = entry;
    try {
        return await promise;
    }
    finally {
        if (inFlight === entry)
            inFlight = null;
    }
}
function verifyProbe(session, result) {
    const ticket = result.ticket;
    if (!currentSession(session) || !relationship_privacy_1.relationshipPrivacy.current(ticket) || (result.relation ? !relationship_privacy_1.relationshipPrivacy.accept(ticket, result.relation) : ticket.relation !== null))
        throw stale();
    return ticket;
}
async function refreshRelationship() {
    const session = (0, auth_session_1.getAuthSession)();
    if (!session) {
        relationship_privacy_1.relationshipPrivacy.setSession('');
        return;
    }
    verifyProbe(session, await probe(session));
}
async function authenticatedRequest(path, method, data, options) {
    var _a, _b, _c;
    // Capture an existing identity before the first asynchronous boundary.
    const existing = (0, auth_session_1.getAuthSession)();
    const entry = relationship_privacy_1.relationshipPrivacy.ticket();
    const session = await sessionForRequest(method);
    if (!currentSession(session) || (existing && !relationship_privacy_1.relationshipPrivacy.current(entry)))
        throw stale();
    if (path === ME && method === 'GET') {
        const observed = await probe(session);
        verifyProbe(session, observed);
        if (!observed.relation)
            throw new ApiError(404, '没有已绑定的情侣关系');
        if (observed.relation.status === 'paused')
            throw new ApiError(409, '情侣关系已暂停，请处理解绑申请');
        return observed.me;
    }
    const invite = method === 'POST' && [INVITES, INVITES + '/accept', INVITES + '/revoke'].includes(path);
    const unlink = path.startsWith(UNLINK + '/') && method === 'POST';
    const terminal = unlink && (path === UNLINK + '/safety-exit' || (path.endsWith('/respond') && (data === null || data === void 0 ? void 0 : data.action) === 'accept'));
    const privateRoute = path === '/api/v1/decisions' || path.startsWith('/api/v1/decisions/') || path.startsWith('/api/v1/decisions?') || /^\/api\/v1\/couples\/[0-9a-f-]{36}\/love-bank(?:[/?]|$)/.test(path) || path.startsWith(UNLINK + '/');
    if (!invite && !privateRoute)
        throw new Error('未支持的业务接口');
    if (unlink && !(options === null || options === void 0 ? void 0 : options.idempotencyKey))
        throw new Error('解绑操作需要幂等编号');
    const prior = relationship_privacy_1.relationshipPrivacy.ticket();
    const gen = (0, auth_session_1.authGeneration)();
    const observed = await probe(session);
    const ticket = verifyProbe(session, observed);
    if (gen !== (0, auth_session_1.authGeneration)())
        throw stale();
    const available = !!ticket.relation;
    // Do not execute a write from a page that belonged to a different relationship.
    // Bootstrap reads may establish an initially unknown relationship.
    if (prior.relation && !relationship_privacy_1.relationshipPrivacy.current(prior))
        throw stale();
    if (!invite && !terminal && !available)
        throw new ApiError(404, '没有已绑定的情侣关系');
    if (invite && available)
        throw new Error('已有情侣关系，请先刷新状态');
    if (!invite && method !== 'GET' && !terminal && !prior.relation)
        throw stale();
    if (((_a = ticket.relation) === null || _a === void 0 ? void 0 : _a.status) === 'paused' && !path.startsWith(UNLINK + '/'))
        throw new ApiError(409, '情侣关系已暂停');
    if ((data === null || data === void 0 ? void 0 : data.couple_id) !== undefined && data.couple_id !== ((_b = ticket.relation) === null || _b === void 0 ? void 0 : _b.coupleId))
        throw stale();
    (_c = options === null || options === void 0 ? void 0 : options.assertBeforeSend) === null || _c === void 0 ? void 0 : _c.call(options);
    const r = await send(path, method, session, data, options);
    requireCurrent(session, ticket);
    if (r.statusCode === 404 && privateRoute) {
        // A missing resource and an unavailable relationship use the same status.
        try {
            await probe(session);
        }
        catch ( /* probe invalidates on uncertainty */_d) { /* probe invalidates on uncertainty */ }
        requireCurrent(session, ticket);
    }
    const result = check(r, session);
    try {
        if (terminal) {
            if (!unboundHeader(r.header) || !relationship_privacy_1.relationshipPrivacy.terminal(ticket))
                throw stale();
            // Confirm current state after the receipt; never return old success after known rebind.
            const after = relationship_privacy_1.relationshipPrivacy.ticket();
            const observed = await probe(session);
            verifyProbe(session, observed);
            if (observed.relation !== null || !relationship_privacy_1.relationshipPrivacy.current(after))
                throw stale();
            return result;
        }
        if (invite && path === INVITES + '/accept') {
            const relation = (0, relationship_privacy_1.readRelation)(r.header);
            verifyMe(result, relation);
            relationship_privacy_1.relationshipPrivacy.invalidate();
            const observed = await probe(session);
            verifyProbe(session, observed);
            if (!relationship_privacy_1.relationshipPrivacy.accept(relationship_privacy_1.relationshipPrivacy.ticket(), relation) || !currentSession(session))
                throw stale();
            return result;
        }
        if (invite) {
            if (path === INVITES ? !unboundHeader(r.header) : (r.statusCode !== 204 || !noRelationMetadata(r.header)))
                throw stale();
            const observed = await probe(session);
            verifyProbe(session, observed);
            requireCurrent(session, ticket);
            if (observed.relation !== null)
                throw stale();
            return result;
        }
        if (!relationship_privacy_1.relationshipPrivacy.accept(ticket, (0, relationship_privacy_1.readRelation)(r.header)))
            throw stale();
        return result;
    }
    catch (e) {
        if (currentSession(session) && relationship_privacy_1.relationshipPrivacy.current(ticket))
            relationship_privacy_1.relationshipPrivacy.invalidate();
        throw e;
    }
}
