
import Taro from '@tarojs/taro'
import { saveAuthSession, authGeneration, getAuthSession } from './auth-session'
import { API_BASE_URL } from './api-config'

interface LoginResponse {
  access_token?: string
  user_id?: string
  expires_in?: number
}

// 避免多个页面同时重复发起微信登录
let pendingLogin: Promise<void> | null = null
// A declined declaration must not trigger repeated automatic prompts in this run.
let adultDeclarationDeclined = false

async function performWechatLogin(): Promise<void> {
  getAuthSession()
  const generation = authGeneration()
  const declaration = await Taro.showModal({
    title: '年龄确认',
    content: '本产品仅面向年满18周岁的用户。请确认你已满18周岁，取消则不登录。',
    confirmText: '已成年',
    cancelText: '取消'
  })
  if (generation !== authGeneration()) throw new Error('登录状态已变化')
  if (declaration.confirm !== true) {
    adultDeclarationDeclined = true
    throw new Error('未确认已满18周岁，未登录')
  }
  adultDeclarationDeclined = false
  const requestLogin = async (registerNew = false) => {
    const loginResult = await Taro.login()
    if (generation !== authGeneration()) throw new Error('登录状态已变化')
    if (!loginResult.code) throw new Error('未能获取微信登录凭证')
    return Taro.request<LoginResponse>({
      url: `${API_BASE_URL}/api/v1/auth/wechat/login`,
      method: 'POST',
      header: { 'content-type': 'application/json' },
      data: { code: loginResult.code, adult_confirmed: true, ...(registerNew ? { register_new: true } : {}) }
    })
  }
  let response = await requestLogin()
  if (generation !== authGeneration()) throw new Error('登录状态已变化')
  if (response.statusCode === 409) {
    const choice = await Taro.showModal({
      title: '原账户不可用',
      content: '如果原账户已注销，可明确选择注册全新账户。不会恢复旧会话、伴侣关系或旧记录访问权。',
      confirmText: '新注册',
      cancelText: '取消'
    })
    if (generation !== authGeneration()) throw new Error('登录状态已变化')
    if (choice.confirm !== true) {
      adultDeclarationDeclined = true
      throw new Error('未注册新账户')
    }
    response = await requestLogin(true)
  }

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

  saveAuthSession({
    access_token: data.access_token,
    user_id: data.user_id,
    expires_in: data.expires_in
  }, generation)
}

// 供应用启动、首页重试等场景调用
export function loginWithWechat(interactive = false): Promise<void> {
  if (!pendingLogin) {
    if (adultDeclarationDeclined && !interactive) return Promise.reject(new Error('请在个人页面主动重新登录'))
    pendingLogin = performWechatLogin().then(
      () => { pendingLogin = null },
      error => { pendingLogin = null; throw error }
    )
  }

  return pendingLogin
}
