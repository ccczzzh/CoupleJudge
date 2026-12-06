import { privacyPage, PrivacyPageProps } from '../../components/privacy-page'
import { useRef, useState, useEffect } from 'react'
import Taro, { useRouter } from '@tarojs/taro'
import { View, Text, Input, Textarea, Button } from '@tarojs/components'

import { getDecisionDetail, submitMyProposal, validateEditRevision } from '../../services/decision-api'
import type { PagePrivacyLease } from '../../services/page-privacy'
import type { DecisionResult } from '../../services/decision-api'
import { getMyCouple } from '../../services/couple-api'
import { getAuthSession } from '../../services/auth-session'
import { authenticatedRequest } from '../../services/api-client'

import './index.scss'

// Step 6.80.25：快速决策默认显示；高级条件仅主动展开。保留既有数据提交与身份逻辑。
// 旧版 api-client.ts 的 ApiData 类型仅声明标量，但 Taro.request 实际支持 JSON 数组。
// 因此仅在此处对已严格校验的条件载荷做局部类型转换，不改变统一认证与重试行为。
type Feature =
  | 'indoor' | 'outdoor' | 'quiet' | 'vegetarian'
  | 'wheelchair_accessible' | 'public_transport' | 'pet_friendly'
type Currency = 'CNY' | 'GBP' | 'USD' | 'EUR'
type Side = 'A' | 'B'

interface ConditionValues {
  budget_max_minor: number | null
  available_minutes: number | null
  required_features: Feature[]
  option_cost_minor: number | null
  option_minutes: number | null
  offered_features: Feature[]
  currency: Currency | null
}
interface ConditionRow extends ConditionValues {
  case_id: string
  edit_revision: number
  side: Side
  submitted_by: string
}
interface ConditionsOverview {
  case_id: string
  edit_revision: number
  partner_a: ConditionRow | null
  partner_b: ConditionRow | null
  editable: boolean
}

const FEATURE_OPTIONS: { key: Feature; label: string }[] = [
  { key: 'indoor', label: '室内' },
  { key: 'outdoor', label: '户外' },
  { key: 'quiet', label: '安静' },
  { key: 'vegetarian', label: '素食友好' },
  { key: 'wheelchair_accessible', label: '无障碍' },
  { key: 'public_transport', label: '公共交通方便' },
  { key: 'pet_friendly', label: '允许宠物' }
]
const CURRENCIES: { key: Currency; label: string }[] = [
  { key: 'CNY', label: '¥ 人民币' },
  { key: 'GBP', label: '£ 英镑' },
  { key: 'USD', label: '$ 美元' },
  { key: 'EUR', label: '€ 欧元' }
]

const cardText = '#34445e'
const mutedText = '#8193ae'
const smallTextStyle = { display: 'block', fontSize: '13px', lineHeight: '1.55', color: mutedText }
const itemLabelStyle = { display: 'block', marginTop: '18px', marginBottom: '9px', fontSize: '15px', fontWeight: '600' as const, color: cardText }
const itemInputStyle = { width: '100%', height: '46px', backgroundColor: '#ffffff', border: '1px solid #e5eaf4', borderRadius: '12px', padding: '0 14px', fontSize: '15px', color: cardText, boxSizing: 'border-box' as const }

function parseMoney(raw: string, label: string): number | null {
  const value = raw.trim()
  if (!value) return null
  if (!/^\d+(?:\.\d{1,2})?$/.test(value)) {
    throw new Error(`${label}请输入非负金额，最多两位小数`)
  }
  const [whole, fraction = ''] = value.split('.')
  const minor = Number(whole) * 100 + Number(fraction.padEnd(2, '0'))
  if (!Number.isSafeInteger(minor) || minor > 1000000000) {
    throw new Error(`${label}超出允许范围`)
  }
  return minor
}

function parseMinutes(raw: string, label: string): number | null {
  const value = raw.trim()
  if (!value) return null
  if (!/^\d+$/.test(value)) {
    throw new Error(`${label}请输入整数分钟`)
  }
  const minutes = Number(value)
  if (!Number.isSafeInteger(minutes) || minutes < 1 || minutes > 10080) {
    throw new Error(`${label}必须在 1 至 10080 分钟之间`)
  }
  return minutes
}

