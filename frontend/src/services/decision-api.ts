
import { authenticatedRequest } from './api-client'
import { getMyCouple } from './couple-api'

// 后端完整决策信息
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

// 创建决策邀请的返回数据
export interface DecisionInviteResult {
  case_id: string
  invitation_status: string
  title: string
}

// 待处理邀请列表
export interface PendingInvitationsResult {
  invitations: DecisionResult[]
}

// 接受或拒绝邀请后的结果
export interface InvitationResponseResult {
  case_id: string
  invitation_status: string
}

// 提交自己的方案后的结果
export interface ProposalSubmitResult {
  side: 'A' | 'B'
  decision: DecisionResult
}

// 检查决策 ID 格式
function validateCaseId(caseId: string): void {
  if (
    !/^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$/.test(caseId)
  ) {
    throw new Error('决策编号格式无效')
  }
}

// 1. 创建真实共同决策邀请
export async function createDecisionInvite(
  topic: string
): Promise<DecisionInviteResult> {
  const title = topic.trim()

  if (!title) {
    throw new Error('请先填写决策主题')
  }

  const couple = await getMyCouple()

  if (couple.status !== 'active') {
    throw new Error('请先完成情侣绑定')
  }

  return authenticatedRequest<DecisionInviteResult>(
    '/api/v1/decisions',
    'POST',
    {
      couple_id: couple.couple_id,
      title
    }
  )
}

// 2. 查询另一半发来的待处理邀请
export async function getPendingDecisionInvitations():
  Promise<PendingInvitationsResult> {

  return authenticatedRequest<PendingInvitationsResult>(
    '/api/v1/decisions/invitations/pending',
    'GET'
  )
}

// 3. 接受或拒绝真实决策邀请
export async function respondToDecisionInvitation(
  caseId: string,
  action: 'accept' | 'decline'
): Promise<InvitationResponseResult> {
  validateCaseId(caseId)

  return authenticatedRequest<InvitationResponseResult>(
    `/api/v1/decisions/${caseId}/invitation/respond`,
    'POST',
    { action }
  )
}

// 4. 获取一份真实决策的详细信息
export async function getDecisionDetail(
  caseId: string
): Promise<DecisionResult> {
  validateCaseId(caseId)

  return authenticatedRequest<DecisionResult>(
    `/api/v1/decisions/${caseId}`,
    'GET'
  )
}

// 5. 提交我自己的方案和理由
export async function submitMyProposal(
  caseId: string,
  option: string,
  reason: string
): Promise<ProposalSubmitResult> {
  validateCaseId(caseId)

  const cleanedOption = option.trim()
  const cleanedReason = reason.trim()

  if (!cleanedOption || !cleanedReason) {
    throw new Error('请填写方案和理由')
  }

  // 后端根据登录身份决定属于 A 还是 B
  // 前端不传 side，也不能修改另一半的内容
  return authenticatedRequest<ProposalSubmitResult>(
    `/api/v1/decisions/${caseId}/proposal`,
    'PATCH',
    {
      option: cleanedOption,
      reason: cleanedReason
    }
  )
}

// 6. 我的决策列表：只显示状态，不包含双方方案和理由的正文
export interface MyDecisionListItem {
  case_id: string
  title: string
  created_at: string | null
  status: string
  invitation_status: string | null
  created_by_me: boolean
  my_proposal_submitted: boolean
  partner_proposal_submitted: boolean
}

export interface MyDecisionListResult {
  decisions: MyDecisionListItem[]
  has_more: boolean
  next_offset: number | null
}

// 使用已有登录会话查询，可在小程序重新打开后再次调用
export async function getMyDecisions(
  limit = 20,
  offset = 0
): Promise<MyDecisionListResult> {
  if (!Number.isInteger(limit) || limit < 1 || limit > 100) {
    throw new Error('每页数量必须在 1 到 100 之间')
  }
  if (!Number.isInteger(offset) || offset < 0) {
    throw new Error('列表起始位置无效')
  }

  return authenticatedRequest<MyDecisionListResult>(
    `/api/v1/decisions?limit=${limit}&offset=${offset}`,
    'GET'
  )
}
