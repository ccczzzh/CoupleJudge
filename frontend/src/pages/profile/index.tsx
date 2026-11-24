import { useRef, useState } from 'react'
import Taro, { useDidShow } from '@tarojs/taro'
import { View, Text, Button, Image } from '@tarojs/components'

import { getMyCouple } from '../../services/couple-api'
import { getAuthSession, clearAuthSession } from '../../services/auth-session'
import { API_BASE_URL } from '../../services/api-config'
import logo from '../../assets/couplejudge-logo.png'

type CoupleStatus = 'loading' | 'linked' | 'paused' | 'unlinked' | 'error' | 'signed_out'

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

export default function Profile() {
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
      } else if (couple.status === 'paused') {
        setCoupleId(couple.couple_id)
        setStatus('paused')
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

  // 退出的是 CoupleJudge 服务器会话，不会退出手机微信账号。
  // 不调用 authenticatedRequest：它会在无会话 / 401 时自动重新登录。
  const logout = async () => {
    if (logoutLock.current) return

    const session = getAuthSession()
    if (!session) {
      setUserId('')
      setCoupleId('')
      setStatus('signed_out')
      await Taro.showModal({
        title: '当前没有有效会话',
        content: '本地登录状态已经失效。再次访问需要账户的功能时，小程序将使用当前微信账号自动登录。',
        showCancel: false
      })
      return
    }

    const confirmation = await Taro.showModal({
      title: '退出当前登录？',
      content: '这会使当前 CoupleJudge 登录会话失效，不会解绑伴侣或删除记录，也不会退出微信。再次使用时会自动用当前微信账号登录。',
      confirmText: '退出登录',
      cancelText: '取消'
    })
    if (!confirmation.confirm || logoutLock.current) return

    logoutLock.current = true
    setLoggingOut(true)
    ++requestVersion.current // 避免旧的读取请求覆盖退出后的页面状态。
    let shouldRefresh = false

    try {
      const response = await Taro.request({
        url: `${API_BASE_URL}/api/v1/auth/logout`,
        method: 'POST',
        header: { Authorization: `Bearer ${session.accessToken}` }
      })

      // 204：服务端已撤销该会话；401：原令牌已不可用。
      if (response.statusCode !== 204 && response.statusCode !== 401) {
        throw new Error(`退出未成功（HTTP ${response.statusCode}）`)
      }

      // 防止清掉并发操作中新生成的其他会话。
      const current = getAuthSession()
      if (current && current.accessToken === session.accessToken) {
        clearAuthSession()
      }

      setUserId('')
      setCoupleId('')
      setStatus('signed_out')
      setErrorText('')

      await Taro.showModal({
        title: response.statusCode === 204 ? '已退出当前会话' : '原登录已失效',
        content: '不会删除情侣关系或历史决策。重新进入需要账户的页面时，小程序将自动用当前微信账号登录。',
        showCancel: false
      })
    } catch (error) {
      const message = error instanceof Error ? error.message : '网络异常'
      // 服务器撤销结果不明时不假装“退出成功”，保留本地状态以便核对。
      await Taro.showModal({
        title: '退出状态尚未确认',
        content: `${message}。请检查网络后再试。`,
        showCancel: false
      })
      shouldRefresh = true
    } finally {
      logoutLock.current = false
      setLoggingOut(false)
      if (shouldRefresh) {
        void refresh()
      }
    }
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
        ) : status === 'paused' ? (
          <>
            <Text style={{ display: 'block', color: '#a36c28', fontSize: '15px', fontWeight: 'bold', marginBottom: '6px' }}>
              情侣关系已暂停
            </Text>
            <Text style={mutedStyle}>你可以只读查看当前关系的共同历史和本人反馈；不能创建、编辑或确认决策，爱情银行也暂不可用。</Text>
            <Button style={secondaryButtonStyle} onClick={openDecisions}>查看共同历史（只读）</Button>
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
        <Button style={secondaryButtonStyle} disabled={status !== 'linked' && status !== 'paused'} onClick={openDecisions}>
          {status === 'paused' ? '我的共同历史（只读）' : '我的共同决策'}
        </Button>
        <Button style={secondaryButtonStyle} disabled={status !== 'linked'} onClick={openLoveBank}>爱情银行与记录</Button>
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
