import Taro from '@tarojs/taro'
import { authenticatedRequest, refreshRelationship } from './api-client'
import { PagePrivacyLease } from './page-privacy'
import { relationshipPrivacy } from './relationship-privacy'

const BASE = '/api/v1/couples/unlink'
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/
export type PendingUnlink = { request_id: string; status: 'pending'; expires_at: string; requester_is_me: boolean; can_respond: boolean }
export type UnlinkAction = 'create' | 'accept' | 'reject' | 'cancel' | 'safety'
let sequence = 0
// Idempotency keys are uniqueness identifiers, not authentication secrets.
export function newUnlinkKey(): string {
  return 'unlink_'+Date.now().toString(36)+'_'+(++sequence).toString(36)+'_'+Array.from({length:5},()=>Math.floor(Math.random()*0x100000000).toString(16).padStart(8,'0')).join('')
}
export async function pendingUnlink(guard: PagePrivacyLease): Promise<PendingUnlink | null> {
  const r = await guard.run(() => authenticatedRequest<PendingUnlink | null>(BASE+'/requests/pending','GET',undefined,{assertBeforeSend:()=>guard.assert()}))
  if (r === null) return null
  if (!r || !UUID.test(r.request_id) || r.status !== 'pending' || typeof r.expires_at !== 'string' || !Number.isFinite(Date.parse(r.expires_at)) || typeof r.requester_is_me !== 'boolean' || typeof r.can_respond !== 'boolean' || r.requester_is_me === r.can_respond) throw new Error('解绑状态无法确认')
  return r
}
export const actionText: Record<UnlinkAction, {title:string;content:string;confirmText:string}> = {
  create:{title:'发起解绑申请？',content:'对方可以接受或拒绝。申请本身不会立即解除关系。',confirmText:'发起申请'},
  accept:{title:'确认接受解绑？',content:'双方关系将解除，旧共同数据不再通过应用授权访问。此操作不可撤销。',confirmText:'确认解绑'},
  reject:{title:'拒绝本次申请？',content:'本次解绑申请将结束，关系不会因这次拒绝而解除。',confirmText:'确认拒绝'},
  cancel:{title:'撤销解绑申请？',content:'本次申请将结束，情侣关系仍然保留。',confirmText:'确认撤销'},
  safety:{title:'立即安全退出？',content:'无需对方同意，立即解除关系并停止新的旧关系数据访问。已经被接收或复制的数据无法撤回。',confirmText:'安全退出'}
}
export function allowedUnlink(action:UnlinkAction, pending:PendingUnlink|null):boolean {
  if(action==='safety') return true
  if(action==='create') return pending===null
  if(!pending) return false
  return action==='cancel' ? pending.requester_is_me : pending.can_respond
}
/** One explicit user action; never resends a write automatically. A fresh code is used once. */
export async function executeUnlink(guard:PagePrivacyLease, action:UnlinkAction, pending:PendingUnlink|null, key:string):Promise<boolean> {
  guard.assert()
  const original=relationshipPrivacy.ticket()
  if(!original.relation || !allowedUnlink(action,pending)) throw new Error('解绑操作不可用')
  const check=()=>{guard.assert();if(!relationshipPrivacy.current(original))throw new Error('关系状态已变化')}
  const confirm=await guard.run(()=>Taro.showModal({...actionText[action],cancelText:'返回',confirmColor:'#a45373'}))
  if(!confirm.confirm)return false
  check()
  await guard.run(()=>refreshRelationship());check()
  // Safety exit does not depend on an outstanding request.
  if(action!=='safety') {
    const latest=await pendingUnlink(guard);check()
    if(!allowedUnlink(action,latest)||latest?.request_id!==pending?.request_id)throw new Error('申请状态已变化，请刷新')
  }
  const proof=await guard.run(()=>Taro.login());check()
  if(!proof.code)throw new Error('微信验证未完成')
  let path=BASE+'/requests';const data:Record<string,unknown>={wechat_code:proof.code}
  if(action==='create') data.confirm=true
  else if(action==='safety'){path=BASE+'/safety-exit';data.confirm=true}
  else {path+='/'+pending!.request_id+(action==='cancel'?'/cancel':'/respond');if(action!=='cancel'){data.action=action;if(action==='accept')data.confirm=true}}
  // The API's terminal processing must run even if the page gets invalidated by
  // the successful terminal receipt. Never let the old page apply its result.
  const r=await authenticatedRequest<{status:string;request_id?:string}>(path,'POST',data,{idempotencyKey:key,assertBeforeSend:check})
  const expected=action==='create'?'pending':action==='cancel'?'cancelled':action==='reject'?'rejected':'unlinked'
  if(!r||r.status!==expected||((action==='cancel'||action==='reject'||action==='accept')&&r.request_id!==pending!.request_id)) throw new Error('操作结果尚未确认，请刷新')
  return true
}
