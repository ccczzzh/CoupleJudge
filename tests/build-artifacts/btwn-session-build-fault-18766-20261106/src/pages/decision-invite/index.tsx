import { withSessionPage } from '../../components/session-page'

import Taro from '@tarojs/taro'
import { View, Text, Button } from '@tarojs/components'
import './index.scss'

function DecisionInvite() {
  const showUnavailable = () => {
    Taro.showToast({
      title: '登录接入后才能处理真实邀请',
      icon: 'none',
      duration: 2500
    })
  }

  return (
    <View className='invite-page'>
      <View className='invite-content'>
        <Text className='invite-tag'>
          OUR DECISION
        </Text>

        <Text className='invite-heading'>
          收到共同决策邀请 ♡
        </Text>

        <Text className='invite-subtitle'>
          有一件事情，你们可以一起商量。
        </Text>

        <View className='invite-card'>
          <Text className='invite-demo-label'>
            页面演示 · 非真实邀请
          </Text>

          <Text className='invite-caption'>
            决策主题
          </Text>

          <Text className='invite-topic'>
            一起看电影
          </Text>

          <Text className='invite-description'>
            你的另一半希望和你一起决定这件事。
            接受后，你们可以分别表达自己的方案和理由。
          </Text>

          <Button
            className='invite-accept'
            onClick={showUnavailable}
          >
            接受邀请
          </Button>

          <Button
            className='invite-decline'
            onClick={showUnavailable}
          >
            暂不参与
          </Button>
        </View>

        <View className='invite-explanation'>
          <Text className='explanation-title'>
            接受邀请后会发生什么？
          </Text>

          <Text className='explanation-text'>
            ① 你填写自己的方案和理由。
          </Text>

          <Text className='explanation-text'>
            ② 另一半独立填写自己的方案和理由。
          </Text>

          <Text className='explanation-text'>
            ③ 双方提交后，系统提供共同决策建议。
          </Text>
        </View>

        <Text className='invite-footer'>
          当前仅为界面预览，不会接受或拒绝真实邀请。
        </Text>
      </View>
    </View>
  )
}

export default withSessionPage(DecisionInvite)
