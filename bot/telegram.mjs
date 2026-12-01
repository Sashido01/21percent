// Optional, explicitly started by the owner. Never prints a token or update.
import {pathToFileURL} from 'node:url';
import {username,portal,publicCommands,replyTo} from './maximus.mjs';
class BotFailure extends Error {constructor(code,method=''){super(code+(method?': '+method:''));this.code=code;this.method=method;}}
export function makeApi(token,fetcher=fetch){
 if(typeof token!=='string'||!/^\d{5,20}:[A-Za-z0-9_-]{20,100}$/.test(token))throw new BotFailure('Missing or invalid bot token');
 const allowed=new Set(['getMe','getWebhookInfo','getChatMenuButton','getMyCommands','getUpdates','sendMessage']);
 return async(method,body={},signal)=>{
  if(!allowed.has(method))throw Error('Unsupported Bot API method');
  const timeout=AbortSignal.timeout(method==='getUpdates'?35000:10000);
  try{
   const r=await fetcher('https://api.telegram.org/bot'+token+'/'+method,{method:'POST',redirect:'error',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),signal:signal?AbortSignal.any([signal,timeout]):timeout});
   if(!r.ok)throw new BotFailure('Telegram HTTP '+r.status,method);
   const data=await r.json();if(data?.ok!==true||!Object.hasOwn(data,'result'))throw Error('API failure');
   return data.result;
  }catch(e){if(e instanceof BotFailure)throw e;throw new BotFailure('Telegram request failed',method);}
 };
}
export async function processBatch(updates,offset,send,signal){
 if(!Array.isArray(updates)||updates.length>20)throw new BotFailure('Invalid update batch');
 if(offset!==undefined&&(!Number.isSafeInteger(offset)||offset<0))throw new BotFailure('Invalid update offset');
 // Validate every ID before sorting or sending. A malformed tail must not cause partial delivery.
 for(const u of updates){
  if(!Number.isSafeInteger(u?.update_id)||u.update_id<0||u.update_id>=Number.MAX_SAFE_INTEGER)throw new BotFailure('Invalid update ID');
 }
 let replied=0,ignored=0;
 const ordered=[...updates].sort((a,b)=>a.update_id-b.update_id);
 for(const u of ordered){
  if(signal?.aborted)break;
  if(offset!==undefined&&u.update_id<offset){ignored++;continue;}
  const reply=replyTo(u);
  if(reply){await send(reply);replied++;}else ignored++;
  offset=u.update_id+1;
 }
 return {offset,replied,ignored};
}
function verifyIdentity(me){
 if(me?.is_bot!==true||typeof me.username!=='string'||me.username.toLowerCase()!==username.toLowerCase())throw new BotFailure('Unexpected bot identity');
}
export async function checkConfiguration(api,signal){
 // Read-only, default scope and Russian private-chat command scope only.
 const me=await api('getMe',{},signal);
 verifyIdentity(me);
 const webhook=await api('getWebhookInfo',{},signal);
 if(typeof webhook?.url!=='string')throw new BotFailure('Invalid webhook response');
 const menu=await api('getChatMenuButton',{},signal);
 if(!['default','commands','web_app'].includes(menu?.type))throw new BotFailure('Invalid menu button response');
 const scopes=[{scope:{type:'default'}},{scope:{type:'all_private_chats'}},{scope:{type:'default'},language_code:'ru'},{scope:{type:'all_private_chats'},language_code:'ru'}];
 const allowed=new Set(publicCommands.map(c=>c.command));
 const commands=[];
 for(const body of scopes){
  const list=await api('getMyCommands',body,signal);
  if(!Array.isArray(list)||list.length>100||list.some(c=>typeof c?.command!=='string'))throw new BotFailure('Invalid commands response');
  const ids=list.map(c=>c.command);
  commands.push({scope:body.scope.type,language:body.language_code||'default',count:ids.length,approved_only:ids.every(id=>allowed.has(id))&&new Set(ids).size===ids.length,hidden_absent:!ids.includes('42')});
 }
 const checks={identity:true,display_name:me.first_name==='MAXIMUS',main_app:me.has_main_web_app===true,menu_url:menu.type==='web_app'&&menu.web_app?.url===portal,menu_label:menu.type==='web_app'&&menu.text==='Лекции',groups_disabled:me.can_join_groups===false,group_privacy:me.can_read_all_group_messages===false,inline_disabled:me.supports_inline_queries===false,webhook_absent:webhook.url==='',commands_approved:commands.every(c=>c.approved_only&&c.hidden_absent)};
 return {event:'maximus_configuration',status:Object.values(checks).every(Boolean)?'PASS':'REVIEW',checks,commands,limitations:['main_app_url_not_available','specific_chat_and_other_language_overrides_not_checked','client_not_checked','runtime_not_checked']};
}
export async function runTelegram(api,signal,log=()=>{}){
 const me=await api('getMe',{},signal);
 verifyIdentity(me);
 const webhook=await api('getWebhookInfo',{},signal);
 if(typeof webhook?.url!=='string'||webhook.url)throw new BotFailure('Webhook already configured; stop without changing it');
 log({event:'maximus_start',identity_verified:true});
 let offset;
 while(!signal?.aborted){
  const started=Date.now();
  const updates=await api('getUpdates',{...(offset===undefined?{}:{offset}),timeout:25,limit:20,allowed_updates:['message']},signal);
  const stats=await processBatch(updates,offset,reply=>api('sendMessage',reply,signal),signal);
  offset=stats.offset;
  log({event:'maximus_batch',received:updates.length,replied:stats.replied,ignored:stats.ignored,duration_ms:Date.now()-started});
 }
}
async function main(){
 const controller=new AbortController();
 const stop=()=>controller.abort();
 process.once('SIGINT',stop);process.once('SIGTERM',stop);
 try{
  const args=process.argv.slice(2);
  if(args.length&&!(args.length===1&&args[0]==='--check'))throw new BotFailure('Use --check or no arguments');
  const api=makeApi(process.env.MAXIMUS_BOT_TOKEN);
  if(args[0]==='--check'){
   const report=await checkConfiguration(api,controller.signal);console.log(JSON.stringify(report));if(report.status!=='PASS')process.exitCode=2;
  }else await runTelegram(api,controller.signal,row=>console.log(JSON.stringify(row)));
 }
 catch(e){if(!controller.signal.aborted){console.error(JSON.stringify({event:'maximus_stop',status:'error',reason:e instanceof BotFailure?e.message:'Invalid update or runtime failure'}));process.exitCode=1;}}
 finally{process.removeListener('SIGINT',stop);process.removeListener('SIGTERM',stop);}
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url)await main();
