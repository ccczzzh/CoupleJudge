import { privacyPage, PrivacyPageProps } from '../../components/privacy-page'
import { useRef, useState, useEffect } from 'react'
import Taro from '@tarojs/taro'
import { View, Text, Button } from '@tarojs/components'

import { authenticatedRequest } from '../../services/api-client'
import { getMyCouple } from '../../services/couple-api'
import { getDecisionDetail } from '../../services/decision-api'

type PartnerSide = 'A' | 'B'

interface LoveBankSummary {
  couple_id: string
  verified_decisions: number
  partner_a_supported_b: number
  partner_b_supported_a: number
  latest_supporter: PartnerSide | null
  latest_consecutive_support_count: number
}

interface LoveBankInsight {
  couple_id: string
  window_days: number
  window_verified_decisions: number
  window_partner_a_supported_b: number
  window_partner_b_supported_a: number
  latest_supporter: PartnerSide | null
  latest_consecutive_support_count: number
  insight_level: 'gentle' | 'continued' | null
  insight_text: string | null
}

interface LoveBankHistoryItem {
  case_id: string
  supporter: PartnerSide
  supported_partner: PartnerSide
  recorded_at: string | null
  confirmed_revision: number
}

interface LoveBankHistory {
  couple_id: string
  total_verified: number
  items: LoveBankHistoryItem[]
}

interface DisplayHistoryItem extends LoveBankHistoryItem {
  title: string
}

// 本页面只读取后端已验证的记录，不会凭前端状态添加爱情银行次数。
// 后端目前只对双方共同认可且最终选择为 A / B 的决策记录一次支持事件。
async function loadLoveBank(coupleId: string, guard: PrivacyPageProps['guard']) {
  const root = `/api/v1/couples/${encodeURIComponent(coupleId)}/love-bank`
  const [summary, history, insights] = await guard.run(() => Promise.all([
    authenticatedRequest<LoveBankSummary>(root, 'GET'),
    authenticatedRequest<LoveBankHistory>(`${root}/history?limit=10`, 'GET'),
    // 近期分析是补充信息：读取失败不能妨碍主记录展示。
    authenticatedRequest<LoveBankInsight>(`${root}/insights?days=30`, 'GET')
      .catch(() => null)
  ]))

  if (
    summary.couple_id !== coupleId ||
    history.couple_id !== coupleId ||
    !Number.isFinite(summary.verified_decisions) ||
    !Array.isArray(history.items)
  ) {
    throw new Error('爱情银行返回的数据格式异常，请稍后重试')
  }

  // 历史接口不返回决策标题，逐条读取有权限访问的原决策作为标题。
  // 单条决策标题加载失败时仍保留这条已验证记录。
  const items: DisplayHistoryItem[] = await guard.run(() => Promise.all(
    history.items.map(async item => {
      try {
        const detail = await guard.run(() => getDecisionDetail(item.case_id))
        return { ...item, title: detail.title || '一次共同完成的决策' }
      } catch {
        return { ...item, title: '一次共同完成的决策' }
      }
    })
  ))

  return { summary, items, insights }
}

const card = {
  backgroundColor: '#ffffff',
  borderRadius: '18px',
  padding: '20px 18px',
  marginBottom: '16px'
}
const muted = {
  display: 'block' as const,
  color: '#77849d',
  fontSize: '13px',
  lineHeight: '23px'
}
const heading = {
  display: 'block' as const,
  color: '#34415e',
  fontSize: '17px',
  fontWeight: 'bold' as const,
  marginBottom: '12px'
}

