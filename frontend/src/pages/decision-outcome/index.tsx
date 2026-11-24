import { useRef, useState } from 'react'
import Taro, { useDidShow, useRouter } from '@tarojs/taro'
import { View, Text, Button, Textarea } from '@tarojs/components'
import { getAuthSession } from '../../services/auth-session'
import { getMyCouple } from '../../services/couple-api'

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
// option_a / option_b 是数据库中固定的情侣角色，不一定是邀请发起人。
// 界面标签基于当前微信登录用户和真实情侣关系计算，不改变提交给后端的值。
const choices: { value: FinalChoice; label: string }[] = [
  { value: 'option_a', label: '采用方案 A' },
  { value: 'option_b', label: '采用方案 B' },
  { value: 'other', label: '我们有一个新方案' },
  { value: 'undecided', label: '暂时不决定' }
]

type ViewerSide = 'A' | 'B' | null
type RelationshipMode = 'checking' | 'active' | 'paused' | 'unavailable'

// 刷新结果需要区分「已确认查到结果」与「服务器暂时不可达」。
// HTTP 409、网络超时后均只执行 GET，不自动补发任何 POST。
type PageReadResult =
  | { kind: 'saved'; outcome: DecisionOutcomeResult; review: OutcomeReviewSummary }
  | { kind: 'not-submitted' }
  | { kind: 'failed' }

function displayChoiceLabel(value: FinalChoice, viewerSide: ViewerSide): string {
  if (value === 'option_a') {
    return viewerSide === 'A' ? '采用我的方案'
      : viewerSide === 'B' ? '采用另一半的方案' : '采用方案 A'
  }
  if (value === 'option_b') {
    return viewerSide === 'B' ? '采用我的方案'
      : viewerSide === 'A' ? '采用另一半的方案' : '采用方案 B'
  }
  return choices.find(item => item.value === value)?.label || '当前结果'
}

