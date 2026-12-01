/** In-memory privacy epoch. Never persists tokens or relationship payloads. */
export type Relation = Readonly<{ coupleId: string; version: number; status: 'active' | 'paused' }>
export type PrivacyTicket = Readonly<{ epoch: number; session: string; relation: Relation | null }>
export type Headers = Record<string, unknown>
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/
export function readRelation(headers: Headers): Relation {
  const single = (name: string): string => {
    const keys = Object.keys(headers).filter(key => key.toLowerCase() === name)
    if (keys.length !== 1 || typeof headers[keys[0]] !== 'string') throw new Error('Missing or duplicate relationship header')
    return headers[keys[0]] as string
  }
  const coupleId = single('x-cj-couple-id')
  const raw = single('x-cj-relationship-version')
  const status = single('x-cj-relationship-status')
  const version = Number(raw)
  if (!UUID.test(coupleId) || !/^(0|[1-9][0-9]*)$/.test(raw) || !Number.isSafeInteger(version) || (status !== 'active' && status !== 'paused')) throw new Error('Invalid relationship header')
  return Object.freeze({coupleId, version, status})
}
function equal(a: Relation | null, b: Relation | null): boolean {
  return a === b || (!!a && !!b && a.coupleId === b.coupleId && a.version === b.version && a.status === b.status)
}
export class RelationshipPrivacy {
  private epoch = 0
  private session = ''
  private relation: Relation | null = null
  private probe = 0
  private listeners = new Set<() => void>()
  subscribe(fn: () => void): () => void { this.listeners.add(fn); return () => { this.listeners.delete(fn) } }
  private advance(): void {
    this.epoch += 1; this.probe += 1
    // One failing cleanup handler must not prevent other pages being invalidated.
    this.listeners.forEach(fn => { try { fn() } catch { /* no private payload logging */ } })
  }
  setSession(session: string): void {
    if (session === this.session) return
    this.session = session; this.relation = null; this.advance()
  }
  invalidate(): void { this.relation = null; this.advance() }
  ticket(): PrivacyTicket { return Object.freeze({epoch: this.epoch, session: this.session, relation: this.relation}) }
  current(ticket: PrivacyTicket): boolean { return !!this.session && ticket.epoch === this.epoch && ticket.session === this.session && equal(ticket.relation, this.relation) }
  beginProbe(): Readonly<{ticket: PrivacyTicket; sequence: number}> {
    return Object.freeze({ticket: this.ticket(), sequence: ++this.probe})
  }
  // Only the latest /me probe can establish or replace relationship state.
  observe(probe: ReturnType<RelationshipPrivacy['beginProbe']>, relation: Relation | null): boolean {
    if (!this.current(probe.ticket) || probe.sequence !== this.probe) return false
    if (!equal(this.relation, relation)) { this.relation = relation; this.advance() }
    return true
  }
  accept(ticket: PrivacyTicket, relation: Relation): boolean {
    return this.current(ticket) && !!ticket.relation && equal(ticket.relation, relation)
  }
  // Terminal receipt is evidence only for the request's still-current session/epoch.
  terminal(ticket: PrivacyTicket): boolean {
    if (!this.current(ticket)) return false
    this.invalidate(); return true
  }
}
export const relationshipPrivacy = new RelationshipPrivacy()
