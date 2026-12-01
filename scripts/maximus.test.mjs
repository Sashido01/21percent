import test from 'node:test';
import assert from 'node:assert/strict';
import {replyTo,publicCommands,username,portal} from '../bot/maximus.mjs';
import {processBatch,runTelegram,makeApi} from '../bot/telegram.mjs';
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
