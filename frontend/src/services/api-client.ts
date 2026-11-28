import Taro from '@tarojs/taro'
import { getAuthSession, clearAuthSession, automaticLoginAllowed, authGeneration, AuthSession } from './auth-session'
import { loginWithWechat } from './wechat-login'
import { API_BASE_URL } from './api-config'
import { relationshipPrivacy as privacy, readRelation, Headers, PrivacyTicket, Relation } from './relationship-privacy'

type ApiMethod = 'GET' | 'POST' | 'PATCH'
type ApiData = Record<string, unknown>
type Wire<T> = { statusCode: number; data: T; header: Headers }
type Options = { idempotencyKey?: string; assertBeforeSend?: () => void }
const ME = '/api/v1/couples/me'
const INVITES = '/api/v1/couples/invites'
const UNLINK = '/api/v1/couples/unlink'
export class ApiError extends Error {
  constructor(public readonly statusCode: number, message: string) { super(message); this.name = 'ApiError' }
}
const stale = () => new Error('关系或登录状态已变化，请刷新后重试')
function currentSession(session: AuthSession): boolean {
  const now = getAuthSession()
  return !!now && now.userId === session.userId && now.accessToken === session.accessToken
}
function requireCurrent(session: AuthSession, ticket: PrivacyTicket): void {
  if (!currentSession(session) || !privacy.current(ticket)) throw stale()
}
async function sessionForRequest(method: ApiMethod): Promise<AuthSession> {
  let session = getAuthSession()
  if (!session && method === 'GET' && automaticLoginAllowed()) {
    await loginWithWechat(); session = getAuthSession()
  }
  if (!session) throw new Error('请先登录')
  return session
}
async function send<T>(path: string, method: ApiMethod, session: AuthSession, data?: ApiData, options?: Options): Promise<Wire<T>> {
  const key = options?.idempotencyKey
  if (key !== undefined && !/^[A-Za-z0-9_-]{16,128}$/.test(key)) throw new Error('操作编号无效')
  if (!currentSession(session)) throw stale()
  const header: Record<string,string> = {'content-type':'application/json', Authorization:`Bearer ${session.accessToken}`, 'X-CJ-Expected-User-Id':session.userId}
  if (path === ME && method === 'GET') header['X-CJ-Relationship-Probe'] = '1'
  if (key !== undefined) header['Idempotency-Key'] = key
  try {
    const response = await Taro.request<T>({url:`${API_BASE_URL}${path}`, method, header, ...(data !== undefined ? {data} : {})})
    return {statusCode:response.statusCode, data:response.data, header:response.header || {}}
  } catch { throw new Error('无法连接服务器，请检查网络；写入结果可能尚未确认') }
}
function check<T>(response: Wire<T>, session: AuthSession): T {
  if (response.statusCode === 401) {
    if (currentSession(session)) clearAuthSession(false)
    throw new ApiError(401,'登录已失效，请重新进入页面')
  }
  if (response.statusCode < 200 || response.statusCode >= 300) {
    // Never surface raw private/error payloads from an obsolete relationship.
    throw new ApiError(response.statusCode, `请求失败（${response.statusCode}）`)
  }
  return response.data
}
function noRelationMetadata(headers: Headers): boolean {
  return !Object.keys(headers).some(k => k.toLowerCase().startsWith('x-cj-'))
}
function unboundHeader(headers: Headers): boolean {
  const keys = Object.keys(headers).filter(k => k.toLowerCase().startsWith('x-cj-'))
  return keys.length === 1 && keys[0].toLowerCase() === 'x-cj-relationship-status' && headers[keys[0]] === 'unbound'
}
function verifyMe(data: unknown, relation: Relation): void {
  const row = data as {couple_id?: unknown; status?: unknown} | null
  if (!row || row.couple_id !== relation.coupleId || row.status !== relation.status) throw new Error('情侣关系响应不一致')
}
// /me intentionally denies paused relationships. Only pending-unlink is allowed there.
type ProbeResult = { me: unknown; relation: Relation | null; ticket: PrivacyTicket }
let inFlight: {ticket: PrivacyTicket; promise: Promise<ProbeResult>} | null = null
async function probe(session: AuthSession): Promise<ProbeResult> {
  if (!currentSession(session)) throw stale()
  const initial = privacy.ticket()
  if (inFlight && privacy.current(inFlight.ticket)) return inFlight.promise
  const marker = privacy.beginProbe()
  const promise = (async (): Promise<ProbeResult> => {
    try {
      const r = await send<unknown>(ME,'GET',session)
      requireCurrent(session, initial)
      let relation: Relation | null = null
      let me: unknown = null
      if (r.statusCode === 204) {
        if (!unboundHeader(r.header)) throw stale()
      } else if (r.statusCode === 404 && noRelationMetadata(r.header)) {
        const pending = await send<unknown>(UNLINK+'/requests/pending','GET',session)
        requireCurrent(session,initial)
        // Two generic denials do not prove absence. B5 requires the explicit
        // authenticated unbound receipt; legacy server failure stays closed.
        if (pending.statusCode === 404) throw stale()
        check(pending,session)
        relation = readRelation(pending.header)
        if (relation.status !== 'paused') throw stale()
      } else {
        me = check(r,session)
        relation = readRelation(r.header)
        verifyMe(me,relation)
      }
      if (!privacy.observe(marker,relation)) throw stale()
      return {me,relation,ticket:privacy.ticket()}
    } catch (e) {
      // A failed probe is not proof of unbinding; stop access until a fresh probe succeeds.
      if (currentSession(session) && privacy.current(initial)) privacy.invalidate()
      throw e
    }
  })()
  const entry = {ticket: initial, promise}
  inFlight = entry
  try { return await promise } finally { if (inFlight === entry) inFlight = null }
}
function verifyProbe(session: AuthSession, result: ProbeResult): PrivacyTicket {
  const ticket = result.ticket
  if (!currentSession(session) || !privacy.current(ticket) || (result.relation ? !privacy.accept(ticket,result.relation) : ticket.relation !== null)) throw stale()
  return ticket
}
export async function refreshRelationship(): Promise<void> {
  const session = getAuthSession()
  if (!session) { privacy.setSession(''); return }
  verifyProbe(session,await probe(session))
}
export async function authenticatedRequest<T>(path: string, method: ApiMethod, data?: ApiData, options?: Options): Promise<T> {
  // Capture an existing identity before the first asynchronous boundary.
  const existing = getAuthSession()
  const entry = privacy.ticket()
  const session = await sessionForRequest(method)
  if (!currentSession(session) || (existing && !privacy.current(entry))) throw stale()
  if (path === ME && method === 'GET') {
    const observed = await probe(session); verifyProbe(session,observed)
    if (!observed.relation) throw new ApiError(404,'没有已绑定的情侣关系')
    if (observed.relation.status === 'paused') throw new ApiError(409,'情侣关系已暂停，请处理解绑申请')
    return observed.me as T
  }
  const invite = method === 'POST' && [INVITES,INVITES+'/accept',INVITES+'/revoke'].includes(path)
  const unlink = path.startsWith(UNLINK+'/') && method === 'POST'
  const terminal = unlink && (path === UNLINK+'/safety-exit' || (path.endsWith('/respond') && data?.action === 'accept'))
  const privateRoute = path === '/api/v1/decisions' || path.startsWith('/api/v1/decisions/') || path.startsWith('/api/v1/decisions?') || /^\/api\/v1\/couples\/[0-9a-f-]{36}\/love-bank(?:[/?]|$)/.test(path) || path.startsWith(UNLINK+'/')
  if (!invite && !privateRoute) throw new Error('未支持的业务接口')
  if (unlink && !options?.idempotencyKey) throw new Error('解绑操作需要幂等编号')
  const prior = privacy.ticket()
  const gen = authGeneration()
  const observed = await probe(session)
  const ticket = verifyProbe(session,observed)
  if (gen !== authGeneration()) throw stale()
  const available = !!ticket.relation
  // Do not execute a write from a page that belonged to a different relationship.
  // Bootstrap reads may establish an initially unknown relationship.
  if (prior.relation && !privacy.current(prior)) throw stale()
  if (!invite && !terminal && !available) throw new ApiError(404,'没有已绑定的情侣关系')
  if (invite && available) throw new Error('已有情侣关系，请先刷新状态')
  if (!invite && method !== 'GET' && !terminal && !prior.relation) throw stale()
  if (ticket.relation?.status === 'paused' && !path.startsWith(UNLINK+'/')) throw new ApiError(409,'情侣关系已暂停')
  if (data?.couple_id !== undefined && data.couple_id !== ticket.relation?.coupleId) throw stale()
  options?.assertBeforeSend?.()
  const r = await send<T>(path,method,session,data,options)
  requireCurrent(session,ticket)
  if (r.statusCode === 404 && privateRoute) {
    // A missing resource and an unavailable relationship use the same status.
    try { await probe(session) } catch { /* probe invalidates on uncertainty */ }
    requireCurrent(session,ticket)
  }
  const result = check(r,session)
  try {
    if (terminal) {
      if (!unboundHeader(r.header) || !privacy.terminal(ticket)) throw stale()
      // Confirm current state after the receipt; never return old success after known rebind.
      const after = privacy.ticket()
      const observed = await probe(session)
      verifyProbe(session,observed)
      if (observed.relation !== null || !privacy.current(after)) throw stale()
      return result
    }
    if (invite && path === INVITES+'/accept') {
      const relation = readRelation(r.header); verifyMe(result,relation)
      privacy.invalidate()
      const observed = await probe(session); verifyProbe(session,observed)
      if (!privacy.accept(privacy.ticket(),relation) || !currentSession(session)) throw stale()
      return result
    }
    if (invite) {
      if (path === INVITES ? !unboundHeader(r.header) : (r.statusCode !== 204 || !noRelationMetadata(r.header))) throw stale()
      const observed = await probe(session); verifyProbe(session,observed)
      requireCurrent(session,ticket)
      if (observed.relation !== null) throw stale()
      return result
    }
    if (!privacy.accept(ticket,readRelation(r.header))) throw stale()
    return result
  } catch (e) {
    if (currentSession(session) && privacy.current(ticket)) privacy.invalidate()
    throw e
  }
}
