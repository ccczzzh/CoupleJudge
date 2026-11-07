const fs=require('node:fs'),cp=require('node:child_process');
const ts=require('E:/Code/Unity Hub/Code/CoupleJudge/frontend/node_modules/typescript');
const root='E:/Code/Unity Hub/Code/CoupleJudge_BTWN_68061/frontend', main='E:/Code/Unity Hub/Code/CoupleJudge/frontend';
const config=ts.readConfigFile(root+'/tsconfig.json',ts.sys.readFile);
const parsed=ts.parseJsonConfigFileContent(config.config,ts.sys,root);
function run(baseline){
 const options={...parsed.options,noEmit:true};const host=ts.createCompilerHost(options);const cache=new Map();
 const original=p=>{if(!cache.has(p)){const r=cp.spawnSync('git',['-C',root,'show','HEAD:frontend/'+p.slice(root.length+1)],{encoding:'utf8'});cache.set(p,r.status===0?r.stdout:undefined)}return cache.get(p)};
 const map=p=>p.replace(root+'/node_modules',main+'/node_modules');
 host.fileExists=p=>baseline&&p.startsWith(root+'/src/')?original(p)!==undefined:ts.sys.fileExists(map(p));
 host.readFile=p=>baseline&&p.startsWith(root+'/src/')?original(p):ts.sys.readFile(map(p));
 host.directoryExists=p=>ts.sys.directoryExists(map(p));
 host.realpath=p=>ts.sys.realpath(map(p));
 const files=parsed.fileNames.filter(p=>!baseline||!p.startsWith(root+'/src/')||original(p)!==undefined);
 const program=ts.createProgram(files,options,host);
 return ts.getPreEmitDiagnostics(program).map(d=>({file:d.file?.fileName.replace(root,'WORKTREE').replace(main,'DEPENDENCIES'),code:d.code,message:ts.flattenDiagnosticMessageText(d.messageText,' ')}));
}
const before=run(true),after=run(false);
const keys=new Set(before.map(d=>JSON.stringify(d)));
const added=after.filter(d=>!keys.has(JSON.stringify(d)));
console.log(JSON.stringify({baseline:before.length,current:after.length,newDiagnostics:added,currentSource:after.filter(d=>d.file?.startsWith('WORKTREE/src'))},null,2));
fs.writeFileSync('session-type-comparison.json',JSON.stringify({before,after,added},null,2));
process.exitCode=added.length?1:0;
