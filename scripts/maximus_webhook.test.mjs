import test from 'node:test';
import assert from 'node:assert/strict';
import {DatabaseSync} from 'node:sqlite';
import {webhookRequest,processDelivery,sendTelegram,MAX_BODY} from '../bot/webhook-core.mjs';
import {createLedger,RETENTION_MS} from '../bot/delivery-ledger.mjs';
import {replyTo} from '../bot/maximus.mjs';
const token='123456:abcdefghijklmnopqrstuvwx',secret='s'.repeat(48),env={MAXIMUS_BOT_TOKEN:token,TELEGRAM_WEBHOOK_SECRET:secret,MAXIMUS_ENABLED:'1'};
const update=(id=1)=>({update_id:id,message:{chat:{id:123,type:'private'},from:{is_bot:false},text:'/start',entities:[{type:'bot_command',offset:0,length:6}]}});
const request=(body=JSON.stringify(update()),headers={},url='https://worker.example/telegram',method='POST')=>new Request(url,{method,headers:{'Content-Type':'application/json','X-Telegram-Bot-Api-Secret-Token':secret,...headers},...(method==='POST'?{body}:{})});
function fixture(){
 const db=new DatabaseSync(':memory:');let alarm=null;
 const storage={sql:{exec(q,...args){const s=db.prepare(q);return {toArray:()=>s.all(...args),...(q.trim().toUpperCase().startsWith('SELECT')?{}:(s.run(...args),{}))};}},transactionSync(fn){db.exec('BEGIN');try{const result=fn();db.exec('COMMIT');return result;}catch(e){db.exec('ROLLBACK');throw e;}},sync:async()=>{},setAlarm:async at=>{alarm=at;},deleteAlarm:async()=>{alarm=null;}};
 return {storage,ledger:createLedger(storage),db,alarm:()=>alarm};
}
test('Fail closed on disabled endpoint, incorrect secret, non-POST and malformed or oversized body',async()=>{
 let calls=0;const forward=async()=>{calls++;return new Response('OK');};
 assert.equal((await webhookRequest(request(),{...env,MAXIMUS_ENABLED:'0'},forward)).status,503);
 assert.equal((await webhookRequest(request(),{...env,TELEGRAM_WEBHOOK_SECRET:''},forward)).status,503);
 assert.equal((await webhookRequest(request(),{...env,MAXIMUS_BOT_TOKEN:''},forward)).status,503);
 assert.equal((await webhookRequest(request(undefined,{'X-Telegram-Bot-Api-Secret-Token':'wrong'}),env,forward)).status,403);
 assert.equal((await webhookRequest(request(undefined,{},'https://worker.example/other'),env,forward)).status,404);
 assert.equal((await webhookRequest(request(undefined,{},'https://worker.example/telegram?x=1'),env,forward)).status,404);
 assert.equal((await webhookRequest(request(undefined,{},'https://worker.example/telegram','GET'),env,forward)).status,405);
 for(const body of ['{','null','[]','{"update_id":-1}','{"update_id":"1"}'])assert.equal((await webhookRequest(request(body),env,forward)).status,400);
 assert.equal((await webhookRequest(request('x'.repeat(MAX_BODY+1)),env,forward)).status,413);
 assert.equal((await webhookRequest(request('{}',{'Content-Length':String(MAX_BODY+1)}),env,forward)).status,413);
 assert.equal((await webhookRequest(request('{}',{'Content-Type':'text/plain'}),env,forward)).status,415);
 assert.equal(calls,0);
 assert.equal((await webhookRequest(request(),env,forward)).status,200);assert.equal(calls,1);
});
test('Persist claim before send, concurrent retries and restarted ledger send only once',async()=>{
 const f=fixture();let sent=0,release,entered;
 const gate=new Promise(r=>release=r),ready=new Promise(r=>entered=r);
 const deps={replyTo,ledger:f.ledger,send:async()=>{sent++;assert.equal(f.db.prepare('SELECT state FROM delivery WHERE id=1').get().state,'claimed');entered();await gate;},clock:()=>1000};
 const first=processDelivery(update(),deps);await ready;
 assert.equal((await processDelivery(update(),{...deps,ledger:createLedger(f.storage)})).status,200);
 release();assert.equal((await first).status,200);assert.equal(sent,1);
 assert.equal(f.db.prepare('SELECT state FROM delivery WHERE id=1').get().state,'sent');
 assert.equal(f.alarm(),1000+RETENTION_MS);
 assert.deepEqual(f.db.prepare('PRAGMA table_info(delivery)').all().map(x=>x.name),['id','claimed','state']);
 await f.ledger.cleanup(1000+RETENTION_MS);assert.equal(f.db.prepare('SELECT COUNT(*) AS n FROM delivery').get().n,0);assert.equal(f.alarm(),null);
 f.db.close();
});
test('Uncertain send, crash after claim, storage errors, ignored command',async()=>{
 const f=fixture(),logs=[];let sends=0;
 const deps={replyTo,ledger:f.ledger,clock:()=>1000,send:async()=>{sends++;throw Error('secret and private text');},report:x=>logs.push(x)};
 assert.equal((await processDelivery(update(),deps)).status,200);
 assert.equal((await processDelivery(update(),deps)).status,200);assert.equal(sends,1);assert.deepEqual(logs,['MAXIMUS_SEND_UNCERTAIN']);
 assert.equal(f.db.prepare('SELECT state FROM delivery WHERE id=1').get().state,'uncertain');
 await f.ledger.claim(2,1000);assert.equal((await processDelivery(update(2),deps)).status,200);assert.equal(sends,1);
 assert.equal((await processDelivery(update(3),{...deps,ledger:{claim:async()=>{throw Error('storage');}}})).status,503);assert.equal(sends,1);
 const ignored=update(4);ignored.message.chat.type='group';assert.equal((await processDelivery(ignored,deps)).status,200);
 assert.equal(f.db.prepare('SELECT COUNT(*) AS n FROM delivery WHERE id=4').get().n,0);
 f.db.close();
});
test('Telegram adapter restricts destination and sanitizes errors',async()=>{
 let call;const reply=replyTo(update());
 await sendTelegram(token,reply,async(url,opts)=>{call={url,opts};return Response.json({ok:true,result:{message_id:7}});});
 assert.equal(call.url,'https://api.telegram.org/bot'+token+'/sendMessage');assert.equal(call.opts.redirect,'manual');assert.deepEqual(JSON.parse(call.opts.body),reply);
 await assert.rejects(sendTelegram(token,reply,async()=>{throw Error(token);}),e=>e.message==='SEND_UNCERTAIN'&&!e.message.includes(token));
 await assert.rejects(sendTelegram(token,reply,async()=>Response.json({ok:false,description:token})),/SEND_UNCERTAIN/);
 let attempts=0;
 await assert.rejects(sendTelegram(token,reply,async(_url,opts)=>{attempts++;assert.equal(opts.redirect,'manual');return new Response(null,{status:302,headers:{Location:'https://blocked.invalid/'}});}),/SEND_UNCERTAIN/);
 assert.equal(attempts,1);
});