function moneyText(value: number | null): string {
  return value === null ? '' : String(value / 100)
}

function includesExactly(a: Feature[], b: Feature[]): boolean {
  return a.length === b.length && a.every(value => b.includes(value))
}
function matchesConditions(saved: ConditionRow, expected: ConditionValues): boolean {
  return saved.budget_max_minor === expected.budget_max_minor &&
    saved.available_minutes === expected.available_minutes &&
    saved.option_cost_minor === expected.option_cost_minor &&
    saved.option_minutes === expected.option_minutes &&
    saved.currency === expected.currency &&
    includesExactly(saved.required_features, expected.required_features) &&
    includesExactly(saved.offered_features, expected.offered_features)
}

async function readConditions(caseId: string): Promise<ConditionsOverview> {
  return authenticatedRequest<ConditionsOverview>(
    `/api/v1/decisions/${caseId}/constraints`, 'GET'
  )
}
async function saveConditions(caseId: string, payload: ConditionValues, expected: number, guard: PagePrivacyLease): Promise<ConditionRow> {
  guard.assert()
  validateEditRevision(expected)
  const data = { ...payload, expected_edit_revision: expected }
  const saved = await authenticatedRequest<ConditionRow>(
    `/api/v1/decisions/${caseId}/constraints`, 'PATCH', data, { assertBeforeSend: () => guard.assert() }
  )
  guard.assert()
  if (saved?.case_id !== caseId || saved.edit_revision !== expected + 1) throw new Error('条件提交结果未确认，请刷新')
  return saved
}

