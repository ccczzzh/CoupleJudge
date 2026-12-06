'use strict';
const fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'..');
function preflight(mode,env,config){
 if(!['development','production'].includes(mode))throw Error('Explicit valid mode required');
 const url=env.TARO_APP_API_BASE_URL;
 if(!url || !url.trim())throw Error('TARO_APP_API_BASE_URL is required');
 const parsed=new URL(url);if(parsed.protocol!=='https:' || parsed.username || parsed.password)throw Error('HTTPS without credentials required');
 if(!/^wx[0-9a-f]{16}$/.test(config.appid||''))throw Error('Authorized test AppID required');
 if(config.setting?.urlCheck!==true)throw Error('urlCheck must remain enabled');
 if(config.compileType!=='miniprogram'||config.miniprogramRoot!=='dist/')throw Error('Unexpected project target');
}
module.exports={preflight};
if(require.main===module){
 const mode=process.argv[2];if(!['development','production'].includes(mode))throw Error('Explicit valid mode required');
 process.chdir(root);process.env.NODE_ENV=mode;
 require('@tarojs/helper').dotenvParse(root,['TARO_APP_'],mode);
 preflight(mode,process.env,JSON.parse(fs.readFileSync(path.join(root,'project.config.json'),'utf8')));
 // Build remains gated separately by the recorded safety regression results.
 const gate=JSON.parse(fs.readFileSync(path.join(root,'../INTEGRATION_GATE.json'),'utf8'));
 if(gate.all_required_security_regressions_passed!==true)throw Error('Security regression gate is not complete');
 if(fs.existsSync(path.join(root,'dist')))throw Error('Existing output must not be overwritten');
 process.argv=[process.execPath,require.resolve('@tarojs/cli/bin/taro'),'build','--type','weapp','--env',mode,'--mode',mode];require('@tarojs/cli/bin/taro');
}
