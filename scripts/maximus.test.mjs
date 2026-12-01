import test from 'node:test';
import assert from 'node:assert/strict';
import {replyTo,publicCommands,username,portal} from '../bot/maximus.mjs';
import {processBatch,runTelegram,makeApi,checkConfiguration} from '../bot/telegram.mjs';
function update(id,text,opts={}){
 return {update_id:id,message:{chat:{id:123,type:'private'},from:{is_bot:false},text,entities:[{type:'bot_command',offset:0,length:text.split(/\s/)[0].length}],...opts}};
}
test('Public commands use the registered identity and common portal',()=>{
 assert.equal(username,'MaximusMD_bot');assert.deepEqual(publicCommands.map(c=>c.command),['start','help']);
 for(const text of ['/start','/start payload','/help@MaximusMD_bot']){
  const r=replyTo(update(1,text));assert.ok(r.text);assert.equal(r.reply_markup.inline_keyboard[0][0].web_app.url,portal);
 }
});
test('Hidden command is separate, symbolic and never advertised',()=>{
 const r=replyTo(update(2,'/42'));assert.ok(r.text.includes('42')&&r.text.includes('Искатель вопроса')&&r.text.includes('постоянный учёт пока не реализован'));assert.equal(r.reply_markup,undefined);
 assert.ok(!JSON.stringify(publicCommands).includes('42'));assert.ok(!replyTo(update(3,'/start')).text.includes('/42'));
 for(const text of ['/42 extra','/42@AnotherBot','/420','42','/help extra'])assert.equal(replyTo(update(3,text)),null);
});
test('Ignores non-private, bot, non-command and malformed input',()=>{
 for(const opts of [{chat:{id:1,type:'group'}},{from:{is_bot:true}},{entities:[]},{entities:{}},{entities:[null]},{entities:[{type:'bot_command',offset:1,length:3}]},{chat:{id:-1,type:'private'}},{text:null}])assert.equal(replyTo(update(1,'/42',opts)),null);
 assert.equal(replyTo({edited_message:update(1,'/42').message}),null);
});
test('Batch is bounded, sequential and deduplicated within the process',async()=>{
 const sent=[];const s=await processBatch([update(3,'/42'),update(1,'/start'),update(1,'/start'),update(2,'/unknown')],undefined,async r=>sent.push(r));
 assert.deepEqual(s,{offset:4,replied:2,ignored:2});assert.equal(sent.length,2);
 await assert.rejects(processBatch(Array(21).fill(update(1,'/start')),undefined,async()=>{}),/Invalid update batch/);
 await assert.rejects(processBatch([update(1,'/start')],undefined,async()=>{throw Error('send failed')}),/send failed/);
});
test('Wrong identity and existing webhook stop before receiving messages',async()=>{
 await assert.rejects(runTelegram(async()=>({is_bot:true,username:'OtherBot'})),/Unexpected bot identity/);
 await assert.rejects(runTelegram(async m=>m==='getMe'?{is_bot:true,username}:{url:'https://example.test/'}),/Webhook already configured/);
});
test('Fake Telegram round trip and sanitized logs',async()=>{
 const calls=[],logs=[],controller=new AbortController();
 const api=async(method,body)=>{
  calls.push({method,body});if(method==='getMe')return {is_bot:true,username};
  if(method==='getWebhookInfo')return {url:''};
  if(method==='getUpdates'){if(calls.filter(c=>c.method==='getUpdates').length===1)return [update(5,'/42')];controller.abort();return [];}
  if(method==='sendMessage')return {message_id:7};
 };
 await runTelegram(api,controller.signal,x=>logs.push(x));
 assert.equal(calls.find(c=>c.method==='sendMessage').body.chat_id,123);
 assert.equal(calls.filter(c=>c.method==='getUpdates')[1].body.offset,6);
 assert.ok(!JSON.stringify(logs).includes('chat_id')&&!JSON.stringify(logs).includes('Искатель'));
});
test('API adapter refuses malformed credentials and hides network errors',async()=>{
 assert.throws(()=>makeApi('bad'),/Invalid|invalid/);
 const token='123456:abcdefghijklmnopqrstuvwx';
 const api=makeApi(token,async()=>{throw Error('URL contains '+token)});
 await assert.rejects(api('getMe'),e=>e.message==='Telegram request failed: getMe'&&!e.message.includes(token));
 await assert.rejects(api('deleteWebhook'),/Unsupported/);
});

