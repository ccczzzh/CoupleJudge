import Taro from '@tarojs/taro'
import { API_BASE_URL } from './api-config'
import { getLogoutToken, beginLocalLogout } from './auth-session'

export async function logoutCurrentSession() {
  let token: string | undefined
  try { token = getLogoutToken() } catch { /* Still block local access. */ }
  const local = beginLocalLogout()
  if (!token) return { ...local, confirmed: true }
  try {
    const response = await Taro.request({
      url: API_BASE_URL + '/api/v1/auth/logout', method: 'POST', timeout: 10000,
      header: { Authorization: 'Bearer ' + token }
    })
    return { ...local, confirmed: response.statusCode === 204 || response.statusCode === 401 }
  } catch { return { ...local, confirmed: false } }
}
