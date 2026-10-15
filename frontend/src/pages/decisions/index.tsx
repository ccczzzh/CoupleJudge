
import { useState } from 'react'
import Taro, { useDidShow } from '@tarojs/taro'
import { View, Text, Input, Button } from '@tarojs/components'

import {
  createDecisionInvite,
  getPendingDecisionInvitations,
  respondToDecisionInvitation
} from '../../services/decision-api'

import type {
  DecisionInviteResult,
  DecisionResult
} from '../../services/decision-api'

import './index.scss'

export default function Decisions() {
  // ==============================
  // 1. 页面状态
  // ==============================

  // 当前填写的决策主题
  const [topic, setTopic] = useState('')

  // 是否正在创建邀请
  const [submitting, setSubmitting] = useState(false)

  // 刚刚成功创建的真实邀请
  const [createdDecision, setCreatedDecision] =
    useState<DecisionInviteResult | null>(null)

  // 从 FastAPI 获取的待处理邀请
  const [pendingInvitations, setPendingInvitations] =
    useState<DecisionResult[]>([])

  // 邀请列表加载状态
  const [loadingInvites, setLoadingInvites] = useState(true)

  // 邀请列表错误信息
  const [inviteError, setInviteError] = useState('')

  // 正在回应的邀请 ID
  // 防止用户连续点击接受或拒绝
  const [respondingCaseId, setRespondingCaseId] =
    useState<string | null>(null)

  // ==============================
  // 2. 查询真实待处理邀请
  // ==============================

  const loadPendingInvitations = async () => {
    setLoadingInvites(true)
    setInviteError('')

    try {
      const result = await getPendingDecisionInvitations()

      if (!Array.isArray(result.invitations)) {
        throw new Error('邀请列表数据格式异常')
      }

      setPendingInvitations(result.invitations)
    } catch (error) {
      const message =
        error instanceof Error
          ? error.message
          : '查询邀请失败，请稍后重试'

      setPendingInvitations([])
      setInviteError(message)
    } finally {
      setLoadingInvites(false)
    }
  }

  // 每次进入决策 Tab 时刷新列表
  useDidShow(() => {
    void loadPendingInvitations()
  })

  // ==============================
  // 3. 创建真实决策邀请
  // ==============================

  const handleCreateDecisionInvite = async () => {
    if (submitting) return

    const title = topic.trim()

    if (!title) {
      Taro.showToast({
        title: '请先填写决策主题',
        icon: 'none'
      })
      return
    }

    setSubmitting(true)

    try {
      // 后端要求先建立真实情侣关系
      // 此时只提交主题，不提交个人方案和理由
      const result = await createDecisionInvite(title)

      setCreatedDecision(result)

      Taro.showToast({
        title: '决策邀请已创建',
        icon: 'success'
      })
    } catch (error) {
      const message =
        error instanceof Error
          ? error.message
          : '创建失败，请稍后重试'

      const displayMessage =
        message === '没有已绑定的情侣关系'
          ? '请先完成情侣绑定'
          : message

      Taro.showToast({
        title: displayMessage.slice(0, 18),
        icon: 'none',
        duration: 2500
      })
    } finally {
      setSubmitting(false)
    }
  }

  // ==============================
  // 4. 接受或拒绝真实决策邀请
  // ==============================

  const handleRespondToInvitation = async (
    caseId: string,
    action: 'accept' | 'decline'
  ) => {
    // 正在处理其他邀请时，不重复发送请求
    if (respondingCaseId !== null) return

    // 拒绝邀请前需要二次确认
    if (action === 'decline') {
      const confirmation = await Taro.showModal({
        title: '暂不参与这次决策？',
        content:
          '确认后，这份邀请将不再出现在待处理列表中。',
        confirmText: '确认',
        cancelText: '返回'
      })

      if (!confirmation.confirm) return
    }

    setRespondingCaseId(caseId)

    try {
      // 使用真实登录身份调用 FastAPI
      const result = await respondToDecisionInvitation(
        caseId,
        action
      )

      const expectedStatus =
        action === 'accept'
          ? 'accepted'
          : 'declined'

      // 不根据按钮点击直接假定成功
      // 必须检查后端确认的状态
      if (result.invitation_status !== expectedStatus) {
        throw new Error('邀请状态异常，请刷新后查看')
      }

      Taro.showToast({
        title:
          action === 'accept'
            ? '已接受邀请'
            : '已选择暂不参与',
        icon: 'success'
      })

      // 真实操作成功后刷新列表
      // 已处理的邀请不应继续显示为待处理
      await loadPendingInvitations()
    } catch (error) {
      const message =
        error instanceof Error
          ? error.message
          : '操作失败，请稍后重试'

      Taro.showToast({
        title: message.slice(0, 18),
        icon: 'none',
        duration: 2500
      })
    } finally {
      setRespondingCaseId(null)
    }
  }

  // ==============================
  // 5. 演示页面导航
  // ==============================

  const previewInvitation = () => {
    Taro.navigateTo({
      url: '/pages/decision-invite/index'
    })
  }

  const previewProposal = () => {
    Taro.navigateTo({
      url: '/pages/my-proposal/index'
    })
  }

  // ==============================
  // 6. 页面 UI
  // ==============================

  return (
    <View className='decision-page'>
      <View className='decision-content'>

        {/* 页面标题 */}
        <Text className='decision-tag'>
          OUR DECISION
        </Text>

        <Text className='decision-title'>
          开启一次共同决策
        </Text>

        <Text className='decision-subtitle'>
          先提出想要一起决定的事情，
          再邀请另一半加入讨论。
        </Text>

        {/* ========================= */}
        {/* 第一步：创建决策邀请 */}
        {/* ========================= */}

        <View className='decision-card'>
          <Text className='partner-heading'>
            第一步 · 发起决策邀请
          </Text>

          <Text className='field-label'>
            这次想一起决定什么？
          </Text>

          <Input
            className='decision-input'
            placeholder='例如：这个周末去哪里约会？'
            maxlength={100}
            value={topic}
            onInput={(event) => {
              setTopic(event.detail.value)
              setCreatedDecision(null)
            }}
          />

          <Text className='decision-subtitle'>
            另一半接受邀请后，
            两个人再分别填写自己的方案和理由。
          </Text>

          <Button
            className='decision-button'
            loading={submitting}
            disabled={submitting}
            onClick={handleCreateDecisionInvite}
          >
            {submitting
              ? '正在发送邀请...'
              : '邀请另一半共同决定'}
          </Button>
        </View>

        {/* 后端创建成功后显示 */}
        {createdDecision && (
          <View className='decision-card'>
            <Text className='partner-heading'>
              ♡ 决策邀请已创建
            </Text>

            <Text className='field-label'>
              {createdDecision.title}
            </Text>

            <Text className='waiting-note'>
              {createdDecision.invitation_status === 'pending'
                ? '正在等待另一半接受邀请。'
                : '决策已创建，请等待下一步操作。'}
            </Text>

            <Text className='waiting-note'>
              另一半接受邀请后，
              双方才能分别填写自己的方案和理由。
            </Text>
          </View>
        )}

        {/* ========================= */}
        {/* 真实收到的决策邀请 */}
        {/* ========================= */}

        <View className='decision-card'>
          <Text className='partner-heading'>
            ♡ 收到的决策邀请
          </Text>

          {/* 正在查询 */}
          {loadingInvites ? (
            <Text className='waiting-note'>
              正在查询收到的邀请…
            </Text>

          ) : inviteError ? (

            /* 查询失败 */
            <>
              <Text className='waiting-note'>
                邀请加载失败：{inviteError}
              </Text>

              <Button
                className='decision-button'
                onClick={() => {
                  void loadPendingInvitations()
                }}
              >
                重新加载邀请
              </Button>
            </>

          ) : pendingInvitations.length === 0 ? (

            /* 没有真实待处理邀请 */
            <>
              <Text className='waiting-text'>
                暂时没有收到新的邀请
              </Text>

              <Text className='waiting-note'>
                当另一半邀请你共同做决定时，
                邀请会出现在这里。
              </Text>
            </>

          ) : (

            /* 显示真实收到的邀请 */
            <>
              {pendingInvitations.map((invitation) => (
                <View
                  key={invitation.case_id}
                  style={{
                    padding: '20px 0',
                    borderBottom: '1px solid #e8eaf2'
                  }}
                >
                  {/* 决策主题 */}
                  <Text className='field-label'>
                    {invitation.title}
                  </Text>

                  <Text className='waiting-note'>
                    来自另一半 · 等待你回应
                  </Text>

                  {/* 可选描述 */}
                  {invitation.description ? (
                    <Text className='waiting-note'>
                      {invitation.description}
                    </Text>
                  ) : null}

                  {/* 真实接受/拒绝按钮 */}
                  <View
                    style={{
                      display: 'flex',
                      flexDirection: 'row',
                      gap: '12px',
                      marginTop: '16px'
                    }}
                  >
                    <Button
                      className='decision-button'
                      style={{
                        flex: 1,
                        margin: '0',
                        fontSize: '14px'
                      }}
                      loading={
                        respondingCaseId === invitation.case_id
                      }
                      disabled={
                        respondingCaseId !== null
                      }
                      onClick={() => {
                        void handleRespondToInvitation(
                          invitation.case_id,
                          'accept'
                        )
                      }}
                    >
                      接受邀请
                    </Button>

                    <Button
                      style={{
                        flex: 1,
                        margin: '0',
                        borderRadius: '12px',
                        backgroundColor: '#f0f2fa',
                        color: '#59647f',
                        fontSize: '14px'
                      }}
                      disabled={
                        respondingCaseId !== null
                      }
                      onClick={() => {
                        void handleRespondToInvitation(
                          invitation.case_id,
                          'decline'
                        )
                      }}
                    >
                      暂不参与
                    </Button>
                  </View>

                </View>
              ))}
            </>
          )}
        </View>

        {/* ========================= */}
        {/* 演示：收到的邀请页面 */}
        {/* ========================= */}

        <View
          className='decision-card'
          onClick={previewInvitation}
        >
          <Text className='field-label'>
            预览收到的邀请（演示） →
          </Text>

          <Text className='waiting-note'>
            点击查看另一半收到邀请后的页面，
            仅供测试。
          </Text>
        </View>

        {/* ========================= */}
        {/* 演示：填写我的方案 */}
        {/* ========================= */}

        <View
          className='decision-card'
          onClick={previewProposal}
        >
          <Text className='field-label'>
            预览填写我的方案和理由（演示） →
          </Text>

          <Text className='waiting-note'>
            查看双方接受邀请后，
            各自在自己账号中填写想法的页面。
          </Text>
        </View>

        {/* ========================= */}
        {/* 第二步：双方独立表达 */}
        {/* ========================= */}

        <View className='decision-card partner-a'>
          <Text className='partner-heading'>
            第二步 · 各自表达想法
          </Text>

          <Text className='field-label'>
            我的方案
          </Text>

          <Text className='waiting-note'>
            我希望怎样解决这件事？
          </Text>

          <Text className='field-label'>
            我的理由
          </Text>

          <Text className='waiting-note'>
            为什么我倾向这个方案？
          </Text>

          <Text className='waiting-note'>
            接受邀请后，
            双方分别进入自己的填写页面。
          </Text>
        </View>

        {/* ========================= */}
        {/* 第三步：共同寻找答案 */}
        {/* ========================= */}

        <View className='decision-card partner-b'>
          <Text className='partner-heading'>
            第三步 · 一起寻找答案
          </Text>

          <Text className='waiting-text'>
            等待双方提交各自的想法
          </Text>

          <Text className='waiting-note'>
            收到双方的方案和理由后，
            系统才会生成共同决策建议。
          </Text>
        </View>

        {/* 页面说明 */}
        <Text className='decision-notice'>
          已接入真实决策邀请列表及接受、拒绝接口。
          双方个人方案的实际提交仍在后续步骤接入。
        </Text>

      </View>
    </View>
  )
}