function fakeConfiguration(overrides={}){
 const calls=[];
 const replies={getMe:{is_bot:true,username,first_name:'MAXIMUS',has_main_web_app:true,can_join_groups:false,can_read_all_group_messages:false,supports_inline_queries:false},getWebhookInfo:{url:''},getChatMenuButton:{type:'web_app',text:'Лекции',web_app:{url:portal}},getMyCommands:[],...overrides};
 return {calls,api:async(method,body)=>{calls.push({method,body});return replies[method];}};
}
test('Configuration preflight reads only, detects registered identity, menu and Main App',async()=>{
 const {calls,api}=fakeConfiguration();const r=await checkConfiguration(api);
 assert.equal(r.status,'PASS');assert.ok(Object.values(r.checks).every(Boolean));
 assert.deepEqual(calls.map(x=>x.method),['getMe','getWebhookInfo','getChatMenuButton',...Array(4).fill('getMyCommands')]);
 assert.ok(r.limitations.includes('main_app_url_not_available')&&r.limitations.includes('client_not_checked'));
 assert.deepEqual(calls.slice(3).map(x=>x.body),[{scope:{type:'default'}},{scope:{type:'all_private_chats'}},{scope:{type:'default'},language_code:'ru'},{scope:{type:'all_private_chats'},language_code:'ru'}]);
});
test('Preflight reports mismatches without printing URLs or command names',async()=>{
 const {api}=fakeConfiguration({getMe:{is_bot:true,username,first_name:'Other',has_main_web_app:false,can_join_groups:true,can_read_all_group_messages:true,supports_inline_queries:true},getWebhookInfo:{url:'https://private.example/secret'},getChatMenuButton:{type:'web_app',text:'Wrong',web_app:{url:'https://other.example/secret'}},getMyCommands:[{command:'42'},{command:'unexpected'}]});
 const r=await checkConfiguration(api);assert.equal(r.status,'REVIEW');assert.equal(r.checks.menu_url,false);assert.equal(r.checks.main_app,false);assert.equal(r.checks.commands_approved,false);assert.equal(r.checks.webhook_absent,false);
 assert.ok(r.commands.every(c=>!c.approved_only&&!c.hidden_absent));
 assert.ok(!JSON.stringify(r).includes('secret')&&!JSON.stringify(r).includes('unexpected'));
});
test('Preflight stops on wrong identity or malformed API data',async()=>{
 const wrong=fakeConfiguration({getMe:{is_bot:true,username:'OtherBot'}});
 await assert.rejects(checkConfiguration(wrong.api),/Unexpected bot identity/);assert.equal(wrong.calls.length,1);
 for(const [method,value,expected] of [['getWebhookInfo',{},/Invalid webhook/],['getChatMenuButton',{type:'other'},/Invalid menu/],['getMyCommands',[null],/Invalid commands/]]){
  await assert.rejects(checkConfiguration(fakeConfiguration({[method]:value}).api),expected);
 }
});
test('Read-only command preflight permits approved commands but rejects duplicates',async()=>{
 const approved=await checkConfiguration(fakeConfiguration({getMyCommands:publicCommands}).api);assert.equal(approved.status,'PASS');
 const duplicate=await checkConfiguration(fakeConfiguration({getMyCommands:[publicCommands[0],publicCommands[0]]}).api);assert.equal(duplicate.status,'REVIEW');
});

test('Malformed batch or offset fails closed before any reply',async()=>{
 const sent=[];const send=async r=>sent.push(r);
 for(const id of [null,undefined,-1,1.5,'7',NaN,Infinity,Number.MAX_SAFE_INTEGER]){
  for(const rows of [[update(1,'/start'),update(id,'/42')],[update(id,'/42'),update(1,'/start')]]){
   await assert.rejects(processBatch(rows,undefined,send),/Invalid update ID/);
   assert.equal(sent.length,0);
  }
 }
 for(const offset of [null,-1,1.5,'7',NaN,Infinity,Number.MAX_SAFE_INTEGER+1]){
  await assert.rejects(processBatch([update(1,'/start')],offset,send),/Invalid update offset/);
  assert.equal(sent.length,0);
 }
 const malformed=Array(2);malformed[0]=update(1,'/start');
 await assert.rejects(processBatch(malformed,undefined,send),/Invalid update ID/);
 assert.equal(sent.length,0);
});
test('Valid boundary IDs and cancellation preserve bounded sequential processing',async()=>{
 const sent=[];const send=async r=>sent.push(r);
 const high=Number.MAX_SAFE_INTEGER-1;
 assert.deepEqual(await processBatch([update(high,'/start')],high,send),{offset:Number.MAX_SAFE_INTEGER,replied:1,ignored:0});
 assert.deepEqual(await processBatch([update(high,'/start')],Number.MAX_SAFE_INTEGER,send),{offset:Number.MAX_SAFE_INTEGER,replied:0,ignored:1});
 const controller=new AbortController();controller.abort();
 assert.deepEqual(await processBatch([update(1,'/start')],0,send,controller.signal),{offset:0,replied:0,ignored:0});
 assert.equal(sent.length,1);
});
