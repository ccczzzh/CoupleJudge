import { PropsWithChildren } from 'react'
import Taro, { useDidHide, useDidShow, useLaunch } from '@tarojs/taro'
import { getAuthSession, automaticLoginAllowed } from './services/auth-session'
import { loginWithWechat } from './services/wechat-login'
import { relationshipPrivacy } from './services/relationship-privacy'
import { ForegroundPrivacyMonitor } from './services/foreground-privacy'
import './app.scss'

const monitor = new ForegroundPrivacyMonitor()
function App({ children }: PropsWithChildren<any>) {
  useLaunch(() => {
    if (Taro.getEnv() !== Taro.ENV_TYPE.WEAPP) return
    if (!getAuthSession() && automaticLoginAllowed()) {
      void loginWithWechat().then(() => monitor.tick()).catch(() => undefined)
    }
  })
  useDidShow(() => {
    if (Taro.getEnv() === Taro.ENV_TYPE.WEAPP) monitor.start()
  })
  useDidHide(() => {
    monitor.stop()
    // No private page from the previous foreground interval may resume its work.
    relationshipPrivacy.invalidate()
  })
  return children
}
export default App
