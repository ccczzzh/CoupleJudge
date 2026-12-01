import { relationshipPrivacy } from './relationship-privacy'

/** A lease belongs to one mounted/visible page and one privacy epoch. */
export class PagePrivacyLease {
  readonly epoch = relationshipPrivacy.ticket().epoch
  private open = true
  close(): void { this.open = false }
  current(): boolean { return this.open && this.epoch === relationshipPrivacy.ticket().epoch }
  assert(): void { if (!this.current()) throw new Error('页面状态已失效，请重新查看') }
  async run<T>(work: () => PromiseLike<T> | T): Promise<T> {
    this.assert()
    const result = await work()
    this.assert()
    return result
  }
  // UI actions must not run after the page is hidden or its relationship changes.
  fire(work: () => unknown): void {
    if (!this.current()) return
    try { void Promise.resolve(work()).catch(() => undefined) } catch { /* no private logging */ }
  }
}
