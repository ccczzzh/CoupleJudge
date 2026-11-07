
import Taro from '@tarojs/taro'

import {
  getAuthSession,
  clearAuthSession, sessionVersion, assertSessionVersion
} from './auth-session'

import { loginWithWechat } from './wechat-login'
import { API_BASE_URL } from './api-config'

type ApiMethod = 'GET' | 'POST' | 'PATCH'
type ApiData = Record<string, string | number | boolean | null>

// 发送一次带有身份验证的请求
let btwnFeedbackTraceCounter = 0

async function sendRequest<T>(
  path: string,
  method: ApiMethod,
  token: string,
  data?: ApiData
): Promise<{ statusCode: number; data: T }> {
  // BTWN_FEEDBACK_REQUEST_TRACE_V1
  // Diagnostic-only. Never log tokens or request bodies.
  const traceId = method === 'POST' && path.endsWith('/outcome/feedback')
    ? `btwn-feedback-${Date.now()}-${++btwnFeedbackTraceCounter}`
    : null

  if (traceId) {
    console.info('BTWN_TRACE_SEND_BEGIN', traceId)
  }

  try {
    const response = await Taro.request<T>({
      url: `${API_BASE_URL}${path}`,
      method,
      header: {
        'content-type': 'application/json',
        Authorization: `Bearer ${token}`,
        ...(traceId ? { 'X-BTWN-Trace-ID': traceId } : {})
      },
      ...(data ? { data } : {})
    })

    if (traceId) {
      console.info('BTWN_TRACE_SEND_RESULT', traceId, response.statusCode)
    }

    return response
  } catch {
    if (traceId) {
      console.warn('BTWN_TRACE_SEND_ERROR', traceId)
    }

    throw new Error('无法连接服务器，请检查网络')
  }
}
// 统一处理非成功 HTTP 状态
function checkResponse<T>(
  response: { statusCode: number; data: T }
): T {
  if (
    response.statusCode < 200 ||
    response.statusCode >= 300
  ) {
    const body = response.data as {
      detail?: unknown
    } | null

    const message =
      body !== null && typeof body.detail === 'string'
        ? body.detail
        : `请求失败（${response.statusCode}）`

    throw new Error(message)
  }

  return response.data
}

// 统一认证请求入口
export async function authenticatedRequest<T>(
  path: string,
  method: ApiMethod,
  data?: ApiData
): Promise<T> {
  const version = sessionVersion()
  assertSessionVersion(version)
  let session = getAuthSession()

  // 没有会话时，尝试完成微信登录
  if (!session) {
    await loginWithWechat()
    assertSessionVersion(version)
    session = getAuthSession()
  }

  if (!session) {
    throw new Error('登录尚未完成，请稍后重试')
  }

  const response = await sendRequest<T>(
    path,
    method,
    session.accessToken,
    data
  )

  assertSessionVersion(version)
  // 正常响应或其他业务错误
  if (response.statusCode !== 401) {
    return checkResponse(response)
  }

  // 401：当前请求的令牌已失效
  // 仅清除对应的旧令牌，避免误删同时产生的新会话
  const currentSession = getAuthSession()

  if (currentSession && currentSession.accessToken === session.accessToken) {
    clearAuthSession()
  }

  // 必要时重新微信登录
  if (!getAuthSession()) {
    await loginWithWechat()
  }

  assertSessionVersion(version)
  // POST/PATCH 写入请求不自动重发，避免重复执行
  if (method !== 'GET') {
    throw new Error('登录已恢复，请再次点击确认')
  }

  // GET 请求允许安全重试一次
  const renewedSession = getAuthSession()

  if (!renewedSession) {
    throw new Error('重新登录失败，请稍后重试')
  }

  const retryResponse = await sendRequest<T>(
    path,
    method,
    renewedSession.accessToken,
    data
  )

  assertSessionVersion(version)
  if (retryResponse.statusCode === 401) {
    const latestSession = getAuthSession()

	if (
	  latestSession &&
	  latestSession.accessToken === renewedSession.accessToken
	) {
	  clearAuthSession()
	}

    throw new Error('登录验证失败，请稍后重试')
  }

  return checkResponse(retryResponse)
}
