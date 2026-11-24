import { useRef, useState } from 'react'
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
  | 'paused'
  | 'error'

export default function Index() {
  const [coupleStatus, setCoupleStatus] =
    useState<CoupleStatus>('loading')

  const [statusError, setStatusError] = useState('')
  const requestVersion = useRef(0)

  // 查询当前用户的真实情侣关系
  const loadCoupleStatus = async () => {
    const version = ++requestVersion.current
    setCoupleStatus('loading')
    setStatusError('')

    try {
      // 由统一 API 模块处理：
      // 1. 检查已有登录会话
      // 2. 必要时自动微信登录
      // 3. 请求情侣关系
      // 4. HTTP 401 时重新登录并重试 GET
      const couple = await getMyCouple()
      if (version !== requestVersion.current) return

      if (couple.status === 'active') {
        setCoupleStatus('linked')
      } else if (couple.status === 'paused') {
        setCoupleStatus('paused')
      } else {
        setCoupleStatus('error')
        setStatusError(
          '情侣关系状态异常，请稍后重试'
        )
      }

    } catch (error) {
      if (version !== requestVersion.current) return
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

        {/* 顶部品牌区域 */}
        <View className='header'>
          <View className='brand-icon'>
            <Image
              className='brand-logo'
              src={logo}
              mode='aspectFill'
            />
          </View>

          {/* 中英文品牌字统一左对齐，不改变 Logo 和页面布局 */}
          <View style={{
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'flex-start',
            justifyContent: 'center',
            textAlign: 'left',
            padding: 0,
            margin: 0
          }}>
            {/* 恢复原版首页字体和字重；样式继承 index.scss */}
            <Text className='brand-name'>
              之间
            </Text>

            <Text className='brand-en'>
              BTWN
            </Text>
          </View>
        </View>

        {/* 首页欢迎卡片 */}
        <View className='hero'>
          <Text className='hero-label'>
            WELCOME TO OUR SPACE
          </Text>

          <Text className='hero-title'>
            让理解比输赢{'\n'}
            更重要
          </Text>

          <Text className='hero-desc'>
            不是为了分出输赢，{'\n'}
            而是为了更懂彼此。
          </Text>

          <View className='hero-heart'>
            <Text>♡</Text>
          </View>
        </View>

        {/* 真实情侣连接状态 */}
        <View className='couple-status'>
          <View className='status-dot' />

          {/* 正在查询 */}
          {coupleStatus === 'loading' && (
            <Text>
              正在检查情侣状态…
            </Text>
          )}

          {/* 尚未绑定 */}
          {coupleStatus === 'unlinked' && (
            <>
              <Text>
                尚未绑定伴侣
              </Text>

              <Text
                className='status-link'
                onClick={openCoupleLink}
              >
                去连接 →
              </Text>
            </>
          )}

          {/* 已经绑定 */}
          {coupleStatus === 'linked' && (
            <Text>
              已连接另一半 ♡
            </Text>
          )}

          {/* 暂停：保留当前关系历史只读入口，不视为网络错误 */}
          {coupleStatus === 'paused' && (
            <Text>情侣关系已暂停 · 仅可查看共同历史</Text>
          )}

          {/* 网络或登录错误 */}
          {coupleStatus === 'error' && (
            <>
              <Text>
                情侣状态查询失败
              </Text>

              <Text
                className='status-link'
                onClick={retryCoupleStatus}
              >
                重试 →
              </Text>
            </>
          )}
        </View>

        {/* 查询失败时显示错误原因 */}
        {coupleStatus === 'error' && (
          <Text
            style={{
              display: 'block',
              textAlign: 'center',
              color: '#9094a7',
              fontSize: '12px',
              marginTop: '8px'
            }}
          >
            {statusError}
          </Text>
        )}

        {/* 共同决策标题 */}
        <View className='section-heading'>
          <Text>
            {coupleStatus === 'paused' ? '我们的共同历史' : '今天，我们一起决定'}
          </Text>
        </View>

        {/* 关系未知、已解绑或查询失败时隐藏操作入口 */}
        {(coupleStatus === 'linked' || coupleStatus === 'paused') && <View
          className='primary-button'
          onClick={openDecisions}
        >
          <Text className='primary-icon'>
            {coupleStatus === 'paused' ? '◷' : '＋'}
          </Text>

          <View>
            <Text className='primary-title'>
              {coupleStatus === 'paused' ? '查看共同历史（只读）' : '发起共同决策'}
            </Text>

            <Text className='primary-desc'>
              {coupleStatus === 'paused' ? '暂停期间不能创建或提交决策' : '说出想法，一起寻找答案'}
            </Text>
          </View>

          <Text className='primary-arrow'>
            →
          </Text>
        </View>}

        {/* 下方功能卡片 */}
        <View className='feature-row'>

          {/* 爱情银行：跳转到已实现的统计和历史页面 */}
          <View
            className='feature-card love-card'
            onClick={coupleStatus === 'linked' ? openLoveBank : undefined}
          >
            <Text className='feature-icon'>
              ♡
            </Text>

            <Text className='feature-title'>
              爱情银行
            </Text>

            <Text className='feature-desc'>
              {coupleStatus === 'linked' ? '看见彼此的支持' : coupleStatus === 'paused' ? '暂停期间不可用' : '关系确认后可用'}
            </Text>
          </View>

          {/* 决策记录：进入包含历史列表的决策 Tab */}
          <View
            className='feature-card history-card'
            onClick={coupleStatus === 'linked' || coupleStatus === 'paused' ? openDecisions : undefined}
          >
            <Text className='feature-icon'>
              ◷
            </Text>

            <Text className='feature-title'>
              决策记录
            </Text>

            <Text className='feature-desc'>
              珍藏共同的选择
            </Text>
          </View>

        </View>

        {/* 底部标语 */}
        <Text className='footer'>
          之间 BTWN · 让理解比输赢更重要
        </Text>

      </View>
    </View>
  )
}
