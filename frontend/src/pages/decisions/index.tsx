import { useRef, useState } from 'react'
import Taro, { useDidShow } from '@tarojs/taro'
import { View, Text, Input, Button } from '@tarojs/components'

import {
  createDecisionInvite,
  getDecisionDetail,
  getMyDecisions,
  getPendingDecisionInvitations,
  respondToDecisionInvitation
} from '../../services/decision-api'

import type {
  DecisionInviteResult,
  DecisionResult,
  MyDecisionListItem
} from '../../services/decision-api'

import './index.scss'

type RecentAcceptedDecision = {
  case_id: string
  title: string
}

type DecisionProgress = {
  title: string
  explanation: string
  canWrite: boolean
}

// 仅根据后端返回的状态确定入口，不根据“谁发起”推断 A / B。
function describeProgress(item: MyDecisionListItem): DecisionProgress {
  if (item.status === 'completed') {
    return { title: '已完成', explanation: '这次共同决策已经结束，结果回顾页面待接入。', canWrite: false }
  }
  if (item.invitation_status === null) {
    return { title: '历史决策', explanation: '旧记录没有邀请状态，不能当作已接受处理。', canWrite: false }
  }
  if (item.invitation_status === 'declined') {
    return { title: '邀请已婉拒', explanation: '本次邀请没有进入方案填写阶段。', canWrite: false }
  }
  if (item.invitation_status === 'pending') {
    return item.created_by_me
      ? { title: '等待另一半接受', explanation: '另一半接受后，才能填写方案和理由。', canWrite: false }
      : { title: '等待我回应', explanation: '请在下方「收到的决策邀请」中接受或拒绝。', canWrite: false }
  }
  if (item.invitation_status !== 'accepted') {
    return { title: '邀请状态待确认', explanation: '请刷新后查看，暂不允许填写。', canWrite: false }
  }
  if (item.status === 'recommended' || item.status === 'awaiting_outcome') {
    return { title: '已进入共同决策阶段', explanation: '建议或结果查看入口将在后续接入。', canWrite: false }
  }
  if (item.my_proposal_submitted && item.partner_proposal_submitted) {
    return { title: '双方已经表达想法', explanation: '两个人都已填写，等待进入共同决策建议阶段。', canWrite: false }
  }
  if (item.my_proposal_submitted) {
    return { title: '我已填写 · 等待另一半', explanation: '你的方案已保存在服务器，等待另一半填写。', canWrite: false }
  }
  return {
    title: '轮到我表达想法',
    explanation: item.partner_proposal_submitted
      ? '另一半已填写，现在可以填写你的方案和理由。'
      : '邀请已接受，你可以先独立写下自己的想法。',
    canWrite: true
  }
}

