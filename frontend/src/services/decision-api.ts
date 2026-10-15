
import { authenticatedRequest } from './api-client'
import { getMyCouple } from './couple-api'

// 创建决策后的返回信息
export interface DecisionInviteResult {
  case_id: string
  invitation_status: string
  title: string
}

// 后端返回的完整决策信息
export interface DecisionResult {
  case_id: string
  couple_id: string
  created_by: string
  title: string
  description: string | null
  status: string
  invitation_status: string | null
  option_a: string | null
  reason_a: string | null
  option_b: string | null
  reason_b: string | null
}

// 待处理邀请列表的返回结构
export interface PendingInvitationsResult {
  invitations: DecisionResult[]
}

// 接受或拒绝邀请后的返回结构
export interface InvitationResponseResult {
  case_id: string
  invitation_status: string
}

// 第一步：创建真实共同决策邀请
export async function createDecisionInvite(
  topic: string
): Promise<DecisionInviteResult> {
  const title = topic.trim()

  if (!title) {
    throw new Error('请先填写决策主题')
  }

  // 必须先建立情侣关系
  const couple = await getMyCouple()

  if (couple.status !== 'active') {
    throw new Error('请先完成情侣绑定')
  }

  // 只提交主题，不要求提交方案和理由
  return authenticatedRequest<DecisionInviteResult>(
    '/api/v1/decisions',
    'POST',
    {
      couple_id: couple.couple_id,
      title
    }
  )
}

// 第二步：查询另一半发来的待处理邀请
export async function getPendingDecisionInvitations():
  Promise<PendingInvitationsResult> {

  return authenticatedRequest<PendingInvitationsResult>(
    '/api/v1/decisions/invitations/pending',
    'GET'
  )
}

// 第三步：接受或拒绝一份真实邀请
export async function respondToDecisionInvitation(
  caseId: string,
  action: 'accept' | 'decline'
): Promise<InvitationResponseResult> {
  if (!/^[0-9a-fA-F-]{36}$/.test(caseId)) {
    throw new Error('决策编号格式无效')
  }

  return authenticatedRequest<InvitationResponseResult>(
    `/api/v1/decisions/${caseId}/invitation/respond`,
    'POST',
    { action }
  )
}
