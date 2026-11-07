const fs=require('node:fs');const root='E:/Code/Unity Hub/Code/CoupleJudge_BTWN_68061/frontend/';
const read=p=>fs.readFileSync(root+p,'utf8');const write=(p,s)=>fs.writeFileSync(root+p,s);
let s=read('src/services/auth-session.ts');
s=s.replace('let epoch = 0','let epoch = 0\nlet cleanupFailed = false\nexport const localCleanupFailed = () => cleanupFailed');
s=s.replace('  notifySession()\n  return { version: epoch, storageOK }','  cleanupFailed = !storageOK\n  notifySession()\n  return { version: epoch, storageOK }');
s=s.replace('  blocked = false\n  notifySession()', '  blocked = false\n  cleanupFailed = false\n  notifySession()');
s=s.replace('export function clearAuthSession()', `// Logout also revokes credentials inside the client's early-expiry margin.
export function getLogoutToken(): string | undefined {
  const value = Taro.getStorageSync(STORAGE_KEY) as Partial<AuthSession> | undefined
  return typeof value?.accessToken === 'string' ? value.accessToken : undefined
}

export function clearAuthSession()`);
write('src/services/auth-session.ts',s);
s=read('src/services/logout.ts').replace('getAuthSession, beginLocalLogout','getLogoutToken, beginLocalLogout').replace('getAuthSession()?.accessToken','getLogoutToken()');write('src/services/logout.ts',s);
s=read('src/components/session-page.tsx').replace('subscribeSession }','subscribeSession, localCleanupFailed, beginLocalLogout }');
s=s.replace('<Text>当前已退出登录，点击下方按钮后重新登录。</Text>',`<Text>当前已退出登录，点击下方按钮后重新登录。</Text>
    {localCleanupFailed() ? <View>
      <Text>本地存储清理未完成，重启前请重试清理。</Text>
      <Button onClick={() => { beginLocalLogout() }}>重试本地清理</Button>
    </View> : null}`);
write('src/components/session-page.tsx',s);
s=read('src/app.ts').replace('    snoozedInvitationIds.add(invitation.case_id)\n  } finally', '    if (isMonitorCurrent(epoch)) snoozedInvitationIds.add(invitation.case_id)\n  } finally');write('src/app.ts',s);
