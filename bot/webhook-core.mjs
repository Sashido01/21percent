// Portable webhook boundary and at-most-once send attempt. No raw update logs.
export const MAX_BODY=65536;
export const secretOK=s=>typeof s==='string'&&/^[A-Za-z0-9_-]{32,256}$/.test(s);
export const tokenOK=s=>typeof s==='string'&&/^\d{5,20}:[A-Za-z0-9_-]{20,100}$/.test(s);
export function equalSecret(expected,actual){
 if(!secretOK(expected)||typeof actual!=='string'||actual.length!==expected.length)return false;
 let diff=0;for(let i=0;i<expected.length;i++)diff|=expected.charCodeAt(i)^actual.charCodeAt(i);
 return diff===0;
}
const response=(status,text)=>new Response(text,{status,headers:{'Cache-Control':'no-store','Content-Type':'text/plain; charset=utf-8'}});
const ok=()=>response(200,'OK');
const unavailable=()=>response(503,'Unavailable');
export function validUpdate(x){return x&&typeof x==='object'&&!Array.isArray(x)&&Number.isSafeInteger(x.update_id)&&x.update_id>=0;}
export async function readUpdate(request){
 const len=request.headers.get('Content-Length');
 if(len!==null&&(!/^\d+$/.test(len)||Number(len)>MAX_BODY))return {error:413};
 if(!/^application\/json(?:\s*;|$)/i.test(request.headers.get('Content-Type')||''))return {error:415};
 if(!request.body)return {error:400};
 const reader=request.body.getReader(),chunks=[];let size=0;
 try{
  while(true){const {done,value}=await reader.read();if(done)break;size+=value.byteLength;if(size>MAX_BODY){await reader.cancel();return {error:413};}chunks.push(value);}
  const bytes=new Uint8Array(size);let offset=0;for(const c of chunks){bytes.set(c,offset);offset+=c.byteLength;}
  const update=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));
  return validUpdate(update)?{update}:{error:400};
 }catch{return {error:400};}finally{reader.releaseLock();}
}
export async function webhookRequest(request,env,forward){
 const url=new URL(request.url);
 if(url.pathname!=='/telegram'||url.search)return response(404,'Not found');
 if(request.method!=='POST')return response(405,'Method not allowed');
 if(!secretOK(env.TELEGRAM_WEBHOOK_SECRET)||!tokenOK(env.MAXIMUS_BOT_TOKEN)||env.MAXIMUS_ENABLED!=='1')return unavailable();
 if(!equalSecret(env.TELEGRAM_WEBHOOK_SECRET,request.headers.get('X-Telegram-Bot-Api-Secret-Token')))return response(403,'Forbidden');
 const result=await readUpdate(request);
 if(result.error)return response(result.error,'Invalid request');
 try{return await forward(result.update);}catch{return unavailable();}
}
// Only Telegram sendMessage, with a bounded timeout. Never expose a URL/token,
// Telegram response, chat ID or message text to errors or logs.
export async function sendTelegram(token,reply,fetcher=fetch){
 if(!tokenOK(token))throw Error('INVALID_TOKEN');
 try{
  const r=await fetcher('https://api.telegram.org/bot'+token+'/sendMessage',{method:'POST',redirect:'manual',headers:{'Content-Type':'application/json'},body:JSON.stringify(reply),signal:AbortSignal.timeout(10000)});
  // workerd before the fetch_redirect_error flag rejects redirect:'error' before I/O.
  // Manual redirect plus the 2xx check never forwards the token or request to a Location.
  if(!r.ok)throw Error('HTTP');
  const data=await r.json();if(data?.ok!==true||!Number.isSafeInteger(data.result?.message_id))throw Error('API');
 }catch{throw Error('SEND_UNCERTAIN');}
}
export async function processDelivery(update,{replyTo,ledger,send,clock=Date.now,report=()=>{}}){
 if(!validUpdate(update))return response(400,'Invalid request');
 let reply;
 try{reply=replyTo(update,new Date(clock()));}catch{return unavailable();}
 if(!reply)return ok(); // unsupported update/command: no storage
 let claimed;
 try{claimed=await ledger.claim(update.update_id,clock());}catch{return unavailable();}
 if(!claimed)return ok();
 // The claim is durable BEFORE network I/O. If we crash after claiming,
 // a redelivery is acknowledged, not sent again. This may lose a reply.
 let status='uncertain';
 try{await send(reply);status='sent';}catch{try{report('MAXIMUS_SEND_UNCERTAIN');}catch{}}
 try{await ledger.finish(update.update_id,status);}catch{try{report('MAXIMUS_FINALIZE_FAILED');}catch{}}
 return ok();
}
