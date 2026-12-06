(async function () {
  'use strict';
  const config = {"role": "B", "host": "https://zhengismworkpc.tail8cb30a.ts.net:8444", "storageKey": "couplejudge_auth_session_v1", "expectedUser": "afa18239-1a2a-4dc0-a578-0cb6b6a4f52f", "caseIds": ["94def0bf-00aa-4c15-a912-3d6634ae5d25", "961fc57f-b9c8-470e-a8bc-7568aab2af8b"], "coupleId": "0afc67d9-72a4-49ca-aa40-b80980820bd9", "peerUser": "8cca93fd-4602-4729-b145-fda5d40a55e3"};
  const checks = [];
  let identity = 'NOT_VERIFIED_FROM_STORAGE', error = null;
  const norm = x => typeof x==='string' && /^(?:[0-9a-f]{32}|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$/i.test(x) ? x.replace(/-/g,'').toLowerCase() : null;
  const me='/api/v1/couples/me';
  const plan=[{name:'CURRENT_RELATION',path:me,expected:204},
    {name:'CASE_LIST',path:'/api/v1/decisions',expected:404},
    {name:'PENDING_INVITATIONS',path:'/api/v1/decisions/invitations/pending',expected:404},
    {name:'PENDING_UNLINK',path:'/api/v1/couples/unlink/requests/pending',expected:404}];
  for (const [i,id] of config.caseIds.entries()) {
    for (const [label,suffix] of [['DETAIL',''],['CONSTRAINTS','/constraints'],['RECOMMENDATION','/recommendation'],['OUTCOME','/outcome'],['REVIEWS','/outcome/reviews']])
      plan.push({name:'OLD_CASE_'+(i+1)+'_'+label,path:'/api/v1/decisions/'+id+suffix,expected:404});
  }
  for (const [label,suffix] of [['LOVE_BANK',''],['LOVE_BANK_INSIGHTS','/insights'],['LOVE_BANK_HISTORY','/history']])
    plan.push({name:label,path:'/api/v1/couples/'+config.coupleId+'/love-bank'+suffix,expected:404});
  plan.push({name:'WRONG_EXPECTED_USER',path:me,expected:401,wrong:true});
  try {
    if(typeof wx==='undefined'||typeof wx.request!=='function')throw Error('WECHAT_APP_SERVICE_CONSOLE_REQUIRED');
    if(plan.length!==18||new Set(plan.map(x=>x.name)).size!==18||!norm(config.peerUser)||norm(config.peerUser)===norm(config.expectedUser)||!norm(config.coupleId)||config.caseIds.length!==2||new Set(config.caseIds).size!==2||!config.caseIds.every(norm))throw Error('INVALID_PLAN');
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
      const receipt=valid&&keys.length===1&&value('x-cj-relationship-status')==='unbound';
      const noMetadata=valid&&keys.length===0;
      const noStore=typeof value('cache-control')==='string'&&/(^|,)\s*no-store\s*(,|$)/i.test(value('cache-control'));
      const empty=response.data===''||response.data===null||typeof response.data==='undefined';
      let body=response.data;if(typeof body==='string'){try{body=JSON.parse(body)}catch(_){body=null;}}
      const generic=!!body&&typeof body==='object'&&!Array.isArray(body)&&Object.keys(body).length===1&&Object.prototype.hasOwnProperty.call(body,'detail')&&body.detail==='Unavailable';
      const bearerChallenge=value('www-authenticate')==='Bearer';
      const pass=response.statusCode===item.expected&&noStore&&(item.expected===204?receipt&&empty:generic&&noMetadata&&(item.expected!==401||bearerChallenge));
      checks.push({test:item.name,expected:item.expected,status:response.statusCode,pass,cacheNoStore:noStore,unboundReceipt:item.expected===204?receipt:null,emptyBody:item.expected===204?empty:null,genericDenialBody:item.expected!==204?generic:null,noRelationMetadata:item.expected!==204?noMetadata:null,bearerChallenge:item.expected===401?bearerChallenge:null});
      if(!pass)throw Error('CONTRACT_CHECK_FAILED');
    }
  }catch(e){const x=String(e&&e.message||'');error=/^[A-Z_]{3,80}$/.test(x)?x:'DEVICE_TEST_ERROR';}
  const report={account:config.role,identity,checks,passed:checks.filter(x=>x.pass).length,planned:18,status:checks.length===18&&checks.every(x=>x.pass)&&!error?'PASS':'FAIL',error,GET_ONLY:true,formalGate:'NOT_FINALIZED'};
  return '===== B5.2E5C-ACCESS-EXTENDED-DEVICE FINAL REPORT =====\n'+JSON.stringify(report,null,2)+'\n===== END FINAL REPORT =====';
})();