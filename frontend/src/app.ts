
import { PropsWithChildren } from 'react'
import Taro, { useLaunch } from '@tarojs/taro'

import { getAuthSession } from './services/auth-session'
import { loginWithWechat } from './services/wechat-login'

import './app.scss'

// 应用启动时准备登录会话
async function initializeAuth(): Promise<void> {
  try {
    const session = getAuthSession()

    if (session) {
      // 不在这里重复验证服务器令牌
      // 由 api-client.ts 在实际 API 请求时验证
      console.log(
        'CoupleJudge 已找到本地会话，等待 API 验证'
      )
      return
    }

    // 没有会话时，执行微信登录
    await loginWithWechat()

    if (!getAuthSession()) {
      console.warn('微信登录结束，但未找到保存的会话')
      return
    }

    console.log(
      'CoupleJudge 微信登录成功，会话已保存'
    )
  } catch {
    console.error(
      'CoupleJudge 登录初始化失败，请检查网络和后端'
    )
  }
}

function App({ children }: PropsWithChildren<any>) {
  useLaunch(() => {
    console.log('CoupleJudge launched.')

    if (Taro.getEnv() !== Taro.ENV_TYPE.WEAPP) {
      return
    }

    void initializeAuth()
  })

  return children
}

export default App