function MyProposal({ guard }: PrivacyPageProps) {
  const router = useRouter()
  const caseId = typeof router.params?.caseId === 'string' ? router.params.caseId : ''
  const isDemo = !caseId

  const [option, setOption] = useState('')
  const [reason, setReason] = useState('')
  const [decision, setDecision] = useState<DecisionResult | null>(null)
  const [mySide, setMySide] = useState<Side | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [submittedSide, setSubmittedSide] = useState<Side | null>(null)
  const requestVersion = useRef(0)
  const writeLock = useRef(false)
  const confirmationLock = useRef(false)

  const [expanded, setExpanded] = useState(false)
  const [structuredEnabled, setStructuredEnabled] = useState(false)
  const [myConditionsSaved, setMyConditionsSaved] = useState(false)
  const [partnerConditionsSaved, setPartnerConditionsSaved] = useState(false)
  const [conditionsLoaded, setConditionsLoaded] = useState(false)
  const [conditionsRevision, setConditionsRevision] = useState<number | null>(null)
  const [conditionsError, setConditionsError] = useState('')
  const [conditionsEditable, setConditionsEditable] = useState(false)
  const [budget, setBudget] = useState('')
  const [timeAvailable, setTimeAvailable] = useState('')
  const [optionCost, setOptionCost] = useState('')
  const [optionTime, setOptionTime] = useState('')
  const [currency, setCurrency] = useState<Currency | ''>('')
  const [requiredFeatures, setRequiredFeatures] = useState<Feature[]>([])
  const [offeredFeatures, setOfferedFeatures] = useState<Feature[]>([])
  const [saveNotice, setSaveNotice] = useState('')

  const loadDecision = async () => {
    try {
    if (!guard.current()) return

    if (isDemo || writeLock.current || confirmationLock.current) return
    const version = ++requestVersion.current
    setLoading(true)
    setError('')
    setConditionsLoaded(false)
    setConditionsRevision(null)
    setConditionsError('')
    setSaveNotice('')
    try {
      // 独立登录身份确定 A/B，绝不能用“谁发起邀请”推断归属。
      const detail = await guard.run(() => getDecisionDetail(caseId))
      if (detail.case_id !== caseId || !Number.isInteger(detail.edit_revision) || detail.edit_revision < 1 || detail.edit_revision > 2147483647) throw new Error('编辑版本无效，请刷新')
      const couple = await guard.run(() => getMyCouple())
      if (version !== requestVersion.current) return
      const userId = getAuthSession()?.userId
      const side: Side | null = userId === couple.partner_a_id ? 'A'
        : userId === couple.partner_b_id ? 'B' : null
      if (!side) throw new Error('无法确认当前账户的情侣身份，请重新登录')
      setMySide(side)
      setDecision(detail)
      const myOption = side === 'A' ? detail.option_a : detail.option_b
      const myReason = side === 'A' ? detail.reason_a : detail.reason_b
      setOption(myOption || '')
      setReason(myReason || '')
      setSubmittedSide(myOption?.trim() && myReason?.trim() ? side : null)

      // 条件读取失败不阻断“普通文字方案”，但不可盲目覆盖未知条件。
      try {
        const overview = await guard.run(() => readConditions(caseId))
        if (version !== requestVersion.current) return
        if (overview.case_id !== caseId || overview.edit_revision !== detail.edit_revision) throw new Error('方案或条件已变化，请刷新')
        const ownRow = side === 'A' ? overview.partner_a : overview.partner_b
        const partnerRow = side === 'A' ? overview.partner_b : overview.partner_a
        setMyConditionsSaved(Boolean(ownRow))
        setPartnerConditionsSaved(Boolean(partnerRow))
        setConditionsEditable(overview.editable)
        setConditionsLoaded(true)
        setConditionsRevision(overview.edit_revision)
        setStructuredEnabled(Boolean(ownRow))
        // 再次进入页面也保持快速填写的简洁布局；已保存条件不会丢失。
        setExpanded(false)
        setBudget(moneyText(ownRow?.budget_max_minor ?? null))
        setTimeAvailable(ownRow?.available_minutes === null || ownRow?.available_minutes === undefined ? '' : String(ownRow.available_minutes))
        setOptionCost(moneyText(ownRow?.option_cost_minor ?? null))
        setOptionTime(ownRow?.option_minutes === null || ownRow?.option_minutes === undefined ? '' : String(ownRow.option_minutes))
        setCurrency(ownRow?.currency || '')
        setRequiredFeatures(ownRow?.required_features || [])
        setOfferedFeatures(ownRow?.offered_features || [])
      } catch (caught) {
      if (!guard.current()) return

        if (version !== requestVersion.current) return
        setConditionsError(caught instanceof Error ? caught.message : '暂时无法读取附加条件')
        setConditionsLoaded(false)
      }
    } catch (caught) {
      if (!guard.current()) return

      if (version !== requestVersion.current) return
      setDecision(null)
      setMySide(null)
      setError(caught instanceof Error ? caught.message : '无法读取决策信息')
    } finally {
      if (version === requestVersion.current) setLoading(false)
    }
  
    } catch {
      if (guard.current()) guard.fire(() => Taro.showToast({title:'操作未确认，请刷新',icon:'none'}))
      return
    }
  }

  useEffect(() => {
    if (!isDemo) void loadDecision()
  }, [])

  const canSubmit = isDemo || (
    !!decision && !!mySide && decision.invitation_status === 'accepted' &&
    decision.status === 'created' && decision.edit_revision < 2147483647
  )
  const inputsEnabled = !submitting && canSubmit
  const structuredInputsEnabled = inputsEnabled && (isDemo || conditionsEditable)

  const toggleFeature = (feature: Feature, kind: 'required' | 'offered') => {
    if (!structuredInputsEnabled) return
    if (kind === 'required') {
      setRequiredFeatures(previous => previous.includes(feature)
        ? previous.filter(item => item !== feature) : [...previous, feature])
    } else {
      setOfferedFeatures(previous => previous.includes(feature)
        ? previous.filter(item => item !== feature) : [...previous, feature])
    }
  }

  const handleSubmit = async () => {
    try {
    if (!guard.current()) return

    if (loading || submitting || writeLock.current || confirmationLock.current) return
    const cleanedOption = option.trim()
    const cleanedReason = reason.trim()
    if (!cleanedOption || !cleanedReason) {
      guard.fire(() => Taro.showToast({ title: '请填写方案和理由', icon: 'none' }))
      return
    }
    if (isDemo) {
      guard.fire(() => Taro.showToast({ title: '演示模式，不会保存', icon: 'none', duration: 2500 }))
      return
    }
    if (!canSubmit) {
      guard.fire(() => Taro.showToast({ title: '邀请未接受或已进入推荐阶段', icon: 'none' }))
      return
    }

    const loaded = decision
    if (!loaded) return
    const expected = loaded.edit_revision
    const viewVersion = requestVersion.current
    let conditionPayload: ConditionValues | null = null
    if (structuredEnabled) {
      if (!conditionsLoaded || conditionsRevision !== expected || expected >= 2147483646) {
        guard.fire(() => Taro.showToast({ title: '请先确认已有条件', icon: 'none' }))
        return
      }
      try {
        const budgetValue = parseMoney(budget, '预算上限')
        const costValue = parseMoney(optionCost, '预计费用')
        conditionPayload = {
          budget_max_minor: budgetValue,
          available_minutes: parseMinutes(timeAvailable, '可用时间'),
          required_features: requiredFeatures,
          option_cost_minor: costValue,
          option_minutes: parseMinutes(optionTime, '方案预计耗时'),
          offered_features: offeredFeatures,
          currency: budgetValue !== null || costValue !== null ? currency as Currency : null
        }
        if ((budgetValue !== null || costValue !== null) && !currency) {
          throw new Error('填写金额时请选择币种')
        }
        if (budgetValue !== null && costValue === null) {
          throw new Error('填写预算时，请同时填写自己方案的预计费用')
        }
        if (conditionPayload.available_minutes !== null && conditionPayload.option_minutes === null) {
          throw new Error('填写可用时间时，请同时填写自己方案的预计耗时')
        }
      } catch (caught) {
      if (!guard.current()) return

        guard.fire(() => Taro.showModal({
          title: '附加条件需要检查',
          content: caught instanceof Error ? caught.message : '请检查附加条件',
          showCancel: false
        }))
        return
      }
      if (!myConditionsSaved) {
        confirmationLock.current = true
        let agreed = false
        try {
          const answer = await guard.run(() => Taro.showModal({
            title: '启用条件比较？',
            content: '启用后，另一半也必须保存自己的条件记录，才能生成结构化建议。当前版本没有撤销条件模式的入口。',
            confirmText: '确认启用', cancelText: '再想想'
          }))
          agreed = answer.confirm
        } finally {
          confirmationLock.current = false
        }
        if (!agreed) return
      }
    }

    guard.assert()
    if (viewVersion !== requestVersion.current || writeLock.current || confirmationLock.current) return
    writeLock.current = true
    setSubmitting(true)
    setSaveNotice('')
    try {
      const result = await guard.run(() => submitMyProposal(caseId, cleanedOption, cleanedReason, expected, guard))
      setSubmittedSide(result.side)
      setDecision(result.decision)
      setConditionsRevision(previous => previous === expected ? result.decision.edit_revision : null)

      if (!conditionPayload) {
        setSaveNotice(partnerConditionsSaved
          ? '方案已保存。另一半已启用条件比较；你也需要参与条件填写才能生成 V2 建议。'
          : '方案和理由已保存。')
        guard.fire(() => Taro.showToast({ title: '我的想法已保存', icon: 'success' }))
        return
      }

      // 第二次写入只发生在用户主动启用结构化条件时。
      // 两次 PATCH 不是同一个事务，必须区分“方案已保存”和“条件已确认”。
      try {
        const saved = await guard.run(() => saveConditions(caseId, conditionPayload!, result.decision.edit_revision, guard))
        if (saved.side !== result.side) throw new Error('条件提交结果未确认，请刷新')
        setDecision({ ...result.decision, edit_revision: saved.edit_revision })
        setConditionsRevision(saved.edit_revision)
        setMyConditionsSaved(true)
        setConditionsLoaded(true)
        setSaveNotice('方案及结构化条件均已由服务器确认保存。请等待另一半填写条件。')
        guard.fire(() => Taro.showToast({ title: '方案与条件已保存', icon: 'success' }))
      } catch (caught) {
      if (!guard.current()) return

        // Do not upgrade the stale form to a fresh edit version on an uncertain response.
        setDecision(null)
        setConditionsLoaded(false)
        setConditionsRevision(null)
        setError('请重新加载当前方案和条件后再编辑')
        // 只使用 GET 核查是否已保存；绝不因超时自动重发 PATCH。
        let confirmed = false
        try {
          const overview = await guard.run(() => readConditions(caseId))
          const own = result.side === 'A' ? overview.partner_a : overview.partner_b
          confirmed = overview.case_id === caseId && overview.edit_revision === result.decision.edit_revision + 1 && !!own && matchesConditions(own, conditionPayload!)
          if (confirmed) {
            setMyConditionsSaved(true)
            setConditionsLoaded(true)
          }
        } catch {
      if (!guard.current()) return

          // 保留不确定状态，交由用户后续刷新确认。
        }
        if (confirmed) {
          setSaveNotice('方案和条件均已保存，已从服务器重新核对。')
          guard.fire(() => Taro.showToast({ title: '方案与条件已保存', icon: 'success' }))
        } else {
          setSaveNotice('文字方案已保存；附加条件是否成功尚未确认。请刷新核对，勿连续重复提交。')
          await guard.run(() => Taro.showModal({
            title: '文字方案已保存',
            content: '附加条件未获得成功确认。请返回或刷新本页查看状态，确认后再决定是否手动重试。\n\n详情：' +
              (caught instanceof Error ? caught.message : '网络异常'),
            showCancel: false
          }))
        }
      }
    } catch (caught) {
      if (!guard.current()) return

      setDecision(null)
      setConditionsLoaded(false)
      setConditionsRevision(null)
      setError('请重新加载当前方案和条件后再编辑')
      // 文字方案 PATCH 未获得成功响应时，不自动重发写入。
      setSaveNotice('方案提交未获得成功确认，请重新进入本页核对服务器状态后再操作。')
      await guard.run(() => Taro.showModal({
        title: '请检查方案状态',
        content: caught instanceof Error ? caught.message : '提交失败，请刷新确认',
        showCancel: false
      }))
    } finally {
      writeLock.current = false
      setSubmitting(false)
    }
  
    } catch {
      if (guard.current()) guard.fire(() => Taro.showToast({title:'操作未确认，请刷新',icon:'none'}))
      return
    }
  }

  return (
    <View className='proposal-page'>
      <View className='proposal-content'>
        <Text className='proposal-tag'>MY PROPOSAL</Text>
        <Text className='proposal-title'>说说你的想法 ♡</Text>
        <Text className='proposal-subtitle'>认真表达自己的期待，也是理解彼此的第一步。</Text>

        <View className='proposal-topic-card'>
          <Text className='proposal-topic-label'>{isDemo ? '决策主题 · 演示数据' : '真实共同决策'}</Text>
          {isDemo ? (
            <Text className='proposal-topic'>一起看电影</Text>
          ) : loading ? (
            <Text className='proposal-topic'>正在读取决策…</Text>
          ) : error ? (
            <>
              <Text className='proposal-partner-status'>加载失败：{error}</Text>
              <Button onClick={() => void loadDecision()}>重新加载</Button>
            </>
          ) : (
            <>
              <Text className='proposal-topic'>{decision?.title || '等待决策信息'}</Text>
              <Text className='proposal-partner-status'>
                {decision?.invitation_status === 'accepted'
                  ? decision.status === 'created' ? '双方已进入独立填写阶段' : '当前决策已进入后续阶段，只能查看已保存的内容'
                  : decision?.invitation_status === 'pending' ? '等待另一半接受邀请' : '当前邀请尚不可提交方案'}
              </Text>
            </>
          )}
        </View>

        <View className='proposal-form'>
          <Text className='proposal-heading' style={{ marginBottom: '8px' }}>我的想法</Text>
          <Text style={{ ...smallTextStyle, marginBottom: '24px' }}>快速决策只需填写方案和理由，其他条件均可选。</Text>
          <Text className='proposal-label'>我的方案</Text>
          <Input className='proposal-input'
            placeholder='例如：去电影院看新上映的电影' maxlength={200}
            value={option} disabled={!inputsEnabled} onInput={e => setOption(e.detail.value)}
          />
          <Text className='proposal-label'>我的理由</Text>
          <Textarea className='proposal-textarea'
            placeholder='为什么你倾向这个方案？说说你的想法和期待……' maxlength={500}
            value={reason} disabled={!inputsEnabled} onInput={e => setReason(e.detail.value)}
          />
          <Text className='proposal-hint'>不用担心谁的方案更好，重要的是让另一半理解你的想法。</Text>
        </View>

        {/* 高级条件是主动选择的附加功能。收起时不显示大块表单。 */}
        <View style={{ marginBottom: '24px' }}>
          {partnerConditionsSaved && !myConditionsSaved && (
            <View style={{ backgroundColor: '#fff6e8', borderRadius: '12px', padding: '12px 14px', marginBottom: '10px' }}>
              <Text style={{ ...smallTextStyle, color: '#996b35' }}>
                另一半已启用条件比较。要生成结构化建议，你也需要保存自己的条件记录。
              </Text>
            </View>
          )}
          <View
            onClick={() => setExpanded(previous => !previous)}
            style={{
              backgroundColor: '#f2f0ff', borderRadius: '14px', padding: '14px 16px',
              border: '1px solid #e8e8f6'
            }}
          >
            <View style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <Text style={{ fontSize: '15px', fontWeight: '600', color: cardText }}>
                {myConditionsSaved ? '✓ 已保存高级条件' : structuredEnabled ? '✓ 已选择高级条件' : '＋ 高级条件（可选）'}
              </Text>
              <Text style={{ fontSize: '13px', color: '#7d86a0' }}>{expanded ? '收起 ⌃' : '展开 ⌄'}</Text>
            </View>
            <Text style={{ ...smallTextStyle, marginTop: '5px' }}>
              预算 · 时间 · 必要条件。日常决定可直接跳过。
            </Text>
          </View>
          {conditionsError && !isDemo && (
            <View style={{ marginTop: '10px' }}>
              <Text style={{ ...smallTextStyle, color: '#b3566e' }}>
                附加条件读取失败：{conditionsError}
              </Text>
              <Button onClick={() => void loadDecision()} style={{ marginTop: '8px' }}>刷新条件状态</Button>
            </View>
          )}
          {expanded && (
            <View className='proposal-form' style={{ backgroundColor: '#f2f0ff', marginTop: '10px', marginBottom: '0' }}>
              <View
                onClick={() => {
                  if (!structuredInputsEnabled || (!isDemo && !conditionsLoaded)) return
                  if (myConditionsSaved && structuredEnabled) {
                    guard.fire(() => Taro.showToast({ title: '已保存的条件模式暂不可撤销', icon: 'none' }))
                    return
                  }
                  setStructuredEnabled(previous => !previous)
                }}
                style={{
                  border: '1px solid #dfe5f4', borderRadius: '12px',
                  padding: '14px', backgroundColor: structuredEnabled ? '#e5f1ff' : '#fff'
                }}
              >
                <Text style={{ display: 'block', fontSize: '15px', fontWeight: '600', color: cardText }}>
                  {structuredEnabled ? '☑ 我参与条件比较' : '□ 我想参与条件比较'}
                </Text>
                <Text style={{ ...smallTextStyle, marginTop: '5px' }}>
                  只有勾选并保存后才会启用；双方都需要提交条件记录。
                </Text>
              </View>
              {structuredEnabled && (
                <>
                  <Text style={itemLabelStyle}>币种（填写金额时必选）</Text>
                  <View style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                    {CURRENCIES.map(item => (
                      <View key={item.key}
                        onClick={() => { if (structuredInputsEnabled) setCurrency(item.key) }}
                        style={{ backgroundColor: currency === item.key ? '#dceaff' : '#ffffff',
                          border: currency === item.key ? '1px solid #759bdf' : '1px solid #e5eaf4',
                          borderRadius: '10px', padding: '8px 12px' }}>
                        <Text style={{ fontSize: '14px', color: cardText }}>{item.label}</Text>
                      </View>
                    ))}
                  </View>

                  <Text style={itemLabelStyle}>我的预算上限</Text>
                  <Input type='digit' value={budget} disabled={!structuredInputsEnabled} onInput={e => setBudget(e.detail.value)}
                    placeholder='例如：30.00' style={itemInputStyle} />
                  <Text style={itemLabelStyle}>我的可用时间（分钟）</Text>
                  <Input type='number' value={timeAvailable} disabled={!structuredInputsEnabled}
                    onInput={e => setTimeAvailable(e.detail.value)} placeholder='例如：180' style={itemInputStyle} />
                  <Text style={itemLabelStyle}>我的方案预计费用</Text>
                  <Input type='digit' value={optionCost} disabled={!structuredInputsEnabled} onInput={e => setOptionCost(e.detail.value)}
                    placeholder='例如：25.00' style={itemInputStyle} />
                  <Text style={itemLabelStyle}>我的方案预计耗时（分钟）</Text>
                  <Input type='number' value={optionTime} disabled={!structuredInputsEnabled}
                    onInput={e => setOptionTime(e.detail.value)} placeholder='例如：120' style={itemInputStyle} />

                  <Text style={itemLabelStyle}>我的必要条件（可多选）</Text>
                  <View style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                    {FEATURE_OPTIONS.map(item => {
                      const selected = requiredFeatures.includes(item.key)
                      return (
                        <View key={item.key} onClick={() => toggleFeature(item.key, 'required')}
                          style={{ backgroundColor: selected ? '#dceaff' : '#ffffff',
                            border: selected ? '1px solid #759bdf' : '1px solid #e5eaf4',
                            borderRadius: '10px', padding: '8px 12px' }}>
                          <Text style={{ fontSize: '14px', color: cardText }}>{selected ? '✓ ' : ''}{item.label}</Text>
                        </View>
                      )
                    })}
                  </View>
                  <Text style={itemLabelStyle}>我的方案实际具备的条件（可多选）</Text>
                  <View style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                    {FEATURE_OPTIONS.map(item => {
                      const selected = offeredFeatures.includes(item.key)
                      return (
                        <View key={item.key} onClick={() => toggleFeature(item.key, 'offered')}
                          style={{ backgroundColor: selected ? '#dceaff' : '#ffffff',
                            border: selected ? '1px solid #759bdf' : '1px solid #e5eaf4',
                            borderRadius: '10px', padding: '8px 12px' }}>
                          <Text style={{ fontSize: '14px', color: cardText }}>{selected ? '✓ ' : ''}{item.label}</Text>
                        </View>
                      )
                    })}
                  </View>
                  <Text style={{ ...smallTextStyle, marginTop: '18px' }}>
                    金额以所选币种填写（如 £30 填 30）。有预算要求时，双方都需填预计费用并统一币种；
                    有可用时间限制时，双方都需填预计耗时。系统不会核实价格或实际安排。
                  </Text>
                  {myConditionsSaved && (
                    <Text style={{ ...smallTextStyle, color: '#488774', marginTop: '16px' }}>
                      ✓ 已有本人条件记录。仅在生成建议前可修改。
                    </Text>
                  )}
                </>
              )}
            </View>
          )}
        </View>

        <View className='proposal-partner-card'>
          <Text className='proposal-partner-title'>另一半的想法</Text>
          <Text className='proposal-partner-status'>由另一半在自己的账号中独立填写</Text>
          <Text className='proposal-partner-description'>
            每个人只能提交自己的方案和理由。若启用条件比较，也需要另一半单独提交条件。
          </Text>
        </View>

        {submittedSide && !isDemo && (
          <View className='proposal-partner-card'>
            <Text className='proposal-partner-title'>♡ 我的想法已保存</Text>
            <Text className='proposal-partner-description'>
              服务器已确认保存你的方案和理由。
              {myConditionsSaved ? '你的结构化条件也已保存。' : ''}
            </Text>
          </View>
        )}
        {saveNotice !== '' && (
          <Text style={{ display: 'block', color: '#567491', fontSize: '13px', lineHeight: '1.55', marginBottom: '14px' }}>
            {saveNotice}
          </Text>
        )}

        <Button className='proposal-button'
          loading={submitting} disabled={submitting || loading || (!isDemo && !canSubmit)}
          onClick={() => void handleSubmit()}>
          {submitting ? '正在保存…' : isDemo ? '检查我的填写' : structuredEnabled ? '保存方案与附加条件' : '保存我的方案和理由'}
        </Button>
        <Text className='proposal-notice'>
          {isDemo ? '当前仅为前端演示，不会保存或提交真实方案。'
            : '真实方案通过微信登录身份提交；预算与条件仅在你主动启用时保存。'}
        </Text>
      </View>
    </View>
  )
}

export default privacyPage(MyProposal)
