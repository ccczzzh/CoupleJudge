import { withSessionPage } from '../../components/session-page'
import { useRef, useState } from 'react'
import Taro, { useDidShow } from '@tarojs/taro'
import { View, Text, Button, Image } from '@tarojs/components'

import { getMyCouple } from '../../services/couple-api'
import { getAuthSession, sessionVersion } from '../../services/auth-session'
import { logoutCurrentSession } from '../../services/logout'
import logo from '../../assets/couplejudge-logo.png'

type CoupleStatus = 'loading' | 'linked' | 'unlinked' | 'error' | 'signed_out'

const pageStyle = {
  minHeight: '100vh',
  backgroundColor: '#f7f8fc',
  padding: '28px 20px 96px',
  boxSizing: 'border-box' as const
}

const cardStyle = {
  backgroundColor: '#ffffff',
  borderRadius: '18px',
  padding: '20px 18px',
  marginBottom: '16px'
}

const mutedStyle = {
  display: 'block' as const,
  color: '#77849d',
  fontSize: '13px',
  lineHeight: '22px'
}

const sectionTitleStyle = {
  display: 'block' as const,
  color: '#34415e',
  fontSize: '17px',
  fontWeight: 'bold' as const,
  marginBottom: '12px'
}

const secondaryButtonStyle = {
  backgroundColor: '#edf0fa',
  color: '#536ca6',
  borderRadius: '12px',
  marginTop: '12px',
  fontSize: '14px'
}

