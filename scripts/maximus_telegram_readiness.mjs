// Manual, read-only Telegram check. No Cloudflare writes or polling.
import {makeApi,checkConfiguration,checkWebhookReadiness} from '../bot/telegram.mjs';
import {pathToFileURL} from 'node:url';
export const APPROVED_WEBHOOK='https://maximus-21percent.malyshev-lex.workers.dev/telegram';
const allowed=new Set(['getMe','getWebhookInfo','getChatMenuButton','getMyCommands']);
export async function inspectTelegram(api){
 const readOnly=(method,body,signal)=>{
  if(!allowed.has(method))throw Error('READ_ONLY_METHOD_REQUIRED');
  return api(method,body,signal);
 };
 const before=await checkWebhookReadiness(readOnly,APPROVED_WEBHOOK);
 if(before.route!=='absent'||before.custom_certificate)return {status:'BLOCKED',webhook:before};
 const configuration=await checkConfiguration(readOnly);
 const after=await checkWebhookReadiness(readOnly,APPROVED_WEBHOOK);
 if(after.route!=='absent'||after.custom_certificate)return {status:'BLOCKED',webhook:after};
 return {status:configuration.status==='PASS'?'PASS':'REVIEW',configuration,webhook:after,
  limitations:['owner_attested_no_other_consumer','read_only_not_activation','queue_count_is_a_snapshot']};
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url){
 try{
  const result=await inspectTelegram(makeApi(process.env.MAXIMUS_BOT_TOKEN));
  console.log(JSON.stringify({event:'MAXIMUS_TELEGRAM_READBACK',...result}));
  process.exitCode=result.status==='PASS'?0:2;
 }catch{
  console.error('MAXIMUS_TELEGRAM_READBACK_REFUSED');
  process.exitCode=1;
 }
}
