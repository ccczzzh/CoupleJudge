import { useEffect, useRef, useState } from 'react'
import { View, Text, Button } from '@tarojs/components'
import { PagePrivacyLease } from '../services/page-privacy'
import { allowedUnlink, executeUnlink, newUnlinkKey, pendingUnlink, PendingUnlink, UnlinkAction } from '../services/unlink-api'

const button={marginTop:'12px',fontSize:'14px',borderRadius:'12px'}
const labels:Record<UnlinkAction,string>={create:'发起解绑申请',accept:'接受解绑',reject:'拒绝申请',cancel:'撤销申请',safety:'立即安全退出'}
export function UnlinkPanel({guard}:{guard:PagePrivacyLease}) {
  const [pending,setPending]=useState<PendingUnlink|null>(null)
  const [known,setKnown]=useState(false)
  const [busy,setBusy]=useState(false)
  const [message,setMessage]=useState('')
  const lock=useRef(false)
  const key=useRef<{signature:string;value:string}|null>(null)
  const refresh=async()=>{
    if(!guard.current()||lock.current)return
    lock.current=true;setBusy(true);setKnown(false)
    try {const r=await pendingUnlink(guard);guard.assert();setPending(r);setKnown(true);setMessage('')}
    catch {if(guard.current()){setPending(null);setKnown(false);setMessage('暂时无法确认申请状态，请刷新。')}}
    finally {lock.current=false;if(guard.current())setBusy(false)}
  }
  useEffect(()=>{void refresh()},[])
  const act=async(action:UnlinkAction)=>{
    if(!guard.current()||lock.current||(action!=='safety'&&!known)||!allowedUnlink(action,pending))return
    lock.current=true;setBusy(true);setMessage('')
    const signature=action+':'+(action==='safety'?'':pending?.request_id||'')
    if(key.current?.signature!==signature)key.current={signature,value:newUnlinkKey()}
    let reload=false
    try {
      const done=await executeUnlink(guard,action,pending,key.current.value)
      if(!guard.current())return
      if(done){key.current=null;reload=true;setKnown(false);setPending(null)}
    } catch {if(guard.current()){setKnown(false);setPending(null);setMessage('操作结果暂未确认，请先刷新当前状态。不要连续重复提交。')}}
    finally {lock.current=false;if(guard.current())setBusy(false)}
    if(reload&&guard.current())await refresh()
  }
  const actionButton=(action:UnlinkAction)=><Button key={action} style={{...button,...(action==='safety'?{backgroundColor:'#fff0f4',color:'#a45373'}:{})}} disabled={busy} onClick={()=>void act(action)}>{labels[action]}</Button>
  return <View style={{marginTop:'20px'}}>
    <Text style={{display:'block',fontWeight:'bold',color:'#34415e'}}>解除情侣关系</Text>
    <Text style={{display:'block',fontSize:'13px',lineHeight:'22px',color:'#77849d'}}>普通解绑需要双方确认。安全退出无需对方批准。每次操作都需要新的微信身份验证。</Text>
    {!known?<Text style={{display:'block',marginTop:'8px'}}>{busy?'正在检查…':'申请状态尚未确认'}</Text>:pending?<View><Text style={{display:'block',marginTop:'8px'}}>{pending.requester_is_me?'你已发起申请，等待对方回应。':'收到对方的解绑申请。'}</Text>{pending.requester_is_me?actionButton('cancel'):pending.can_respond?<View>{actionButton('accept')}{actionButton('reject')}</View>:null}</View>:actionButton('create')}
    {message?<Text style={{display:'block',color:'#a45373'}}>{message}</Text>:null}
    <Button style={button} disabled={busy} onClick={()=>void refresh()}>刷新解绑状态</Button>
    {actionButton('safety')}
    <Text style={{display:'block',fontSize:'12px',lineHeight:'20px',color:'#77849d',marginTop:'10px'}}>解绑不等于删除账户或所有历史数据。已被对方保存或复制的信息无法撤回。</Text>
  </View>
}
