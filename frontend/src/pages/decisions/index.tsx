
import { useState } from 'react'
import Taro from '@tarojs/taro'
import { View, Text, Input, Button } from '@tarojs/components'
import './index.scss'

export default function Decisions() {
  const [topic, setTopic] = useState('')

  const createDecisionInvite = () => {
    if (!topic.trim()) {
      Taro.showToast({
        title: '请先填写决策主题',
        icon: 'none'
      })
      return
    }

    Taro.showToast({
      title: '登录接入后可发送决策邀请',
      icon: 'none',
      duration: 2500
    })
  }

  return (
    <View className='decision-page'>
      <View className='decision-content'>

        <Text className='decision-tag'>OUR DECISION</Text>

        <Text className='decision-title'>
          开启一次共同决策
        </Text>

        <Text className='decision-subtitle'>
          先提出想要一起决定的事情，
          再邀请另一半加入讨论。
        </Text>

        <View className='decision-card'>
          <Text className='partner-heading'>
            第一步 · 发起决策邀请
          </Text>

          <Text className='field-label'>
            这次想一起决定什么？
          </Text>

          <Input
            className='decision-input'
            placeholder='例如：这个周末去哪里约会？'
            maxlength={100}
            value={topic}
            onInput={e => setTopic(e.detail.value)}
          />

          <Text className='decision-subtitle'>
            另一半接受邀请后，两个人再分别填写自己的方案和理由。
          </Text>

          <Button
            className='decision-button'
            onClick={createDecisionInvite}
          >
            邀请另一半共同决定
          </Button>
        </View>

		
		<View
		  className='decision-card'
		  onClick={() => {
			Taro.navigateTo({
			  url: '/pages/decision-invite/index'
			})
		  }}
		>
		  <Text className='field-label'>
			预览收到的邀请（演示） →
		  </Text>
		  <Text className='waiting-note'>
			点击查看另一半收到邀请后的页面，仅供测试。
		  </Text>
		</View>

		
		<View
		  className='decision-card'
		  onClick={() => {
			Taro.navigateTo({
			  url: '/pages/my-proposal/index'
			})
		  }}
		>
		  <Text className='field-label'>
			预览填写我的方案和理由（演示） →
		  </Text>
		  <Text className='waiting-note'>
			查看双方接受邀请后，各自在自己账号中填写想法的页面。
		  </Text>
		</View>

		
		
        <View className='decision-card partner-a'>
          <Text className='partner-heading'>
            第二步 · 各自表达想法
          </Text>

          <Text className='field-label'>
            我的方案
          </Text>
          <Text className='waiting-note'>
            我希望怎样解决这件事？
          </Text>

          <Text className='field-label'>
            我的理由
          </Text>
          <Text className='waiting-note'>
            为什么我倾向这个方案？
          </Text>

          <Text className='waiting-note'>
            接受邀请后，双方分别进入自己的填写页面。
          </Text>
        </View>

        <View className='decision-card partner-b'>
          <Text className='partner-heading'>
            第三步 · 一起寻找答案
          </Text>

          <Text className='waiting-text'>
            等待双方提交各自的想法
          </Text>

          <Text className='waiting-note'>
            收到双方的方案和理由后，
            系统才会生成共同决策建议。
          </Text>
        </View>

        <Text className='decision-notice'>
          当前为前端预览，尚未发送真实邀请或创建决策。
        </Text>

      </View>
    </View>
  )
}
