const fs = require('node:fs');
const root = 'E:/Code/Unity Hub/Code/CoupleJudge_BTWN_68061/frontend/';
const read = p => fs.readFileSync(root+p,'utf8').replace(/\r\n/g,'\n');
const write = (p,s) => {fs.mkdirSync(require('node:path').dirname(root+p),{recursive:true});fs.writeFileSync(root+p,s);};
let s = read('src/services/auth-session.ts');
s = s.replace('const EXPIRY_MARGIN_MS', `const SIGNED_OUT_KEY = 'couplejudge_signed_out_v1'
let blocked: boolean | undefined
let epoch = 0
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
  notifySession()
}

const EXPIRY_MARGIN_MS`);
s=s.replace('  const value: unknown = Taro.getStorageSync(STORAGE_KEY)', '  if (isSignedOut()) return null\n  const value: unknown = Taro.getStorageSync(STORAGE_KEY)');
if (!read('src/services/auth-session.ts').includes('SIGNED_OUT_KEY')) write('src/services/auth-session.ts',s);
s=read('src/services/wechat-login.ts').replace("import { saveAuthSession }", "import { completeLogin, sessionVersion, assertSessionVersion }");
s=s.replace('let pendingLogin: Promise<void> | null = null','let pendingLogin: { version: number; promise: Promise<void> } | null = null');
s=s.replace('performWechatLogin():', 'performWechatLogin(version: number, explicit: boolean):');
s=s.replace('  if (!loginResult.code)', '  assertSessionVersion(version, explicit)\n  if (!loginResult.code)');
s=s.replace('  const data = response.data','  assertSessionVersion(version, explicit)\n  const data = response.data');
s=s.replace('  saveAuthSession({','  completeLogin(version, {');
s=s.slice(0,s.indexOf('// 供应用启动'))+`// Only an explicit user action may bypass the signed-out state.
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
`;
write('src/services/wechat-login.ts',s);
s=read('src/services/api-client.ts').replace('  clearAuthSession','  clearAuthSession, sessionVersion, assertSessionVersion');
s=s.replace('  let session = getAuthSession()', '  const version = sessionVersion()\n  assertSessionVersion(version)\n  let session = getAuthSession()');
s=s.replace('    session = getAuthSession()', '    assertSessionVersion(version)\n    session = getAuthSession()');
s=s.replace('  // 正常响应', '  assertSessionVersion(version)\n  // 正常响应');
s=s.replace('  // POST/PATCH', '  assertSessionVersion(version)\n  // POST/PATCH');
s=s.replace('  if (retryResponse.statusCode', '  assertSessionVersion(version)\n  if (retryResponse.statusCode');
write('src/services/api-client.ts',s);
write('src/services/logout.ts',`import Taro from '@tarojs/taro'
import { API_BASE_URL } from './api-config'
import { getAuthSession, beginLocalLogout } from './auth-session'

export async function logoutCurrentSession() {
  let token: string | undefined
  try { token = getAuthSession()?.accessToken } catch { /* Still block local access. */ }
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
`);
write('src/components/session-page.tsx',`import { useState, useSyncExternalStore, type ComponentType } from 'react'
import { View, Text, Button } from '@tarojs/components'
import { isSignedOut, sessionVersion, subscribeSession } from '../services/auth-session'
import { loginWithWechat } from '../services/wechat-login'

function SignedOut() {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const login = async () => {
    if (busy) return
    setBusy(true)
    setError('')
    try { await loginWithWechat(true) }
    catch (cause) { setError(cause instanceof Error ? cause.message : '登录失败，请重试') }
    finally { setBusy(false) }
  }
  return <View style={{ padding: '32px' }}>
    <Text>当前已退出登录，点击下方按钮后重新登录。</Text>
    <Button loading={busy} disabled={busy} onClick={() => void login()}>重新登录</Button>
    {error ? <Text>{error}</Text> : null}
  </View>
}

// Unmount private page state, including hidden tabs, instead of merely hiding it.
export function withSessionPage(Page: ComponentType) {
  return function SessionPage() {
    const snapshot = useSyncExternalStore(subscribeSession,
      () => String(sessionVersion()) + ':' + String(isSignedOut()))
    return isSignedOut() ? <SignedOut /> : <Page key={snapshot} />
  }
}
`);
const pages=fs.readdirSync(root+'src/pages');
for(const p of pages){
 const file='src/pages/'+p+'/index.tsx'; if(!fs.existsSync(root+file))continue;
 let text=read(file); const match=text.match(/export default function (\w+)\(/); if(!match)throw Error(file);
 text="import { withSessionPage } from '../../components/session-page'\n"+text.replace('export default function '+match[1], 'function '+match[1]);
 text+='\nexport default withSessionPage('+match[1]+')\n';write(file,text);
}
s=read('src/pages/profile/index.tsx');
s=s.replace("import { getAuthSession, clearAuthSession }", "import { getAuthSession, sessionVersion }");
s=s.replace("import { API_BASE_URL } from '../../services/api-config'", "import { logoutCurrentSession } from '../../services/logout'");
const start=s.indexOf('  // 退出的是');const end=s.indexOf('\n  return (',start);
s=s.slice(0,start)+`  const logout = async () => {
    if (logoutLock.current) return
    const version = sessionVersion()
    const confirmation = await Taro.showModal({
      title: '退出当前登录？',
      content: '将清除本机页面数据和未提交草稿。不会删除服务器记录或解绑伴侣，之后需点击重新登录。',
      confirmText: '退出登录', cancelText: '取消'
    })
    if (!confirmation.confirm || logoutLock.current || sessionVersion() !== version) return
    logoutLock.current = true
    setLoggingOut(true)
    const result = await logoutCurrentSession()
    if (sessionVersion() !== result.version || getAuthSession()) return
    await Taro.showModal({
      title: result.storageOK ? '已退出本机' : '本地清理异常',
      content: !result.storageOK
        ? '本地存储清理未完成，当前已阻止自动登录。请勿将本机视为已安全清理，重启前请重试退出。'
        : result.confirmed ? '当前凭证已清除。需要时请点击重新登录。'
        : '已退出本机，但服务器会话撤销未确认。旧凭证可能持续有效至原定过期时间。',
      showCancel: false
    })
  }
`+s.slice(end);write('src/pages/profile/index.tsx',s);
s=read('src/app.ts').replace("import { getAuthSession }", "import { getAuthSession, isSignedOut, subscribeSession, sessionVersion }");
s=s.replace('    const session = getAuthSession()', '    if (isSignedOut()) return\n    const session = getAuthSession()');
s=s.replace('return monitorActive && monitorEpoch === epoch','return monitorActive && !isSignedOut() && monitorEpoch === epoch');
s=s.replace('  if (monitorActive) return','  if (monitorActive || isSignedOut()) return');
s=s.replace('function App({ children }', `let foreground = false
let observedVersion = sessionVersion()
subscribeSession(() => {
  if (isSignedOut() || observedVersion !== sessionVersion()) {
    stopInvitationMonitor()
    snoozedInvitationIds.clear()
  }
  observedVersion = sessionVersion()
  if (!isSignedOut() && foreground) startInvitationMonitor()
})

function App({ children }`);
s=s.replace('    startInvitationMonitor()','    foreground = true\n    startInvitationMonitor()');
s=s.replace('  useDidHide(() => {\n    stopInvitationMonitor()', '  useDidHide(() => {\n    foreground = false\n    stopInvitationMonitor()');
write('src/app.ts',s);

