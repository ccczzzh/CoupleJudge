const fs=require('node:fs');const root='E:/Code/Unity Hub/Code/CoupleJudge_BTWN_68061/frontend/';
let s=fs.readFileSync(root+'src/components/session-page.tsx','utf8');
s="import Taro from '@tarojs/taro'\n"+s;
s=s.replace('try { await loginWithWechat(true) }',`try {
      await loginWithWechat(true)
      // Re-enter the page lifecycle after remounting; useDidShow-only loaders
      // must run even when login was initiated on the currently visible tab.
      try { await Taro.reLaunch({ url: '/pages/profile/index' }) }
      catch { await Taro.showToast({ title: '已登录，请重新进入账户页面', icon: 'none' }) }
    }`);
fs.writeFileSync(root+'src/components/session-page.tsx',s);
fs.writeFileSync(root+'tests/SESSION_LIFECYCLE.md',`# Session lifecycle regression tests

Run from frontend with Node and existing frontend dependencies:

\
    node tests/session-lifecycle.cjs

The runner uses TypeScript transpilation, React, ReactDOM and jsdom. If this
worktree has no node_modules, point BTWN_FRONTEND_DEPENDENCIES at an existing
frontend node_modules directory. It does not install packages or contact services.
jsdom must be available there; its availability as a transitive dependency is
not a guarantee for a future clean install. A declared test dependency/toolchain
should be decided separately before enabling this runner in CI.

All storage, Taro requests, login, timers and invitation APIs are mocked.
Tests load the actual TypeScript services and React session boundary. No real
credentials, databases, WeChat login or backend containers are used.

14 behavioral groups cover local logout results, persistent blocking, explicit
login, stale responses, write non-replay, storage errors, early expiry,
React state disposal and foreground invitation monitoring.

WeChat Developer Tools acceptance is still required for tab/page lifecycle,
navigation after login, native modal dismissal and full mini-program restart.
The React DOM test is not a WeChat runtime or device E2E test.
`);
