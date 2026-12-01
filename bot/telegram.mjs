// Optional, explicitly started by the owner. Never prints a token or update.
import {pathToFileURL} from 'node:url';
import {username,replyTo} from './maximus.mjs';
class BotFailure extends Error {constructor(code,method=''){super(code+(method?': '+method:''));this.code=code;this.method=method;}}
export function makeApi(token,fetcher=fetch){
 if(typeof token!=='string'||!/^\d{5,20}:[A-Za-z0-9_-]{20,100}$/.test(token))throw new BotFailure('Missing or invalid bot token');
 const allowed=new Set(['getMe','getWebhookInfo','getUpdates','sendMessage']);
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
 if(!Array.isArray(updates)||updates.length>20)throw Error('Invalid update batch');
 let replied=0,ignored=0;
 const ordered=[...updates].sort((a,b)=>a?.update_id-b?.update_id);
 for(const u of ordered){
  if(signal?.aborted)break;
  if(!Number.isSafeInteger(u?.update_id)||u.update_id<0||u.update_id>=Number.MAX_SAFE_INTEGER)throw Error('Invalid update ID');
  if(offset!==undefined&&u.update_id<offset){ignored++;continue;}
  const reply=replyTo(u);
  if(reply){await send(reply);replied++;}else ignored++;
  offset=u.update_id+1;
 }
 return {offset,replied,ignored};
}
export async function runTelegram(api,signal,log=()=>{}){
 const me=await api('getMe',{},signal);
 if(!me?.is_bot||String(me.username).toLowerCase()!==username.toLowerCase())throw new BotFailure('Unexpected bot identity');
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
 try{await runTelegram(makeApi(process.env.MAXIMUS_BOT_TOKEN),controller.signal,row=>console.log(JSON.stringify(row)));}
 catch(e){if(!controller.signal.aborted){console.error(JSON.stringify({event:'maximus_stop',status:'error',reason:e instanceof BotFailure?e.message:'Invalid update or runtime failure'}));process.exitCode=1;}}
 finally{process.removeListener('SIGINT',stop);process.removeListener('SIGTERM',stop);}
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url)await main();
