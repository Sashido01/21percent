// Pure orchestration contract. No production transport, credentials, or workflow entrypoint.
// The future trusted caller must supply independently verified Worker and Telegram reads,
// the owner-approved URL, and the exact target version and source digest.
import {secretOK} from '../bot/webhook-core.mjs';

const UUID=/^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;
const SHA256=/^[0-9a-f]{64}$/;
const endpointOK=value=>typeof value==='string'&&value.endsWith('/telegram')&&/^https:\/\/maximus-21percent\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.workers\.dev\/telegram$/.test(value);
const countOK=value=>Number.isSafeInteger(value)&&value>=0;
const exactId=value=>typeof value==='string'&&value.length===36&&UUID.test(value);
const exactDigest=value=>typeof value==='string'&&value.length===64&&SHA256.test(value);
const report=(status,reason,writeAttempted=false)=>({status,reason,write_attempted:writeAttempted});
const telegramReady=result=>result?.status==='PASS'&&result.configuration?.status==='PASS'&&result.configuration.checks?.identity===true&&
 result.webhook?.identity===true&&result.webhook.route==='absent'&&result.webhook.custom_certificate===false&&countOK(result.webhook.pending_update_count);
const workerReady=(result,version,digest)=>result?.version===version&&result.module_sha256===digest&&result.enabled===true&&
 result.bindings_verified===true&&result.namespace_verified===true&&result.unauthorized_status===403&&result.authenticated_invalid_status===400;
const exactReadback=(info,url)=>info?.url===url&&info.has_custom_certificate===false&&info.max_connections===1&&
 countOK(info.pending_update_count)&&Array.isArray(info.allowed_updates)&&info.allowed_updates.length===1&&info.allowed_updates[0]==='message';

export async function registerWebhookOnce({approvedUrl,expectedVersion,expectedDigest,secret,readiness,verifyWorker,writeWebhook,readWebhook}){
 if(!endpointOK(approvedUrl)||!exactId(expectedVersion)||!exactDigest(expectedDigest)||!secretOK(secret)||!/[A-Za-z0-9_-]$/.test(secret))
  return report('BLOCKED','INVALID_CUTOVER_INPUT');
 if(![readiness,verifyWorker,writeWebhook,readWebhook].every(fn=>typeof fn==='function'))return report('BLOCKED','MISSING_VERIFIER');
 try{
  if(!workerReady(await verifyWorker(),expectedVersion,expectedDigest))return report('BLOCKED','WORKER_NOT_VERIFIED');
  if(!telegramReady(await readiness()))return report('BLOCKED','TELEGRAM_NOT_READY');
  if(!workerReady(await verifyWorker(),expectedVersion,expectedDigest))return report('BLOCKED','WORKER_CHANGED');
  // Last read immediately before write. A concurrent external change remains possible;
  // production caller must serialize all mutations and not auto-retry.
  const current=await readWebhook();
  if(current?.url!==''||current.has_custom_certificate!==false||!countOK(current.pending_update_count))
   return report('BLOCKED','WEBHOOK_ALREADY_SET_OR_INVALID');
 }catch{return report('BLOCKED','CUTOVER_READ_FAILED');}
 let acknowledged=false;
 try{
  acknowledged=(await writeWebhook({url:approvedUrl,secret_token:secret,allowed_updates:['message'],
   drop_pending_updates:false,max_connections:1}))===true;
 }catch{}
 // Even an ambiguous write gets exactly one readback, never another write or a queue reset.
 try{
  const current=await readWebhook();
  if(!exactReadback(current,approvedUrl))return report('REVIEW','WEBHOOK_READBACK_MISMATCH',true);
  if(!acknowledged)return report('REVIEW','WEBHOOK_WRITE_UNCERTAIN',true);
  if(!workerReady(await verifyWorker(),expectedVersion,expectedDigest))return report('REVIEW','WORKER_CHANGED_AFTER_WRITE',true);
  return {...report('REGISTERED','REAL_DELIVERY_NOT_VERIFIED',true),pending_update_count:current.pending_update_count};
 }catch{return report('REVIEW','WEBHOOK_READBACK_UNAVAILABLE',true);}
}
