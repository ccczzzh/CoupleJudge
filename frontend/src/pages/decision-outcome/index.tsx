import { useRef, useState } from 'react'
import Taro, { useDidShow, useRouter } from '@tarojs/taro'
import { View, Text, Button, Textarea } from '@tarojs/components'

import {
  getDecisionDetail,
  getDecisionOutcome,
  getOutcomeReviewSummary,
  submitDecisionOutcome,
  submitMyOutcomeConfirmation
} from '../../services/decision-api'

import type {
  DecisionResult,
  DecisionOutcomeResult,
  FinalChoice,
  OutcomeConfirmation,
  OutcomeReviewSummary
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

    const selected = choices.find(item => item.value === choice)
    const dialog = await Taro.showModal({
      title: '提出这一份最终决定？',
      content: `当前选择：${selected ? selected.label : ''}。提交后不能直接覆盖，但这不代表另一半已经同意；两个人仍需分别确认。`,
      confirmText: '确认提出',
      cancelText: '再讨论'
    })
    if (!dialog.confirm || writeLock.current) return

    writeLock.current = true
    setSubmittingOutcome(true)
    try {
      // POST 严格只执行一次；请求失败时不自动重发，先刷新查询真实状态。
      await submitDecisionOutcome(caseId, choice, choice === 'other' ? cleanDetail : '')
      Taro.showToast({ title: '已提出，等待双方确认', icon: 'none' })
      await readPage()
    } catch (error) {
      const message = error instanceof Error ? error.message : '提交失败，请先刷新检查'
      await Taro.showModal({ title: '请检查结果状态', content: message, showCancel: false })
      await readPage()
    } finally {
      writeLock.current = false
      setSubmittingOutcome(false)
    }
  }

  const confirmForMyself = async (answer: OutcomeConfirmation) => {
    if (!caseId || !outcome || !review || review.my_confirmation !== null ||
      review.mutually_confirmed || writeLock.current) return

    const agreeing = answer === 'confirmed'
    const dialog = await Taro.showModal({
      title: agreeing ? '确认你认可这份结果？' : '确认你有不同意见？',
      content: agreeing
        ? '这是你本人对当前版本的独立确认，另一半也必须用自己的微信账号确认。提交后暂不能直接修改。'
        : '系统将记录你希望继续讨论。本次结果不会被视作双方共同认可。提交后需要通过结果修订流程继续协商。',
      confirmText: agreeing ? '我确认' : '提出异议',
      cancelText: '返回'
    })
    if (!dialog.confirm || writeLock.current) return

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
            <Text style={muted}>提出结果和双方确认是两个独立步骤。</Text>
          </View>

          {canPropose ? (
            <View style={card}>
              <Text style={title}>第一步 · 提出最终决定</Text>
              <Text style={{ ...muted, marginBottom: '12px' }}>请先与另一半讨论，再选择想要记录的结果。</Text>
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
                提交后系统会记录一份结果，但仍须两个人分别明确确认。
              </Text>
              <Button
                loading={submittingOutcome}
                disabled={submittingOutcome}
                onClick={() => void proposeOutcome()}
                style={primaryButton}
              >
                {submittingOutcome ? '正在提交…' : '提交最终决定提议'}
              </Button>
            </View>
          ) : outcome && review ? (
            <>
              <View style={card}>
                <Text style={title}>第一步 · 已提出的结果</Text>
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
                <Text style={title}>第二步 · 双方独立确认</Text>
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
                    有人希望继续讨论。原结果提出者可以在后续的「结果修订」功能中提出新版本；本页面暂不支持修改。
                  </Text>
                )}
                {review.mutually_confirmed ? (
                  <Text style={{ display: 'block', color: '#348875', marginTop: '14px', fontWeight: 'bold' }}>
                    ♡ 双方已共同认可这份结果
                  </Text>
                ) : review.my_confirmation === null ? (
                  <>
                    <Text style={{ ...muted, marginTop: '14px' }}>请只代表自己回应。另一半需要使用自己的微信账号确认。</Text>
                    <Button
                      disabled={submittingConfirmation}
                      loading={submittingConfirmation}
                      onClick={() => void confirmForMyself('confirmed')}
                      style={primaryButton}
                    >
                      我认可这个结果
                    </Button>
                    <Button
                      disabled={submittingConfirmation}
                      onClick={() => void confirmForMyself('disputed')}
                      style={{ backgroundColor: '#edf0f8', color: '#59647f', borderRadius: '14px', marginTop: '12px' }}
                    >
                      我有不同意见
                    </Button>
                  </>
                ) : (
                  <Text style={{ ...muted, marginTop: '14px' }}>
                    你的回应已经保存，等待另一半回应。当前版本不能重复确认。
                  </Text>
                )}
              </View>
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
