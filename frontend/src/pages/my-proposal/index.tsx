
import { useState } from 'react'
import Taro, { useDidShow, useRouter } from '@tarojs/taro'
import {
  View,
  Text,
  Input,
  Textarea,
  Button
} from '@tarojs/components'

import {
  getDecisionDetail,
  submitMyProposal
} from '../../services/decision-api'

import type {
  DecisionResult
} from '../../services/decision-api'

import './index.scss'

export default function MyProposal() {
  const router = useRouter()

  // 从页面地址读取真实决策 ID
  const caseId = router.params?.caseId || ''

  // 没有 ID 时保留演示模式
  const isDemo = !caseId

  const [option, setOption] = useState('')
  const [reason, setReason] = useState('')

  const [decision, setDecision] =
    useState<DecisionResult | null>(null)

  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const [submittedSide, setSubmittedSide] =
    useState<'A' | 'B' | null>(null)

  // 读取真实决策信息
  const loadDecision = async () => {
    if (isDemo) return

    setLoading(true)
    setError('')

    try {
      const result = await getDecisionDetail(caseId)
      setDecision(result)
    } catch (err) {
      const message = err instanceof Error
        ? err.message
        : '无法读取决策信息'

      setDecision(null)
      setError(message)
    } finally {
      setLoading(false)
    }
  }

  // 每次进入真实方案页面时刷新
  useDidShow(() => {
    if (!isDemo) {
      void loadDecision()
    }
  })

  // 只有接受邀请后才允许提交
  const canSubmit =
    isDemo ||
    (
      decision !== null &&
      decision.invitation_status === 'accepted'
    )

  // 检查并提交我的方案
  const handleSubmit = async () => {
    if (submitting) return

    const cleanedOption = option.trim()
    const cleanedReason = reason.trim()

    if (!cleanedOption || !cleanedReason) {
      Taro.showToast({
        title: '请填写方案和理由',
        icon: 'none'
      })
      return
    }

    // 演示模式不发送任何请求
    if (isDemo) {
      Taro.showToast({
        title: '演示模式，不会保存',
        icon: 'none',
        duration: 2500
      })
      return
    }

    if (!canSubmit) {
      Taro.showToast({
        title: '请等待另一半接受邀请',
        icon: 'none'
      })
      return
    }

    setSubmitting(true)

    try {
      // 由后端根据登录身份确定 A/B
      // 前端只发送我的方案和理由
      const result = await submitMyProposal(
        caseId,
        cleanedOption,
        cleanedReason
      )

      // 必须由后端确认保存成功
      setSubmittedSide(result.side)
      setDecision(result.decision)

      Taro.showToast({
        title: '我的想法已保存',
        icon: 'success'
      })
    } catch (err) {
      const message = err instanceof Error
        ? err.message
        : '提交失败，请稍后重试'

      Taro.showToast({
        title: message.slice(0, 18),
        icon: 'none',
        duration: 2500
      })
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <View className='proposal-page'>
      <View className='proposal-content'>

        <Text className='proposal-tag'>
          MY PROPOSAL
        </Text>

        <Text className='proposal-title'>
          说说你的想法 ♡
        </Text>

        <Text className='proposal-subtitle'>
          认真表达自己的期待，
          也是理解彼此的第一步。
        </Text>

        {/* 决策主题 */}
        <View className='proposal-topic-card'>
          <Text className='proposal-topic-label'>
            {isDemo
              ? '决策主题 · 演示数据'
              : '真实共同决策'}
          </Text>

          {isDemo ? (
            <Text className='proposal-topic'>
              一起看电影
            </Text>
          ) : loading ? (
            <Text className='proposal-topic'>
              正在读取决策…
            </Text>
          ) : error ? (
            <>
              <Text className='proposal-partner-status'>
                加载失败：{error}
              </Text>

              <Button onClick={() => void loadDecision()}>
                重新加载
              </Button>
            </>
          ) : (
            <>
              <Text className='proposal-topic'>
                {decision?.title || '等待决策信息'}
              </Text>

              <Text className='proposal-partner-status'>
                {decision?.invitation_status === 'accepted'
                  ? '双方已进入独立填写阶段'
                  : decision?.invitation_status === 'pending'
                    ? '等待另一半接受邀请'
                    : '当前邀请尚不可提交方案'}
              </Text>
            </>
          )}
        </View>

        {/* 我的方案 */}
        <View className='proposal-form'>
          <Text className='proposal-heading'>
            我的想法
          </Text>

          <Text className='proposal-label'>
            我的方案
          </Text>

          <Input
            className='proposal-input'
            placeholder='例如：去电影院看新上映的电影'
            maxlength={200}
            value={option}
            disabled={submitting}
            onInput={e => setOption(e.detail.value)}
          />

          <Text className='proposal-label'>
            我的理由
          </Text>

          <Textarea
            className='proposal-textarea'
            placeholder='为什么你倾向这个方案？说说你的想法和期待……'
            maxlength={500}
            value={reason}
            disabled={submitting}
            onInput={e => setReason(e.detail.value)}
          />

          <Text className='proposal-hint'>
            不用担心谁的方案更好，
            重要的是让另一半理解你的想法。
          </Text>
        </View>

        {/* 另一半的状态 */}
        <View className='proposal-partner-card'>
          <Text className='proposal-partner-title'>
            另一半的想法
          </Text>

          <Text className='proposal-partner-status'>
            由另一半在自己的账号中独立填写
          </Text>

          <Text className='proposal-partner-description'>
            每个人只能提交自己的方案和理由。
            双方都完成后，才能进入共同决策建议。
          </Text>
        </View>

        {/* 后端提交成功后的状态 */}
        {submittedSide && !isDemo && (
          <View className='proposal-partner-card'>
            <Text className='proposal-partner-title'>
              ♡ 我的想法已保存
            </Text>

            <Text className='proposal-partner-description'>
              服务器已确认保存你的方案和理由。
              请等待双方完成填写。
            </Text>
          </View>
        )}

        {/* 提交按钮 */}
        <Button
          className='proposal-button'
          loading={submitting}
          disabled={
            submitting ||
            loading ||
            (!isDemo && !canSubmit)
          }
          onClick={handleSubmit}
        >
          {submitting
            ? '正在保存…'
            : isDemo
              ? '检查我的填写'
              : '保存我的方案和理由'}
        </Button>

        <Text className='proposal-notice'>
          {isDemo
            ? '当前仅为前端演示，不会保存或提交真实方案。'
            : '真实方案通过微信登录身份提交，不能代替另一半填写。'}
        </Text>

      </View>
    </View>
  )
}