export default function Decisions() {
  const [topic, setTopic] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [createdDecision, setCreatedDecision] =
    useState<DecisionInviteResult | null>(null)

  const [pendingInvitations, setPendingInvitations] =
    useState<DecisionResult[]>([])
  const [loadingInvites, setLoadingInvites] = useState(true)
  const [inviteError, setInviteError] = useState('')

  const [respondingCaseId, setRespondingCaseId] =
    useState<string | null>(null)
  const respondingLock = useRef(false)

  // 仅用于本次页面会话的返回入口；真实权限仍由后端验证。
  const [recentAccepted, setRecentAccepted] =
    useState<RecentAcceptedDecision | null>(null)
  const [checkingCaseId, setCheckingCaseId] =
    useState<string | null>(null)

  // 从服务器加载的全部决策摘要。重新打开小程序后仍可找回。
  const [myDecisions, setMyDecisions] = useState<MyDecisionListItem[]>([])
  const [loadingDecisions, setLoadingDecisions] = useState(true)
  const [decisionListError, setDecisionListError] = useState('')
  const [hasMoreDecisions, setHasMoreDecisions] = useState(false)
  const [nextOffset, setNextOffset] = useState<number | null>(null)
  const [loadingMore, setLoadingMore] = useState(false)
  const listRequestVersion = useRef(0)

  const loadMyDecisionList = async () => {
    const currentVersion = ++listRequestVersion.current
    setLoadingDecisions(true)
    setDecisionListError('')
    try {
      const response = await getMyDecisions(20, 0)
      if (!Array.isArray(response.decisions)) {
        throw new Error('决策列表数据格式异常')
      }
      if (currentVersion !== listRequestVersion.current) return
      setMyDecisions(response.decisions)
      setHasMoreDecisions(response.has_more === true)
      setNextOffset(typeof response.next_offset === 'number' ? response.next_offset : null)
    } catch (error) {
      if (currentVersion !== listRequestVersion.current) return
      const message = error instanceof Error ? error.message : '决策列表加载失败'
      setDecisionListError(message)
      setMyDecisions([])
      setHasMoreDecisions(false)
      setNextOffset(null)
    } finally {
      if (currentVersion === listRequestVersion.current) {
        setLoadingDecisions(false)
      }
    }
  }

  const loadMoreDecisions = async () => {
    if (loadingDecisions || loadingMore || !hasMoreDecisions || nextOffset === null) return
    const currentVersion = listRequestVersion.current
    setLoadingMore(true)
    try {
      const response = await getMyDecisions(20, nextOffset)
      if (!Array.isArray(response.decisions)) {
        throw new Error('决策列表数据格式异常')
      }
      if (currentVersion !== listRequestVersion.current) return
      setMyDecisions(previous => {
        const known = new Set(previous.map(item => item.case_id))
        return [...previous, ...response.decisions.filter(item => !known.has(item.case_id))]
      })
      setHasMoreDecisions(response.has_more === true)
      setNextOffset(typeof response.next_offset === 'number' ? response.next_offset : null)
    } catch (error) {
      if (currentVersion !== listRequestVersion.current) return
      const message = error instanceof Error ? error.message : '加载更多失败，请重试'
      Taro.showToast({ title: message.slice(0, 18), icon: 'none' })
    } finally {
      setLoadingMore(false)
    }
  }

  // 每次进入“决策”时读取真实邀请列表。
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
      const message = error instanceof Error
        ? error.message
        : '查询邀请失败，请稍后重试'
      setPendingInvitations([])
      setInviteError(message)
    } finally {
      setLoadingInvites(false)
    }
  }

  useDidShow(() => {
    void loadPendingInvitations()
    void loadMyDecisionList()
  })

  const handleCreateDecisionInvite = async () => {
    if (submitting) return
    const title = topic.trim()
    if (!title) {
      Taro.showToast({ title: '请先填写决策主题', icon: 'none' })
      return
    }

    setSubmitting(true)
    try {
      const result = await createDecisionInvite(title)
      setCreatedDecision(result)
      setTopic('')
      Taro.showToast({ title: '决策邀请已创建', icon: 'success' })
      void loadMyDecisionList()
    } catch (error) {
      const message = error instanceof Error
        ? error.message
        : '创建失败，请稍后重试'
      Taro.showToast({
        title: (message === '没有已绑定的情侣关系'
          ? '请先完成情侣绑定'
          : message).slice(0, 18),
        icon: 'none',
        duration: 2500
      })
    } finally {
      setSubmitting(false)
    }
  }

  // 打开真实填写页之前，从后端重新验证决策已被接受。
  // 绝不使用本地按钮状态代替后端确认。
  const openRealProposal = async (caseId: string) => {
    if (checkingCaseId !== null) return
    setCheckingCaseId(caseId)
    try {
      const detail = await getDecisionDetail(caseId)

      if (createdDecision?.case_id === caseId) {
        setCreatedDecision({
          case_id: detail.case_id,
          title: detail.title,
          invitation_status: detail.invitation_status || ''
        })
      }

      if (detail.invitation_status !== 'accepted') {
        const message = detail.invitation_status === 'pending'
          ? '等待另一半接受邀请'
          : detail.invitation_status === 'declined'
            ? '另一半暂不参与本次决策'
            : '当前决策尚不能填写'
        Taro.showToast({ title: message, icon: 'none' })
        return
      }

      await Taro.navigateTo({
        url: `/pages/my-proposal/index?caseId=${encodeURIComponent(caseId)}`
      })
    } catch (error) {
      const message = error instanceof Error
        ? error.message
        : '无法读取决策，请稍后重试'
      Taro.showToast({
        title: message.slice(0, 18),
        icon: 'none',
        duration: 2500
      })
    } finally {
      setCheckingCaseId(null)
    }
  }

  const handleRespondToInvitation = async (
    caseId: string,
    action: 'accept' | 'decline'
  ) => {
    if (respondingLock.current) return
    respondingLock.current = true

    try {
      if (action === 'decline') {
        const confirmation = await Taro.showModal({
          title: '暂不参与这次决策？',
          content: '确认后，这份邀请将不再出现在待处理列表中。',
          confirmText: '确认',
          cancelText: '返回'
        })
        if (!confirmation.confirm) return
      }

      setRespondingCaseId(caseId)
      const result = await respondToDecisionInvitation(caseId, action)
      const expected = action === 'accept' ? 'accepted' : 'declined'
      if (result.invitation_status !== expected) {
        throw new Error('邀请状态异常，请刷新后查看')
      }

      if (action === 'accept') {
        const invitation = pendingInvitations.find(
          item => item.case_id === caseId
        )
        setRecentAccepted({
          case_id: caseId,
          title: invitation?.title || '已接受的决策'
        })
      } else {
        Taro.showToast({ title: '已选择暂不参与', icon: 'success' })
      }

      // 页面返回时会再次从服务器刷新；这里也主动更新一次。
      void loadPendingInvitations()
      void loadMyDecisionList()

      if (action === 'accept') {
        // 收到后端 accepted 后才进入真实填写页。
        await Taro.navigateTo({
          url: `/pages/my-proposal/index?caseId=${encodeURIComponent(caseId)}`
        })
      }
    } catch (error) {
      const message = error instanceof Error
        ? error.message
        : '操作失败，请稍后重试'
      Taro.showToast({
        title: message.slice(0, 18),
        icon: 'none',
        duration: 2500
      })
    } finally {
      setRespondingCaseId(null)
      respondingLock.current = false
    }
  }

  const previewInvitation = () => {
    Taro.navigateTo({ url: '/pages/decision-invite/index' })
  }

  const previewProposal = () => {
    // 没有 caseId，保留只读后端的演示模式，不会提交真实方案。
    Taro.navigateTo({ url: '/pages/my-proposal/index' })
  }

  return (
    <View className='decision-page'>
      <View className='decision-content'>
        <Text className='decision-tag'>OUR DECISION</Text>
        <Text className='decision-title'>开启一次共同决策</Text>
        <Text className='decision-subtitle'>
          先提出想要一起决定的事情，再邀请另一半加入讨论。
        </Text>

        {/* 创建新邀请 */}
        <View className='decision-card'>
          <Text className='partner-heading'>第一步 · 发起决策邀请</Text>
          <Text className='field-label'>这次想一起决定什么？</Text>
          <Input
            className='decision-input'
            placeholder='例如：这个周末去哪里约会？'
            maxlength={100}
            value={topic}
            onInput={event => setTopic(event.detail.value)}
          />
          <Text className='decision-subtitle'>
            另一半接受邀请后，两个人再分别填写自己的方案和理由。
          </Text>
          <Button
            className='decision-button'
            loading={submitting}
            disabled={submitting}
            onClick={() => void handleCreateDecisionInvite()}
          >
            {submitting ? '正在发送邀请...' : '邀请另一半共同决定'}
          </Button>
        </View>

        {/* 发起人：本次会话中刚创建的真实决策 */}
        {createdDecision && (
          <View className='decision-card'>
            <Text className='partner-heading'>♡ 我发起的决策</Text>
            <Text className='field-label'>{createdDecision.title}</Text>
            <Text className='waiting-note'>
              {createdDecision.invitation_status === 'pending'
                ? '等待另一半接受邀请。'
                : createdDecision.invitation_status === 'accepted'
                  ? '另一半已接受，可以填写你的想法。'
                  : createdDecision.invitation_status === 'declined'
                    ? '另一半暂不参与本次决策。'
                    : '点击下方按钮查询最新邀请状态。'}
            </Text>
            <Button
              className='decision-button'
              loading={checkingCaseId === createdDecision.case_id}
              disabled={checkingCaseId !== null}
              onClick={() => void openRealProposal(createdDecision.case_id)}
            >
              查看邀请状态 / 填写我的方案
            </Button>
            <Text className='waiting-note'>
              只有后端确认另一半已接受后，才能进入真实填写页面。
            </Text>
          </View>
        )}

        {/* 真实决策列表：每次回到此 Tab 都从 FastAPI 读取，不依赖当前页面会话。 */}
        <View className='decision-card'>
          <Text className='partner-heading'>♡ 我的决策</Text>
          <Text className='waiting-note'>
            这里展示你们曾经发起、接受或完成的共同决策。
          </Text>

          {loadingDecisions ? (
            <Text className='waiting-note'>正在加载我的决策…</Text>
          ) : decisionListError ? (
            <>
              <Text className='waiting-note'>
                加载失败：{decisionListError}
              </Text>
              <Button
                className='decision-button'
                onClick={() => void loadMyDecisionList()}
              >
                重新加载我的决策
              </Button>
            </>
          ) : myDecisions.length === 0 ? (
            <>
              <Text className='waiting-text'>还没有共同决策</Text>
              <Text className='waiting-note'>
                当你们建立情侣关系并开始共同决策后，记录会保存在这里。
              </Text>
            </>
          ) : (
            <>
              {myDecisions.map(item => {
                const progress = describeProgress(item)
                return (
                  <View
                    key={item.case_id}
                    style={{ padding: '20px 0', borderBottom: '1px solid #e8eaf2' }}
                  >
                    <Text className='field-label'>{item.title}</Text>
                    <Text className='waiting-note'>
                      {item.created_by_me ? '由我发起' : '由另一半发起'} · {progress.title}
                    </Text>
                    <Text className='waiting-note'>
                      {progress.explanation}
                    </Text>
                    {item.invitation_status === 'accepted' && (
                      <Text className='waiting-note'>
                        我的方案：{item.my_proposal_submitted ? '已填写' : '待填写'}
                        {'  '}另一半：{item.partner_proposal_submitted ? '已填写' : '待填写'}
                      </Text>
                    )}
                    {progress.canWrite && (
                      <Button
                        className='decision-button'
                        loading={checkingCaseId === item.case_id}
                        disabled={checkingCaseId !== null}
                        onClick={() => void openRealProposal(item.case_id)}
                      >
                        填写我的方案和理由
                      </Button>
                    )}
                    {item.invitation_status === 'accepted' &&
                      item.my_proposal_submitted &&
                      item.partner_proposal_submitted && (
                        <Button
                          className='decision-button'
                          onClick={() => {
                            void Taro.navigateTo({
                              url: `/pages/decision-recommendation/index?caseId=${encodeURIComponent(item.case_id)}`
                            })
                          }}
                        >
                          查看 / 生成共同决策建议
                        </Button>
                      )}
                  </View>
                )
              })}
              {hasMoreDecisions && nextOffset !== null && (
                <Button
                  className='decision-button'
                  loading={loadingMore}
                  disabled={loadingMore || loadingDecisions}
                  onClick={() => void loadMoreDecisions()}
                >
                  {loadingMore ? '正在加载…' : '加载更多决策'}
                </Button>
              )}
            </>
          )}

          {!loadingDecisions && !decisionListError && (
            <Button
              style={{
                marginTop: '16px',
                borderRadius: '12px',
                backgroundColor: '#f0f2fa',
                color: '#59647f'
              }}
              onClick={() => void loadMyDecisionList()}
            >
              刷新我的决策
            </Button>
          )}
        </View>

        {/* 接收者：真实待处理邀请 */}
        <View className='decision-card'>
          <Text className='partner-heading'>♡ 收到的决策邀请</Text>
          {loadingInvites ? (
            <Text className='waiting-note'>正在查询收到的邀请…</Text>
          ) : inviteError ? (
            <>
              <Text className='waiting-note'>
                邀请加载失败：{inviteError}
              </Text>
              <Button
                className='decision-button'
                onClick={() => void loadPendingInvitations()}
              >
                重新加载邀请
              </Button>
            </>
          ) : pendingInvitations.length === 0 ? (
            <>
              <Text className='waiting-text'>暂时没有收到新的邀请</Text>
              <Text className='waiting-note'>
                当另一半邀请你共同做决定时，邀请会出现在这里。
              </Text>
            </>
          ) : (
            <>
              {pendingInvitations.map(invitation => (
                <View
                  key={invitation.case_id}
                  style={{
                    padding: '20px 0',
                    borderBottom: '1px solid #e8eaf2'
                  }}
                >
                  <Text className='field-label'>{invitation.title}</Text>
                  <Text className='waiting-note'>
                    来自另一半 · 等待你回应
                  </Text>
                  {invitation.description ? (
                    <Text className='waiting-note'>
                      {invitation.description}
                    </Text>
                  ) : null}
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
                      style={{ flex: 1, margin: '0', fontSize: '14px' }}
                      loading={respondingCaseId === invitation.case_id}
                      disabled={respondingCaseId !== null}
                      onClick={() => void handleRespondToInvitation(
                        invitation.case_id,
                        'accept'
                      )}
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
                      disabled={respondingCaseId !== null}
                      onClick={() => void handleRespondToInvitation(
                        invitation.case_id,
                        'decline'
                      )}
                    >
                      暂不参与
                    </Button>
                  </View>
                </View>
              ))}
            </>
          )}
        </View>

        {/* 接收者：本次页面会话中最近接受的真实邀请 */}
        {recentAccepted && (
          <View className='decision-card'>
            <Text className='partner-heading'>♡ 已接受的邀请</Text>
            <Text className='field-label'>{recentAccepted.title}</Text>
            <Button
              className='decision-button'
              loading={checkingCaseId === recentAccepted.case_id}
              disabled={checkingCaseId !== null}
              onClick={() => void openRealProposal(recentAccepted.case_id)}
            >
              继续填写我的方案和理由
            </Button>
          </View>
        )}

        {/* 以下两个入口仅供演示，不发送真实请求 */}
        <View className='decision-card' onClick={previewInvitation}>
          <Text className='field-label'>
            预览收到的邀请（演示） →
          </Text>
          <Text className='waiting-note'>
            点击查看另一半收到邀请后的页面，仅供测试。
          </Text>
        </View>

        <View className='decision-card' onClick={previewProposal}>
          <Text className='field-label'>
            预览填写我的方案和理由（演示） →
          </Text>
          <Text className='waiting-note'>
            查看双方接受邀请后，各自在自己账号中填写想法的页面。
          </Text>
        </View>

        <View className='decision-card partner-a'>
          <Text className='partner-heading'>第二步 · 各自表达想法</Text>
          <Text className='field-label'>我的方案</Text>
          <Text className='waiting-note'>我希望怎样解决这件事？</Text>
          <Text className='field-label'>我的理由</Text>
          <Text className='waiting-note'>为什么我倾向这个方案？</Text>
          <Text className='waiting-note'>
            接受邀请后，双方分别进入自己的填写页面。
          </Text>
        </View>

        <View className='decision-card partner-b'>
          <Text className='partner-heading'>第三步 · 一起寻找答案</Text>
          <Text className='waiting-text'>等待双方提交各自的想法</Text>
          <Text className='waiting-note'>
            收到双方的方案和理由后，系统才会生成共同决策建议。
          </Text>
        </View>

        <Text className='decision-notice'>
          我的决策列表来自服务器。真实方案由本人独立填写；演示页面不会保存。
        </Text>
      </View>
    </View>
  )
}
