import { useRef, useState } from 'react'
import Taro, { useDidShow, useRouter } from '@tarojs/taro'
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

// 真实共同决策建议页：不在前端判断谁赢谁输。
// 用户身份、是否允许生成建议、是否重复生成，最终由 FastAPI 验证。
export default function DecisionRecommendation() {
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
  const generationLock = useRef(false)
  const requestVersion = useRef(0)

  const readPage = async () => {
    const version = ++requestVersion.current
    setLoading(true)
    setLoadingError('')
    setRecommendation(null)
    setDecision(null)

    if (!caseId) {
      setLoadingError('没有收到决策编号，请从「我的决策」重新进入')
      setLoading(false)
      return
    }

    try {
      const detail = await getDecisionDetail(caseId)
      if (version !== requestVersion.current) return
      setDecision(detail)

      // 已生成的建议必须从服务器读取，不能再次 POST。
      if (
        detail.status === 'recommended' ||
        detail.status === 'awaiting_outcome' ||
        detail.status === 'completed'
      ) {
        const saved = await getDecisionRecommendation(caseId)
        if (version !== requestVersion.current) return
        setRecommendation(saved)
      }
    } catch (error) {
      if (version !== requestVersion.current) return
      const message = error instanceof Error
        ? error.message
        : '读取共同决策失败，请稍后再试'
      setLoadingError(message)
    } finally {
      if (version === requestVersion.current) setLoading(false)
    }
  }

  useDidShow(() => {
    void readPage()
  })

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

  const generate = async () => {
    if (!canGenerate || generating || generationLock.current || !caseId) return

    const confirmation = await Taro.showModal({
      title: '生成共同决策建议？',
      content: '会根据双方提交的方案和理由生成并保存一份规则建议。每份决策只生成一次，建议不代表任何一方获胜。',
      confirmText: '生成建议',
      cancelText: '再想想'
    })
    if (!confirmation.confirm || generationLock.current) return

    generationLock.current = true
    setGenerating(true)
    try {
      const result = await createDecisionRecommendation(caseId)
      setRecommendation(result)
      setDecision(previous => previous
        ? { ...previous, status: result.status }
        : previous)
      Taro.showToast({ title: '建议已生成', icon: 'success' })
    } catch (error) {
      const message = error instanceof Error ? error.message : '生成建议失败'
      // 第二部手机可能已经生成过。只尝试 GET，不会重复 POST。
      if (message.includes('已生成建议') || message.includes('重复推荐')) {
        try {
          const saved = await getDecisionRecommendation(caseId)
          setRecommendation(saved)
          setDecision(previous => previous
            ? { ...previous, status: saved.status }
            : previous)
          return
        } catch {
          // 保留原来的具体业务错误，用户可选择刷新。
        }
      }
      Taro.showModal({
        title: '暂时无法生成建议',
        content: message,
        showCancel: false
      })
    } finally {
      generationLock.current = false
      setGenerating(false)
    }
  }

  return (
    <View style={{ minHeight: '100vh', backgroundColor: '#f7f8fc', padding: '28px 20px', boxSizing: 'border-box' }}>
      <Text style={{ display: 'block', color: '#8da0c0', letterSpacing: '2px', fontSize: '11px', marginBottom: '8px' }}>
        OUR RECOMMENDATION
      </Text>
      <Text style={{ display: 'block', color: '#34415e', fontWeight: 'bold', fontSize: '24px', marginBottom: '8px' }}>
        一起寻找答案 ♡
      </Text>
      <Text style={{ display: 'block', color: '#78849c', fontSize: '13px', lineHeight: '22px', marginBottom: '24px' }}>
        尊重双方的想法，寻找可行的共同选择，而不是评判谁对谁错。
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
        <View style={{ borderRadius: '18px', padding: '24px 18px', backgroundColor: '#f2eafa', marginBottom: '18px' }}>
          <Text style={{ display: 'block', fontWeight: 'bold', color: '#434566', fontSize: '17px', marginBottom: '14px' }}>
            ♡ 共同决策建议
          </Text>

          {recommendation ? (
            <View>
              <Text style={{ display: 'block', fontSize: '15px', color: '#384360', lineHeight: '25px', marginBottom: '16px' }}>
                {recommendation.recommendation}
              </Text>
              <Text style={{ display: 'block', fontWeight: 'bold', color: '#434566', marginBottom: '8px' }}>为什么这样建议？</Text>
              <Text style={{ display: 'block', fontSize: '13px', color: '#67738b', lineHeight: '23px' }}>
                {recommendation.recommendation_reason}
              </Text>
              <Text style={{ display: 'block', fontSize: '11px', color: '#929bb0', marginTop: '18px' }}>
                规则版本：{recommendation.rule_version} · 最终决定由双方共同作出
              </Text>
              {/* 已有服务器保存的建议后，才能前往最终决定页面。 */}
              <Button
                onClick={() => void Taro.navigateTo({
                  url: `/pages/decision-outcome/index?caseId=${encodeURIComponent(caseId)}`
                })}
                style={{ backgroundColor: '#7e9de7', color: '#ffffff', borderRadius: '14px', marginTop: '18px' }}
              >
                继续：记录我们的最终决定
              </Button>
            </View>
          ) : canGenerate ? (
            <View>
              <Text style={{ display: 'block', fontSize: '13px', color: '#67738b', lineHeight: '23px', marginBottom: '16px' }}>
                双方已填写，可以生成第一版规则建议。该功能不会读取你们的历史让步记录，也不会根据理由长短判断对错。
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
        onClick={() => void Taro.navigateBack({ delta: 1 })}
        style={{ borderRadius: '14px', backgroundColor: '#edf0f8', color: '#55647f' }}
      >
        返回我的决策
      </Button>
    </View>
  )
}
