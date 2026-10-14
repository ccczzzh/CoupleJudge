
import { useState } from 'react'
import Taro from '@tarojs/taro'
import { View, Text, Input, Button } from '@tarojs/components'
import './index.scss'

export default function CoupleLink() {
  const [inviteCode, setInviteCode] = useState('')

  const createInvite = () => {
    Taro.showToast({
      title: '微信登录接入后开放邀请功能',
      icon: 'none'
    })
  }

  const acceptInvite = () => {
    if (inviteCode.length !== 12) {
      Taro.showToast({
        title: '请输入完整的12位邀请码',
        icon: 'none'
      })
      return
    }

    Taro.showToast({
      title: '邀请码验证将在登录接入后开放',
      icon: 'none'
    })
  }

  return (
    <View className='link-page'>
      <View className='link-content'>

        <View className='link-heading'>
          <Text className='link-tag'>OUR CONNECTION</Text>
          <Text className='link-title'>连接彼此，从这里开始 ♡</Text>
          <Text className='link-subtitle'>
            两个人的想法，都值得被认真倾听。
          </Text>
        </View>

        <View className='link-card invite-card'>
          <Text className='card-symbol'>♡</Text>
          <Text className='card-title'>邀请你的另一半</Text>
          <Text className='card-description'>
            创建一份专属邀请，让你们拥有共同的决策空间。
          </Text>

          <Button className='invite-button' onClick={createInvite}>
            创建邀请
          </Button>
        </View>

        <View className='link-divider'>
          <View className='divider-line' />
          <Text>或者</Text>
          <View className='divider-line' />
        </View>

        <View className='link-card accept-card'>
          <Text className='card-title'>已有邀请码？</Text>
          <Text className='card-description'>
            输入伴侣分享的12位邀请码。
          </Text>

          <Input
            className='invite-input'
            type='text'
            maxlength={12}
            placeholder='输入邀请码'
            value={inviteCode}
            onInput={(event) => {
              const value = event.detail.value
                .toUpperCase()
                .replace(/[^A-Z0-9]/g, '')
                .slice(0, 12)
              setInviteCode(value)
            }}
          />

          <Button className='accept-button' onClick={acceptInvite}>
            确认连接
          </Button>
        </View>

        <Text className='link-footer'>
          连接不是束缚，而是让彼此更了解。
        </Text>

        <Text className='link-notice'>
          当前为界面预览，真实情侣绑定功能尚未开放。
        </Text>

      </View>
    </View>
  )
}
