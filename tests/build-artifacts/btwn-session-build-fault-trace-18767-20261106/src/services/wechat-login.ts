
import Taro from '@tarojs/taro'
import { completeLogin, sessionVersion, assertSessionVersion } from './auth-session'
import { API_BASE_URL } from './api-config'

interface LoginResponse {
  access_token?: string
  user_id?: string
  expires_in?: number
}

// 避免多个页面同时重复发起微信登录
let pendingLogin: { version: number; promise: Promise<void> } | null = null

async function performWechatLogin(version: number, explicit: boolean): Promise<void> {
  const loginResult = await Taro.login()

  assertSessionVersion(version, explicit)
  if (!loginResult.code) {
    throw new Error('未能获取微信登录凭证')
  }

  const response = await Taro.request<LoginResponse>({
    url: `${API_BASE_URL}/api/v1/auth/wechat/login`,
    method: 'POST',
    header: {
      'content-type': 'application/json'
    },
    data: {
      code: loginResult.code
    }
  })

  assertSessionVersion(version, explicit)
  const data = response.data

if (
  response.statusCode !== 200 ||
  !data ||
  typeof data.access_token !== 'string' ||
  !data.access_token ||
  typeof data.user_id !== 'string' ||
  !data.user_id ||
  typeof data.expires_in !== 'number' ||
  !Number.isFinite(data.expires_in) ||
  data.expires_in <= 0
) {
  throw new Error(`微信登录失败（HTTP ${response.statusCode}）`)
}

  completeLogin(version, {
    access_token: data.access_token,
    user_id: data.user_id,
    expires_in: data.expires_in
  })
}

// Only an explicit user action may bypass the signed-out state.
export function loginWithWechat(explicit = false): Promise<void> {
  const version = sessionVersion()
  try { assertSessionVersion(version, explicit) } catch (error) { return Promise.reject(error) }
  if (pendingLogin?.version === version) return pendingLogin.promise
  const promise = performWechatLogin(version, explicit).finally(() => {
    if (pendingLogin?.promise === promise) pendingLogin = null
  })
  pendingLogin = { version, promise }
  return promise
}
