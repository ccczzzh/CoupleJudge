
import { authenticatedRequest } from './api-client'

// 创建情侣邀请的返回数据
export interface CoupleInviteResult {
  code: string
  expires_in_minutes: number
}

// 情侣关系数据
export interface CoupleResult {
  couple_id: string
  partner_a_id: string
  partner_b_id: string
  status: 'active' | 'paused' | 'unlinked'
}

// A：创建情侣邀请码
export async function createCoupleInvite():
  Promise<CoupleInviteResult> {

  return authenticatedRequest<CoupleInviteResult>(
    '/api/v1/couples/invites',
    'POST',
    { ttl_minutes: 30 }
  )
}

// B：接受情侣邀请码
export async function acceptCoupleInvite(
  code: string
): Promise<CoupleResult> {

  return authenticatedRequest<CoupleResult>(
    '/api/v1/couples/invites/accept',
    'POST',
    { code: code.trim().toUpperCase() }
  )
}

// 查询当前微信用户的情侣关系
export async function getMyCouple():
  Promise<CoupleResult> {

  return authenticatedRequest<CoupleResult>(
    '/api/v1/couples/me',
    'GET'
  )
}
