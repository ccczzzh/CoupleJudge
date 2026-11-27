import Taro from '@tarojs/taro'
import { relationshipPrivacy } from './relationship-privacy'

const STORAGE_KEY = 'couplejudge_auth_session_v1'
const EXPIRY_MARGIN_MS = 60000
let generation = 0
let identity = ''
let explicitLogout = false
export interface AuthSession { accessToken: string; userId: string; expiresAt: number }
function syncIdentity(next: string): void {
  if (identity !== next) {
    identity = next; generation += 1; relationshipPrivacy.setSession(next)
  }
}
export function authGeneration(): number { return generation }
export function automaticLoginAllowed(): boolean { return !explicitLogout }
export function saveAuthSession(data: {access_token: string; user_id: string; expires_in: number}, expectedGeneration = generation): void {
  getAuthSession()
  if (expectedGeneration !== generation) throw new Error('登录状态已变化，请重新操作')
  if (!data.access_token || !data.user_id || !Number.isFinite(data.expires_in) || data.expires_in <= 0) throw new Error('登录会话数据无效')
  const session = {accessToken: data.access_token, userId: data.user_id, expiresAt: Date.now() + data.expires_in * 1000}
  Taro.setStorageSync(STORAGE_KEY, session)
  explicitLogout = false
  syncIdentity(JSON.stringify([session.userId, session.accessToken]))
}
// Default is explicit logout (existing Profile caller). Credential failures do not sign out intentionally.
export function clearAuthSession(explicit = true): void {
  explicitLogout = explicitLogout || explicit
  generation += 1
  try { Taro.removeStorageSync(STORAGE_KEY) } catch { explicitLogout = true }
  syncIdentity('')
  relationshipPrivacy.invalidate()
}
export function getAuthSession(): AuthSession | null {
  let value: unknown
  try { value = Taro.getStorageSync(STORAGE_KEY) } catch { syncIdentity(''); return null }
  if (!value || typeof value !== 'object') { syncIdentity(''); return null }
  const s = value as Partial<AuthSession>
  if (typeof s.accessToken !== 'string' || !s.accessToken || typeof s.userId !== 'string' || !s.userId || typeof s.expiresAt !== 'number' || !Number.isFinite(s.expiresAt) || Date.now()+EXPIRY_MARGIN_MS >= s.expiresAt) {
    clearAuthSession(false); return null
  }
  if (explicitLogout) return null
  syncIdentity(JSON.stringify([s.userId, s.accessToken]))
  return s as AuthSession
}
