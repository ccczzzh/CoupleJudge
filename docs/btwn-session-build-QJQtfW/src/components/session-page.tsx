import Taro from '@tarojs/taro'
import { useState, useSyncExternalStore, type ComponentType } from 'react'
import { View, Text, Button } from '@tarojs/components'
import { isSignedOut, sessionVersion, subscribeSession, localCleanupFailed, beginLocalLogout } from '../services/auth-session'
import { loginWithWechat } from '../services/wechat-login'

function SignedOut() {
  console.log('[BTWN_DIAG] SignedOut render')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const login = async () => {
    if (busy) return
    setBusy(true)
    setError('')
    try {
      await loginWithWechat(true)
      // Re-enter the page lifecycle after remounting; useDidShow-only loaders
      // must run even when login was initiated on the currently visible tab.
      try { await Taro.reLaunch({ url: '/pages/profile/index' }) }
      catch { await Taro.showToast({ title: '已登录，请重新进入账户页面', icon: 'none' }) }
    }
    catch (cause) { setError(cause instanceof Error ? cause.message : '登录失败，请重试') }
    finally { setBusy(false) }
  }
  return <View style={{ padding: '32px' }}>
    <Text>当前已退出登录，点击下方按钮后重新登录。</Text>
    {localCleanupFailed() ? <View>
      <Text>本地存储清理未完成，重启前请重试清理。</Text>
      <Button onClick={() => { beginLocalLogout() }}>重试本地清理</Button>
    </View> : null}
    <Button loading={busy} disabled={busy} onClick={() => void login()}>重新登录</Button>
    {error ? <Text>{error}</Text> : null}
  </View>
}

// Unmount private page state, including hidden tabs, instead of merely hiding it.
export function withSessionPage(Page: ComponentType) {
  return function SessionPage() {
    const snapshot = useSyncExternalStore(subscribeSession,
      () => String(sessionVersion()) + ':' + String(isSignedOut()))
    console.log('[BTWN_DIAG] wrapper', Page.name, isSignedOut())
    return isSignedOut() ? <SignedOut /> : <Page key={snapshot} />
  }
}
