import { useRef, useState } from 'react'
import Taro, { useDidShow } from '@tarojs/taro'
import { View, Text, Input, Button } from '@tarojs/components'

import { getMyCouple } from '../../services/couple-api'

import {
  createDecisionInvite,
  getDecisionDetail,
  getDecisionOutcome,
  getMyDecisions,
  getOutcomeReviewSummary,
  respondToDecisionInvitation
} from '../../services/decision-api'

import type {
  DecisionResult,
  DecisionOutcomeResult,
  MyDecisionListItem,
  OutcomeReviewSummary
} from '../../services/decision-api'

import './index.scss'

type RelationshipMode = 'checking' | 'active' | 'paused' | 'unavailable'

type PausedHistorySnapshot = {
  detail: DecisionResult
  outcome: DecisionOutcomeResult | null
  review: OutcomeReviewSummary | null
}

type DecisionProgress = {
  title: string
  explanation: string
  canWrite: boolean
}

// completed 表示有人提交了结果，不代表双方共同认可。
// 仅使用本人有权读取的 reviews 判定认可与异议，不根据决策发起人推断 A/B。
function describeProgress(
  item: MyDecisionListItem,
  review: OutcomeReviewSummary | null | undefined
): DecisionProgress {
  if (item.status === 'completed') {
    if (review === undefined) {
      return { title: '已提交最终选择', explanation: '正在读取双方确认进度…', canWrite: false }
    }
    if (review === null) {
      return { title: '已提交最终选择', explanation: '暂时无法读取双方确认进度，请打开结果页或刷新。', canWrite: false }
    }
    if (review.mutually_confirmed) {
      return { title: '双方已共同认可', explanation: '双方均已认可这份结果，可以打开结果页回顾。', canWrite: false }
    }
    if (review.disputed_count > 0) {
      return { title: '存在不同意见', explanation: '双方尚未达成一致，请打开结果页查看异议与修订状态。', canWrite: false }
    }
    if (review.my_confirmation === null) {
      return { title: '等待我确认', explanation: `目前 ${review.confirmation_count}/2 人认可，请在结果页独立表态。`, canWrite: false }
    }
    return {
      title: '等待另一半确认',
      explanation: `你已回应，目前 ${review.confirmation_count}/2 人认可；等待另一半表态。`,
      canWrite: false
    }
  }
  if (item.invitation_status === null) {
    return { title: '历史决策', explanation: '旧记录没有邀请状态，请先核对后端数据。', canWrite: false }
  }
  if (item.invitation_status === 'declined') {
    return { title: '邀请已婉拒', explanation: '本次邀请没有进入方案填写阶段。', canWrite: false }
  }
  if (item.invitation_status === 'pending') {
    return item.created_by_me
      ? { title: '等待另一半接受', explanation: '邀请已发出；另一半接受后才能填写方案。', canWrite: false }
      : { title: '等待我回应', explanation: '这是另一半邀请你参与的决策，可以在下方接受或婉拒。', canWrite: false }
  }
  if (item.invitation_status !== 'accepted') {
    return { title: '邀请状态待确认', explanation: '请刷新后查看邀请状态，暂不允许填写。', canWrite: false }
  }
  if (item.status === 'recommended' || item.status === 'awaiting_outcome') {
    return {
      title: '建议已生成 · 等待最终选择',
      explanation: '建议已保存在服务器，可以进入建议页查看并讨论最终选择。',
      canWrite: false
    }
  }
  if (item.status !== 'created') {
    return { title: '决策状态待核对', explanation: '当前状态暂时无法识别，请刷新后再操作。', canWrite: false }
  }
  if (item.my_proposal_submitted && item.partner_proposal_submitted) {
    return { title: '双方已提交方案', explanation: '双方都已经填写，可以查看或生成共同决策建议。', canWrite: false }
  }
  if (item.my_proposal_submitted) {
    return { title: '我已填写 · 等待另一半', explanation: '你的方案已保存，正在等待另一半填写。', canWrite: false }
  }
  return {
    title: '轮到我表达想法',
    explanation: item.partner_proposal_submitted
      ? '另一半已经填写，现在可以提交自己的方案和理由。'
      : '邀请已接受，你可以先独立写下自己的想法。',
    canWrite: true
  }
}

