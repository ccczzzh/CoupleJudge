import { PropsWithChildren } from 'react'
import Taro, { useDidHide, useDidShow, useLaunch } from '@tarojs/taro'

import { getAuthSession } from './services/auth-session'
import { loginWithWechat } from './services/wechat-login'
import { getMyCouple } from './services/couple-api'
import {
  getPendingDecisionInvitations,
  respondToDecisionInvitation
} from './services/decision-api'

import type { DecisionResult } from './services/decision-api'

import './app.scss'

/**
 * Step 6.80.20 — 全局待处理决策邀请提醒。
 * 只在微信小程序位于前台时轮询。不是微信后台推送或系统通知。
 * 不在本地保存对方的决策内容，也不替任何一方自动作出决定。
 */
const INVITATION_POLL_INTERVAL_MS = 15000

let monitorActive = false
let polling = false
let dialogOpen = false
let invitationTimer: ReturnType<typeof setInterval> | null = null
let monitorEpoch = 0

// 用户在第二次确认中选择「返回」时，本次前台会话不再打扰；
// 仍可随时在「决策」页手动接受或拒绝。
const snoozedInvitationIds = new Set<string>()

// 应用启动时准备登录会话。原来的登录恢复逻辑不变。
async function initializeAuth(): Promise<void> {
  try {
    const session = getAuthSession()

    if (session) {
      // 实际的会话验证仍然由 api-client.ts 处理。
      console.log('CoupleJudge 已找到本地会话，等待 API 验证')
      return
    }

    await loginWithWechat()

    if (!getAuthSession()) {
      console.warn('微信登录结束，但未找到保存的会话')
      return
    }

    console.log('CoupleJudge 微信登录成功，会话已保存')
  } catch {
    console.error('CoupleJudge 登录初始化失败，请检查网络和后端')
  }
}

function isMonitorCurrent(epoch: number): boolean {
  return monitorActive && monitorEpoch === epoch
}

/**
 * 后端拒绝重复回应；这里只根据服务端状态判定操作是否成功。
 * 对 POST 发生的网络超时，不进行自动重试，避免重复写入。
 */
async function respondToPopupInvitation(
  invitation: DecisionResult,
  action: 'accept' | 'decline',
  epoch: number
): Promise<void> {
  const expected = action === 'accept' ? 'accepted' : 'declined'

  try {
    const result = await respondToDecisionInvitation(invitation.case_id, action)

    if (result.invitation_status !== expected) {
      throw new Error('服务器返回的邀请状态与本次操作不一致')
    }

    if (!isMonitorCurrent(epoch)) return

    if (action === 'decline') {
      Taro.showToast({ title: '已拒绝这次邀请', icon: 'success' })
      return
    }

    // 接受后直接前往本人填写方案页。后端依然会核验真实登录身份。
    const url = `/pages/my-proposal/index?caseId=${encodeURIComponent(invitation.case_id)}`
    try {
      await Taro.navigateTo({ url })
    } catch {
      // 如果小程序已达到页面栈上限，仍可从「决策」页继续填写。
      await Taro.switchTab({ url: '/pages/decisions/index' }).catch(() => undefined)
      Taro.showToast({ title: '已接受，请进入决策填写', icon: 'none' })
    }
  } catch (error) {
    if (!isMonitorCurrent(epoch)) return

    const detail = error instanceof Error ? error.message : '网络异常'

    // 请求有可能已经在服务器写入成功，先读取状态，不重发 POST。
    try {
      const latest = await getPendingDecisionInvitations()
      if (!isMonitorCurrent(epoch)) return
      if (
        Array.isArray(latest.invitations) &&
        !latest.invitations.some(item => item.case_id === invitation.case_id)
      ) {
        await Taro.showModal({
          title: '邀请状态已变化',
          content: '这条邀请已不在待处理列表中。请进入「决策」查看当前状态。',
          showCancel: false,
          confirmText: '知道了'
        })
        return
      }
    } catch {
      // 网络不可用时不再发起写请求。
    }

    if (!isMonitorCurrent(epoch)) return
    await Taro.showModal({
      title: '操作暂未确认',
      content: `${detail}\n请进入「决策」检查最新状态，不要连续重复提交。`,
      showCancel: false,
      confirmText: '知道了'
    })
  }
}

