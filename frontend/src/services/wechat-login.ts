
import Taro from '@tarojs/taro'
import { saveAuthSession } from './auth-session'

// 仅供微信开发者工具本地调试
const API_BASE_URL = 'http://127.0.0.1:8000'

interface LoginResponse {
  access_token?: string
  user_id?: string
  expires_in?: number
}

// 避免多个页面同时重复发起微信登录
let pendingLogin: Promise<void> | null = null

async function performWechatLogin(): Promise<void> {
  const loginResult = await Taro.login()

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

  const data = response.data

  if (
    response.statusCode !== 200 ||
    typeof data?.access_token !== 'string' ||
    !data.access_token ||
    typeof data.user_id !== 'string' ||
    !data.user_id ||
    typeof data.expires_in !== 'number' ||
    !Number.isFinite(data.expires_in) ||
    data.expires_in <= 0
  ) {
    throw new Error(`微信登录失败（HTTP ${response.statusCode}）`)
  }

  saveAuthSession({
    access_token: data.access_token,
    user_id: data.user_id,
    expires_in: data.expires_in
  })
}

// 供应用启动、首页重试等场景调用
export function loginWithWechat(): Promise<void> {
  if (!pendingLogin) {
    pendingLogin = performWechatLogin().finally(() => {
      pendingLogin = null
    })
  }

  return pendingLogin
}
