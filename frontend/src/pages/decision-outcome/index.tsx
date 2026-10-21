import { useRef, useState } from 'react'
import Taro, { useDidShow, useRouter } from '@tarojs/taro'
import { View, Text, Button, Textarea } from '@tarojs/components'
import { getAuthSession } from '../../services/auth-session'

import {
  getDecisionDetail,
  getDecisionOutcome,
  getOutcomeReviewSummary,
  submitDecisionOutcome,
  submitMyOutcomeConfirmation,
  submitMyOutcomeFeedback,
  reviseDecisionOutcome
} from '../../services/decision-api'

import type {
  DecisionResult,
  DecisionOutcomeResult,
  FinalChoice,
  OutcomeConfirmation,
  OutcomeReviewSummary,
  RepeatIntent
} from '../../services/decision-api'

// 注意：后端的 completed 仅表示“结果已上报”，不代表双方已经同意。
// 只有 ReviewSummary.mutually_confirmed 才能表示双方共同认可。
const choices: { value: FinalChoice; label: string; hint: string }[] = [
  { value: 'option_a', label: '采用方案 A', hint: '共同采用 A 提出的方案' },
  { value: 'option_b', label: '采用方案 B', hint: '共同采用 B 提出的方案' },
  { value: 'other', label: '我们有一个新方案', hint: '记录两个人商量出的其他选择' },
  { value: 'undecided', label: '暂时不决定', hint: '保留讨论空间，不强行作出选择' }
]

function outcomeText(outcome: DecisionOutcomeResult): string {
  if (outcome.final_choice === 'undecided') {
    return '暂时没有达成最终选择，准备继续讨论。'
  }
  return outcome.final_decision || '结果内容暂时不可用'
}

function statusText(review: OutcomeReviewSummary): string {
  if (review.mutually_confirmed) return '双方已共同认可'
  if (review.disputed_count > 0) return '存在不同意见，需要继续讨论'
  return `等待双方确认（${review.confirmation_count}/2）`
}

