import { privacyPage, PrivacyPageProps } from '../../components/privacy-page'
import { useRef, useState, useEffect } from 'react'
import Taro, { useRouter } from '@tarojs/taro'
import { View, Text, Button } from '@tarojs/components'

import {
  getDecisionDetail,
  getDecisionRecommendation,
  createDecisionRecommendation
} from '../../services/decision-api'

import type {
  DecisionResult,
  DecisionRecommendationResult
} from '../../services/decision-api'

import { getMyCouple } from '../../services/couple-api'
import { getAuthSession } from '../../services/auth-session'

// 真实共同决策建议页：不在前端判断谁赢谁输。
// 所有风险识别、推荐类型、身份授权和重复生成保护均以 FastAPI 为准。
// 安全建议必须与普通共同决策分流，不能引导用户继续随机裁决或强制折中。
const ORDINARY_STRATEGIES = [
  'shared_choice',
  'guided_compromise',
  'option_a_feasible',
  'option_b_feasible',
  'both_feasible',
  'neither_feasible',
  'keyword_weighted_random'
]


// 只整理服务端已经保存的建议文案，不在前端重新抽签或判断谁更合理。
// 无法准确识别旧版本格式时，原样显示服务端建议，避免截断真实内容。
type RandomDisplay = {
  side: 'A' | 'B'
  optionText: string
  reminder: string | null
}

function readSavedRandomDisplay(
  saved: DecisionRecommendationResult,
  detail: DecisionResult
): RandomDisplay | null {
  const content = saved.recommendation.trim()
  const matched = /^本次(?:通过关键词加权)?随机抽中了方案\s*([AB])\s*[：:]\s*/.exec(content)
  if (!matched) return null

  const side = matched[1] as 'A' | 'B'
  const optionText = (side === 'A' ? detail.option_a : detail.option_b)?.trim()
  if (!optionText) return null
  // 对照服务器的方案正文，防止因文案格式变化而错误展示抽签结果。
  if (!content.slice(matched[0].length).startsWith(optionText)) return null

  const remainder = content.slice(matched[0].length + optionText.length)
  // 必须确认完整方案的结束边界；新格式无法确认时回退显示原始推荐。
  if (remainder && !remainder.startsWith('。')) return null
  // 正向条件提醒没有‘提醒：’前缀。保留全部尾文，避免新格式或多句提醒丢失。
  const reminder = remainder.slice(1).replace(/^提醒[：:]/, '').trim() || null

  return { side, optionText, reminder }
}

