import { useState } from 'react'
import Taro, { useDidShow } from '@tarojs/taro'
import { View, Text, Image } from '@tarojs/components'

import { getMyCouple } from '../../services/couple-api'
import logo from '../../assets/couplejudge-logo.png'

import './index.scss'

// 首页情侣状态
type CoupleStatus =
  | 'loading'
  | 'unlinked'
  | 'linked'
  | 'error'

export default function Index() {
  const [coupleStatus, setCoupleStatus] =
    useState<CoupleStatus>('loading')

  const [statusError, setStatusError] = useState('')

  // 查询当前用户的真实情侣关系
  const loadCoupleStatus = async () => {
    setCoupleStatus('loading')
    setStatusError('')

    try {
      // 由统一 API 模块处理：
      // 1. 检查已有登录会话
      // 2. 必要时自动微信登录
      // 3. 请求情侣关系
      // 4. HTTP 401 时重新登录并重试 GET
      const couple = await getMyCouple()

      if (couple.status === 'active') {
        setCoupleStatus('linked')
      } else {
        setCoupleStatus('error')
        setStatusError(
          '情侣关系状态异常，请稍后重试'
        )
      }

    } catch (error) {
      const message =
        error instanceof Error
          ? error.message
          : '查询失败，请稍后重试'

      // HTTP 404：后端明确表示没有情侣关系
      if (message === '没有已绑定的情侣关系') {
        setCoupleStatus('unlinked')
        return
      }

      // 网络错误、认证失败等均不能视为未绑定
      setCoupleStatus('error')
      setStatusError(message)
    }
  }

  // 每次进入首页或从其他页面返回时重新查询
  useDidShow(() => {
    void loadCoupleStatus()
  })

  // 重试情侣状态查询
  const retryCoupleStatus = () => {
    if (coupleStatus === 'loading') {
      return
    }

    // getMyCouple 内部会自动处理登录恢复
    void loadCoupleStatus()
  }

  // 打开情侣连接页面
  const openCoupleLink = () => {
    Taro.navigateTo({
      url: '/pages/couple-link/index'
    })
  }

  // 进入共同决策页面及其历史记录列表
  const openDecisions = () => {
    Taro.switchTab({
      url: '/pages/decisions/index'
    })
  }

  // 进入已经实现的爱情银行 Tab
  const openLoveBank = () => {
    Taro.switchTab({
      url: '/pages/love-bank/index'
    })
  }


  return (
    <View className='home'>
      <View className='home-content'>
        <View className='header'>
          <View className='brand-icon'>
            <Image className='brand-logo' src={logo} mode='aspectFill' />
          </View>
          <View className='brand-copy'>
            <Text className='brand-name'>之间</Text>
            <Text className='brand-en'>BTWN · 我们的共同空间</Text>
          </View>
        </View>

        <View className='hero'>
          <Text className='hero-label'>给两个人的日常决定</Text>
          <Text className='hero-title'>让理解比输赢{'\n'}更重要</Text>
          <Text className='hero-desc'>先听见彼此，再一起找到双方都愿意认可的选择。</Text>
          <View className='hero-visual'>
            <View className='hero-voice'>
              <Text className='voice-index'>A</Text>
              <Text className='voice-copy'>我的想法</Text>
            </View>
            <View className='hero-connection'>
              <View className='connection-line' />
              <Text className='connection-label'>一起商量</Text>
              <View className='connection-line' />
            </View>
            <View className='hero-voice'>
              <Text className='voice-index'>B</Text>
              <Text className='voice-copy'>你的想法</Text>
            </View>
          </View>
        </View>

        <View className={'couple-status status-' + coupleStatus}>
          <View className='status-dot' />
          <View className='status-copy'>
            {coupleStatus === 'loading' && <Text className='status-title'>正在检查情侣状态…</Text>}
            {coupleStatus === 'unlinked' && <Text className='status-title'>尚未连接另一半</Text>}
            {coupleStatus === 'linked' && <Text className='status-title'>已连接另一半</Text>}
            {coupleStatus === 'error' && (
              <>
                <Text className='status-title'>暂时无法检查连接状态</Text>
                <Text className='status-detail'>{statusError}</Text>
              </>
            )}
          </View>
          {coupleStatus === 'unlinked' && (
            <Text className='status-link' onClick={openCoupleLink}>去连接 →</Text>
          )}
          {coupleStatus === 'error' && (
            <Text className='status-link' onClick={retryCoupleStatus}>重试 →</Text>
          )}
        </View>

        <View className='section-heading'>
          <Text className='section-title'>今天，一起做个决定</Text>
          <Text className='section-note'>从各自表达，到共同选择</Text>
        </View>

        <View className='primary-button' onClick={openDecisions}>
          <View className='primary-copy'>
            <Text className='primary-title'>发起共同决策</Text>
            <Text className='primary-desc'>说出各自的想法，一起寻找答案</Text>
          </View>
          <Text className='primary-arrow'>→</Text>
        </View>

        <View className='feature-row'>
          <View className='feature-card' onClick={openLoveBank}>
            <Text className='feature-eyebrow'>共同认可</Text>
            <Text className='feature-title'>爱情银行</Text>
            <Text className='feature-desc'>回顾彼此的理解与支持</Text>
            <Text className='feature-arrow'>→</Text>
          </View>
          <View className='feature-card' onClick={openDecisions}>
            <Text className='feature-eyebrow'>共同经历</Text>
            <Text className='feature-title'>决策记录</Text>
            <Text className='feature-desc'>找回每一次共同的选择</Text>
            <Text className='feature-arrow'>→</Text>
          </View>
        </View>

        <Text className='footer'>之间 · BTWN / 让理解比输赢更重要</Text>
      </View>
    </View>
  )
}

}