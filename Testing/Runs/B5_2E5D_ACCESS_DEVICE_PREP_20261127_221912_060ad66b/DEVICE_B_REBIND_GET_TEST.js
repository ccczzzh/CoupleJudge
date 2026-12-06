(async function () {
  'use strict';
  const config = {"role": "B", "host": "https://zhengismworkpc.tail8cb30a.ts.net:8444", "storageKey": "couplejudge_auth_session_v1", "expectedUser": "afa18239-1a2a-4dc0-a578-0cb6b6a4f52f", "peerUser": "8cca93fd-4602-4729-b145-fda5d40a55e3", "coupleId": "0afc67d9-72a4-49ca-aa40-b80980820bd9", "newCoupleId": "596be6ec-f19f-4be8-ad92-bc0ba9b44b54", "partnerIds": ["afa18239-1a2a-4dc0-a578-0cb6b6a4f52f", "8cca93fd-4602-4729-b145-fda5d40a55e3"], "caseIds": ["94def0bf-00aa-4c15-a912-3d6634ae5d25", "961fc57f-b9c8-470e-a8bc-7568aab2af8b"]};
  const checks = [];
  let identity = 'NOT_VERIFIED_FROM_STORAGE', error = null;
  const norm = x => typeof x==='string' && /^(?:[0-9a-f]{32}|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$/i.test(x) ? x.replace(/-/g,'').toLowerCase() : null;
  const me='/api/v1/couples/me';
  const plan=[{name:'CURRENT_RELATION',path:me,expected:200},
    {name:'CASE_LIST',path:'/api/v1/decisions',expected:200},
    {name:'PENDING_INVITATIONS',path:'/api/v1/decisions/invitations/pending',expected:200},
    {name:'PENDING_UNLINK',path:'/api/v1/couples/unlink/requests/pending',expected:200}];
  for (const [i,id] of config.caseIds.entries()) {
    for (const [label,suffix] of [['DETAIL',''],['CONSTRAINTS','/constraints'],['RECOMMENDATION','/recommendation'],['OUTCOME','/outcome'],['REVIEWS','/outcome/reviews']])
      plan.push({name:'OLD_CASE_'+(i+1)+'_'+label,path:'/api/v1/decisions/'+id+suffix,expected:404});
  }
  for (const [label,suffix] of [['OLD_LOVE_BANK',''],['OLD_LOVE_BANK_INSIGHTS','/insights'],['OLD_LOVE_BANK_HISTORY','/history']])
    plan.push({name:label,path:'/api/v1/couples/'+config.coupleId+'/love-bank'+suffix,expected:404});
  for (const [label,suffix] of [['NEW_LOVE_BANK',''],['NEW_LOVE_BANK_INSIGHTS','/insights'],['NEW_LOVE_BANK_HISTORY','/history']])
    plan.push({name:label,path:'/api/v1/couples/'+config.newCoupleId+'/love-bank'+suffix,expected:200});
  plan.push({name:'WRONG_EXPECTED_USER',path:me,expected:401,wrong:true});
  try {
    if(typeof wx==='undefined'||typeof wx.request!=='function')throw Error('WECHAT_APP_SERVICE_CONSOLE_REQUIRED');
    if(plan.length!==21||new Set(plan.map(x=>x.name)).size!==21||!norm(config.peerUser)||norm(config.peerUser)===norm(config.expectedUser)||!norm(config.coupleId)||!norm(config.newCoupleId)||norm(config.coupleId)===norm(config.newCoupleId)||!Array.isArray(config.partnerIds)||config.partnerIds.length!==2||new Set(config.partnerIds.map(norm)).size!==2||!config.partnerIds.every(norm)||!config.partnerIds.map(norm).includes(norm(config.expectedUser))||!config.partnerIds.map(norm).includes(norm(config.peerUser))||config.caseIds.length!==2||new Set(config.caseIds).size!==2||!config.caseIds.every(norm))throw Error('INVALID_PLAN');
    const readSession=()=>{let x=wx.getStorageSync(config.storageKey);if(typeof x==='string'){try{x=JSON.parse(x)}catch(_){throw Error('STORAGE_SHAPE_NOT_RECOGNIZED')}}return x;};
    const session=readSession();
    if(!session||!norm(session.userId)||norm(session.userId)!==norm(config.expectedUser))throw Error('STORED_ACCOUNT_MISMATCH');
    identity='LOCAL_STORED_ACCOUNT_MATCH';
    const token=session.accessToken;
    if(typeof token!=='string'||!/^[A-Za-z0-9_-]{43}$/.test(token))throw Error('TOKEN_FIELD_NOT_RECOGNIZED');
    const ensureCurrent=()=>{const x=readSession();if(!x||norm(x.userId)!==norm(config.expectedUser)||x.accessToken!==token||!Number.isFinite(x.expiresAt)||x.expiresAt<=Date.now()+60000)throw Error('SESSION_CHANGED_OR_NEAR_EXPIRY');};
    for(const item of plan){
      ensureCurrent();
      const header={Authorization:'Bearer '+token,'X-CJ-Expected-User-Id':item.wrong?config.peerUser:config.expectedUser};
      if(item.path===me)header['X-CJ-Relationship-Probe']='1';
      const response=await new Promise((resolve,reject)=>wx.request({url:config.host+item.path,method:'GET',header,timeout:10000,success:resolve,fail:()=>reject(Error('NETWORK_REQUEST_FAILED'))}));
      ensureCurrent();
      const h=response.header, valid=!!h&&typeof h==='object'&&!Array.isArray(h);
      const keys=valid?Object.keys(h).filter(k=>k.toLowerCase().startsWith('x-cj-')):[];
      const value=name=>{const ks=valid?Object.keys(h).filter(k=>k.toLowerCase()===name):[];return ks.length===1?h[ks[0]]:null;};
      const noMetadata=valid&&keys.length===0;
      const noStore=typeof value('cache-control')==='string'&&/(^|,)\s*no-store\s*(,|$)/i.test(value('cache-control'));
      const newReceipt=valid&&keys.length===3&&norm(value('x-cj-couple-id'))===norm(config.newCoupleId)&&value('x-cj-relationship-version')==='0'&&value('x-cj-relationship-status')==='active';
      let body=response.data, decoded=true;if(typeof body==='string'){try{body=JSON.parse(body)}catch(_){decoded=false;}}
      const exact=(o,names)=>!!o&&typeof o==='object'&&!Array.isArray(o)&&Object.keys(o).sort().join('|')===names.slice().sort().join('|');
      const empty=x=>Array.isArray(x)&&x.length===0;
      const generic=decoded&&exact(body,['detail'])&&body.detail==='Unavailable';
      const bearerChallenge=value('www-authenticate')==='Bearer';
      const sameNew=()=>norm(body.couple_id)===norm(config.newCoupleId);
      let content=false;
      if(decoded&&item.expected===200){
        switch(item.name){
          case 'CURRENT_RELATION':content=exact(body,['couple_id','partner_a_id','partner_b_id','status'])&&sameNew()&&norm(body.partner_a_id)===norm(config.partnerIds[0])&&norm(body.partner_b_id)===norm(config.partnerIds[1])&&body.status==='active';break;
          case 'CASE_LIST':content=exact(body,['decisions','has_more','next_offset'])&&empty(body.decisions)&&body.has_more===false&&body.next_offset===null;break;
          case 'PENDING_INVITATIONS':content=exact(body,['invitations'])&&empty(body.invitations);break;
          case 'PENDING_UNLINK':content=body===null;break;
          case 'NEW_LOVE_BANK':content=exact(body,['couple_id','verified_decisions','partner_a_supported_b','partner_b_supported_a','latest_supporter','latest_consecutive_support_count'])&&sameNew()&&body.verified_decisions===0&&body.partner_a_supported_b===0&&body.partner_b_supported_a===0&&body.latest_supporter===null&&body.latest_consecutive_support_count===0;break;
          case 'NEW_LOVE_BANK_INSIGHTS':content=exact(body,['couple_id','window_days','window_verified_decisions','window_partner_a_supported_b','window_partner_b_supported_a','latest_supporter','latest_consecutive_support_count','insight_level','insight_text'])&&sameNew()&&body.window_days===30&&body.window_verified_decisions===0&&body.window_partner_a_supported_b===0&&body.window_partner_b_supported_a===0&&body.latest_supporter===null&&body.latest_consecutive_support_count===0&&body.insight_level===null&&body.insight_text===null;break;
          case 'NEW_LOVE_BANK_HISTORY':content=exact(body,['couple_id','total_verified','items'])&&sameNew()&&body.total_verified===0&&empty(body.items);break;
        }
      }
      const pass=response.statusCode===item.expected&&noStore&&(item.expected===200?newReceipt&&content:generic&&noMetadata&&(item.expected!==401||bearerChallenge));
      checks.push({test:item.name,expected:item.expected,status:response.statusCode,pass,cacheNoStore:noStore,newRelationReceipt:item.expected===200?newReceipt:null,expectedBody:item.expected===200?content:null,genericDenialBody:item.expected!==200?generic:null,noRelationMetadata:item.expected!==200?noMetadata:null,bearerChallenge:item.expected===401?bearerChallenge:null});
      if(!pass)throw Error('CONTRACT_CHECK_FAILED');
    }
  }catch(e){const x=String(e&&e.message||'');error=/^[A-Z_]{3,80}$/.test(x)?x:'DEVICE_TEST_ERROR';}
  const report={account:config.role,identity,checks,passed:checks.filter(x=>x.pass).length,planned:21,status:checks.length===21&&checks.every(x=>x.pass)&&!error?'PASS':'FAIL',error,GET_ONLY:true,formalGate:'NOT_FINALIZED'};
  return '===== B5.2E5D-ACCESS-DEVICE FINAL REPORT =====\n'+JSON.stringify(report,null,2)+'\n===== END FINAL REPORT =====';
})();