function Profile() {
  const [status, setStatus] = useState<CoupleStatus>('loading')
  const [userId, setUserId] = useState('')
  const [coupleId, setCoupleId] = useState('')
  const [errorText, setErrorText] = useState('')
  const [loggingOut, setLoggingOut] = useState(false)

  const requestVersion = useRef(0)
  const logoutLock = useRef(false)

  // 读取现有微信会话及服务端情侣关系，不在前端猜测绑定状态。
  const refresh = async () => {
    if (logoutLock.current) return
    const version = ++requestVersion.current
    setStatus('loading')
    setErrorText('')
    setCoupleId('')

    try {
      // 统一 API 客户端会在需要时通过微信登录恢复本应用的会话。
      const couple = await getMyCouple()
      if (version !== requestVersion.current) return

      setUserId(getAuthSession()?.userId || '')
      if (couple.status === 'active') {
        setCoupleId(couple.couple_id)
        setStatus('linked')
      } else {
        setStatus('error')
        setErrorText('情侣关系状态异常，请稍后刷新')
      }
    } catch (error) {
      if (version !== requestVersion.current) return
      const message = error instanceof Error ? error.message : '读取账户状态失败'
      setUserId(getAuthSession()?.userId || '')

      // 尚未绑定是正常业务状态，不是网络故障。
      if (message.includes('没有已绑定的情侣关系')) {
        setStatus('unlinked')
      } else {
        setErrorText(message)
        setStatus('error')
      }
    }
  }

  useDidShow(() => {
    void refresh()
  })

  const openCoupleLink = () => {
    void Taro.navigateTo({ url: '/pages/couple-link/index' })
  }

  const openLoveBank = () => {
    void Taro.switchTab({ url: '/pages/love-bank/index' })
  }

  const openDecisions = () => {
    void Taro.switchTab({ url: '/pages/decisions/index' })
  }

  const logout = async () => {
    if (logoutLock.current) return
    const version = sessionVersion()
    const confirmation = await Taro.showModal({
      title: '退出当前登录？',
      content: '将清除本机页面数据和未提交草稿。不会删除服务器记录或解绑伴侣，之后需点击重新登录。',
      confirmText: '退出登录', cancelText: '取消'
    })
    if (!confirmation.confirm || logoutLock.current || sessionVersion() !== version) return
    logoutLock.current = true
    setLoggingOut(true)
    const result = await logoutCurrentSession()
    if (sessionVersion() !== result.version || getAuthSession()) return
    await Taro.showModal({
      title: result.storageOK ? '已退出本机' : '本地清理异常',
      content: !result.storageOK
        ? '本地存储清理未完成，当前已阻止自动登录。请勿将本机视为已安全清理，重启前请重试退出。'
        : result.confirmed ? '当前凭证已清除。需要时请点击重新登录。'
        : '已退出本机，但服务器会话撤销未确认。旧凭证可能持续有效至原定过期时间。',
      showCancel: false
    })
  }

  return (
    <View style={pageStyle}>
      <Text style={{ ...mutedStyle, letterSpacing: '2px', color: '#8da0c0', fontSize: '11px', marginBottom: '8px' }}>
        OUR SPACE
      </Text>
      <Text style={{ display: 'block', fontSize: '25px', fontWeight: 'bold', color: '#34415e', marginBottom: '8px' }}>
        我的 ♡
      </Text>
      <Text style={{ ...mutedStyle, marginBottom: '22px' }}>
        一起做决定，也保留各自的表达与选择。
      </Text>

      <View style={{ ...cardStyle, backgroundColor: '#f0e9fb' }}>
        <View style={{ display: 'flex', alignItems: 'center', flexDirection: 'row' }}>
          <Image
            src={logo}
            mode='aspectFill'
            style={{ width: '56px', height: '56px', borderRadius: '16px', marginRight: '14px' }}
          />
          <View style={{ flex: 1 }}>
            <Text style={{ ...sectionTitleStyle, marginBottom: '4px' }}>更连接用户</Text>
            <Text style={mutedStyle}>
              {status === 'loading' ? '正在检查账户状态…' :
                status === 'signed_out' ? '当前会话已退出' :
                  userId ? '当前微信账号已建立应用会话' : '登录状态暂时不可用'}
            </Text>
            {userId ? (
              <Text style={{ ...mutedStyle, fontSize: '11px', marginTop: '4px' }}>
                账户编号：{userId.slice(0, 8)}…
              </Text>
            ) : null}
          </View>
        </View>
      </View>

      <View style={cardStyle}>
        <Text style={sectionTitleStyle}>♡ 情侣关系</Text>

        {status === 'loading' ? (
          <Text style={mutedStyle}>正在读取服务器上的绑定状态…</Text>
        ) : status === 'linked' ? (
          <>
            <Text style={{ display: 'block', color: '#398b72', fontSize: '15px', fontWeight: 'bold', marginBottom: '6px' }}>
              已连接另一半
            </Text>
            <Text style={mutedStyle}>你们的关系已在服务端确认，可以查看共同决策与爱情银行。</Text>
            {coupleId ? (
              <Text style={{ ...mutedStyle, fontSize: '11px', marginTop: '6px' }}>
                关系编号：{coupleId.slice(0, 8)}…
              </Text>
            ) : null}
            <Button style={secondaryButtonStyle} onClick={openLoveBank}>查看爱情银行</Button>
          </>
        ) : status === 'unlinked' ? (
          <>
            <Text style={mutedStyle}>目前尚未绑定伴侣，可以通过邀请码建立连接。</Text>
            <Button style={secondaryButtonStyle} onClick={openCoupleLink}>去连接另一半</Button>
          </>
        ) : status === 'signed_out' ? (
          <>
            <Text style={mutedStyle}>本应用会话已退出；需要时可重新登录。</Text>
            <Button style={secondaryButtonStyle} onClick={() => void refresh()}>重新登录并查看</Button>
          </>
        ) : (
          <>
            <Text style={{ ...mutedStyle, color: '#a45373' }}>
              查询失败：{errorText || '请稍后重试'}
            </Text>
            <Button style={secondaryButtonStyle} onClick={() => void refresh()}>重新检查</Button>
          </>
        )}
      </View>

      <View style={cardStyle}>
        <Text style={sectionTitleStyle}>常用功能</Text>
        <Button style={secondaryButtonStyle} onClick={openDecisions}>我的共同决策</Button>
        <Button style={secondaryButtonStyle} onClick={openLoveBank}>爱情银行与记录</Button>
      </View>

      <View style={cardStyle}>
        <Text style={sectionTitleStyle}>隐私与数据说明</Text>
        <Text style={mutedStyle}>
          双方方案与理由属于私人决策记录；只有双方共同认可后，符合条件的选择才会计入爱情银行。
        </Text>
        <Text style={{ ...mutedStyle, marginTop: '10px' }}>
          个人反馈应仅对本人可见。当前开发版尚未提供自助解绑、账户删除或数据导出入口；这些能力需要后续开发和验收。
        </Text>
      </View>

      <View style={cardStyle}>
        <Text style={sectionTitleStyle}>关于更连接</Text>
        <Text style={mutedStyle}>
          更连接 · CoupleJudge（开发测试版）
        </Text>
        <Text style={{ ...mutedStyle, marginTop: '8px' }}>
          每一次选择，都让我们更靠近。应用提供讨论辅助建议，而不是替任何一方判断输赢。
        </Text>
      </View>

      <View style={cardStyle}>
        <Text style={sectionTitleStyle}>账户操作</Text>
        <Text style={mutedStyle}>
          退出只撤销当前应用会话，不会解除情侣关系，也不会删除已有记录。
        </Text>
        <Button
          loading={loggingOut}
          disabled={loggingOut || status === 'loading' || status === 'signed_out'}
          onClick={() => void logout()}
          style={{ backgroundColor: '#fff0f4', color: '#a45373', borderRadius: '12px', marginTop: '14px', fontSize: '14px' }}
        >
          {loggingOut ? '正在退出…' : '退出当前登录'}
        </Button>
      </View>

      <Text style={{ ...mutedStyle, textAlign: 'center', color: '#a3aaba', marginTop: '14px' }}>
        更连接 · 让理解比输赢更重要
      </Text>
    </View>
  )
}

export default withSessionPage(Profile)