// 列表必须保留完整业务状态；行内使用短标签，避免手机上挤成多行。
function compactStatus(item: MyDecisionListItem, progress: DecisionProgress): string {
  if (item.status === 'completed') {
    const labels: Record<string, string> = {
      '双方已共同认可': '双方已认可',
      '等待另一半确认': '待对方确认',
      '等待我确认': '待我确认',
      '存在不同意见': '存在异议',
      '已提交最终选择': '结果已提交'
    }
    return labels[progress.title] || progress.title
  }
  if (item.invitation_status === 'pending') {
    return item.created_by_me ? '等待对方接受' : '待我回应'
  }
  if (item.invitation_status === 'declined') return '邀请已婉拒'
  if (item.status === 'recommended' || item.status === 'awaiting_outcome') return '待最终选择'
  if (item.invitation_status !== 'accepted') return '状态待核对'
  if (item.my_proposal_submitted && item.partner_proposal_submitted) return '待生成建议'
  if (item.my_proposal_submitted) return '等另一半填写'
  return '待我填写'
}

// GET /decisions 的顺序由后端统一决定：
// 有创建时间的记录按时间从新到旧；旧 SQLite 空时间记录按插入顺序从新到旧。
// UUID 是随机标识，绝不能在前端拿来推断创建顺序；尤其不能在分页后再排序。
// 前端只原样接收第一批，后续分页按服务器顺序顺次拼接。

function displayDate(value: string | null): string {
  // created_at 可能不带时区；仅显示服务器提供的日期，避免擅自进行时区转换。
  return value ? value.slice(0, 10) : '日期未知'
}

