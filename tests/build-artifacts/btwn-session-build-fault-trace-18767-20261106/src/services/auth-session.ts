import Taro from '@tarojs/taro'

const STORAGE_KEY = 'couplejudge_auth_session_v1'
const SIGNED_OUT_KEY = 'couplejudge_signed_out_v1'
let blocked: boolean | undefined
let epoch = 0
let cleanupFailed = false
export const localCleanupFailed = () => cleanupFailed
const listeners = new Set<() => void>()
export const sessionVersion = () => epoch
export function subscribeSession(listener: () => void): () => void {
  listeners.add(listener)
  return () => { listeners.delete(listener) }
}
function notifySession(): void { listeners.forEach(listener => listener()) }
export function isSignedOut(): boolean {
  if (blocked === undefined) {
    try { blocked = Taro.getStorageSync(SIGNED_OUT_KEY) === true }
    catch { blocked = true }
  }
  return blocked
}
export function assertSessionVersion(version: number, explicit = false): void {
  if (version !== epoch || (!explicit && isSignedOut())) throw new Error('会话已退出，请点击重新登录')
}
export function beginLocalLogout(): { version: number; storageOK: boolean } {
  blocked = true
  epoch += 1
  let storageOK = true
  try { Taro.setStorageSync(SIGNED_OUT_KEY, true) } catch { storageOK = false }
  try { Taro.removeStorageSync(STORAGE_KEY) } catch { storageOK = false }
  cleanupFailed = !storageOK
  notifySession()
  return { version: epoch, storageOK }
}
export function completeLogin(version: number, data: Parameters<typeof saveAuthSession>[0]): void {
  assertSessionVersion(version, true)
  saveAuthSession(data)
  try { Taro.removeStorageSync(SIGNED_OUT_KEY) }
  catch {
    beginLocalLogout()
    throw new Error('无法保存登录状态，请重试')
  }
  blocked = false
  cleanupFailed = false
  notifySession()
}

const EXPIRY_MARGIN_MS = 60000

export interface AuthSession {
  accessToken: string
  userId: string
  expiresAt: number
}

export function saveAuthSession(data: {
  access_token: string
  user_id: string
  expires_in: number
}): void {
  if (
    !data.access_token ||
    !data.user_id ||
    !Number.isFinite(data.expires_in) ||
    data.expires_in <= 0
  ) {
    throw new Error('登录会话数据无效')
  }

  const session: AuthSession = {
    accessToken: data.access_token,
    userId: data.user_id,
    expiresAt: Date.now() + data.expires_in * 1000
  }

  Taro.setStorageSync(STORAGE_KEY, session)
}

// Logout also revokes credentials inside the client's early-expiry margin.
export function getLogoutToken(): string | undefined {
  const value = Taro.getStorageSync(STORAGE_KEY) as Partial<AuthSession> | undefined
  return typeof value?.accessToken === 'string' ? value.accessToken : undefined
}

export function clearAuthSession(): void {
  Taro.removeStorageSync(STORAGE_KEY)
}

export function getAuthSession(): AuthSession | null {
  if (isSignedOut()) return null
  const value: unknown = Taro.getStorageSync(STORAGE_KEY)

  if (!value || typeof value !== 'object') {
    return null
  }

  const session = value as Partial<AuthSession>

  if (
    typeof session.accessToken !== 'string' ||
    !session.accessToken ||
    typeof session.userId !== 'string' ||
    !session.userId ||
    typeof session.expiresAt !== 'number' ||
    Date.now() + EXPIRY_MARGIN_MS >= session.expiresAt
  ) {
    clearAuthSession()
    return null
  }

  return session as AuthSession
}