function optionText(value: FinalChoice, decision: DecisionResult): string | null {
  if (value === 'option_a') return decision.option_a?.trim() || '方案内容暂不可用'
  if (value === 'option_b') return decision.option_b?.trim() || '方案内容暂不可用'
  return null
}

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
  const [viewerSide, setViewerSide] = useState<ViewerSide>(null)
  const [relationshipMode, setRelationshipMode] = useState<RelationshipMode>('checking')
  const [outcome, setOutcome] = useState<DecisionOutcomeResult | null>(null)
  const [review, setReview] = useState<OutcomeReviewSummary | null>(null)
  const [loading, setLoading] = useState(true)
  const [loadingError, setLoadingError] = useState('')
  // 不预选任何正式结果，尤其不能默认提交「暂时不决定」。
  const [choice, setChoice] = useState<FinalChoice | null>(null)
  const [otherDetail, setOtherDetail] = useState('')
  const [submittingOutcome, setSubmittingOutcome] = useState(false)
  const [confirmingOutcome, setConfirmingOutcome] = useState(false)
  const [submittingConfirmation, setSubmittingConfirmation] = useState(false)
  const [showRevisionForm, setShowRevisionForm] = useState(false)
  const [revisionChoice, setRevisionChoice] = useState<FinalChoice | null>(null)
  const [revisionDetail, setRevisionDetail] = useState('')
  const [revisionReason, setRevisionReason] = useState('')
  const [revising, setRevising] = useState(false)
  const [confirmingRevision, setConfirmingRevision] = useState(false)
  const [feedbackScore, setFeedbackScore] = useState<number | null>(null)
  const [feedbackRepeat, setFeedbackRepeat] = useState<RepeatIntent | null>(null)
  const [feedbackResolved, setFeedbackResolved] = useState<boolean | null>(null)
  const [submittingFeedback, setSubmittingFeedback] = useState(false)
  const writeLock = useRef(false)
  const requestVersion = useRef(0)

  const readPage = async (): Promise<PageReadResult> => {
    const version = ++requestVersion.current
    setLoading(true)
    setLoadingError('')
    setRelationshipMode('checking')
    setDecision(null)
    setOutcome(null)
    setReview(null)
    setViewerSide(null)
    // 每次重新进入/刷新，要求用户重新主动选择；避免沿用上一次未提交的选项。
    setChoice(null)
    setOtherDetail('')
    setShowRevisionForm(false)

    if (!caseId) {
      setLoadingError('缺少决策编号，请从「我的决策」重新进入')
      setLoading(false)
      return { kind: 'failed' }
    }

    try {
      const detail = await getDecisionDetail(caseId)
      if (version !== requestVersion.current) return { kind: 'failed' }
      // 必须先核实当前关系，再呈现任何写入入口。GET 成功不代表可写。
      const couple = await getMyCouple()
      if (version !== requestVersion.current) return { kind: 'failed' }
      const userId = getAuthSession()?.userId.toLowerCase()
      if (!userId || couple.couple_id.toLowerCase() !== detail.couple_id.toLowerCase() ||
        (couple.status !== 'active' && couple.status !== 'paused') ||
        (userId !== couple.partner_a_id.toLowerCase() && userId !== couple.partner_b_id.toLowerCase())) {
        throw new Error('当前情侣关系无法核实，请从「我的决策」重新进入')
      }
      setRelationshipMode(couple.status)
      setViewerSide(userId === couple.partner_a_id.toLowerCase() ? 'A' : 'B')
      setDecision(detail)

      // 避免把“还没有上报结果”的 404 误当作网络错误。
      if (detail.status === 'completed') {
        const savedOutcome = await getDecisionOutcome(caseId)
        if (version !== requestVersion.current) return { kind: 'failed' }
        const savedReview = await getOutcomeReviewSummary(caseId)
        if (version !== requestVersion.current) return { kind: 'failed' }
        setOutcome(savedOutcome)
        setReview(savedReview)
        return { kind: 'saved', outcome: savedOutcome, review: savedReview }
      }
      return { kind: 'not-submitted' }
    } catch (error) {
      if (version !== requestVersion.current) return { kind: 'failed' }
      setRelationshipMode('unavailable')
      setDecision(null)
      setOutcome(null)
      setReview(null)
      setLoadingError(error instanceof Error ? error.message : '读取最终决定失败，请稍后重试')
      return { kind: 'failed' }
    } finally {
      if (version === requestVersion.current) setLoading(false)
    }
  }

  useDidShow(() => {
    // 防止页面重新显示时的自动刷新清空正在提交的快照。
    if (!writeLock.current) void readPage()
  })

  const canWrite = relationshipMode === 'active' && !loading && !loadingError
  const canPropose = canWrite && decision !== null &&
    (decision.status === 'recommended' || decision.status === 'awaiting_outcome') &&
    decision.invitation_status === 'accepted' &&
    !outcome

  // 两种已有方案按当前用户视角排序：本人优先；未知身份时保留中性 A/B 顺序。
  // 只调整渲染顺序，不调整提交给 API 的 option_a / option_b 值。
  const displayedChoices = viewerSide === 'B'
    ? [choices[1], choices[0], choices[2], choices[3]]
    : choices

  // 即使页面仍显示旧的 Active 状态，弹窗确认后也要重新核实关系。
  // 服务端仍负责最后的事务级权限判断。
  const verifyWritableNow = async (): Promise<boolean> => {
    try {
      const couple = await getMyCouple()
      const userId = getAuthSession()?.userId.toLowerCase()
      if (!decision || !userId || couple.status !== 'active' ||
        couple.couple_id.toLowerCase() !== decision.couple_id.toLowerCase() ||
        (userId !== couple.partner_a_id.toLowerCase() && userId !== couple.partner_b_id.toLowerCase())) {
        throw new Error('当前关系不能继续写入')
      }
      return true
    } catch {
      await readPage()
      Taro.showToast({ title: '关系状态无法核实，请刷新后再操作', icon: 'none' })
      return false
    }
  }

  const proposeOutcome = async () => {
    if (!canPropose || !caseId || writeLock.current) return
    if (choice === null) {
      Taro.showToast({ title: '请先主动选择一个结果', icon: 'none' })
      return
    }

    // 把这次选择冻结为快照；弹窗前后均使用相同的结果，避免提交到其他选项。
    const selectedChoice = choice
    const cleanDetail = otherDetail.trim()
    if (selectedChoice === 'other' && !cleanDetail) {
      Taro.showToast({ title: '请填写共同提出的新方案', icon: 'none' })
      return
    }
    if (selectedChoice === 'other' && cleanDetail.length > 2000) {
      Taro.showToast({ title: '新方案不能超过2000字', icon: 'none' })
      return
    }

    const selectedLabel = displayChoiceLabel(selectedChoice, viewerSide)
    const selectedText = selectedChoice === 'other'
      ? cleanDetail
      : decision ? optionText(selectedChoice, decision) : null
    const preview = selectedText
      ? `\n方案内容：${selectedText.length > 80 ? `${selectedText.slice(0, 80)}…` : selectedText}`
      : ''
    const consequence = selectedChoice === 'undecided'
      ? '这会把「暂时不决定」作为本次正式记录，并计入你本人对该记录的确认。'
      : '确认后将正式保存这次选择，并计入你本人的确认。'

    // 弹窗显示期间也锁住操作；取消时绝不发送任何写请求。
    writeLock.current = true
    setConfirmingOutcome(true)
    let outcomeSaved = false
    let startedWrite = false
    try {
      const confirmation = await Taro.showModal({
        title: '确认提交最终选择？',
        content: `你选择了「${selectedLabel}」。${preview}\n${consequence}另一半仍需独立确认。提交后不能直接撤回。`,
        confirmText: '确认提交',
        cancelText: '再检查'
      })
      if (!confirmation.confirm) return
      if (!(await verifyWritableNow())) return

      startedWrite = true
      setSubmittingOutcome(true)
      // 第一步：只保存一次结果，失败时绝不自动重复 POST。
      const submittedOutcome = await submitDecisionOutcome(caseId, selectedChoice, selectedChoice === 'other' ? cleanDetail : '')
      outcomeSaved = true

      // 第二步：自动记录此次明确提交者的确认；不能代另一半表态。
      // 两次请求非同一事务；若第二步失败，使用已有的单独补记入口。
      await submitMyOutcomeConfirmation(caseId, 'confirmed', submittedOutcome.outcome_revision)
      Taro.showToast({ title: '已记录你的选择（1/2）', icon: 'none' })
      await readPage()
    } catch (error) {
      if (!startedWrite) {
        Taro.showToast({ title: '确认窗口暂时无法打开', icon: 'none' })
        return
      }
      // 409 / 超时 / 响应丢失：只读取真实状态，绝不再次 POST。
      const refreshed = await readPage()
      const message = error instanceof Error ? error.message : '网络异常，请检查当前状态'
      if (refreshed.kind === 'saved') {
        const currentId = getAuthSession()?.userId.toLowerCase()
        const submittedByMe = !!currentId &&
          refreshed.outcome.reported_by.toLowerCase() === currentId
        const mine = refreshed.review.my_confirmation
        const confirmInfo = mine === 'confirmed'
          ? '你对当前版本的认可也已记录。'
          : mine === 'disputed'
            ? '你对当前版本的不同意见已记录。'
            : '你尚未确认当前版本；如结果是你提交的，可以点击「补记我的认可」。'
        await Taro.showModal({
          title: submittedByMe ? '已查到你提交的结果' : '已查到另一半提交的结果',
          content: `服务器已保存一份最终结果（V${refreshed.outcome.outcome_revision}）。${confirmInfo}请以刷新后的页面为准，不要重复提交。详情：${message}`,
          showCancel: false
        })
      } else if (refreshed.kind === 'not-submitted') {
        await Taro.showModal({
          title: '目前尚未查到最终结果',
          content: `刚才重新读取了服务器，但目前未查到已提交结果。请求可能仍在处理中，请稍后再次点击「刷新结果和确认状态」，不要立即重复提交。详情：${message}`,
          showCancel: false
        })
      } else {
        await Taro.showModal({
          title: outcomeSaved ? '结果已收到成功响应' : '暂时无法核实是否已保存',
          content: `目前无法从服务器成功读取最新结果。请在网络恢复后先手动刷新，再决定下一步；不要盲目重复提交。详情：${message}`,
          showCancel: false
        })
      }
    } finally {
      writeLock.current = false
      setSubmittingOutcome(false)
      setConfirmingOutcome(false)
    }
  }

  const confirmForMyself = async (answer: OutcomeConfirmation) => {
    if (!canWrite || !caseId || !outcome || !review || review.my_confirmation !== null ||
      review.mutually_confirmed || writeLock.current) return

    // 用户点击本人「认可」或「有异议」即视为明确表态，不再弹出第二次确认。
    const agreeing = answer === 'confirmed'
    const expectedRevision = outcome.outcome_revision
    writeLock.current = true
    setSubmittingConfirmation(true)
    try {
      if (!(await verifyWritableNow())) return
      const updated = await submitMyOutcomeConfirmation(caseId, answer, expectedRevision)
      setReview(updated)
      Taro.showToast({ title: agreeing ? '已记录你的确认' : '已记录你的不同意见', icon: 'none' })
    } catch (error) {
      // 必须先 GET；如果 POST 成功但响应丢失，不允许诱导用户重新确认。
      const refreshed = await readPage()
      const message = error instanceof Error ? error.message : '确认状态暂时无法核实'
      const result = refreshed.kind === 'saved' && refreshed.review.my_confirmation !== null
        ? `服务器已记录你的回应：${refreshed.review.my_confirmation === 'confirmed' ? '我已认可' : '我有不同意见'}。请勿重复提交。`
        : refreshed.kind === 'failed'
          ? '网络暂时不可用，未能核实是否已保存；恢复网络后先刷新。'
          : '尚未查到你的确认记录，请稍后刷新，避免重复提交。'
      await Taro.showModal({ title: '请核对确认状态', content: `${result}详情：${message}`, showCancel: false })
    } finally {
      writeLock.current = false
      setSubmittingConfirmation(false)
    }
  }

  // 异议修订仅允许原结果提出者操作。提交前先展示完整影响，取消则不写入。
  // 修订与本人确认是两个独立请求；失败时先读取服务器，不盲目重试。
  const submitRevision = async () => {
    if (!canWrite || !caseId || !outcome || !review || !isReporter ||
      review.disputed_count === 0 || review.mutually_confirmed ||
      !revisionChoice || writeLock.current) return

    // 保存用户当前选择的快照，防止在确认期间意外改变实际提交内容。
    const selectedChoice = revisionChoice
    const expectedRevision = outcome.outcome_revision
    const reason = revisionReason.trim()
    const detail = revisionDetail.trim()
    if (!reason || reason.length > 1000) {
      Taro.showToast({ title: '请填写1至1000字的修改原因', icon: 'none' })
      return
    }
    if (selectedChoice === 'other' && !detail) {
      Taro.showToast({ title: '请填写新的共同方案', icon: 'none' })
      return
    }
    if (selectedChoice === 'other' && detail.length > 2000) {
      Taro.showToast({ title: '新方案不能超过2000字', icon: 'none' })
      return
    }

    const candidate = selectedChoice === 'option_a' ? (decision ? decision.option_a : null)
      : selectedChoice === 'option_b' ? (decision ? decision.option_b : null)
        : selectedChoice === 'other' ? detail : null
    if (selectedChoice === outcome.final_choice &&
      candidate === outcome.final_decision) {
      Taro.showToast({ title: '新结果必须与上一版不同', icon: 'none' })
      return
    }

    const selectedLabel = displayChoiceLabel(selectedChoice, viewerSide)
    const contentPreview = selectedChoice === 'other' ? detail
      : selectedChoice === 'undecided' ? '暂时不决定'
        : (decision ? optionText(selectedChoice, decision) : null)
    const shortPreview = contentPreview
      ? `${contentPreview.slice(0, 80)}${contentPreview.length > 80 ? '…' : ''}`
      : '无'
    const shortReason = `${reason.slice(0, 80)}${reason.length > 80 ? '…' : ''}`

    // 用户点击确认之前不调用任何写入接口，也不改变现有结果。
    // writeLock 在弹窗出现前锁定，避免连续点击打开多个确认框。
    writeLock.current = true
    setConfirmingRevision(true)
    let startedWrite = false
    let revisionSaved = false
    try {
      const confirmation = await Taro.showModal({
        title: '确认提交修订？',
        content: `当前结果版本：V${expectedRevision} → V${expectedRevision + 1}\n新选择：${selectedLabel}\n方案：${shortPreview}\n修改原因：${shortReason}\n\n确认后将保存新版本、归档旧版确认，并记录你对新版本的认可；另一半仍需重新确认。提交后不能直接撤回。`,
        confirmText: '确认修订',
        cancelText: '再检查'
      })
      if (!confirmation.confirm) return
      if (!(await verifyWritableNow())) return

      startedWrite = true
      setRevising(true)
      // 后端依据 expected_revision 阻止旧页面覆盖更新后的结果。
      const revisedOutcome = await reviseDecisionOutcome(
        caseId, expectedRevision, selectedChoice, reason,
        selectedChoice === 'other' ? detail : ''
      )
      revisionSaved = true

      // 本人提交修订后，单独记录对新版本的确认；不能代替另一半确认。
      await submitMyOutcomeConfirmation(caseId, 'confirmed', revisedOutcome.outcome_revision)
      setShowRevisionForm(false)
      setRevisionChoice(null)
      setRevisionReason('')
      setRevisionDetail('')
      await readPage()
      Taro.showToast({ title: '新版本已保存，等待另一半回应', icon: 'none' })
    } catch (error) {
      if (!startedWrite) {
        Taro.showToast({ title: '确认窗口暂时无法打开', icon: 'none' })
        return
      }
      // 修订响应丢失后先核实结果版本与确认状态；不重复 POST。
      const refreshed = await readPage()
      setShowRevisionForm(false)
      const message = error instanceof Error ? error.message : '网络异常，请刷新状态'
      const revisionState = refreshed.kind === 'failed'
        ? '网络暂时不可用，未能核实最新版本；请恢复网络后刷新，勿重复提交。'
        : refreshed.kind === 'saved' && refreshed.outcome.outcome_revision > expectedRevision
          ? `服务器已有新版本 V${refreshed.outcome.outcome_revision}。${refreshed.review.my_confirmation === null ? '你的认可尚未记录，可使用「补记我的认可」。' : '你的回应也已记录。'}`
          : '服务器尚未查到新版本，请稍后手动刷新，勿立即重复提交。'
      await Taro.showModal({
        title: revisionSaved ? '修订请求已成功响应' : '请核对修订结果',
        content: `${revisionState}详情：${message}`,
        showCancel: false
      })
    } finally {
      writeLock.current = false
      setRevising(false)
      setConfirmingRevision(false)
    }
  }

  // 本人的主观反馈只在双方已共同认可后提交。
  // 发送失败时先读服务器状态，防止响应丢失而重复写入。
  const saveMyFeedback = async () => {
    if (!canWrite || !caseId || !outcome || !review || !review.mutually_confirmed ||
      review.my_feedback !== null || feedbackScore === null || writeLock.current) return

    const expectedRevision = outcome.outcome_revision
    writeLock.current = true
    setSubmittingFeedback(true)
    try {
      if (!(await verifyWritableNow())) return
      const updated = await submitMyOutcomeFeedback(
        caseId, feedbackScore, feedbackRepeat, feedbackResolved, expectedRevision
      )
      setReview(updated)
      Taro.showToast({ title: '个人反馈已保存', icon: 'success' })
    } catch (error) {
      const refreshed = await readPage()
      const message = error instanceof Error ? error.message : '请检查反馈是否已保存'
      const status = refreshed.kind === 'saved' && refreshed.review.my_feedback !== null
        ? '服务器已记录你的个人反馈，不要重复提交。'
        : refreshed.kind === 'failed'
          ? '网络暂时不可用，未能核实反馈是否保存；恢复网络后请先刷新。'
          : '尚未查到你的个人反馈，请稍后刷新后再决定下一步。'
      await Taro.showModal({
        title: '请核对反馈状态',
        content: `${status}详情：${message}`,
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
    session.userId.toLowerCase() === outcome.reported_by.toLowerCase()

  const pageBusy = confirmingOutcome || submittingOutcome || submittingConfirmation ||
    confirmingRevision || revising || submittingFeedback
  const manualRefresh = () => {
    if (writeLock.current) {
      Taro.showToast({ title: '正在处理当前操作，请稍候', icon: 'none' })
      return
    }
    void readPage()
  }

  // 无论从列表进入还是通过外部参数直达，均安全返回决策 Tab；
  // Paused 下不得误进入仅限 Active 的共同建议页。
  const returnToDecisions = async () => {
    try {
      await Taro.switchTab({ url: '/pages/decisions/index' })
    } catch {
      Taro.showToast({ title: '返回失败，请点击底部「决策」', icon: 'none' })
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

      {relationshipMode === 'paused' && !loading && !loadingError && (
        <View style={{ ...card, backgroundColor: '#f2eafa' }}>
          <Text style={muted}>情侣关系已暂停：此页仅可查看已保存的结果、确认进度和本人反馈，不能提交或修改。</Text>
        </View>
      )}

      {loading ? (
        <View style={card}><Text style={muted}>正在读取决策结果…</Text></View>
      ) : loadingError ? (
        <View style={card}>
          <Text style={{ ...muted, color: '#b3566e', marginBottom: '12px' }}>加载失败：{loadingError}</Text>
          <Button disabled={pageBusy} onClick={manualRefresh}>重新加载</Button>
        </View>
      ) : decision ? (
        <>
          <View style={card}>
            <Text style={{ ...muted, marginBottom: '6px' }}>本次共同决策</Text>
            <Text style={{ ...title, fontSize: '20px' }}>{decision.title}</Text>
            <Text style={muted}>{canWrite ? '提交一次最终选择，就计入你本人的确认；另一半需要独立表态。' : '当前仅显示服务器允许查看的历史内容。'}</Text>
          </View>

          {canPropose ? (
            <View style={card}>
              <Text style={title}>记录我们的最终选择</Text>
              <Text style={{ ...muted, marginBottom: '12px' }}>请先与另一半讨论好，再主动选择一项。默认不选择任何结果；确认提交后才会计入你的确认（1/2）。</Text>
              {displayedChoices.map(item => (
                <Button
                  key={item.value}
                  disabled={confirmingOutcome || submittingOutcome}
                  onClick={() => setChoice(item.value)}
                  style={{
                    textAlign: 'left', margin: '0 0 10px', padding: '10px 14px',
                    backgroundColor: choice === item.value ? '#e5eafb' : '#f7f8fc',
                    color: '#34415e', borderRadius: '12px', fontSize: '14px',
                    border: choice === item.value ? '1px solid #7e9de7' : '1px solid #edf0f6',
                    lineHeight: '25px'
                  }}
                >
                  <View style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-start' }}>
                    <Text style={{ display: 'block', fontWeight: 'bold' }}>
                      {choice === item.value ? '● ' : '○ '}{displayChoiceLabel(item.value, viewerSide)}
                    </Text>
                    {optionText(item.value, decision) !== null && (
                      <Text style={{ display: 'block', fontSize: '12px', color: '#687792', lineHeight: '20px', marginTop: '4px', whiteSpace: 'normal', wordBreak: 'break-word' }}>
                        {optionText(item.value, decision)}
                      </Text>
                    )}
                  </View>
                </Button>
              ))}
              {choice === 'other' && (
                <Textarea
                  disabled={confirmingOutcome || submittingOutcome}
                  value={otherDetail}
                  maxlength={2000}
                  onInput={event => setOtherDetail(event.detail.value)}
                  placeholder='请写下你们共同讨论出的新方案'
                  style={{ width: '100%', height: '125px', backgroundColor: '#f7f8fc', borderRadius: '12px', padding: '12px', boxSizing: 'border-box', fontSize: '14px', color: '#34415e' }}
                />
              )}
              <Text style={{ ...muted, marginTop: '12px' }}>
                {choice === null
                  ? '请先主动选择一个结果。包括「暂时不决定」在内，任何选项都不会被自动提交。'
                  : '点击提交后会再次展示确认弹窗；只有选择「确认提交」才会保存，并计入你的认可。另一半仍需独立表态。'}
              </Text>
              <Button
                loading={submittingOutcome}
                disabled={confirmingOutcome || submittingOutcome || choice === null}
                onClick={() => void proposeOutcome()}
                style={{ ...primaryButton, backgroundColor: choice === null ? '#c4cde0' : '#7e9de7' }}
              >
                {submittingOutcome ? '正在保存我的选择…' : confirmingOutcome ? '请在弹窗中确认…' : choice === null ? '请先选择一个结果' : '提交选择并计入我的确认'}
              </Button>
            </View>
          ) : outcome && review ? (
            <>
              <View style={card}>
                <Text style={title}>已记录的最终选择</Text>
                <Text style={{ ...muted, marginBottom: '8px' }}>
                  {displayChoiceLabel(outcome.final_choice, viewerSide)}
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
                      ? (canWrite ? '另一半提出了不同意见。你可以在下方修改最终选择，说明原因，再次邀请双方确认。' : '另一半提出了不同意见；关系暂停期间不能修订。')
                      : '你提出的不同意见已记录，请等待原结果提出者修改选择。新版本发布后你可以重新回应。'}
                  </Text>
                )}
                {review.mutually_confirmed ? (
                  <Text style={{ display: 'block', color: '#348875', marginTop: '14px', fontWeight: 'bold' }}>
                    ♡ 双方已共同认可这份结果
                  </Text>
                ) : review.my_confirmation === null && canWrite ? (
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
                    {review.my_confirmation === null ? '当前关系仅允许查看，不能提交确认或异议。' : '你的回应已经保存，当前版本不能重复表态。'}
                  </Text>
                )}
              </View>

              {canWrite && review.disputed_count > 0 && isReporter && !review.mutually_confirmed && (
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
                      {displayedChoices.map(item => (
                        <Button
                          key={item.value}
                          disabled={confirmingRevision || revising}
                          onClick={() => setRevisionChoice(item.value)}
                          style={{
                            textAlign: 'left', margin: '0 0 10px', padding: '10px 14px',
                            backgroundColor: revisionChoice === item.value ? '#e5eafb' : '#f7f8fc',
                            color: '#34415e', borderRadius: '12px', fontSize: '14px',
                            border: revisionChoice === item.value ? '1px solid #7e9de7' : '1px solid #edf0f6',
                            lineHeight: '25px'
                          }}
                        >
                          <View style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-start' }}>
                            <Text style={{ display: 'block', fontWeight: 'bold' }}>
                              {revisionChoice === item.value ? '● ' : '○ '}{displayChoiceLabel(item.value, viewerSide)}
                            </Text>
                            {optionText(item.value, decision) !== null && (
                              <Text style={{ display: 'block', fontSize: '12px', color: '#687792', lineHeight: '20px', marginTop: '4px', whiteSpace: 'normal', wordBreak: 'break-word' }}>
                                {optionText(item.value, decision)}
                              </Text>
                            )}
                          </View>
                        </Button>
                      ))}
                      {revisionChoice === 'other' && (
                        <Textarea
                          disabled={confirmingRevision || revising}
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
                        disabled={confirmingRevision || revising}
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
                        disabled={confirmingRevision || revising || revisionChoice === null || !revisionReason.trim()}
                        onClick={() => void submitRevision()}
                        style={primaryButton}
                      >
                        {revising ? '正在保存新版本…' : confirmingRevision ? '请在弹窗中确认…' : '提交修订并计入我的确认'}
                      </Button>
                      <Button
                        disabled={confirmingRevision || revising}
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
                  ) : canWrite ? (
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
                  ) : (
                    <Text style={muted}>当前关系仅允许查看，暂不能填写新的个人反馈。</Text>
                  )}
                </View>
              )}
            </>
          ) : (
            <View style={card}>
              <Text style={title}>暂不能提出最终结果</Text>
              <Text style={muted}>
                {relationshipMode === 'paused'
                  ? '关系暂停期间无法提出新的最终结果；如有已保存的结果，刷新页面查看。'
                  : '请先完成双方方案填写和共同建议；如已提交结果，请刷新页面查看当前状态。'}
              </Text>
            </View>
          )}

          <Button
            disabled={pageBusy}
            onClick={manualRefresh}
            style={{ backgroundColor: '#edf0f8', color: '#59647f', borderRadius: '14px', marginBottom: '12px' }}
          >
            刷新结果和确认状态
          </Button>
        </>
      ) : null}

      <Button
        onClick={() => void returnToDecisions()}
        style={{ borderRadius: '14px', backgroundColor: '#edf0f8', color: '#59647f' }}
      >
        返回我的决策
      </Button>
    </View>
  )
}
