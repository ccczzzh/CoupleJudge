'use strict';
// Local runtime fixture only. No database, outbound requests, or real identities.
const http = require('node:http');
const { randomUUID } = require('node:crypto');
const sessions = new Map();
const feedbackFaultMode =
  process.argv.find(arg => arg.startsWith('--feedback-fault='))?.split('=')[1] || 'none';

if (!['none', 'drop-ack-after-save'].includes(feedbackFaultMode)) {
  throw new Error('Expected --feedback-fault=none|drop-ack-after-save');
}
const feedbackByVersion = new Map();
// BTWN_VERSION_ISOLATION_MOCK_V1
// Local fictional fixture only.
let versionIsolationRevision = 1;
// Fictional user feedback, retained across token rotation within this process.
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
const loveBankMode = process.argv.find(arg => arg.startsWith('--lovebank-mode='))?.split('=')[1] || 'empty';
if (!['empty', 'populated'].includes(loveBankMode)) {
  throw new Error('Expected --lovebank-mode=empty|populated');
}
let requestNumber = 0;
const server = http.createServer((req, res) => {
  const pathname = new URL(req.url, 'http://127.0.0.1').pathname;
  const known = ['/health', '/api/v1/auth/wechat/login', '/api/v1/auth/logout',
    '/api/v1/couples/me', '/api/v1/decisions/invitations/pending', '/api/v1/decisions'];
  const route = known.includes(pathname) ? pathname : '[unsupported route]';
  const id = ++requestNumber;
  // BTWN_FEEDBACK_TRACE_SERVER_V1
  // Log request identity only. Never log tokens or feedback bodies.
  if (
    req.method === 'POST' &&
    /^\/api\/v1\/decisions\/[0-9a-fA-F-]+\/outcome\/feedback$/.test(pathname)
  ) {
    const rawTraceId = req.headers['x-btwn-trace-id'];

    console.log(JSON.stringify({
      at: new Date().toISOString(),
      id,
      event: 'feedback-trace-received',
      method: req.method,
      caseId: pathname.split('/')[4],
      traceId: typeof rawTraceId === 'string'
        ? rawTraceId.slice(0, 128)
        : null,
      remotePort: req.socket.remotePort
    }));
  }
  const reply = (status, body) => {
    res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'no-store', 'X-BTWN-Mock': '68062' });
    res.end(status === 204 ? undefined : JSON.stringify(body));
    console.log(JSON.stringify({ at: new Date().toISOString(), id, method: req.method, route, status }));
  };
  // Discard login codes and request bodies; never log credentials or headers.
  // BTWN_FEEDBACK_POST_FIXTURE_V1
  // The feedback route must consume its body before the general req.resume().
  const feedbackMatch = pathname.match(
    /^\/api\/v1\/decisions\/([0-9a-fA-F-]+)\/outcome\/feedback$/
  );

  if (req.method === 'POST' && feedbackMatch && loveBankMode === 'populated') {
    const feedbackToken = (req.headers.authorization || '').replace(/^Bearer /, '');

    if (!sessions.has(feedbackToken) ||
        sessions.get(feedbackToken) <= Date.now()) {
      req.resume();
      return reply(401, { detail: 'Mock session missing or expired' });
    }

    const feedbackCases = {
      '00000000-0000-4000-8000-000000006901': {
        revision: 2, choice: 'option_a'
      },
      '00000000-0000-4000-8000-000000006902': {
        revision: versionIsolationRevision, choice: 'option_b'
      },
      '00000000-0000-4000-8000-000000006903': {
        revision: 3, choice: 'option_a'
      }
    };

    const caseId = feedbackMatch[1];
    const fixture = feedbackCases[caseId];

    if (!fixture) {
      req.resume();
      return reply(404, { detail: 'Mock decision not found' });
    }

    const key = `${userId}:${caseId}:${fixture.revision}`;
    let raw = '';
    let finished = false;

    req.setEncoding('utf8');

    req.on('data', chunk => {
      if (finished) return;

      raw += chunk;

      if (Buffer.byteLength(raw, 'utf8') > 8192) {
        finished = true;
        reply(413, { detail: 'Feedback body too large' });
        req.resume();
      }
    });

    req.on('end', () => {
      if (finished) return;
      finished = true;

      let body;

      try {
        body = JSON.parse(raw);
      } catch {
        return reply(400, { detail: 'Invalid JSON body' });
      }

      if (!body || typeof body !== 'object' || Array.isArray(body) ||
          !Number.isInteger(body.satisfaction_score) ||
          body.satisfaction_score < 1 ||
          body.satisfaction_score > 5 ||
          !Object.prototype.hasOwnProperty.call(body, 'would_repeat') ||
          !Object.prototype.hasOwnProperty.call(body, 'resolved') ||
          ![null, 'yes', 'no', 'maybe'].includes(body.would_repeat) ||
          ![null, true, false].includes(body.resolved)) {
        return reply(422, { detail: 'Invalid feedback values' });
      }

      if (feedbackByVersion.has(key)) {
        return reply(409, {
          detail: 'Feedback already submitted for this outcome revision'
        });
      }

      const saved = {
        satisfaction_score: body.satisfaction_score,
        would_repeat: body.would_repeat,
        resolved: body.resolved,
        submitted_at: new Date().toISOString()
      };

      feedbackByVersion.set(key, saved);

      // BTWN_FEEDBACK_RESPONSE_LOSS_V1
      // Commit the fictional feedback, then simulate loss of the HTTP response.
      if (feedbackFaultMode === 'drop-ack-after-save') {
        console.log(JSON.stringify({
          at: new Date().toISOString(),
          id,
          method: 'POST',
          route: '/api/v1/decisions/:caseId/outcome/feedback',
          event: 'feedback-committed-response-aborted',
          httpResponseSent: false
        }));

        res.destroy();
        return;
      }

      return reply(200, {
        outcome_revision: fixture.revision,
        case_id: caseId,
        final_choice: fixture.choice,
        reported_by: userId,
        my_confirmation: 'confirmed',
        my_feedback: saved,
        confirmation_count: 2,
        disputed_count: 0,
        feedback_count: 1,
        mutually_confirmed: true
      });
    });

    return;
  }
  req.resume();
  if (req.method === 'GET' && pathname === '/health')
    return reply(200, { service: 'btwn-runtime-mock-68062', mock: true, host: '127.0.0.1', port: 18768, logoutMode, pendingDelayMs, pendingStatus, loveBankMode, feedbackFaultMode });
  if (req.method === 'POST' && pathname === '/api/v1/auth/wechat/login') {
    const token = 'btwn-mock-only-' + randomUUID();
    sessions.set(token, Date.now() + 86400000);
    return reply(200, { access_token: token, user_id: userId, expires_in: 86400 });
  }
  const token = (req.headers.authorization || '').replace(/^Bearer /, '');
  if (!sessions.has(token) || sessions.get(token) <= Date.now())
    return reply(401, { detail: 'Mock session missing, expired, or revoked' });

  // Local test control, protected by the existing session check.
  const versionMatch = pathname.match(
    /^\/__btwn_test\/revision\/([12])$/
  );

  if (req.method === 'POST' && versionMatch) {
    const previous = versionIsolationRevision;
    versionIsolationRevision = Number(versionMatch[1]);

    console.log(JSON.stringify({
      at: new Date().toISOString(),
      id,
      event: 'mock-revision-changed',
      caseId: '00000000-0000-4000-8000-000000006902',
      from: previous,
      to: versionIsolationRevision
    }));

    return reply(200, {
      case_id: '00000000-0000-4000-8000-000000006902',
      previous_revision: previous,
      outcome_revision: versionIsolationRevision
    });
  }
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
  // BTWN_LOVEBANK_POPULATED_V1
  // Fictional data only. Authentication is checked above this handler.
  if (loveBankMode === 'populated' && req.method === 'GET') {
    const coupleId = 'mock-couple-btwn-68062';

    const records = [
      {
        case_id: '00000000-0000-4000-8000-000000006901',
        supporter: 'B', supported_partner: 'A',
        recorded_at: '2026-11-05T12:00:00Z',
        confirmed_revision: 2,
        title: '周末散步地点'
      },
      {
        case_id: '00000000-0000-4000-8000-000000006902',
        supporter: 'A', supported_partner: 'B',
        recorded_at: '2026-11-03T12:00:00Z',
        confirmed_revision: versionIsolationRevision,
        title: '一起选择晚餐'
      },
      {
        case_id: '00000000-0000-4000-8000-000000006903',
        supporter: 'B', supported_partner: 'A',
        recorded_at: '2026-10-30T12:00:00Z',
        confirmed_revision: 3,
        title: '决定周末小旅行'
      }
    ];

    const match = pathname.match(
      /^\/api\/v1\/couples\/([^/]+)\/love-bank(?:\/(history|insights))?$/
    );

    if (match) {
      if (match[1] !== coupleId) {
        return reply(404, { detail: 'Mock couple not found' });
      }

      if (!match[2]) {
        return reply(200, {
          couple_id: coupleId,
          verified_decisions: 3,
          partner_a_supported_b: 1,
          partner_b_supported_a: 2,
          latest_supporter: 'B',
          latest_consecutive_support_count: 1
        });
      }

      if (match[2] === 'history') {
        return reply(200, {
          couple_id: coupleId,
          total_verified: 3,
          items: records.map(({ title, ...item }) => item)
        });
      }

      if (match[2] === 'insights') {
        return reply(200, {
          couple_id: coupleId,
          window_days: 30,
          window_verified_decisions: 3,
          window_partner_a_supported_b: 1,
          window_partner_b_supported_a: 2,
          latest_supporter: 'B',
          latest_consecutive_support_count: 1,
          insight_level: 'gentle',
          insight_text: '本地虚构数据：最近30天共同完成了3次选择。'
        });
      }
    }

    // BTWN_OUTCOME_READ_FIXTURE_V1
    // Fictional GET-only data. No POST or mutation handlers.
    const outcomeMatch = pathname.match(
      /^\/api\/v1\/decisions\/([0-9a-fA-F-]+)\/outcome(\/reviews)?$/
    );

    if (outcomeMatch) {
      const record = records.find(
        item => item.case_id === outcomeMatch[1]
      );

      if (!record) {
        return reply(404, { detail: 'Mock outcome not found' });
      }

      const finalChoice = record.supported_partner === 'A'
        ? 'option_a'
        : 'option_b';

      const common = {
        outcome_revision: record.confirmed_revision,
        case_id: record.case_id,
        final_choice: finalChoice,
        reported_by: userId,
        mutually_confirmed: true
      };

      if (outcomeMatch[2] === '/reviews') {
        return reply(200, {
          ...common,
          my_confirmation: 'confirmed',
          my_feedback: feedbackByVersion.get(`${userId}:${record.case_id}:${record.confirmed_revision}`) || null,
          confirmation_count: 2,
          disputed_count: 0,
          feedback_count: feedbackByVersion.has(`${userId}:${record.case_id}:${record.confirmed_revision}`) ? 1 : 0
        });
      }

      return reply(200, {
        ...common,
        final_decision:
          '本地虚构结果：' + record.title +
          '，采用' + record.supported_partner + '方案',
        completed_at: record.recorded_at,
        satisfaction_score: null,
        would_repeat: null,
        resolved: null
      });
    }
    const detailMatch = pathname.match(
      /^\/api\/v1\/decisions\/([0-9a-fA-F-]+)$/
    );

    if (detailMatch) {
      const record = records.find(item => item.case_id === detailMatch[1]);

      if (!record) {
        return reply(404, { detail: 'Mock decision not found' });
      }

      return reply(200, {
        case_id: record.case_id,
        couple_id: coupleId,
        created_by: userId,
        title: record.title,
        description: '仅用于隔离测试的虚构决策',
        status: 'completed',
        invitation_status: 'accepted',
        option_a: '方案 A',
        reason_a: null,
        option_b: '方案 B',
        reason_b: null
      });
    }
  }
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
server.listen(18768, '127.0.0.1', () => console.log('BTWN_MOCK_READY http://127.0.0.1:18768 pid=' + process.pid + ' logoutMode=' + logoutMode));
