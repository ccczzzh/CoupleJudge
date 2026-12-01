import { relationshipPrivacy } from './relationship-privacy'
import { refreshRelationship } from './api-client'
import { getAuthSession } from './auth-session'
import { getPendingDecisionInvitations } from './decision-api'
import Taro from '@tarojs/taro'

/** Foreground-only; relation check never waits for an invitation dialog. */
export class ForegroundPrivacyMonitor {
  private active = false
  private generation = 0
  private busy = false
  private timer: ReturnType<typeof setInterval> | null = null
  private seen = new Set<string>()
  private unsubscribe: (() => void) | null = null
  start(): void {
    if (this.active) return
    this.active = true; this.generation += 1
    this.unsubscribe = relationshipPrivacy.subscribe(() => { this.seen.clear(); this.generation += 1 })
    void this.tick()
    this.timer = setInterval(() => { void this.tick() }, 15000)
  }
  stop(): void {
    this.active = false; this.generation += 1; this.seen.clear()
    this.unsubscribe?.(); this.unsubscribe = null
    if (this.timer !== null) { clearInterval(this.timer); this.timer = null }
  }
  async tick(): Promise<void> {
    if (!this.active || this.busy) return
    const session = getAuthSession()
    if (!session) return
    this.busy = true
    const start = this.generation
    try {
      await refreshRelationship()
      // A state change during this probe is intentionally handled on the next tick.
      if (!this.active || start !== this.generation) return
      const ticket = relationshipPrivacy.ticket()
      if (ticket.relation?.status !== 'active') return
      const result = await getPendingDecisionInvitations()
      if (!this.active || start !== this.generation || !relationshipPrivacy.current(ticket)) return
      const item = Array.isArray(result.invitations) && result.invitations.find(i => i.couple_id === ticket.relation?.coupleId && i.created_by !== session.userId && i.invitation_status === 'pending' && !this.seen.has(i.case_id))
      if (item) {
        this.seen.add(item.case_id)
        // No title, partner identifier, case id or native confirmation that can outlive a relationship.
        await Taro.showToast({ title:'有新邀请，请进入决策页查看',icon:'none' })
      }
    } catch { /* fail closed in the request layer; no private errors shown */ }
    finally { this.busy = false }
  }
}