function DecisionRecommendation({ guard }: PrivacyPageProps) {
  const router = useRouter()
  const caseId = typeof router.params.caseId === 'string'
    ? router.params.caseId
    : ''

  const [decision, setDecision] = useState<DecisionResult | null>(null)
  const [recommendation, setRecommendation] =
    useState<DecisionRecommendationResult | null>(null)
  const [loading, setLoading] = useState(true)
  const [loadingError, setLoadingError] = useState('')
  const [generating, setGenerating] = useState(false)
  // A/B 是情侣绑定角色，不是决策的邀请发起人。
  // 仅在已核实当前微信会话与情侣关系时，展示‘我的/另一半的方案’。
  const [viewerSide, setViewerSide] = useState<'A' | 'B' | null>(null)
  const generationLock = useRef(false)
  const requestVersion = useRef(0)

  const loadViewerSide = async (version: number, expectedCoupleId: string) => {
    try {
    if (!guard.current()) return

    try {
      const couple = await guard.run(() => getMyCouple())
      if (version !== requestVersion.current) return
      const session = getAuthSession()
      const userId = session?.userId.toLowerCase()
      if (!userId || couple.couple_id !== expectedCoupleId || couple.status !== 'active') return
      if (userId === couple.partner_a_id.toLowerCase()) {
        setViewerSide('A')
      } else if (userId === couple.partner_b_id.toLowerCase()) {
        setViewerSide('B')
      }
    } catch {
      if (!guard.current()) return

      // 身份辅助标签查询失败不能阻断推荐数据读取。
    }
  
    } catch {
      if (guard.current()) guard.fire(() => Taro.showToast({title:'操作未确认，请刷新',icon:'none'}))
      return
    }
  }

  const readPage = async () => {
    try {
    if (!guard.current()) return

    const version = ++requestVersion.current
    setLoading(true)
    setLoadingError('')
    setRecommendation(null)
    setDecision(null)
    setViewerSide(null)

    if (!caseId) {
      setLoadingError('没有收到决策编号，请从「我的决策」重新进入')
      setLoading(false)
      return
    }

    try {
      const detail = await guard.run(() => getDecisionDetail(caseId))
      if (version !== requestVersion.current) return
      setDecision(detail)

      // 独立读取真实登录账号身份，不延迟推荐内容加载。
      // 如果无法确认身份，就只显示方案正文，不推断它属于谁。
      void loadViewerSide(version, detail.couple_id)

      // 已生成的建议必须从服务器读取，不得重复 POST 或在前端重新推断策略。
      if (
        detail.status === 'recommended' ||
        detail.status === 'awaiting_outcome' ||
        detail.status === 'completed'
      ) {
        const saved = await guard.run(() => getDecisionRecommendation(caseId))
        if (version !== requestVersion.current) return
        setRecommendation(saved)
      }
    } catch (error) {
      if (!guard.current()) return

      if (version !== requestVersion.current) return
      const message = error instanceof Error
        ? error.message
        : '读取共同决策失败，请稍后再试'
      setLoadingError(message)
    } finally {
      if (version === requestVersion.current) setLoading(false)
    }
  
    } catch {
      if (guard.current()) guard.fire(() => Taro.showToast({title:'操作未确认，请刷新',icon:'none'}))
      return
    }
  }

  useEffect(() => {
    void readPage()
  }, [])

  const bothSubmitted = decision !== null &&
    Boolean(decision.option_a && decision.option_a.trim()) &&
    Boolean(decision.reason_a && decision.reason_a.trim()) &&
    Boolean(decision.option_b && decision.option_b.trim()) &&
    Boolean(decision.reason_b && decision.reason_b.trim())

  const canGenerate = decision !== null &&
    decision.invitation_status === 'accepted' &&
    decision.status === 'created' &&
    bothSubmitted &&
    !recommendation

  // 只使用后端持久化的 strategy，而不是在前端另写一套不一致的风险词典。
  const isSafetyRecommendation = recommendation?.strategy === 'safety_support'
  const isOrdinaryRecommendation = Boolean(
    recommendation && ORDINARY_STRATEGIES.includes(recommendation.strategy)
  )
  const isUnsupportedRecommendation = Boolean(
    recommendation && !isSafetyRecommendation && !isOrdinaryRecommendation
  )

  // 只对真正抽出 A/B 的普通推荐做友好排版；旧版、共同选择和安全策略不冒充随机结果。
  const randomDisplay = recommendation && isOrdinaryRecommendation && decision
    ? readSavedRandomDisplay(recommendation, decision)
    : null

  // 这里的‘我’指当前登录用户，不根据谁创建了本次邀请推断 A/B。
  const selectedSource = randomDisplay && viewerSide
    ? (randomDisplay.side === viewerSide ? '我的方案' : '另一半的方案')
    : null

  const generate = async () => {
    try {
    if (!guard.current()) return

    if (!canGenerate || generating || generationLock.current || !caseId) return

    const confirmation = await guard.run(() => Taro.showModal({
      title: '生成共同决策建议？',
      content: '将根据双方的方案和理由生成一次讨论建议。遇到可能的安全风险会改为安全提示。每份决策只生成一次。',
      confirmText: '生成建议',
      cancelText: '再想想'
    }))
    if (!confirmation.confirm || generationLock.current) return

    generationLock.current = true
    setGenerating(true)
    try {
      const result = await guard.run(() => createDecisionRecommendation(caseId))
      setRecommendation(result)
      setDecision(previous => previous
        ? { ...previous, status: result.status }
        : previous)
      guard.fire(() => Taro.showToast({ title: '结果已生成', icon: 'success' }))
    } catch (error) {
      if (!guard.current()) return

      const message = error instanceof Error ? error.message : '生成建议失败'
      // 另一部手机可能已经生成过。只尝试 GET，不会重复 POST。
      if (message.includes('已生成建议') || message.includes('重复推荐')) {
        try {
          const saved = await guard.run(() => getDecisionRecommendation(caseId))
          setRecommendation(saved)
          setDecision(previous => previous
            ? { ...previous, status: saved.status }
            : previous)
          return
        } catch {
      if (!guard.current()) return

          // 保留原来的具体业务错误，用户可选择刷新。
        }
      }
      guard.fire(() => Taro.showModal({
        title: '暂时无法生成建议',
        content: message,
        showCancel: false
      }))
    } finally {
      generationLock.current = false
      setGenerating(false)
    }
  
    } catch {
      if (guard.current()) guard.fire(() => Taro.showToast({title:'操作未确认，请刷新',icon:'none'}))
      return
    }
  }

  return (
    <View style={{ minHeight: '100vh', backgroundColor: '#f7f8fc', padding: '28px 20px', boxSizing: 'border-box' }}>
      <Text style={{ display: 'block', color: '#8da0c0', letterSpacing: '2px', fontSize: '11px', marginBottom: '8px' }}>
        {isSafetyRecommendation ? 'SAFETY FIRST' : 'OUR RECOMMENDATION'}
      </Text>
      <Text style={{ display: 'block', color: '#34415e', fontWeight: 'bold', fontSize: '24px', marginBottom: '8px' }}>
        {isSafetyRecommendation ? '先照顾好自己的安全' : '一起寻找答案 ♡'}
      </Text>
      <Text style={{ display: 'block', color: '#78849c', fontSize: '13px', lineHeight: '22px', marginBottom: '24px' }}>
        {isSafetyRecommendation
          ? '当描述中可能涉及人身安全、威胁或胁迫时，安全比作出共同选择更重要。'
          : '尊重双方的想法，寻找可行的共同选择，而不是评判谁对谁错。'}
      </Text>

      <View style={{ borderRadius: '18px', backgroundColor: '#fff', padding: '24px 18px', marginBottom: '18px' }}>
        {loading ? (
          <Text style={{ color: '#77849d', fontSize: '14px' }}>正在读取共同决策…</Text>
        ) : loadingError ? (
          <View>
            <Text style={{ display: 'block', color: '#b3566e', marginBottom: '16px' }}>加载失败：{loadingError}</Text>
            <Button onClick={() => void readPage()}>重新加载</Button>
          </View>
        ) : decision ? (
          <View>
            <Text style={{ display: 'block', color: '#96a0b4', fontSize: '12px', marginBottom: '6px' }}>本次共同决策</Text>
            <Text style={{ display: 'block', color: '#34415e', fontWeight: 'bold', fontSize: '20px', marginBottom: '16px' }}>{decision.title}</Text>
            <Text style={{ display: 'block', color: '#768198', fontSize: '13px', lineHeight: '22px' }}>
              {bothSubmitted ? '双方已经填写方案和理由。' : '还需要双方分别填写完整的方案和理由。'}
            </Text>
          </View>
        ) : null}
      </View>

      {!loading && !loadingError && decision && (
        <View style={{
          borderRadius: '18px',
          padding: '24px 18px',
          backgroundColor: isSafetyRecommendation ? '#fff0f1' : '#f2eafa',
          marginBottom: '18px'
        }}>
          <Text style={{
            display: 'block',
            fontWeight: 'bold',
            color: isSafetyRecommendation ? '#854859' : '#434566',
            fontSize: '17px',
            marginBottom: '14px'
          }}>
            {isSafetyRecommendation ? '安全支持提示' : '♡ 共同决策建议'}
          </Text>

          {recommendation ? (
            <View>
              {randomDisplay ? (
                <View>
                  <Text style={{ display: 'block', color: '#34415e', fontSize: '18px', fontWeight: 'bold', lineHeight: '28px', marginBottom: '14px' }}>
                    这次，我们试试这个选择 ♡
                  </Text>
                  <View style={{ backgroundColor: '#ffffff', borderRadius: '14px', padding: '18px 16px', marginBottom: '14px' }}>
                    <Text style={{ display: 'block', color: '#8d97aa', fontSize: '12px', marginBottom: '8px' }}>
                      本次选中的方案
                    </Text>
                    <Text style={{ display: 'block', color: '#34415e', fontSize: '21px', fontWeight: 'bold', lineHeight: '31px', marginBottom: selectedSource ? '10px' : '0' }}>
                      {randomDisplay.optionText}
                    </Text>
                    {selectedSource && (
                      <Text style={{ display: 'block', color: '#8794ad', fontSize: '12px' }}>
                        来自{selectedSource}
                      </Text>
                    )}
                  </View>
                  <Text style={{ display: 'block', color: '#67738b', fontSize: '13px', lineHeight: '23px', marginBottom: randomDisplay.reminder ? '16px' : '4px' }}>
                    这是一次加权随机选出的讨论建议，不代表谁的想法更正确。最后仍由你们一起决定。
                  </Text>
                  {randomDisplay.reminder && (
                    <View style={{ padding: '14px', backgroundColor: '#ffffff', borderRadius: '12px', marginTop: '12px' }}>
                      <Text style={{ display: 'block', color: '#596c89', fontWeight: 'bold', fontSize: '13px', marginBottom: '6px' }}>
                        ♡ 小提醒
                      </Text>
                      <Text style={{ display: 'block', color: '#67738b', fontSize: '13px', lineHeight: '22px' }}>
                        {randomDisplay.reminder}
                      </Text>
                    </View>
                  )}
                </View>
              ) : (
                <Text style={{ display: 'block', fontSize: '15px', color: '#384360', lineHeight: '25px', marginBottom: '16px' }}>
                  {recommendation.recommendation}
                </Text>
              )}

              {/* 风险提醒需要保留解释，但普通用户不展示算法的概率、权重和规则版本。 */}
              {isSafetyRecommendation && (
                <View>
                  <Text style={{ display: 'block', fontWeight: 'bold', color: '#854859', marginBottom: '8px' }}>
                    为什么出现安全提醒？
                  </Text>
                  <Text style={{ display: 'block', fontSize: '13px', color: '#67738b', lineHeight: '23px' }}>
                    {recommendation.recommendation_reason}
                  </Text>
                </View>
              )}

              {isSafetyRecommendation && (
                <View style={{ backgroundColor: '#fff', borderRadius: '12px', padding: '16px 14px', marginTop: '18px' }}>
                  <Text style={{ display: 'block', color: '#854859', fontWeight: 'bold', fontSize: '14px', marginBottom: '8px' }}>
                    你不需要为了达成一致而忽略自己的安全
                  </Text>
                  <Text style={{ display: 'block', color: '#67738b', fontSize: '13px', lineHeight: '22px' }}>
                    你可以停止这次讨论，不必继续提交共同决定或要求对方同意。如有现实危险，请优先前往安全地点，并联系当地紧急服务或可信赖的专业支持。
                  </Text>
                  <Text style={{ display: 'block', color: '#9099aa', fontSize: '12px', lineHeight: '20px', marginTop: '10px' }}>
                    提醒：当前仅使用有限的文字规则识别风险，可能误报或漏报，不能作为事实判断，也不能替代专业援助。
                  </Text>
                </View>
              )}

              {isUnsupportedRecommendation && (
                <View style={{ backgroundColor: '#fff', borderRadius: '12px', padding: '14px', marginTop: '18px' }}>
                  <Text style={{ display: 'block', color: '#854859', fontSize: '13px', lineHeight: '22px' }}>
                    当前建议类型暂不受此版本页面支持，为避免错误跳转，请先刷新页面或联系维护人员。
                  </Text>
                </View>
              )}

              {/* 只有服务端明确标记为普通策略才可以进入最终决定页。
                  安全提示不是双方应当折中或继续确认的建议。 */}
              {isOrdinaryRecommendation && (
                <Button
                  onClick={() => void guard.fire(() => Taro.navigateTo({
                    url: `/pages/decision-outcome/index?caseId=${encodeURIComponent(caseId)}`
                  }))}
                  style={{ backgroundColor: '#7e9de7', color: '#ffffff', borderRadius: '14px', marginTop: '18px' }}
                >
                  继续：记录我们的最终决定
                </Button>
              )}
            </View>
          ) : canGenerate ? (
            <View>
              <Text style={{ display: 'block', fontSize: '13px', color: '#67738b', lineHeight: '23px', marginBottom: '16px' }}>
                双方已填写，可以生成一份供你们讨论的建议。系统不会根据历史让步评判谁对谁错，遇到可能的安全风险时会显示安全提示。
              </Text>
              <Button
                loading={generating}
                disabled={generating}
                onClick={() => void generate()}
                style={{ backgroundColor: '#7e9de7', color: '#fff', borderRadius: '14px' }}
              >
                {generating ? '正在生成…' : '生成共同决策建议'}
              </Button>
            </View>
          ) : (
            <Text style={{ display: 'block', color: '#67738b', lineHeight: '23px', fontSize: '13px' }}>
              {decision.invitation_status !== 'accepted'
                ? '另一半尚未接受本次决策邀请。'
                : !bothSubmitted
                  ? '双方都提交完整的方案与理由后，才能生成建议。'
                  : '当前状态暂不能生成新建议，请刷新查看已有结果。'}
            </Text>
          )}
        </View>
      )}

      <Button
        onClick={() => void guard.fire(() => Taro.navigateBack({ delta: 1 }))}
        style={{ borderRadius: '14px', backgroundColor: '#edf0f8', color: '#55647f' }}
      >
        返回我的决策
      </Button>
    </View>
  )
}

export default privacyPage(DecisionRecommendation)
