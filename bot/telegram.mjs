// Optional, explicitly started by the owner. Never prints a token or update.
import {pathToFileURL,fileURLToPath} from 'node:url';
import {mkdir,rmdir} from 'node:fs/promises';
import {dirname} from 'node:path';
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
// Explicit read-only cutover check. Empty URL does not prove polling is stopped.
// Never expose current/foreign webhook URL, IP, error text, token or update payload.
export async function checkWebhookReadiness(api,expectedUrl,signal){
 if(typeof expectedUrl!=='string'||!expectedUrl.endsWith('/telegram')||!/^https:\/\/maximus-21percent\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.workers\.dev\/telegram$/.test(expectedUrl))throw new BotFailure('Invalid expected webhook endpoint');
 const me=await api('getMe',{},signal);
 verifyIdentity(me);
 const info=await api('getWebhookInfo',{},signal);
 if(!info||typeof info.url!=='string'||typeof info.has_custom_certificate!=='boolean'||!Number.isSafeInteger(info.pending_update_count)||info.pending_update_count<0)throw new BotFailure('Invalid webhook response');
 const updates=info.allowed_updates;
 if(updates!==undefined&&(!Array.isArray(updates)||updates.length>100||updates.some(v=>typeof v!=='string'||!v)||new Set(updates).size!==updates.length))throw new BotFailure('Invalid webhook update types');
 for(const key of ['last_error_date','last_synchronization_error_date']){
  if(info[key]!==undefined&&(!Number.isSafeInteger(info[key])||info[key]<=0))throw new BotFailure('Invalid webhook error timestamp');
 }
 const route=info.url===''?'absent':info.url===expectedUrl?'expected':'foreign';
 const messageOnly=Array.isArray(updates)&&updates.length===1&&updates[0]==='message';
 const status=route==='foreign'||info.has_custom_certificate?'BLOCKED':route==='absent'?'WAITING':'REVIEW';
 return {event:'maximus_webhook_readiness',status,identity:true,route,pending_update_count:info.pending_update_count,
  message_only:messageOnly,custom_certificate:info.has_custom_certificate,delivery_error_reported:info.last_error_date!==undefined,
  synchronization_error_reported:info.last_synchronization_error_date!==undefined,
  limitations:['polling_consumers_not_verified','secret_header_not_verifiable_via_getWebhookInfo','no_mutation_performed','owner_approval_required']};
}

export async function runTelegram(api,signal,log=()=>{},markPending=()=>{}){
 const me=await api('getMe',{},signal);
 verifyIdentity(me);
 const webhook=await api('getWebhookInfo',{},signal);
 if(typeof webhook?.url!=='string'||webhook.url)throw new BotFailure('Webhook already configured; stop without changing it');
 log({event:'maximus_start',identity_verified:true});
 let offset,pending=false;
 const setPending=value=>{pending=value;markPending(value);};
 const poll=(next,timeout,requestSignal)=>api('getUpdates',{...(next===undefined?{}:{offset:next}),timeout,limit:20,allowed_updates:['message']},requestSignal);
 const confirm=rows=>{
  if(!Array.isArray(rows)||rows.length>20)throw new BotFailure('Invalid update batch');
  if(pending)setPending(false);
 };
 while(!signal?.aborted){
  const started=Date.now();
  let updates;
  try{updates=await poll(offset,25,signal);}
  catch(e){if(signal?.aborted)break;throw e;}
  // A successful getUpdates with the completed offset acknowledges the prior sends.
  confirm(updates);
  const stats=await processBatch(updates,offset,async reply=>{
   setPending(true);
   await api('sendMessage',reply,signal);
  },signal);
  // Empty acknowledged queue: do not carry a stale offset through a long idle period.
  offset=updates.length===0?undefined:stats.offset;
  log({event:'maximus_batch',received:updates.length,replied:stats.replied,ignored:stats.ignored,duration_ms:Date.now()-started});
 }
 if(pending){
  // On an orderly stop acknowledge only completed updates; never process returned rows.
  if(offset===undefined)throw new BotFailure('Unconfirmed delivery');
  const started=Date.now();
  confirm(await poll(offset,0,AbortSignal.timeout(10000)));
  log({event:'maximus_acknowledged_on_stop',duration_ms:Date.now()-started});
 }
}
const defaultGuard=fileURLToPath(new URL('../local/maximus-session.lock',import.meta.url));
export async function runGuardedTelegram(api,signal,log=()=>{},guard=defaultGuard){
 // One empty local directory, acquired atomically. No identifiers or payloads are stored.
 try{await mkdir(dirname(guard),{recursive:true,mode:0o700});await mkdir(guard,{mode:0o700});}
 catch(e){throw new BotFailure(e?.code==='EEXIST'?'MAXIMUS session already active or recovery required':'MAXIMUS session guard unavailable');}
 let pending=false;
 try{
  log({event:'maximus_session_guard',status:'acquired'});
  await runTelegram(api,signal,log,value=>{pending=value;});
 }finally{
  if(pending){
   log({event:'maximus_session_guard',status:'recovery_required'});
  }else{
   try{await rmdir(guard);}
   catch{throw new BotFailure('MAXIMUS session guard could not be released');}
   log({event:'maximus_session_guard',status:'released'});
  }
 }
}
async function main(){
 const controller=new AbortController();
 const stop=()=>controller.abort();
 process.once('SIGINT',stop);process.once('SIGTERM',stop);
 try{
  const args=process.argv.slice(2);
  const webhookCheck=args.length===2&&args[0]==='--check-webhook';
  if(args.length&&!(args.length===1&&args[0]==='--check')&&!webhookCheck)throw new BotFailure('Use --check, --check-webhook EXPECTED_URL or no arguments');
  const api=makeApi(process.env.MAXIMUS_BOT_TOKEN);
  if(webhookCheck){
   const report=await checkWebhookReadiness(api,args[1],controller.signal);console.log(JSON.stringify(report));process.exitCode=2;
  }else if(args[0]==='--check'){
   const report=await checkConfiguration(api,controller.signal);console.log(JSON.stringify(report));if(report.status!=='PASS')process.exitCode=2;
  }else await runGuardedTelegram(api,controller.signal,row=>console.log(JSON.stringify(row)));
 }
 catch(e){console.error(JSON.stringify({event:'maximus_stop',status:'error',reason:e instanceof BotFailure?e.message:'Invalid update or runtime failure'}));process.exitCode=1;}
 finally{process.removeListener('SIGINT',stop);process.removeListener('SIGTERM',stop);}
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url)await main();