export default function DecisionOutcomePage() {
  const router = useRouter()
  const caseId = typeof router.params.caseId === 'string' ? router.params.caseId : ''

  const [decision, setDecision] = useState<DecisionResult | null>(null)
  const [outcome, setOutcome] = useState<DecisionOutcomeResult | null>(null)
  const [review, setReview] = useState<OutcomeReviewSummary | null>(null)
  const [loading, setLoading] = useState(true)
  const [loadingError, setLoadingError] = useState('')
  const [choice, setChoice] = useState<FinalChoice>('undecided')
  const [otherDetail, setOtherDetail] = useState('')
  const [submittingOutcome, setSubmittingOutcome] = useState(false)
  const [submittingConfirmation, setSubmittingConfirmation] = useState(false)
  const [showRevisionForm, setShowRevisionForm] = useState(false)
  const [revisionChoice, setRevisionChoice] = useState<FinalChoice | null>(null)
  const [revisionDetail, setRevisionDetail] = useState('')
  const [revisionReason, setRevisionReason] = useState('')
  const [revising, setRevising] = useState(false)
  const [feedbackScore, setFeedbackScore] = useState<number | null>(null)
  const [feedbackRepeat, setFeedbackRepeat] = useState<RepeatIntent | null>(null)
  const [feedbackResolved, setFeedbackResolved] = useState<boolean | null>(null)
  const [submittingFeedback, setSubmittingFeedback] = useState(false)
  const writeLock = useRef(false)
  const requestVersion = useRef(0)

  const readPage = async () => {
    const version = ++requestVersion.current
    setLoading(true)
    setLoadingError('')
    setDecision(null)
    setOutcome(null)
    setReview(null)

    if (!caseId) {
      setLoadingError('缺少决策编号，请从「我的决策」重新进入')
      setLoading(false)
      return
    }

    try {
      const detail = await getDecisionDetail(caseId)
      if (version !== requestVersion.current) return
      setDecision(detail)

      // 避免把“还没有上报结果”的 404 误当作网络错误。
      if (detail.status === 'completed') {
        const savedOutcome = await getDecisionOutcome(caseId)
        if (version !== requestVersion.current) return
        const savedReview = await getOutcomeReviewSummary(caseId)
        if (version !== requestVersion.current) return
        setOutcome(savedOutcome)
        setReview(savedReview)
      }
    } catch (error) {
      if (version !== requestVersion.current) return
      setLoadingError(error instanceof Error ? error.message : '读取最终决定失败，请稍后重试')
    } finally {
      if (version === requestVersion.current) setLoading(false)
    }
  }

  useDidShow(() => {
    void readPage()
  })

  const canPropose = decision !== null &&
    (decision.status === 'recommended' || decision.status === 'awaiting_outcome') &&
    decision.invitation_status === 'accepted' &&
    !outcome

  const proposeOutcome = async () => {
    if (!canPropose || !caseId || writeLock.current) return
    const cleanDetail = otherDetail.trim()
    if (choice === 'other' && !cleanDetail) {
      Taro.showToast({ title: '请填写共同提出的新方案', icon: 'none' })
      return
    }
    if (choice === 'other' && cleanDetail.length > 2000) {
      Taro.showToast({ title: '新方案不能超过2000字', icon: 'none' })
      return
    }

    // 一次明确的「提交」点击 = 保存结果 + 记录提交者本人认可。
    // 后端仍分别鉴权两次请求，不会代替另一半表达意见。
    writeLock.current = true
    setSubmittingOutcome(true)
    let outcomeSaved = false
    try {
      // 第一步：只保存一次结果，失败时绝不自动重复 POST。
      await submitDecisionOutcome(caseId, choice, choice === 'other' ? cleanDetail : '')
      outcomeSaved = true

      // 第二步：自动记录此次明确提交者的确认，无需再次点击「我认可」。
      // 两次请求不是同一个数据库事务；若确认失败，页面提供单独补记入口。
      await submitMyOutcomeConfirmation(caseId, 'confirmed')
      Taro.showToast({ title: '已记录你的选择（1/2）', icon: 'none' })
      await readPage()
    } catch (error) {
      // 先 GET 对照实际状态，避免超时但服务端已写入导致重复提交。
      await readPage()
      const message = error instanceof Error ? error.message : '网络异常，请检查当前状态'
      if (outcomeSaved) {
        await Taro.showModal({
          title: '结果已保存，请检查确认进度',
          content: `结果已提交，但你的认可是否成功保存尚不确定。请查看刷新后的「我的状态」；如显示「尚未回应」，点击「补记我的认可」即可，不要再次提交结果。详情：${message}`,
          showCancel: false
        })
      } else {
        await Taro.showModal({
          title: '请检查结果状态',
          content: `本次提交未获得成功响应，已尝试刷新确认服务端状态；不要连续重试。详情：${message}`,
          showCancel: false
        })
      }
    } finally {
      writeLock.current = false
      setSubmittingOutcome(false)
    }
  }

  const confirmForMyself = async (answer: OutcomeConfirmation) => {
    if (!caseId || !outcome || !review || review.my_confirmation !== null ||
      review.mutually_confirmed || writeLock.current) return

    // 用户点击本人「认可」或「有异议」即视为明确表态，不再弹出第二次确认。
    const agreeing = answer === 'confirmed'
    writeLock.current = true
    setSubmittingConfirmation(true)
    try {
      const updated = await submitMyOutcomeConfirmation(caseId, answer)
      setReview(updated)
      Taro.showToast({ title: agreeing ? '已记录你的确认' : '已记录你的不同意见', icon: 'none' })
    } catch (error) {
      const message = error instanceof Error ? error.message : '确认失败，请先刷新'
      await Taro.showModal({ title: '请检查确认状态', content: message, showCancel: false })
      await readPage()
    } finally {
      writeLock.current = false
      setSubmittingConfirmation(false)
    }
  }

  // 异议修订仅允许原结果提出者操作：必须选一个不同的新结果并填写原因。
  // 修订与本人确认是两个独立请求，网络失败后不得盲目重发写入。
  const submitRevision = async () => {
    if (!caseId || !outcome || !review || !isReporter ||
      review.disputed_count === 0 || review.mutually_confirmed ||
      !revisionChoice || writeLock.current) return

    const reason = revisionReason.trim()
    const detail = revisionDetail.trim()
    if (!reason || reason.length > 1000) {
      Taro.showToast({ title: '请填写1至1000字的修改原因', icon: 'none' })
      return
    }
    if (revisionChoice === 'other' && !detail) {
      Taro.showToast({ title: '请填写新的共同方案', icon: 'none' })
      return
    }
    if (revisionChoice === 'other' && detail.length > 2000) {
      Taro.showToast({ title: '新方案不能超过2000字', icon: 'none' })
      return
    }

    const candidate = revisionChoice === 'option_a' ? (decision ? decision.option_a : null)
      : revisionChoice === 'option_b' ? (decision ? decision.option_b : null)
        : revisionChoice === 'other' ? detail : null
    if (revisionChoice === outcome.final_choice &&
      candidate === outcome.final_decision) {
      Taro.showToast({ title: '新结果必须与上一版不同', icon: 'none' })
      return
    }

    writeLock.current = true
    setRevising(true)
    let revisionSaved = false
    try {
      // 后端依据 expected_revision 阻止旧页面覆盖更新后的结果。
      await reviseDecisionOutcome(
        caseId, outcome.outcome_revision, revisionChoice, reason,
        revisionChoice === 'other' ? detail : ''
      )
      revisionSaved = true

      // 与原先的简化版一致：本人明确提交修订，也计入本人对新版本的确认。
      // 但另一半的意见绝不能沿用旧版本，两人都需要对新版本表态。
      await submitMyOutcomeConfirmation(caseId, 'confirmed')
      setShowRevisionForm(false)
      setRevisionChoice(null)
      setRevisionReason('')
      setRevisionDetail('')
      await readPage()
      Taro.showToast({ title: '新版本已保存，等待另一半回应', icon: 'none' })
    } catch (error) {
      // 不自动重试 POST：先 GET 以避免版本已更新而重复修订。
      await readPage()
      setShowRevisionForm(false)
      const message = error instanceof Error ? error.message : '网络异常，请刷新状态'
      await Taro.showModal({
        title: revisionSaved ? '修订已保存，请核对确认状态' : '请先核对当前结果版本',
        content: revisionSaved
          ? `结果已产生新版本，但你的认可是否成功保存仍需确认。刷新后如显示「尚未回应」，点击「补记我的认可」。详情：${message}`
          : `未收到修订成功响应，已尝试刷新服务器数据，请不要连续重试。详情：${message}`,
        showCancel: false
      })
    } finally {
      writeLock.current = false
      setRevising(false)
    }
  }

  // 本人的主观反馈只在双方已共同认可后提交。
  // 发送失败时先读服务器状态，防止响应丢失而重复写入。
  const saveMyFeedback = async () => {
    if (!caseId || !outcome || !review || !review.mutually_confirmed ||
      review.my_feedback !== null || feedbackScore === null || writeLock.current) return

    writeLock.current = true
    setSubmittingFeedback(true)
    try {
      const updated = await submitMyOutcomeFeedback(
        caseId, feedbackScore, feedbackRepeat, feedbackResolved
      )
      setReview(updated)
      Taro.showToast({ title: '个人反馈已保存', icon: 'success' })
    } catch (error) {
      await readPage()
      const message = error instanceof Error ? error.message : '请检查反馈是否已保存'
      await Taro.showModal({
        title: '请检查反馈状态',
        content: `已重新读取服务器状态。若显示「我的反馈已保存」，请勿重复提交。详情：${message}`,
        showCancel: false
      })
    } finally {
      writeLock.current = false
      setSubmittingFeedback(false)
    }
  }

  // 老案例或短暂断网的情况：提交者的结果已保存但本人还未计入确认。
  const session = getAuthSession()
  const isReporter = outcome !== null && session !== null &&
    session.userId === outcome.reported_by

  const card = {
    backgroundColor: '#ffffff', borderRadius: '18px', padding: '22px 18px', marginBottom: '18px'
  }
  const muted = { display: 'block' as const, color: '#77849d', fontSize: '13px', lineHeight: '23px' }
  const title = { display: 'block' as const, color: '#34415e', fontSize: '17px', fontWeight: 'bold' as const, marginBottom: '12px' }
  const primaryButton = { backgroundColor: '#7e9de7', color: '#ffffff', borderRadius: '14px', marginTop: '14px' }

  return (
    <View style={{ minHeight: '100vh', backgroundColor: '#f7f8fc', padding: '28px 20px', boxSizing: 'border-box' }}>
      <Text style={{ display: 'block', color: '#8da0c0', letterSpacing: '2px', fontSize: '11px', marginBottom: '8px' }}>
        OUR OUTCOME
      </Text>
      <Text style={{ display: 'block', color: '#34415e', fontSize: '24px', fontWeight: 'bold', marginBottom: '8px' }}>
        我们的最终决定 ♡
      </Text>
      <Text style={{ ...muted, marginBottom: '24px' }}>
        不是判断谁赢谁输，而是记录双方一起认可的选择。
      </Text>

      {loading ? (
        <View style={card}><Text style={muted}>正在读取决策结果…</Text></View>
      ) : loadingError ? (
        <View style={card}>
          <Text style={{ ...muted, color: '#b3566e', marginBottom: '12px' }}>加载失败：{loadingError}</Text>
          <Button onClick={() => void readPage()}>重新加载</Button>
        </View>
      ) : decision ? (
        <>
          <View style={card}>
            <Text style={{ ...muted, marginBottom: '6px' }}>本次共同决策</Text>
            <Text style={{ ...title, fontSize: '20px' }}>{decision.title}</Text>
            <Text style={muted}>提交一次最终选择，就计入你本人的确认；另一半需要独立表态。</Text>
          </View>

          {canPropose ? (
            <View style={card}>
              <Text style={title}>记录我们的最终选择</Text>
              <Text style={{ ...muted, marginBottom: '12px' }}>请先与另一半讨论好，再选择并提交。提交后直接计入你的确认（1/2）。</Text>
              {choices.map(item => (
                <Button
                  key={item.value}
                  disabled={submittingOutcome}
                  onClick={() => setChoice(item.value)}
                  style={{
                    textAlign: 'left', margin: '0 0 10px', padding: '10px 14px',
                    backgroundColor: choice === item.value ? '#e5eafb' : '#f7f8fc',
                    color: '#34415e', borderRadius: '12px', fontSize: '14px',
                    border: choice === item.value ? '1px solid #7e9de7' : '1px solid #edf0f6',
                    lineHeight: '25px'
                  }}
                >
                  {choice === item.value ? '● ' : '○ '}{item.label}
                </Button>
              ))}
              {choice === 'option_a' && (
                <Text style={{ ...muted, marginBottom: '12px' }}>方案 A：{decision.option_a || '暂无内容'}</Text>
              )}
              {choice === 'option_b' && (
                <Text style={{ ...muted, marginBottom: '12px' }}>方案 B：{decision.option_b || '暂无内容'}</Text>
              )}
              {choice === 'other' && (
                <Textarea
                  value={otherDetail}
                  maxlength={2000}
                  onInput={event => setOtherDetail(event.detail.value)}
                  placeholder='请写下你们共同讨论出的新方案'
                  style={{ width: '100%', height: '125px', backgroundColor: '#f7f8fc', borderRadius: '12px', padding: '12px', boxSizing: 'border-box', fontSize: '14px', color: '#34415e' }}
                />
              )}
              <Text style={{ ...muted, marginTop: '12px' }}>
                点击下方按钮会保存你选定的结果，并自动记录你本人认可；不能直接撤回。另一半仍需自行认可或提出异议。
              </Text>
              <Button
                loading={submittingOutcome}
                disabled={submittingOutcome}
                onClick={() => void proposeOutcome()}
                style={primaryButton}
              >
                {submittingOutcome ? '正在保存我的选择…' : '提交选择并计入我的确认'}
              </Button>
            </View>
          ) : outcome && review ? (
            <>
              <View style={card}>
                <Text style={title}>已记录的最终选择</Text>
                <Text style={{ ...muted, marginBottom: '8px' }}>
                  {choices.find(item => item.value === outcome.final_choice)?.label || '当前结果'}
                </Text>
                <Text style={{ display: 'block', fontSize: '15px', color: '#34415e', lineHeight: '26px' }}>
                  {outcomeText(outcome)}
                </Text>
                <Text style={{ ...muted, marginTop: '12px' }}>
                  结果版本：{outcome.outcome_revision} · 已提出不等于双方同意
                </Text>
              </View>

              <View style={{ ...card, backgroundColor: '#f2eafa' }}>
                <Text style={title}>双方确认进度</Text>
                <Text style={{ ...muted, marginBottom: '10px' }}>{statusText(review)}</Text>
                <Text style={muted}>
                  我的状态：{review.my_confirmation === 'confirmed'
                    ? '我已认可'
                    : review.my_confirmation === 'disputed'
                      ? '我已提出不同意见'
                      : '尚未回应'}
                </Text>
                <Text style={muted}>
                  已确认人数：{review.confirmation_count}/2
                </Text>
                {review.disputed_count > 0 && (
                  <Text style={{ ...muted, color: '#a45373', marginTop: '10px' }}>
                    {isReporter
                      ? '另一半提出了不同意见。你可以在下方修改最终选择，说明原因，再次邀请双方确认。'
                      : '你提出的不同意见已记录，请等待原结果提出者修改选择。新版本发布后你可以重新回应。'}
                  </Text>
                )}
                {review.mutually_confirmed ? (
                  <Text style={{ display: 'block', color: '#348875', marginTop: '14px', fontWeight: 'bold' }}>
                    ♡ 双方已共同认可这份结果
                  </Text>
                ) : review.my_confirmation === null ? (
                  <>
                    <Text style={{ ...muted, marginTop: '14px' }}>
                      {isReporter
                        ? '你的选择已保存，但你本人的确认尚未记录。点击补记即可，不需要重新提交结果。'
                        : '这是另一半提交的选择。请只代表自己表态，点击后会直接保存，无需重复确认。'}
                    </Text>
                    <Button
                      disabled={submittingConfirmation}
                      loading={submittingConfirmation}
                      onClick={() => void confirmForMyself('confirmed')}
                      style={primaryButton}
                    >
                      {isReporter ? '补记我的认可' : '我认可这个结果'}
                    </Button>
                    <Button
                      disabled={submittingConfirmation}
                      onClick={() => void confirmForMyself('disputed')}
                      style={{ backgroundColor: '#edf0f8', color: '#59647f', borderRadius: '14px', marginTop: '12px' }}
                    >
                      我有不同意见（直接提交）
                    </Button>
                  </>
                ) : (
                  <Text style={{ ...muted, marginTop: '14px' }}>
                    你的回应已经保存，当前版本不能重复表态。
                  </Text>
                )}
              </View>

              {review.disputed_count > 0 && isReporter && !review.mutually_confirmed && (
                <View style={card}>
                  <Text style={title}>根据不同意见，修订最终选择</Text>
                  <Text style={{ ...muted, marginBottom: '12px' }}>
                    当前是第 {outcome.outcome_revision} 版。只有最初提交结果的人可以修改。
                    修改成功后，旧版确认会归档；你提交新方案会直接计入本人确认，另一半需重新回应。
                  </Text>

                  {!showRevisionForm ? (
                    <Button
                      disabled={revising || submittingConfirmation}
                      onClick={() => {
                        setShowRevisionForm(true)
                        setRevisionChoice(null)
                        setRevisionDetail('')
                        setRevisionReason('')
                      }}
                      style={primaryButton}
                    >
                      修改最终选择
                    </Button>
                  ) : (
                    <View>
                      <Text style={{ ...muted, marginBottom: '10px' }}>选择修改后的结果：</Text>
                      {choices.map(item => (
                        <Button
                          key={item.value}
                          disabled={revising}
                          onClick={() => setRevisionChoice(item.value)}
                          style={{
                            textAlign: 'left', margin: '0 0 10px', padding: '10px 14px',
                            backgroundColor: revisionChoice === item.value ? '#e5eafb' : '#f7f8fc',
                            color: '#34415e', borderRadius: '12px', fontSize: '14px',
                            border: revisionChoice === item.value ? '1px solid #7e9de7' : '1px solid #edf0f6',
                            lineHeight: '25px'
                          }}
                        >
                          {revisionChoice === item.value ? '● ' : '○ '}{item.label}
                        </Button>
                      ))}
                      {revisionChoice === 'option_a' && (
                        <Text style={{ ...muted, marginBottom: '12px' }}>
                          方案 A：{decision.option_a || '暂无内容'}
                        </Text>
                      )}
                      {revisionChoice === 'option_b' && (
                        <Text style={{ ...muted, marginBottom: '12px' }}>
                          方案 B：{decision.option_b || '暂无内容'}
                        </Text>
                      )}
                      {revisionChoice === 'other' && (
                        <Textarea
                          value={revisionDetail}
                          maxlength={2000}
                          onInput={event => setRevisionDetail(event.detail.value)}
                          placeholder='写下你们商量出的新方案'
                          style={{ width: '100%', height: '110px', backgroundColor: '#f7f8fc', borderRadius: '12px', padding: '12px', boxSizing: 'border-box', fontSize: '14px', color: '#34415e', marginBottom: '12px' }}
                        />
                      )}
                      <Text style={{ ...muted, marginTop: '12px', marginBottom: '8px' }}>
                        本次修改的原因（必填）：
                      </Text>
                      <Textarea
                        value={revisionReason}
                        maxlength={1000}
                        onInput={event => setRevisionReason(event.detail.value)}
                        placeholder='例如：听取另一半的意见后，我们决定调整原方案。'
                        style={{ width: '100%', height: '110px', backgroundColor: '#f7f8fc', borderRadius: '12px', padding: '12px', boxSizing: 'border-box', fontSize: '14px', color: '#34415e' }}
                      />
                      <Text style={{ ...muted, marginTop: '12px' }}>
                        提交会生成下一版结果并自动记录你的认可，不会替另一半确认，提交后不能直接撤回。
                      </Text>
                      <Button
                        loading={revising}
                        disabled={revising || revisionChoice === null || !revisionReason.trim()}
                        onClick={() => void submitRevision()}
                        style={primaryButton}
                      >
                        {revising ? '正在保存新版本…' : '提交修订并计入我的确认'}
                      </Button>
                      <Button
                        disabled={revising}
                        onClick={() => setShowRevisionForm(false)}
                        style={{ backgroundColor: '#edf0f8', color: '#59647f', borderRadius: '14px', marginTop: '12px' }}
                      >
                        暂不修改
                      </Button>
                    </View>
                  )}
                </View>
              )}

              {review.mutually_confirmed && (
                <View style={card}>
                  <Text style={title}>♡ 我的决策感受</Text>
                  <Text style={{ ...muted, marginBottom: '12px' }}>
                    双方已经共同认可这份选择。可以记录你自己的真实感受；另一半看不到你的个人评分。
                    反馈不会改变双方确认结果，也不会改变爱情银行统计。
                  </Text>

                  {review.my_feedback !== null ? (
                    <View>
                      <Text style={{ ...muted, color: '#348875', fontWeight: 'bold', marginBottom: '8px' }}>
                        我的反馈已保存（当前版本不能重复提交）
                      </Text>
                      <Text style={muted}>满意度：{review.my_feedback.satisfaction_score} / 5 分</Text>
                      <Text style={muted}>
                        下次还愿意这样决定：{review.my_feedback.would_repeat === 'yes'
                          ? '愿意' : review.my_feedback.would_repeat === 'no'
                            ? '不愿意' : review.my_feedback.would_repeat === 'maybe'
                              ? '不确定' : '未填写'}
                      </Text>
                      <Text style={muted}>
                        这件事解决了吗：{review.my_feedback.resolved === true
                          ? '是' : review.my_feedback.resolved === false ? '否' : '未填写'}
                      </Text>
                    </View>
                  ) : (
                    <View>
                      <Text style={{ ...muted, marginBottom: '8px' }}>这次决定，你有多满意？（必选）</Text>
                      <View style={{ display: 'flex', flexDirection: 'row', flexWrap: 'wrap', marginBottom: '14px' }}>
                        {[1, 2, 3, 4, 5].map(score => (
                          <Button
                            key={score}
                            disabled={submittingFeedback}
                            onClick={() => setFeedbackScore(score)}
                            style={{
                              flex: '1', minWidth: '40px', margin: '0 5px 7px 0', padding: '4px 0',
                              borderRadius: '10px', fontSize: '14px',
                              color: '#34415e',
                              backgroundColor: feedbackScore === score ? '#dce7ff' : '#f5f6fa',
                              border: feedbackScore === score ? '1px solid #7e9de7' : '1px solid #edf0f6'
                            }}
                          >{score} 分</Button>
                        ))}
                      </View>

                      <Text style={{ ...muted, marginBottom: '8px' }}>
                        下次还愿意采用类似的决定方式吗？（可选）
                      </Text>
                      <View style={{ display: 'flex', flexDirection: 'row', flexWrap: 'wrap', marginBottom: '14px' }}>
                        {([
                          { value: 'yes' as const, label: '愿意' },
                          { value: 'no' as const, label: '不愿意' },
                          { value: 'maybe' as const, label: '不确定' }
                        ]).map(item => (
                          <Button
                            key={item.value}
                            disabled={submittingFeedback}
                            onClick={() => setFeedbackRepeat(feedbackRepeat === item.value ? null : item.value)}
                            style={{
                              flex: '1', minWidth: '64px', margin: '0 6px 7px 0',
                              borderRadius: '10px', fontSize: '13px',
                              color: '#34415e',
                              backgroundColor: feedbackRepeat === item.value ? '#dce7ff' : '#f5f6fa'
                            }}
                          >{item.label}</Button>
                        ))}
                      </View>

                      <Text style={{ ...muted, marginBottom: '8px' }}>这件事情现在解决了吗？（可选）</Text>
                      <View style={{ display: 'flex', flexDirection: 'row', marginBottom: '12px' }}>
                        {([
                          { value: true, label: '解决了' },
                          { value: false, label: '还没有' }
                        ]).map(item => (
                          <Button
                            key={item.label}
                            disabled={submittingFeedback}
                            onClick={() => setFeedbackResolved(feedbackResolved === item.value ? null : item.value)}
                            style={{
                              flex: '1', margin: '0 8px 0 0', borderRadius: '10px', fontSize: '14px',
                              color: '#34415e',
                              backgroundColor: feedbackResolved === item.value ? '#dce7ff' : '#f5f6fa'
                            }}
                          >{item.label}</Button>
                        ))}
                      </View>

                      <Text style={{ ...muted, marginTop: '10px' }}>
                        反馈只代表你的感受，不会替另一半填写。提交后当前版本不能修改。
                      </Text>
                      <Button
                        disabled={submittingFeedback || feedbackScore === null}
                        loading={submittingFeedback}
                        onClick={() => void saveMyFeedback()}
                        style={primaryButton}
                      >{submittingFeedback ? '正在保存反馈…' : '保存我的反馈'}</Button>
                    </View>
                  )}
                </View>
              )}
            </>
          ) : (
            <View style={card}>
              <Text style={title}>暂不能提出最终结果</Text>
              <Text style={muted}>
                请先完成双方方案填写和共同建议；如已提交结果，请刷新页面查看当前状态。
              </Text>
            </View>
          )}

          <Button
            onClick={() => void readPage()}
            style={{ backgroundColor: '#edf0f8', color: '#59647f', borderRadius: '14px', marginBottom: '12px' }}
          >
            刷新结果和确认状态
          </Button>
        </>
      ) : null}

      <Button
        onClick={() => void Taro.navigateBack({ delta: 1 })}
        style={{ borderRadius: '14px', backgroundColor: '#edf0f8', color: '#59647f' }}
      >
        返回共同决策建议
      </Button>
    </View>
  )
}