function LoveBank({ guard }: PrivacyPageProps) {
  const [summary, setSummary] = useState<LoveBankSummary | null>(null)
  const [history, setHistory] = useState<DisplayHistoryItem[]>([])
  const [insights, setInsights] = useState<LoveBankInsight | null>(null)
  const [loading, setLoading] = useState(true)
  const [errorText, setErrorText] = useState('')
  const requestVersion = useRef(0)

  const refresh = async () => {
    try {
    if (!guard.current()) return

    const version = ++requestVersion.current
    setLoading(true)
    setErrorText('')

    try {
      const couple = await guard.run(() => getMyCouple())
      if (couple.status !== 'active') {
        throw new Error('请先完成情侣绑定，再查看爱情银行')
      }
      const data = await guard.run(() => loadLoveBank(couple.couple_id, guard))
      if (version !== requestVersion.current) return
      setSummary(data.summary)
      setHistory(data.items)
      setInsights(data.insights)
    } catch (error) {
      if (!guard.current()) return

      if (version !== requestVersion.current) return
      setSummary(null)
      setHistory([])
      setInsights(null)
      setErrorText(error instanceof Error ? error.message : '爱情银行加载失败，请稍后重试')
    } finally {
      if (version === requestVersion.current) setLoading(false)
    }
  
    } catch {
      if (guard.current()) guard.fire(() => Taro.showToast({title:'操作未确认，请刷新',icon:'none'}))
      return
    }
  }

  // 从其他 Tab 返回时读取后端最新数据，避免显示旧的计数。
  useEffect(() => {
    void refresh()
  }, [])

  const openDecision = async (caseId: string) => {
    try {
    if (!guard.current()) return

    try {
      await guard.run(() => Taro.navigateTo({
        url: `/pages/decision-outcome/index?caseId=${encodeURIComponent(caseId)}`
      }))
    } catch {
      if (!guard.current()) return

      guard.fire(() => Taro.showToast({ title: '暂时无法打开决策详情', icon: 'none' }))
    }
  
    } catch {
      if (guard.current()) guard.fire(() => Taro.showToast({title:'操作未确认，请刷新',icon:'none'}))
      return
    }
  }

  return (
    <View style={{ minHeight: '100vh', backgroundColor: '#f7f8fc', padding: '28px 20px 96px', boxSizing: 'border-box' }}>
      <Text style={{ display: 'block', fontSize: '11px', letterSpacing: '2px', color: '#8da0c0', marginBottom: '8px' }}>
        OUR LOVE BANK
      </Text>
      <Text style={{ display: 'block', color: '#34415e', fontWeight: 'bold', fontSize: '25px', marginBottom: '8px' }}>
        爱情银行 ♡
      </Text>
      <Text style={{ ...muted, marginBottom: '24px' }}>
        记录彼此的理解与支持。每一次真正达成的共识，都值得被记住。
      </Text>

      {loading ? (
        <View style={card}>
          <Text style={muted}>正在读取你们的共同记录…</Text>
        </View>
      ) : errorText ? (
        <View style={card}>
          <Text style={{ ...heading, color: '#a45373' }}>暂时无法读取爱情银行</Text>
          <Text style={{ ...muted, marginBottom: '12px' }}>{errorText}</Text>
          <Button onClick={() => void refresh()} style={{ backgroundColor: '#e9eefb', color: '#435c94', borderRadius: '12px' }}>
            重新加载
          </Button>
        </View>
      ) : summary ? (
        <>
          <View style={{ ...card, backgroundColor: '#f0e9fb' }}>
            <Text style={{ ...heading, marginBottom: '4px' }}>♡ 已珍藏的共同选择</Text>
            <Text style={{ display: 'block', fontSize: '38px', fontWeight: 'bold', color: '#6f83c7', lineHeight: '56px' }}>
              {summary.verified_decisions}
              <Text style={{ color: '#77849d', fontSize: '14px', fontWeight: 'normal' }}> 次</Text>
            </Text>
            <Text style={muted}>双方都认可、且最终采用 A 或 B 方案的决策</Text>
          </View>

          <View style={card}>
            <Text style={heading}>我们的共同选择</Text>
            <View style={{ display: 'flex', flexDirection: 'row', gap: '12px' }}>
              <View style={{ flex: 1, backgroundColor: '#f6f8fe', padding: '14px 10px', borderRadius: '12px' }}>
                <Text style={{ ...muted, fontSize: '12px' }}>采用 A 方方案</Text>
                <Text style={{ display: 'block', fontSize: '25px', fontWeight: 'bold', color: '#5577b0', marginTop: '5px' }}>
                  {summary.partner_b_supported_a} 次
                </Text>
              </View>
              <View style={{ flex: 1, backgroundColor: '#fbf4fa', padding: '14px 10px', borderRadius: '12px' }}>
                <Text style={{ ...muted, fontSize: '12px' }}>采用 B 方方案</Text>
                <Text style={{ display: 'block', fontSize: '25px', fontWeight: 'bold', color: '#a1709c', marginTop: '5px' }}>
                  {summary.partner_a_supported_b} 次
                </Text>
              </View>
            </View>
            <Text style={{ ...muted, marginTop: '12px', fontSize: '12px' }}>
              这里的 A、B 是各自提交方案的角色，不代表谁赢谁输，也不意味着另一方必须让步。
            </Text>
          </View>

          <View style={card}>
            <Text style={heading}>最近 30 天</Text>
            <Text style={muted}>
              {insights ? `共同认可的 A/B 方案：${insights.window_verified_decisions} 次` : '近期统计暂时不可用'}
            </Text>
            {insights && insights.insight_text ? (
              <Text style={{ ...muted, color: '#946083', marginTop: '8px' }}>{insights.insight_text}</Text>
            ) : (
              <Text style={{ ...muted, marginTop: '6px', fontSize: '12px' }}>
                重要的不是次数多少，而是你们愿意听见彼此。
              </Text>
            )}
          </View>

          <View style={card}>
            <Text style={heading}>♡ 共同决定的回忆</Text>
            {history.length === 0 ? (
              <>
                <Text style={{ ...muted, marginBottom: '8px' }}>还没有符合记录条件的共同选择。</Text>
                <Text style={muted}>
                  当双方都认可 A 或 B 的最终方案后，这里会出现第一条记录。
                </Text>
              </>
            ) : (
              history.map((item, index) => (
                <View key={`${item.case_id}-${item.confirmed_revision}`} style={{ padding: '14px 0', borderBottom: index === history.length - 1 ? 'none' : '1px solid #edf0f6' }}>
                  <Text style={{ display: 'block', color: '#34415e', fontSize: '16px', fontWeight: 'bold', marginBottom: '6px' }}>
                    {item.title}
                  </Text>
                  <Text style={muted}>
                    共同采用方案 {item.supported_partner} · 结果版本 {item.confirmed_revision}
                  </Text>
                  <Text style={{ ...muted, fontSize: '12px', marginBottom: '8px' }}>
                    {item.recorded_at ? `记录日期：${item.recorded_at.slice(0, 10)}` : '已存入共同记录'}
                  </Text>
                  <Button
                    size='mini'
                    onClick={() => void openDecision(item.case_id)}
                    style={{ marginLeft: 0, backgroundColor: '#edf0f9', color: '#556ba0', borderRadius: '10px' }}
                  >
                    查看这次决定
                  </Button>
                </View>
              ))
            )}
            {summary.verified_decisions > history.length && (
              <Text style={{ ...muted, marginTop: '12px', fontSize: '12px' }}>
                当前展示最近 {history.length} 条记录。
              </Text>
            )}
          </View>

          <Button onClick={() => void refresh()} style={{ backgroundColor: '#edf0f8', color: '#59647f', borderRadius: '14px' }}>
            刷新爱情银行
          </Button>
        </>
      ) : null}
    </View>
  )
}

export default privacyPage(LoveBank)
