import test from 'node:test';
import assert from 'node:assert/strict';
import {registerWebhookOnce} from './maximus_cutover.mjs';
const approvedUrl='https://maximus-21percent.test-subdomain.workers.dev/telegram';
const expectedVersion='12345678-1234-1234-1234-123456789abc';
const expectedDigest='a'.repeat(64),secret='synthetic_webhook_secret_12345678901234567890';
function fixture(){
 const calls=[];
 const worker={version:expectedVersion,module_sha256:expectedDigest,enabled:true,bindings_verified:true,namespace_verified:true,unauthorized_status:403,authenticated_invalid_status:400};
 const ready={status:'PASS',configuration:{status:'PASS',checks:{identity:true}},webhook:{identity:true,route:'absent',custom_certificate:false,pending_update_count:7}};
 const absent={url:'',has_custom_certificate:false,pending_update_count:7};
 const registered={url:approvedUrl,has_custom_certificate:false,pending_update_count:7,max_connections:1,allowed_updates:['message']};
 let reads=0;
 const options={approvedUrl,expectedVersion,expectedDigest,secret,
  readiness:async()=>{calls.push('readiness');return ready;},
  verifyWorker:async()=>{calls.push('worker');return worker;},
  writeWebhook:async body=>{calls.push(['write',body]);return true;},
  readWebhook:async()=>{calls.push('webhook');return reads++?registered:absent;}};
 return {options,calls,worker,ready,absent,registered};
}
test('Register exactly once after both independent checks, preserve queue and limit connections',async()=>{
 const f=fixture();const r=await registerWebhookOnce(f.options);
 assert.deepEqual(r,{status:'REGISTERED',reason:'REAL_DELIVERY_NOT_VERIFIED',write_attempted:true,pending_update_count:7});
 assert.deepEqual(f.calls,['worker','readiness','worker','webhook',['write',{url:approvedUrl,secret_token:secret,allowed_updates:['message'],drop_pending_updates:false,max_connections:1}],'webhook','worker']);
 assert.ok(!JSON.stringify(r).includes(secret));
});
test('Reject unsafe inputs before any API reads',async()=>{
 for(const patch of [{approvedUrl:approvedUrl+'\n'},{approvedUrl:'https://other.invalid/telegram'},{expectedVersion:'latest'},{expectedDigest:'a'.repeat(64)+'\n'},{secret:secret+'\n'},{secret:'short'}]){
  const f=fixture();assert.equal((await registerWebhookOnce({...f.options,...patch})).status,'BLOCKED');assert.deepEqual(f.calls,[]);
 }
});
test('Worker evidence drift refuses before mutation',async()=>{
 for(const patch of [{version:'other'},{module_sha256:'b'.repeat(64)},{enabled:false},{bindings_verified:false},{namespace_verified:false},{unauthorized_status:503},{authenticated_invalid_status:200}]){
  const f=fixture();Object.assign(f.worker,patch);const r=await registerWebhookOnce(f.options);
  assert.equal(r.reason,'WORKER_NOT_VERIFIED');assert.ok(!r.write_attempted);
 }
 const f=fixture();let calls=0;f.options.verifyWorker=async()=>++calls===1?f.worker:{...f.worker,version:'other'};
 assert.equal((await registerWebhookOnce(f.options)).reason,'WORKER_CHANGED');
});
test('Foreign, already set, malformed or concurrent webhook refuses before write',async()=>{
 for(const patch of [{url:'https://private.invalid/path'},{url:approvedUrl},{has_custom_certificate:true},{pending_update_count:-1}]){
  const f=fixture();Object.assign(f.absent,patch);const r=await registerWebhookOnce(f.options);
  assert.equal(r.reason,'WEBHOOK_ALREADY_SET_OR_INVALID');assert.ok(!r.write_attempted);assert.ok(!JSON.stringify(r).includes('private.invalid'));
 }
 const f=fixture();f.ready.status='REVIEW';assert.equal((await registerWebhookOnce(f.options)).reason,'TELEGRAM_NOT_READY');
});
test('Unknown write result is read back once without retry and cannot PASS',async()=>{
 const f=fixture();let writes=0;f.options.writeWebhook=async()=>{writes++;throw Error(secret);};
 const r=await registerWebhookOnce(f.options);
 assert.equal(writes,1);assert.equal(r.reason,'WEBHOOK_WRITE_UNCERTAIN');assert.equal(r.status,'REVIEW');assert.ok(!JSON.stringify(r).includes(secret));
 assert.equal(f.calls.filter(x=>x==='webhook').length,2);
});
test('Readback mismatch or failure never retries or reports delivery success',async()=>{
 for(const patch of [{url:''},{max_connections:40},{allowed_updates:['message','callback_query']},{has_custom_certificate:true}]){
  const f=fixture();Object.assign(f.registered,patch);const r=await registerWebhookOnce(f.options);
  assert.equal(r.reason,'WEBHOOK_READBACK_MISMATCH');assert.equal(f.calls.filter(x=>Array.isArray(x)).length,1);
 }
 const f=fixture();let reads=0;f.options.readWebhook=async()=>{if(reads++===0)return f.absent;throw Error(secret);};
 const r=await registerWebhookOnce(f.options);assert.equal(r.reason,'WEBHOOK_READBACK_UNAVAILABLE');assert.ok(!JSON.stringify(r).includes(secret));
});
test('Changed Worker after acknowledged registration requires review',async()=>{
 const f=fixture();let count=0;f.options.verifyWorker=async()=>++count<3?f.worker:{...f.worker,enabled:false};
 const r=await registerWebhookOnce(f.options);
 assert.equal(r.reason,'WORKER_CHANGED_AFTER_WRITE');assert.equal(r.status,'REVIEW');assert.equal(f.calls.filter(x=>Array.isArray(x)).length,1);
});