export default function Decisions() {
  const [relationshipMode, setRelationshipMode] = useState<RelationshipMode>('checking')
  const [pausedHistory, setPausedHistory] = useState<Record<string, PausedHistorySnapshot>>({})
  const [pausedHistoryLoading, setPausedHistoryLoading] = useState<Record<string, boolean>>({})
  const [pausedHistoryError, setPausedHistoryError] = useState<Record<string, string>>({})
  const [topic, setTopic] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [showCreateForm, setShowCreateForm] = useState(false)
  const [showDemo, setShowDemo] = useState(false)
  const [expandedCaseId, setExpandedCaseId] = useState<string | null>(null)

  const [respondingCaseId, setRespondingCaseId] = useState<string | null>(null)
  const respondingLock = useRef(false)
  const [checkingCaseId, setCheckingCaseId] = useState<string | null>(null)

  const [myDecisions, setMyDecisions] = useState<MyDecisionListItem[]>([])
  const [loadingDecisions, setLoadingDecisions] = useState(true)
  const [decisionListError, setDecisionListError] = useState('')
  const [hasMoreDecisions, setHasMoreDecisions] = useState(false)
  const [nextOffset, setNextOffset] = useState<number | null>(null)
  const [loadingMore, setLoadingMore] = useState(false)
  const listRequestVersion = useRef(0)
  // undefined：还在查询；null：读取失败；对象：服务端真实确认摘要。
  const [reviewByCase, setReviewByCase] =
    useState<Record<string, OutcomeReviewSummary | null>>({})

  // 每批最多查询 4 条历史结果，全部为只读 GET；绝不重抽建议或写入确认。
  const loadCompletedReviews = async (items: MyDecisionListItem[], version: number) => {
    const completed = items.filter(item => item.status === 'completed')
    for (let i = 0; i < completed.length; i += 4) {
      if (version !== listRequestVersion.current) return
      const group = completed.slice(i, i + 4)
      const results = await Promise.all(group.map(async item => {
        try {
          const review = await getOutcomeReviewSummary(item.case_id)
          return [item.case_id, review] as const
        } catch {
          return [item.case_id, null] as const
        }
      }))
      if (version !== listRequestVersion.current) return
      setReviewByCase(previous => {
        const next = { ...previous }
        results.forEach(([caseId, review]) => { next[caseId] = review })
        return next
      })
    }
  }

  const loadMyDecisionList = async () => {
    const currentVersion = ++listRequestVersion.current
    // Invalidate old relationship data before async verification; never show stale rows.
    setRelationshipMode('checking')
    setMyDecisions([])
    setHasMoreDecisions(false)
    setNextOffset(null)
    setExpandedCaseId(null)
    setPausedHistory({})
    setPausedHistoryError({})
    setPausedHistoryLoading({})
    setShowCreateForm(false)
    setLoadingDecisions(true)
    setDecisionListError('')
    setReviewByCase({})
    try {
      const current = await getMyCouple()
      if (currentVersion !== listRequestVersion.current) return
      if (current.status !== 'active' && current.status !== 'paused') {
        throw new Error('当前关系不可访问，请刷新后重试')
      }
      const response = await getMyDecisions(20, 0)
      if (!Array.isArray(response.decisions)) throw new Error('决策列表数据格式异常')
      if (currentVersion !== listRequestVersion.current) return
      setRelationshipMode(current.status)
      setMyDecisions(response.decisions)
      setHasMoreDecisions(response.has_more === true)
      setNextOffset(typeof response.next_offset === 'number' ? response.next_offset : null)
      void loadCompletedReviews(response.decisions, currentVersion)
    } catch (error) {
      if (currentVersion !== listRequestVersion.current) return
      setDecisionListError(error instanceof Error ? error.message : '决策列表加载失败')
      setRelationshipMode('unavailable')
      setMyDecisions([])
      setHasMoreDecisions(false)
      setNextOffset(null)
    } finally {
      if (currentVersion === listRequestVersion.current) setLoadingDecisions(false)
    }
  }

  const loadMoreDecisions = async () => {
    if (relationshipMode !== 'active' && relationshipMode !== 'paused') return
    if (loadingDecisions || loadingMore || !hasMoreDecisions || nextOffset === null) return
    const currentVersion = listRequestVersion.current
    setLoadingMore(true)
    try {
      const response = await getMyDecisions(20, nextOffset)
      if (!Array.isArray(response.decisions)) throw new Error('决策列表数据格式异常')
      if (currentVersion !== listRequestVersion.current) return
      setMyDecisions(previous => {
        const seen = new Set(previous.map(item => item.case_id))
        return [...previous, ...response.decisions.filter(item => !seen.has(item.case_id))]
      })
      setHasMoreDecisions(response.has_more === true)
      setNextOffset(typeof response.next_offset === 'number' ? response.next_offset : null)
      void loadCompletedReviews(response.decisions, currentVersion)
    } catch (error) {
      Taro.showToast({
        title: (error instanceof Error ? error.message : '加载更多失败').slice(0, 18),
        icon: 'none'
      })
    } finally {
      setLoadingMore(false)
    }
  }

  useDidShow(() => {
    void loadMyDecisionList()
  })

  const handleCreateDecisionInvite = async () => {
    if (relationshipMode !== 'active' || submitting) return
    const title = topic.trim()
    if (!title) {
      Taro.showToast({ title: '请先填写决策主题', icon: 'none' })
      return
    }
    setSubmitting(true)
    try {
      await createDecisionInvite(title)
      setTopic('')
      setShowCreateForm(false)
      setExpandedCaseId(null)
      Taro.showToast({ title: '邀请已发出', icon: 'success' })
      // 列表 GET 使用后端真实数据；最新创建的邀请将排到第一行。
      void loadMyDecisionList()
    } catch (error) {
      const message = error instanceof Error ? error.message : '创建失败，请稍后重试'
      Taro.showToast({ title: message.slice(0, 18), icon: 'none', duration: 2500 })
    } finally {
      setSubmitting(false)
    }
  }

  // 填写前先向后端核对邀请已经被接受；不根据前端按钮状态推断权限。
  const openRealProposal = async (caseId: string) => {
    if (relationshipMode !== 'active' || checkingCaseId !== null) return
    setCheckingCaseId(caseId)
    try {
      const detail = await getDecisionDetail(caseId)
      if (detail.invitation_status !== 'accepted') {
        Taro.showToast({
          title: (detail.invitation_status === 'pending'
            ? '等待另一半接受邀请'
            : '当前决策暂不能填写').slice(0, 18),
          icon: 'none'
        })
        return
      }
      await Taro.navigateTo({
        url: `/pages/my-proposal/index?caseId=${encodeURIComponent(caseId)}`
      })
    } catch (error) {
      const message = error instanceof Error ? error.message : '无法读取决策，请稍后重试'
      Taro.showToast({ title: message.slice(0, 18), icon: 'none', duration: 2500 })
    } finally {
      setCheckingCaseId(null)
    }
  }

  // 待我回应的邀请也在同一张时间排序列表内；不再在页面下方重复出现。
  const handleRespondToInvitation = async (caseId: string, action: 'accept' | 'decline') => {
    if (relationshipMode !== 'active' || respondingLock.current) return
    respondingLock.current = true
    try {
      if (action === 'decline') {
        const confirmation = await Taro.showModal({
          title: '暂不参与这次决策？',
          content: '确认后，这份邀请将标记为已婉拒。',
          confirmText: '确认',
          cancelText: '返回'
        })
        if (!confirmation.confirm) return
      }
      setRespondingCaseId(caseId)
      const result = await respondToDecisionInvitation(caseId, action)
      const expected = action === 'accept' ? 'accepted' : 'declined'
      if (result.invitation_status !== expected) throw new Error('邀请状态异常，请刷新查看')
      void loadMyDecisionList()
      if (action === 'accept') {
        await Taro.navigateTo({
          url: `/pages/my-proposal/index?caseId=${encodeURIComponent(caseId)}`
        })
      } else {
        Taro.showToast({ title: '已选择暂不参与', icon: 'success' })
      }
    } catch (error) {
      const message = error instanceof Error ? error.message : '操作失败，请稍后重试'
      Taro.showToast({ title: message.slice(0, 18), icon: 'none', duration: 2500 })
      void loadMyDecisionList()
    } finally {
      setRespondingCaseId(null)
      respondingLock.current = false
    }
  }

  const openRecommendation = (caseId: string) => {
    if (relationshipMode !== 'active') return
    void Taro.navigateTo({
      url: `/pages/decision-recommendation/index?caseId=${encodeURIComponent(caseId)}`
    })
  }

  const openOutcome = (caseId: string) => {
    // 已完成结果允许在 Paused 下只读访问；结果页会再次核对当前情侣关系。
    if (relationshipMode !== 'active' && relationshipMode !== 'paused') return
    void Taro.navigateTo({
      url: `/pages/decision-outcome/index?caseId=${encodeURIComponent(caseId)}`
    })
  }

  const showHistory = async (caseId: string) => {
    if (relationshipMode !== 'paused') return
    const version = listRequestVersion.current
    setPausedHistoryLoading(previous => ({ ...previous, [caseId]: true }))
    setPausedHistoryError(previous => ({ ...previous, [caseId]: '' }))
    try {
      const detail = await getDecisionDetail(caseId)
      if (version !== listRequestVersion.current) return
      // Paused: 仅调用后端允许的只读详情/结果/本人反馈。
      // 建议 GET 会返回 409，不应请求后静默当作「无建议」。
      // 可读取的结果若发生网络错误，应提示错误而不是伪装为 null。
      const [outcome, review] = await Promise.all([
        detail.status === 'completed'
          ? getDecisionOutcome(caseId) : Promise.resolve(null),
        detail.status === 'completed'
          ? getOutcomeReviewSummary(caseId) : Promise.resolve(null)
      ])
      if (version !== listRequestVersion.current) return
      setPausedHistory(previous => ({ ...previous, [caseId]: { detail, outcome, review } }))
    } catch (error) {
      if (version !== listRequestVersion.current) return
      setPausedHistoryError(previous => ({
        ...previous, [caseId]: error instanceof Error ? error.message : '历史详情读取失败'
      }))
    } finally {
      if (version === listRequestVersion.current) {
        setPausedHistoryLoading(previous => ({ ...previous, [caseId]: false }))
      }
    }
  }

  const toggleHistory = (caseId: string) => {
    const opening = expandedCaseId !== caseId
    setExpandedCaseId(opening ? caseId : null)
    if (opening && relationshipMode === 'paused' && !pausedHistory[caseId]) {
      void showHistory(caseId)
    }
  }

  const subtleText = { display: 'block' as const, color: '#8591a9', fontSize: '12px', lineHeight: '20px' }

  return (
    <View className='decision-page'>
      <View className='decision-content'>
        <Text className='decision-tag'>OUR DECISION</Text>
        <Text className='decision-title'>我们的共同决策</Text>
        <Text className='decision-subtitle'>最近发起的邀请和决策排在最前面，点击「查看详情」继续处理。</Text>
        {relationshipMode === 'paused' && (
          <Text className='waiting-note'>情侣关系已暂停：仅可查看共同历史与本人反馈，不能提交、编辑或使用爱情银行。</Text>
        )}

        {relationshipMode === 'active' && <Button
          className='decision-button'
          onClick={() => setShowCreateForm(previous => !previous)}
          style={{ marginBottom: '16px' }}
        >
          {showCreateForm ? '收起新决策表单' : '＋ 发起新的共同决策'}
        </Button>}

        {showCreateForm && relationshipMode === 'active' && (
          <View className='decision-card'>
            <Text className='partner-heading'>发起决策邀请</Text>
            <Text className='field-label'>这次想一起决定什么？</Text>
            <Input
              className='decision-input'
              placeholder='例如：这个周末去哪里约会？'
              maxlength={100}
              value={topic}
              onInput={event => setTopic(event.detail.value)}
            />
            <Text className='decision-subtitle'>另一半接受后，两个人再分别填写自己的方案和理由。</Text>
            <Button
              className='decision-button'
              loading={submitting}
              disabled={submitting}
              onClick={() => void handleCreateDecisionInvite()}
            >
              {submitting ? '正在发送邀请…' : '邀请另一半共同决定'}
            </Button>
          </View>
        )}

        {/* 最新的邀请与历史决策统一按创建时间由新到旧排列。 */}
        <View className='decision-card'>
          <Text className='partner-heading'>♡ 我的决策</Text>
          <Text className='waiting-note'>按发起时间排序 · 最新在前。点「查看详情」后可填写、回应邀请或查看结果。</Text>

          {loadingDecisions ? (
            <Text className='waiting-note'>正在加载决策列表…</Text>
          ) : decisionListError ? (
            <View>
              <Text className='waiting-note'>加载失败：{decisionListError}</Text>
              <Button className='decision-button' onClick={() => void loadMyDecisionList()}>重新加载</Button>
            </View>
          ) : myDecisions.length === 0 ? (
            <View>
              <Text className='waiting-text'>还没有共同决策</Text>
              <Text className='waiting-note'>可以从上方「发起新的共同决策」开始。</Text>
            </View>
          ) : (
            <View>
              {/* 紧凑列表表头：名称 / 真实状态 / 查看详情 */}
              <View style={{
                display: 'flex', flexDirection: 'row', alignItems: 'center',
                padding: '11px 6px', backgroundColor: '#f3f5fb', borderRadius: '10px'
              }}>
                <Text style={{ flex: 1, minWidth: 0, color: '#7e8ba5', fontSize: '12px' }}>决策名称</Text>
                <Text style={{ width: '90px', color: '#7e8ba5', fontSize: '12px', textAlign: 'center' }}>当前状态</Text>
                <Text style={{ width: '72px', color: '#7e8ba5', fontSize: '12px', textAlign: 'center' }}>操作</Text>
              </View>

              {myDecisions.map(item => {
                const progress = describeProgress(item, reviewByCase[item.case_id])
                const expanded = expandedCaseId === item.case_id
                const readyForRecommendation = item.invitation_status === 'accepted' &&
                  item.my_proposal_submitted && item.partner_proposal_submitted &&
                  (item.status === 'created' || item.status === 'recommended' || item.status === 'awaiting_outcome')
                const waitingForMyInvitationReply =
                  item.invitation_status === 'pending' && !item.created_by_me

                return (
                  <View key={item.case_id} style={{ borderBottom: '1px solid #edf0f6' }}>
                    <View style={{
                      display: 'flex', flexDirection: 'row', alignItems: 'center',
                      padding: '12px 6px', minHeight: '50px'
                    }}>
                      <View style={{ flex: 1, minWidth: 0, paddingRight: '5px' }}>
                        <Text style={{
                          display: 'block', color: '#34415e', fontSize: '14px',
                          lineHeight: '21px', fontWeight: 'bold', wordBreak: 'break-word'
                        }}>{item.title}</Text>
                        <Text style={{ ...subtleText, marginTop: '3px', fontSize: '11px' }}>
                          {displayDate(item.created_at)}
                        </Text>
                      </View>
                      <Text style={{
                        display: 'block', width: '90px', color:
                          progress.title === '存在不同意见' || waitingForMyInvitationReply
                            ? '#ad5577' : '#647490',
                        fontSize: '12px', lineHeight: '18px', textAlign: 'center'
                      }}>
                        {compactStatus(item, progress)}
                      </Text>
                      <View style={{ width: '72px' }}>
                        <Button
                          size='mini'
                          onClick={() => toggleHistory(item.case_id)}
                          style={{
                            margin: '0', padding: '5px 5px', width: '72px',
                            lineHeight: '23px', fontSize: '12px', borderRadius: '9px',
                            backgroundColor: expanded ? '#e9edf9' : '#edf2ff', color: '#587cc8'
                          }}
                        >
                          {expanded ? '收起' : '查看详情'}
                        </Button>
                      </View>
                    </View>

                    {expanded && (
                      <View style={{
                        backgroundColor: '#f7f8fc', borderRadius: '12px',
                        padding: '14px 12px', margin: '0 2px 12px'
                      }}>
                        <Text style={{ ...subtleText, color: '#65738c', marginBottom: '7px' }}>
                          {item.created_by_me ? '由我发起' : '由另一半发起'} · {progress.title}
                        </Text>
                        <Text style={{ ...subtleText, marginBottom: '10px' }}>{progress.explanation}</Text>
                        {item.invitation_status === 'accepted' && (
                          <Text style={{ ...subtleText, marginBottom: '12px' }}>
                            我的方案：{item.my_proposal_submitted ? '已填写' : '待填写'}
                            {'  '}另一半：{item.partner_proposal_submitted ? '已填写' : '待填写'}
                          </Text>
                        )}

                        {relationshipMode === 'paused' && (
                          <View>
                            {pausedHistoryLoading[item.case_id] && (
                              <Text style={subtleText}>正在加载只读历史详情…</Text>
                            )}
                            {pausedHistoryError[item.case_id] && (
                              <Text style={subtleText}>读取失败：{pausedHistoryError[item.case_id]}</Text>
                            )}
                            {pausedHistory[item.case_id] && (
                              <View>
                                <Text style={subtleText}>方案 A：{pausedHistory[item.case_id].detail.option_a || (pausedHistory[item.case_id].detail.proposals_revealed === false ? '未填写或暂未公开' : '尚未填写')}</Text>
                                <Text style={subtleText}>A 的理由：{pausedHistory[item.case_id].detail.reason_a || '无'}</Text>
                                <Text style={subtleText}>方案 B：{pausedHistory[item.case_id].detail.option_b || (pausedHistory[item.case_id].detail.proposals_revealed === false ? '未填写或暂未公开' : '尚未填写')}</Text>
                                <Text style={subtleText}>B 的理由：{pausedHistory[item.case_id].detail.reason_b || '无'}</Text>
                                {['recommended', 'awaiting_outcome', 'completed'].includes(pausedHistory[item.case_id].detail.status) && (
                                  <Text style={subtleText}>已保存的共同建议在关系暂停期间不可读取。</Text>
                                )}
                                {pausedHistory[item.case_id].outcome && (
                                  <Text style={subtleText}>最终选择：{pausedHistory[item.case_id].outcome?.final_decision || pausedHistory[item.case_id].outcome?.final_choice}</Text>
                                )}
                                {pausedHistory[item.case_id].review && (
                                  <View>
                                    <Text style={subtleText}>已确认人数：{pausedHistory[item.case_id].review?.confirmation_count}/2</Text>
                                    <Text style={subtleText}>我的确认：{pausedHistory[item.case_id].review?.my_confirmation || '尚未确认'}</Text>
                                    <Text style={subtleText}>我的满意度：{pausedHistory[item.case_id].review?.my_feedback?.satisfaction_score ?? '未填写'}</Text>
                                  </View>
                                )}
                              </View>
                            )}
                          </View>
                        )}

                        {relationshipMode === 'active' && waitingForMyInvitationReply && (
                          <View style={{ display: 'flex', flexDirection: 'row', gap: '10px' }}>
                            <Button
                              className='decision-button'
                              style={{ flex: 1, margin: '0', fontSize: '13px' }}
                              loading={respondingCaseId === item.case_id}
                              disabled={respondingCaseId !== null}
                              onClick={() => void handleRespondToInvitation(item.case_id, 'accept')}
                            >接受邀请</Button>
                            <Button
                              style={{
                                flex: 1, margin: '0', borderRadius: '12px',
                                backgroundColor: '#edf0f8', color: '#59647f', fontSize: '13px'
                              }}
                              disabled={respondingCaseId !== null}
                              onClick={() => void handleRespondToInvitation(item.case_id, 'decline')}
                            >暂不参与</Button>
                          </View>
                        )}

                        {relationshipMode === 'active' && progress.canWrite && (
                          <Button
                            className='decision-button'
                            loading={checkingCaseId === item.case_id}
                            disabled={checkingCaseId !== null}
                            onClick={() => void openRealProposal(item.case_id)}
                          >填写我的方案和理由</Button>
                        )}

                        {relationshipMode === 'active' && readyForRecommendation && (
                          <Button className='decision-button' onClick={() => openRecommendation(item.case_id)}>
                            {item.status === 'created' ? '生成共同决策建议' : '查看共同决策建议 / 记录最终选择'}
                          </Button>
                        )}

                        {(relationshipMode === 'active' || relationshipMode === 'paused') && item.status === 'completed' && (
                          <Button className='decision-button' onClick={() => openOutcome(item.case_id)}>
                            {relationshipMode === 'paused' ? '查看完整结果（只读）' : '查看最终结果与双方确认'}
                          </Button>
                        )}
                      </View>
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
                  {loadingMore ? '正在加载…' : '加载更多历史决策'}
                </Button>
              )}
            </View>
          )}

          {!loadingDecisions && !decisionListError && (
            <Button
              onClick={() => void loadMyDecisionList()}
              style={{
                marginTop: '16px', backgroundColor: '#edf0f8', color: '#59647f',
                borderRadius: '12px'
              }}
            >刷新我的决策</Button>
          )}
        </View>

        {/* 原有演示页面入口保留，但默认收起，避免在真实决策下方堆叠大量说明。 */}
        {relationshipMode === 'active' && <View className='decision-card'>
          <Button
            onClick={() => setShowDemo(previous => !previous)}
            style={{ backgroundColor: '#edf0f8', color: '#59647f', borderRadius: '12px' }}
          >
            {showDemo ? '收起演示入口' : '开发演示与使用说明（可选）'}
          </Button>
          {showDemo && (
            <View>
              <View style={{ padding: '14px 0' }} onClick={() => void Taro.navigateTo({ url: '/pages/decision-invite/index' })}>
                <Text className='field-label'>预览收到的邀请（演示） →</Text>
                <Text style={subtleText}>仅供查看，不能代替另一半接受真实邀请。</Text>
              </View>
              <View style={{ padding: '14px 0' }} onClick={() => void Taro.navigateTo({ url: '/pages/my-proposal/index' })}>
                <Text className='field-label'>预览填写我的方案和理由（演示） →</Text>
                <Text style={subtleText}>演示页面不会保存真实方案。</Text>
              </View>
              <Text style={subtleText}>真实流程：发起邀请 → 双方独立填写 → 生成建议 → 双方确认 → 爱情银行。</Text>
            </View>
          )}
        </View>}
      </View>
    </View>
  )
}
