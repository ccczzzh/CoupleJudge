(async function () {
  'use strict';
  const config = {"role": "A", "host": "https://zhengismworkpc.tail8cb30a.ts.net:8444", "storageKey": "couplejudge_auth_session_v1", "expectedUser": "8cca93fd-4602-4729-b145-fda5d40a55e3", "caseIds": ["94def0bf-00aa-4c15-a912-3d6634ae5d25", "961fc57f-b9c8-470e-a8bc-7568aab2af8b"]};
  const results = [];
  let identity = 'NOT_VERIFIED_FROM_STORAGE';
  let error = null;
  try {
    if (typeof wx === 'undefined' || typeof wx.request !== 'function') throw Error('WECHAT_APP_SERVICE_CONSOLE_REQUIRED');
    let session = wx.getStorageSync(config.storageKey);
    if (typeof session === 'string') {
      try { session = JSON.parse(session); } catch (_) { throw Error('STORAGE_SHAPE_NOT_RECOGNIZED'); }
    }
    if (!session || typeof session !== 'object') throw Error('SESSION_STORAGE_NOT_FOUND');
    const norm = x => typeof x==='string' && /^(?:[0-9a-f]{32}|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$/i.test(x) ? x.replace(/-/g,'').toLowerCase() : null;
    if (!norm(session.userId) || norm(session.userId)!==norm(config.expectedUser)) throw Error('STORED_ACCOUNT_MISMATCH');
    identity = 'LOCAL_STORED_ACCOUNT_MATCH';
    if (!Number.isFinite(session.expiresAt) || session.expiresAt <= Date.now()+60000) throw Error('SESSION_EXPIRED_OR_NEAR_EXPIRY');
    if (typeof session.accessToken !== 'string' || !session.accessToken || /\s/.test(session.accessToken)) throw Error('TOKEN_FIELD_NOT_RECOGNIZED');
    const token = session.accessToken;
    const request = (path) => {
      const header={Authorization:'Bearer '+token};
      if(path==='/api/v1/couples/me') header['X-CJ-Relationship-Probe']='1';
      return new Promise((resolve,reject)=>wx.request({url:config.host+path,method:'GET',header,timeout:10000,success:resolve,fail:()=>reject(Error('NETWORK_REQUEST_FAILED'))}));
    };
    const cases = config.caseIds;
    const plan = [{name:'CURRENT_RELATION',path:'/api/v1/couples/me',expected:204},{name:'CASE_LIST_OBSERVATION',path:'/api/v1/decisions',expected:null},...cases.map((id,i)=>({name:'OLD_CASE_'+(i+1),path:'/api/v1/decisions/'+encodeURIComponent(id),expected:404}))];
    for (const item of plan) {
      const response = await request(item.path);
      const status = response.statusCode;
      let listEmpty = null;
      if (item.name==='CASE_LIST_OBSERVATION' && status===200) {
        const d=response.data;
        const list=Array.isArray(d)?d:d&&Array.isArray(d.items)?d.items:d&&Array.isArray(d.decisions)?d.decisions:null;
        listEmpty=list===null?null:list.length===0;
      }
      const h=response.header;
      const hasHeaders=!!h && typeof h==='object' && !Array.isArray(h);
      const keys=hasHeaders?Object.keys(h).filter(k=>k.toLowerCase().startsWith('x-cj-')):[];
      const unboundReceipt=hasHeaders && keys.length===1 && keys[0].toLowerCase()==='x-cj-relationship-status' && h[keys[0]]==='unbound';
      const bodyEmpty=response.data==='' || response.data===null || typeof response.data==='undefined';
      const control=item.name==='CURRENT_RELATION';
      const oldCase=item.name.startsWith('OLD_CASE_');
      const noRelationMetadata=hasHeaders && keys.length===0;
      const passed=control?status===204 && unboundReceipt && bodyEmpty:oldCase?status===404 && noRelationMetadata:null;
      results.push({test:item.name,expected:item.expected,status,pass:passed,emptyList:listEmpty,
        unboundReceipt:control?unboundReceipt:null,emptyBody:control?bodyEmpty:null,
        noRelationMetadata:oldCase?noRelationMetadata:null});
      if (status===401) throw Error('AUTHENTICATION_FAILED');
      if (control && !passed) throw Error('CURRENT_RELATION_CONTROL_FAILED');
    }
  } catch (e) {
    const code=String(e&&e.message||'');
    error=/^[A-Z_]{3,80}$/.test(code)?code:'DEVICE_TEST_ERROR';
  }
  console.log('===== B5.2E5C-ACCESS-DEVICE-R5 FINAL REPORT =====\n'+JSON.stringify({account:config.role,identity,checks:results,error,GET_ONLY:true,formalGate:'NOT_FINALIZED'},null,2)+'\n===== END FINAL REPORT =====');
})();