import Taro from '@tarojs/taro'

const STORAGE_KEY = 'couplejudge_auth_session_v1'
const EXPIRY_MARGIN_MS = 60_000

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

export function clearAuthSession(): void {
  Taro.removeStorageSync(STORAGE_KEY)
}

export function getAuthSession(): AuthSession | null {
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