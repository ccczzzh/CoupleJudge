
import { useState } from 'react'
import Taro from '@tarojs/taro'
import { View, Text, Input, Textarea, Button } from '@tarojs/components'
import './index.scss'

export default function MyProposal() {
  const [option, setOption] = useState('')
  const [reason, setReason] = useState('')

  const checkProposal = () => {
    if (!option.trim() || !reason.trim()) {
      Taro.showToast({
        title: '请填写方案和理由',
        icon: 'none'
      })
      return
    }

    Taro.showToast({
      title: '填写完成，提交功能待接入',
      icon: 'none',
      duration: 2500
    })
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

        <View className='proposal-topic-card'>
          <Text className='proposal-topic-label'>
            决策主题 · 演示数据
          </Text>
          <Text className='proposal-topic'>
            一起看电影
          </Text>
        </View>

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
            onInput={e => setReason(e.detail.value)}
          />

          <Text className='proposal-hint'>
            不用担心谁的方案更好，
            重要的是让另一半理解你的想法。
          </Text>
        </View>

        <View className='proposal-partner-card'>
          <Text className='proposal-partner-title'>
            另一半的想法
          </Text>

          <Text className='proposal-partner-status'>
            等待另一半独立填写
          </Text>

          <Text className='proposal-partner-description'>
            每个人只能提交自己的方案和理由。
            双方都完成后，才能进入共同决策建议。
          </Text>
        </View>

        <Button
          className='proposal-button'
          onClick={checkProposal}
        >
          检查我的填写
        </Button>

        <Text className='proposal-notice'>
          当前仅为前端演示，不会保存或提交真实方案。
        </Text>

      </View>
    </View>
  )
}
