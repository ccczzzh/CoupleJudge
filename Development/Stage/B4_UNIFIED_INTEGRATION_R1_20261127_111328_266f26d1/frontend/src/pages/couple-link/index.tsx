import { privacyPage, PrivacyPageProps } from '../../components/privacy-page'

import { useState } from 'react'
import Taro from '@tarojs/taro'
import { View, Text, Input, Button } from '@tarojs/components'

import {
  createCoupleInvite,
  acceptCoupleInvite
} from '../../services/couple-api'

import './index.scss'

function CoupleLink({ guard }: PrivacyPageProps) {
  const [inviteCode, setInviteCode] = useState('')
  const [createdCode, setCreatedCode] = useState('')
  const [expiresIn, setExpiresIn] = useState(30)

  const [creating, setCreating] = useState(false)
  const [accepting, setAccepting] = useState(false)
  const [connected, setConnected] = useState(false)

  // 创建情侣邀请码
  const createInvite = async () => {
    try {
    if (!guard.current()) return

    if (creating || connected) return

    setCreating(true)
    setCreatedCode('')

    try {
      const result = await guard.run(() => createCoupleInvite())

      setCreatedCode(result.code)
      setExpiresIn(result.expires_in_minutes)

      guard.fire(() => Taro.showToast({
        title: '邀请码创建成功',
        icon: 'success'
      }))
    } catch (error) {
      if (!guard.current()) return

      const message = error instanceof Error
        ? error.message
        : '创建失败，请稍后重试'

      guard.fire(() => Taro.showToast({
        title: message.slice(0, 16),
        icon: 'none'
      }))
    } finally {
      setCreating(false)
    }
  
    } catch {
      if (guard.current()) guard.fire(() => Taro.showToast({title:'操作未确认，请刷新',icon:'none'}))
      return
    }
  }

  // 复制邀请码
  const copyInvite = async () => {
    try {
    if (!guard.current()) return

    if (!createdCode) return

    try {
      await guard.run(() => Taro.setClipboardData({
        data: createdCode
      }))

      guard.fire(() => Taro.showToast({
        title: '邀请码已复制',
        icon: 'success'
      }))
    } catch {
      if (!guard.current()) return

      guard.fire(() => Taro.showToast({
        title: '复制失败，请重试',
        icon: 'none'
      }))
    }
  
    } catch {
      if (guard.current()) guard.fire(() => Taro.showToast({title:'操作未确认，请刷新',icon:'none'}))
      return
    }
  }

  // 接受另一半的情侣邀请
  const acceptInvite = async () => {
    try {
    if (!guard.current()) return

    if (accepting || connected) return

    const code = inviteCode.trim().toUpperCase()

    if (code.length !== 12) {
      guard.fire(() => Taro.showToast({
        title: '请输入完整的12位邀请码',
        icon: 'none'
      }))
      return
    }

    // 排除易混淆的 O、0、I、1
    if (!/^[A-HJ-NP-Z2-9]{12}$/.test(code)) {
      guard.fire(() => Taro.showToast({
        title: '邀请码包含无效字符',
        icon: 'none'
      }))
      return
    }

    setAccepting(true)

    try {
      const result = await guard.run(() => acceptCoupleInvite(code))

      if (result.status === 'active') {
        setConnected(true)
        setCreatedCode('')

        guard.fire(() => Taro.showToast({
          title: '情侣连接成功',
          icon: 'success'
        }))
      } else {
        guard.fire(() => Taro.showToast({
          title: '连接状态异常，请重试',
          icon: 'none'
        }))
      }
    } catch (error) {
      if (!guard.current()) return

      const message = error instanceof Error
        ? error.message
        : '连接失败，请稍后重试'

      guard.fire(() => Taro.showToast({
        title: message.slice(0, 16),
        icon: 'none'
      }))
    } finally {
      setAccepting(false)
    }
  
    } catch {
      if (guard.current()) guard.fire(() => Taro.showToast({title:'操作未确认，请刷新',icon:'none'}))
      return
    }
  }

  return (
    <View className='link-page'>
      <View className='link-content'>

        <View className='link-heading'>
          <Text className='link-tag'>
            OUR CONNECTION
          </Text>

          <Text className='link-title'>
            连接彼此，从这里开始 ♡
          </Text>

          <Text className='link-subtitle'>
            两个人的想法，都值得被认真倾听。
          </Text>
        </View>

        <View className='link-card invite-card'>
          <Text className='card-symbol'>♡</Text>

          <Text className='card-title'>
            邀请你的另一半
          </Text>

          <Text className='card-description'>
            创建一份专属邀请，让你们拥有共同的决策空间。
          </Text>

          <Button
            className='invite-button'
            loading={creating}
            disabled={creating || connected}
            onClick={createInvite}
          >
            {creating ? '正在创建...' : '创建邀请'}
          </Button>

          {createdCode ? (
            <View style={{
              marginTop: '24px',
              padding: '20px',
              borderRadius: '16px',
              backgroundColor: '#f4f3ff'
            }}>
              <Text style={{
                display: 'block',
                textAlign: 'center',
                color: '#34345c',
                fontSize: '26px',
                fontWeight: 'bold',
                letterSpacing: '3px'
              }}>
                {createdCode}
              </Text>

              <Text style={{
                display: 'block',
                textAlign: 'center',
                marginTop: '12px',
                color: '#777891',
                fontSize: '12px'
              }}>
                邀请码有效期：{expiresIn} 分钟
              </Text>

              <Button
                className='invite-button'
                onClick={copyInvite}
              >
                复制邀请码
              </Button>
            </View>
          ) : null}
        </View>

        <View className='link-divider'>
          <View className='divider-line' />
          <Text>或者</Text>
          <View className='divider-line' />
        </View>

        <View className='link-card accept-card'>
          <Text className='card-title'>
            已有邀请码？
          </Text>

          <Text className='card-description'>
            输入伴侣分享的12位邀请码。
          </Text>

          <Input
            className='invite-input'
            type='text'
            maxlength={12}
            placeholder='输入邀请码'
            value={inviteCode}
            disabled={connected}
            onInput={(event) => {
              const value = event.detail.value
                .toUpperCase()
                .replace(/[^A-Z0-9]/g, '')
                .slice(0, 12)

              setInviteCode(value)
            }}
          />

          <Button
            className='accept-button'
            loading={accepting}
            disabled={accepting || connected}
            onClick={acceptInvite}
          >
            {connected
              ? '已连接'
              : accepting
                ? '正在连接...'
                : '确认连接'}
          </Button>

          {connected ? (
            <Text style={{
              display: 'block',
              marginTop: '20px',
              textAlign: 'center',
              color: '#398b72'
            }}>
              ♡ 你们已经建立情侣关系
            </Text>
          ) : null}
        </View>

        <Text className='link-footer'>
          连接不是束缚，而是让彼此更了解。
        </Text>

        <Text className='link-notice'>
          {connected
            ? '连接成功！首页状态将在后续步骤同步。'
            : '邀请码仅供你信任的另一半使用。'}
        </Text>

      </View>
    </View>
  )
}

export default privacyPage(CoupleLink)
