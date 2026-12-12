import test from 'node:test';
import assert from 'node:assert/strict';
import {inspectTelegram,APPROVED_WEBHOOK} from './maximus_telegram_readiness.mjs';
import {username,portal} from '../bot/maximus.mjs';
function mock({before='',after='',wrong=false,menu=portal,cert=false}={}){
 const calls=[];let reads=0;
 const api=async(method,body)=>{
  calls.push(method);
  if(method==='getMe')return {is_bot:true,username:wrong?'WrongBot':username,first_name:'MAXIMUS',has_main_web_app:true,can_join_groups:false,can_read_all_group_messages:false,supports_inline_queries:false};
  if(method==='getWebhookInfo')return {url:reads++<2?before:after,has_custom_certificate:cert,pending_update_count:7};
  if(method==='getChatMenuButton')return {type:'web_app',text:'Лекции',web_app:{url:menu}};
  if(method==='getMyCommands')return [];
  throw Error('unexpected write or poll');
 };
 return {api,calls};
}
test('Read-only cutover workflow reports approved configuration and preserves queue',async()=>{
 const {api,calls}=mock();
 const r=await inspectTelegram(api);
 assert.equal(r.status,'PASS');assert.equal(r.webhook.pending_update_count,7);
 assert.deepEqual(calls,['getMe','getWebhookInfo','getMe','getWebhookInfo','getChatMenuButton',...Array(4).fill('getMyCommands'),'getMe','getWebhookInfo']);
 assert.ok(r.limitations.includes('read_only_not_activation'));
});
test('Existing webhook, certificate or concurrent webhook setup blocks workflow',async()=>{
 for(const options of [{before:APPROVED_WEBHOOK},{before:'https://private.invalid/secret'},{after:APPROVED_WEBHOOK},{cert:true}]){
  const {api,calls}=mock(options);const r=await inspectTelegram(api);
  assert.equal(r.status,'BLOCKED');assert.ok(!JSON.stringify(r).includes('private.invalid'));
  assert.ok(calls.every(m=>['getMe','getWebhookInfo','getChatMenuButton','getMyCommands'].includes(m)));
 }
});
test('Wrong identity refuses and configuration mismatch requires review',async()=>{
 const wrong=mock({wrong:true});await assert.rejects(inspectTelegram(wrong.api));assert.deepEqual(wrong.calls,['getMe']);
 const r=await inspectTelegram(mock({menu:'https://private.invalid/secret'}).api);
 assert.equal(r.status,'REVIEW');assert.ok(!JSON.stringify(r).includes('private.invalid'));
});
