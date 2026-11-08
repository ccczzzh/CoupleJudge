'use strict';
// Local runtime fixture only. No database, outbound requests, or real identities.
const http = require('node:http');
const { randomUUID } = require('node:crypto');
const sessions = new Map();
const userId = 'mock-user-btwn-68062';
const pendingStatus = Number(process.argv.find(arg => arg.startsWith('--pending-status='))?.split('=')[1] || '401');
if (![200, 401].includes(pendingStatus)) throw new Error('Expected --pending-status=200|401');
const delayedInvitation = {
  case_id: '00000000-0000-4000-8000-000000006862', couple_id: 'mock-couple-btwn-68062',
  created_by: 'mock-partner-btwn-68062', title: 'BTWN_LATE_RESPONSE_TEST_ONLY',
  description: 'Fictional delayed-response fixture', status: 'pending', invitation_status: 'pending',
  option_a: null, reason_a: null, option_b: null, reason_b: null
};
const pendingDelayMs = Number(process.argv.find(arg => arg.startsWith('--pending-delay-ms='))?.split('=')[1] || '0');
if (!Number.isInteger(pendingDelayMs) || pendingDelayMs < 0 || pendingDelayMs > 45000) {
  throw new Error('Expected --pending-delay-ms integer between 0 and 45000');
}
const logoutMode = process.argv.find(arg => arg.startsWith('--logout-mode='))?.split('=')[1] || '204';
if (!['204', '401', '500', 'timeout', 'delayed204'].includes(logoutMode)) {
  throw new Error('Expected --logout-mode=204|401|500|timeout|delayed204');
}
let requestNumber = 0;
const server = http.createServer((req, res) => {
  const pathname = new URL(req.url, 'http://127.0.0.1').pathname;
  const known = ['/health', '/api/v1/auth/wechat/login', '/api/v1/auth/logout',
    '/api/v1/couples/me', '/api/v1/decisions/invitations/pending', '/api/v1/decisions'];
  const route = known.includes(pathname) ? pathname : '[unsupported route]';
  const id = ++requestNumber;
  const reply = (status, body) => {
    res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'no-store', 'X-BTWN-Mock': '68062' });
    res.end(status === 204 ? undefined : JSON.stringify(body));
    console.log(JSON.stringify({ at: new Date().toISOString(), id, method: req.method, route, status }));
  };
  // Discard login codes and request bodies; never log credentials or headers.
  req.resume();
  if (req.method === 'GET' && pathname === '/health')
    return reply(200, { service: 'btwn-runtime-mock-68062', mock: true, host: '127.0.0.1', port: 18765, logoutMode, pendingDelayMs, pendingStatus });
  if (req.method === 'POST' && pathname === '/api/v1/auth/wechat/login') {
    const token = 'btwn-mock-only-' + randomUUID();
    sessions.set(token, Date.now() + 86400000);
    return reply(200, { access_token: token, user_id: userId, expires_in: 86400 });
  }
  const token = (req.headers.authorization || '').replace(/^Bearer /, '');
  if (!sessions.has(token) || sessions.get(token) <= Date.now())
    return reply(401, { detail: 'Mock session missing, expired, or revoked' });
  if (req.method === 'POST' && pathname === '/api/v1/auth/logout') {
    if (logoutMode === '500') return reply(500, { detail: 'Injected mock logout failure; session retained' });
    if (logoutMode === 'timeout') {
      console.log(JSON.stringify({ at: new Date().toISOString(), id, route, event: 'logout-delay-start', delayMs: 15000 }));
      // Client logout timeout is 10 seconds. Keep session valid and never revoke later.
      const timer = setTimeout(() => {
        if (!res.destroyed) reply(504, { detail: 'Injected mock delay; session retained' });
      }, 15000);
      res.on('close', () => {
        clearTimeout(timer);
        if (!res.writableEnded) console.log(JSON.stringify({ at: new Date().toISOString(), id, route, event: 'client-disconnected-before-response' }));
      });
      return;
    }
    if (logoutMode === 'delayed204') {
      const delayMs = 8500;
      console.log(JSON.stringify({
        at: new Date().toISOString(), id, route,
        event: 'logout-delay-start', delayMs
      }));
      const timer = setTimeout(() => {
        if (!res.destroyed) {
          sessions.delete(token);
          reply(204);
        }
      }, delayMs);
      res.on('close', () => {
        clearTimeout(timer);
        if (!res.writableEnded) {
          console.log(JSON.stringify({
            at: new Date().toISOString(), id, route,
            event: 'logout-client-disconnected'
          }));
        }
      });
      return;
    }
    sessions.delete(token);
    if (logoutMode === '401') return reply(401, { detail: 'Injected mock credential invalidation at logout' });
    return reply(204);
  }
  if (req.method === 'GET' && pathname === '/api/v1/couples/me')
    return reply(200, { couple_id: 'mock-couple-btwn-68062', partner_a_id: userId,
      partner_b_id: 'mock-partner-btwn-68062', status: 'active' });
  if (req.method === 'GET' && pathname === '/api/v1/decisions/invitations/pending' && pendingDelayMs > 0) {
    // Authenticate at receipt; deliberately deliver a stale response after local logout.
    console.log(JSON.stringify({ at: new Date().toISOString(), id, route, event: 'pending-delay-start', delayMs: pendingDelayMs }));
    const timer = setTimeout(() => {
      if (!res.destroyed) reply(pendingStatus, pendingStatus === 200
        ? { invitations: [delayedInvitation] }
        : { detail: 'Injected delayed mock invitation 401' });
    }, pendingDelayMs);
    res.on('close', () => {
      clearTimeout(timer);
      if (!res.writableEnded) console.log(JSON.stringify({ at: new Date().toISOString(), id, route, event: 'pending-client-disconnected' }));
    });
    return;
  }
  if (req.method === 'GET' && pathname === '/api/v1/decisions/invitations/pending')
    return reply(200, { invitations: [] });
  if (req.method === 'GET' && pathname === '/api/v1/decisions')
    return reply(200, { decisions: [], has_more: false, next_offset: null });
  // BTWN_LOVEBANK_FIXTURE_V1
  // Fictional empty-state data. Requires an authenticated mock session.
  const loveBankMatch = req.method === 'GET'
    ? pathname.match(/^\/api\/v1\/couples\/([^/]+)\/love-bank(?:\/(history|insights))?$/)
    : null;

  if (loveBankMatch) {
    const coupleId = 'mock-couple-btwn-68062';

    // Never serve this couple's data under another couple identifier.
    if (loveBankMatch[1] !== coupleId) {
      return reply(404, { detail: 'Mock couple not found' });
    }

    const endpoint = loveBankMatch[2];

    if (!endpoint) {
      return reply(200, {
        couple_id: coupleId,
        verified_decisions: 0,
        partner_a_supported_b: 0,
        partner_b_supported_a: 0,
        latest_supporter: null,
        latest_consecutive_support_count: 0
      });
    }

    if (endpoint === 'history') {
      return reply(200, {
        couple_id: coupleId,
        total_verified: 0,
        items: []
      });
    }

    if (endpoint === 'insights') {
      return reply(200, {
        couple_id: coupleId,
        window_days: 30,
        window_verified_decisions: 0,
        window_partner_a_supported_b: 0,
        window_partner_b_supported_a: 0,
        latest_supporter: null,
        latest_consecutive_support_count: 0,
        insight_level: null,
        insight_text: null
      });
    }
  }
  return reply(404, { detail: 'Route not implemented in this mock' });
});
server.requestTimeout = 10000;
server.on('error', error => { console.error('MOCK_START_FAILED', error.code); process.exitCode = 1; });
server.listen(18765, '127.0.0.1', () => console.log('BTWN_MOCK_READY http://127.0.0.1:18765 pid=' + process.pid + ' logoutMode=' + logoutMode));
