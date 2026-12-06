
import { authenticatedRequest } from './api-client'
import { getMyCouple } from './couple-api'
import { PagePrivacyLease } from './page-privacy'
import { relationshipPrivacy } from './relationship-privacy'
import { authGeneration } from './auth-session'

// 后端完整决策信息
export interface DecisionResult {
  case_id: string
  edit_revision: number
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

// One uncertain create per current app runtime. Keep only opaque request identity,
// never a private title, DTO, bearer or durable local storage record.
type PendingCreate = Readonly<{key: string; generation: number; coupleId: string; version: number}>
let pendingCreate: PendingCreate | null = null
let createInFlight = false
let createSequence = 0
function currentPendingCreate(): PendingCreate | null {
  const ticket = relationshipPrivacy.ticket()
  const relation = ticket.relation
  if (pendingCreate && (pendingCreate.generation !== authGeneration() || !ticket.session ||
      (relation && (relation.coupleId !== pendingCreate.coupleId || relation.version !== pendingCreate.version)))) {
    pendingCreate = null
  }
  return pendingCreate
}
// A failed probe can make the relationship temporarily unknown. Preserve only
// the opaque intent in that case; a new session or known changed pair clears it.
relationshipPrivacy.subscribe(() => { currentPendingCreate() })
export function hasPendingDecisionCreate(): boolean { return currentPendingCreate() !== null }

function newCreateKey(): string {
  // Uniqueness identifier, not authentication. Match the existing unlink key pattern.
  return 'create_'+Date.now().toString(36)+'_'+(++createSequence).toString(36)+'_'+Array.from({length:5},()=>Math.floor(Math.random()*0x100000000).toString(16).padStart(8,'0')).join('')
}

// 1. 创建真实共同决策邀请；结果不确定时只读确认，不自动再写入。
export async function createDecisionInvite(
  topic: string, guard: PagePrivacyLease
): Promise<Pick<DecisionInviteResult, 'case_id'>> {
  guard.assert()
  if (createInFlight) throw new Error('上一次操作仍在处理中')
  createInFlight = true
  try {
    const generation = authGeneration()
    const ticket = relationshipPrivacy.ticket()
    const couple = await guard.run(() => getMyCouple())
    const check = () => {
      guard.assert()
      if (generation !== authGeneration() || !relationshipPrivacy.current(ticket) ||
          ticket.relation?.status !== 'active' || ticket.relation.coupleId !== couple.couple_id || couple.status !== 'active') {
        throw new Error('关系已变化，请重新查看')
      }
    }
    check()
    const existing = currentPendingCreate()
    const title = topic.trim()
    if (!existing && !title) throw new Error('请先填写决策主题')
    const intent: PendingCreate = existing ?? {key:newCreateKey(), generation,
      coupleId:couple.couple_id, version:ticket.relation!.version}
    const result = await authenticatedRequest<Pick<DecisionInviteResult, 'case_id'>>(
      '/api/v1/decisions', 'POST', existing ? {couple_id:intent.coupleId} : {couple_id:intent.coupleId,title},
      {idempotencyKey:intent.key, recoverDecisionCreate:!!existing, assertBeforeSend:() => {
        check()
        if (currentPendingCreate() !== existing) throw new Error('操作状态已变化')
        // Mark uncertainty immediately before the first actual send, not on a failed preflight.
        pendingCreate = intent
      }}
    )
    check()
    if (!result || typeof result.case_id !== 'string') throw new Error('操作结果未确认')
    validateCaseId(result.case_id)
    if (pendingCreate !== intent) throw new Error('操作状态已变化')
    pendingCreate = null
    return {case_id:result.case_id}
  } finally { createInFlight = false }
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

export function validateEditRevision(value: number): void {
  if (!Number.isInteger(value) || value < 1 || value > 2147483646) throw new Error('编辑版本无效，请刷新后重试')
}

// 5. 提交我自己的方案和理由
export async function submitMyProposal(
  caseId: string,
  option: string,
  reason: string,
  expectedEditRevision: number,
  guard: PagePrivacyLease
): Promise<ProposalSubmitResult> {
  guard.assert()
  validateEditRevision(expectedEditRevision)
  validateCaseId(caseId)

  const cleanedOption = option.trim()
  const cleanedReason = reason.trim()

  if (!cleanedOption || !cleanedReason) {
    throw new Error('请填写方案和理由')
  }

  // 后端根据登录身份决定属于 A 还是 B
  // 前端不传 side，也不能修改另一半的内容
  const result = await authenticatedRequest<ProposalSubmitResult>(
    `/api/v1/decisions/${caseId}/proposal`,
    'PATCH',
    {
      option: cleanedOption,
      reason: cleanedReason,
      expected_edit_revision: expectedEditRevision
    }, { assertBeforeSend: () => guard.assert() }
  )
  guard.assert()
  if (result?.decision?.case_id !== caseId || result.decision.edit_revision !== expectedEditRevision + 1) throw new Error('方案提交结果未确认，请刷新')
  return result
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

// 7. 共同决策建议：对应后端 recommendations.py
// 仅在双方已分别提交完整方案和理由后才能生成
export interface DecisionRecommendationResult {
  case_id: string
  status: string
  category: string
  strategy: string
  recommendation: string
  recommendation_reason: string
  rule_version: string
}

// 首次生成并保存建议；后端拒绝重复生成，不要自动重发 POST
export async function createDecisionRecommendation(
  caseId: string
): Promise<DecisionRecommendationResult> {
  validateCaseId(caseId)

  return authenticatedRequest<DecisionRecommendationResult>(
    `/api/v1/decisions/${caseId}/recommendation`,
    'POST'
  )
}

// 读取已保存的建议；尚未生成时后端返回 404
export async function getDecisionRecommendation(
  caseId: string
): Promise<DecisionRecommendationResult> {
  validateCaseId(caseId)

  return authenticatedRequest<DecisionRecommendationResult>(
    `/api/v1/decisions/${caseId}/recommendation`,
    'GET'
  )
}

// 8. 最终决定：由情侣中的一方先提出，不代表双方已经认可。
export type FinalChoice = 'option_a' | 'option_b' | 'other' | 'undecided'
export type RepeatIntent = 'yes' | 'no' | 'maybe'

export interface DecisionOutcomeResult {
  outcome_revision: number
  case_id: string
  final_choice: FinalChoice
  final_decision: string | null
  reported_by: string
  completed_at: string
  satisfaction_score: number | null
  would_repeat: RepeatIntent | null
  resolved: boolean | null
  mutually_confirmed: boolean
}

// 只提交结果选择；个人满意度在之后的独立反馈步骤处理。
// 后端虽将状态置为 completed，但这不等于双方已同意。
export async function submitDecisionOutcome(
  caseId: string,
  choice: FinalChoice,
  otherDetail = ''
): Promise<DecisionOutcomeResult> {
  validateCaseId(caseId)
  const detail = otherDetail.trim()
  if (choice === 'other' && !detail) {
    throw new Error('请填写共同提出的新方案')
  }
  if (choice === 'other' && detail.length > 2000) {
    throw new Error('新方案不能超过 2000 字')
  }
  if (choice !== 'other' && detail) {
    throw new Error('只有选择新方案时才能填写方案内容')
  }

  const payload: Record<string, string> = { final_choice: choice }
  if (choice === 'other') {
    payload.other_detail = detail
  }

  // POST 只执行一次，禁止在网络超时后无提示地自动重试。
  return authenticatedRequest<DecisionOutcomeResult>(
    `/api/v1/decisions/${caseId}/outcome`,
    'POST',
    payload
  )
}

// 未有人提交结果时，后端返回 404「尚未提交结果」。
export async function getDecisionOutcome(
  caseId: string
): Promise<DecisionOutcomeResult> {
  validateCaseId(caseId)
  return authenticatedRequest<DecisionOutcomeResult>(
    `/api/v1/decisions/${caseId}/outcome`,
    'GET'
  )
}

// 9. 双方独立确认：每个账号只能确认自己的意见。
export type OutcomeConfirmation = 'confirmed' | 'disputed'

export interface MyOutcomeFeedback {
  satisfaction_score: number
  would_repeat: RepeatIntent | null
  resolved: boolean | null
  submitted_at: string
}

export interface OutcomeReviewSummary {
  outcome_revision: number
  case_id: string
  final_choice: FinalChoice
  reported_by: string
  my_confirmation: OutcomeConfirmation | null
  my_feedback: MyOutcomeFeedback | null
  confirmation_count: number
  disputed_count: number
  feedback_count: number
  mutually_confirmed: boolean
}

// 只返回本人确认状态和聚合人数，不泄露另一半的私人反馈。
export async function getOutcomeReviewSummary(
  caseId: string
): Promise<OutcomeReviewSummary> {
  validateCaseId(caseId)
  return authenticatedRequest<OutcomeReviewSummary>(
    `/api/v1/decisions/${caseId}/outcome/reviews`,
    'GET'
  )
}

// 不传 user_id；后端根据当前微信会话识别是谁确认。
// 每人每个结果版本仅能提交一次，选择前应在界面二次确认。
export async function submitMyOutcomeConfirmation(
  caseId: string,
  confirmation: OutcomeConfirmation,
  expectedRevision: number
): Promise<OutcomeReviewSummary> {
  validateCaseId(caseId)
  if (!Number.isInteger(expectedRevision) || expectedRevision < 1) {
    throw new Error('结果版本无效，请刷新后重试')
  }
  return authenticatedRequest<OutcomeReviewSummary>(
    `/api/v1/decisions/${caseId}/outcome/confirmation`,
    'POST',
    { confirmation, expected_revision: expectedRevision }
  )
}

// 10. 结果修订：仅原结果提出者，在另一半明确提出异议后可以更正。
// 后端验证发起人、异议来源与版本号，并归档上一版结果/评价。
export async function reviseDecisionOutcome(
  caseId: string,
  expectedRevision: number,
  choice: FinalChoice,
  reason: string,
  otherDetail = ''
): Promise<DecisionOutcomeResult> {
  validateCaseId(caseId)

  if (!Number.isInteger(expectedRevision) || expectedRevision < 1) {
    throw new Error('结果版本无效，请刷新后重试')
  }

  const cleanReason = reason.trim()
  if (!cleanReason || cleanReason.length > 1000) {
    throw new Error('请填写 1 至 1000 字的修订原因')
  }

  const cleanDetail = otherDetail.trim()
  if (choice === 'other' && !cleanDetail) {
    throw new Error('请填写共同提出的新方案')
  }
  if (cleanDetail.length > 2000) {
    throw new Error('新方案不能超过 2000 字')
  }
  if (choice !== 'other' && cleanDetail) {
    throw new Error('只有选择新方案时才能填写方案内容')
  }

  const payload: Record<string, string | number> = {
    expected_revision: expectedRevision,
    final_choice: choice,
    reason: cleanReason
  }
  if (choice === 'other') {
    payload.other_detail = cleanDetail
  }

  // 此 POST 会产生新结果版本，不可在网络超时后盲目重发；先 GET 核查。
  // 修订完成后两个用户的确认需要重新计算，不能沿用旧版 1/2。
  return authenticatedRequest<DecisionOutcomeResult>(
    `/api/v1/decisions/${caseId}/outcome/revision`,
    'POST',
    payload
  )
}

 // 11. 提交本人对最终结果的个人反馈。
 // 每人每个当前结果版本只能提交一次。
 // 不公开另一半的个人评分。
 export async function submitMyOutcomeFeedback(
   caseId: string,
   satisfactionScore: number,
   wouldRepeat: RepeatIntent | null,
   resolved: boolean | null,
   expectedRevision: number
 ): Promise<OutcomeReviewSummary> {
   validateCaseId(caseId)
   if (!Number.isInteger(expectedRevision) || expectedRevision < 1) {
     throw new Error('结果版本无效，请刷新后重试')
   }

   if (
     !Number.isInteger(satisfactionScore) ||
     satisfactionScore < 1 ||
     satisfactionScore > 5
   ) {
     throw new Error('满意度必须为 1 到 5 分')
   }

   return authenticatedRequest<OutcomeReviewSummary>(
     `/api/v1/decisions/${caseId}/outcome/feedback`,
     'POST',
     {
       satisfaction_score: satisfactionScore,
       would_repeat: wouldRepeat,
       resolved,
       expected_revision: expectedRevision
     }
   )
 }