async function showInvitationPopup(invitation: DecisionResult, epoch: number): Promise<void> {
  if (!isMonitorCurrent(epoch) || dialogOpen) return

  dialogOpen = true
  try {
    const response = await Taro.showModal({
      title: '新的抉择邀请',
      content: `${invitation.title}\n\n由对方发起`,
      confirmText: '接受',
      confirmColor: '#648FE3',
      cancelText: '拒绝',
      cancelColor: '#8B92A3'
    })

    if (!isMonitorCurrent(epoch)) return

    if (response.confirm) {
      await respondToPopupInvitation(invitation, 'accept', epoch)
      return
    }

    if (response.cancel) {
      // 「拒绝」会改变服务端数据，需要再明确确认一次，避免误触。
      const confirmation = await Taro.showModal({
        title: '确认拒绝邀请？',
        content: `「${invitation.title}」将不再出现在待处理邀请中。`,
        confirmText: '确认拒绝',
        cancelText: '返回',
        confirmColor: '#648FE3'
      })
      if (!isMonitorCurrent(epoch)) return

      if (confirmation.confirm) {
        await respondToPopupInvitation(invitation, 'decline', epoch)
      } else {
        snoozedInvitationIds.add(invitation.case_id)
      }
    }
  } catch {
    // 原生弹窗中断时保留邀请，让用户能从「决策」页处理。
    snoozedInvitationIds.add(invitation.case_id)
  } finally {
    dialogOpen = false
  }
}

async function checkPendingInvitations(): Promise<void> {
  if (!monitorActive || polling || dialogOpen) return

  // 避免后台轮询意外触发自动登录：只在已有会话时查询。
  const session = getAuthSession()
  if (!session) return

  const epoch = monitorEpoch
  polling = true
  try {
    // 每次轮询前核实当前情侣关系。Paused / Unlinked 不可继续查待处理邀请；
    // 解除绑定时 /couples/me 可能返回 404，不能持续请求 /invitations/pending。
    const couple = await getMyCouple()
    if (!isMonitorCurrent(epoch)) return
    if (couple.status !== 'active' ||
      (session.userId.toLowerCase() !== couple.partner_a_id.toLowerCase() &&
       session.userId.toLowerCase() !== couple.partner_b_id.toLowerCase())) {
      stopInvitationMonitor()
      return
    }

    const result = await getPendingDecisionInvitations()
    if (!isMonitorCurrent(epoch) || !Array.isArray(result.invitations)) return

    // API 已过滤发起者；前端额外核验，只提醒真实接收者。
    const invitation = result.invitations.find(item =>
      item.invitation_status === 'pending' &&
      item.created_by !== session.userId &&
      !snoozedInvitationIds.has(item.case_id)
    )
    if (invitation) {
      await showInvitationPopup(invitation, epoch)
    }
  } catch {
    // 当前关系或网络状态无法核实时禁止邀请操作，停止本轮前台轮询。
    // 下次小程序重新进入前台时会重新核实关系并恢复监测（如已 Active）。
    if (isMonitorCurrent(epoch)) stopInvitationMonitor()
  } finally {
    polling = false
  }
}

function startInvitationMonitor(): void {
  if (monitorActive) return
  monitorActive = true
  monitorEpoch += 1

  // 切回前台时立即检查，前台停留期间每 15 秒检查一次。
  void checkPendingInvitations()
  invitationTimer = setInterval(() => {
    void checkPendingInvitations()
  }, INVITATION_POLL_INTERVAL_MS)
}

function stopInvitationMonitor(): void {
  monitorActive = false
  monitorEpoch += 1
  if (invitationTimer !== null) {
    clearInterval(invitationTimer)
    invitationTimer = null
  }
}

function App({ children }: PropsWithChildren<any>) {
  useLaunch(() => {
    console.log('CoupleJudge launched.')
    if (Taro.getEnv() !== Taro.ENV_TYPE.WEAPP) return

    // 登录初始化完成后再补做一次检查，避免首次启动时没有 session。
    void initializeAuth().then(() => {
      if (monitorActive) void checkPendingInvitations()
    })
  })

  useDidShow(() => {
    if (Taro.getEnv() !== Taro.ENV_TYPE.WEAPP) return
    startInvitationMonitor()
  })

  useDidHide(() => {
    stopInvitationMonitor()
  })

  return children
}

export default App
