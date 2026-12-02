import test from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {mkdtempSync,readFileSync,rmSync,writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {decode64,sha256,uploadTransport} from './asset_transport.mjs';

const root=fileURLToPath(new URL('../',import.meta.url));
const python=fileURLToPath(new URL('./prepare_asset_transport.py',import.meta.url));
const hash=(algorithm,b)=>createHash(algorithm).update(b).digest('hex');
function fixture(t, name='signal-room-dark.webp'){
  const dir=mkdtempSync(join(tmpdir(),'asset-transport-'));
  t.after(()=>rmSync(dir,{recursive:true,force:true}));
  const source=join(root,'design','references','signal-room',name), target=join(dir,'transport.txt');
  const bytes=readFileSync(source);
  const expected=JSON.parse(execFileSync('python3',[python,source,target],{encoding:'utf8'}));
  const lines=readFileSync(target,'ascii').trimEnd().split('\n');
  const ref='temporary-file',repository='Sashido01/21percent';
  let calls=0;
  function read({read:requests}){
    assert.ok(requests.length<=5);
    return {results:requests.map(({ref_id,start_line,max_lines})=>{
      assert.equal(ref_id,ref);
      return {start_line,end_line:start_line+max_lines-1,total_lines:lines.length,
        warnings:[],content:[lines.slice(start_line-1,start_line-1+max_lines).join('\n')]};
    })};
  }
  async function createBlob({repository_full_name,encoding,content}){
    calls++;
    assert.equal(repository_full_name,repository);
    assert.equal(encoding,'base64');
    assert.deepEqual(Buffer.from(content,'base64'),bytes);
    return {result:{sha:expected.git_blob}};
  }
  return {expected,bytes,source,target,lines,read,createBlob,ref,repository,calls:()=>calls};
}
test('hash and canonical base64 match standard library',()=>{
  for (const n of [1,2,3,55,56,63,64,65,1024]){
    const b=Buffer.from(Array.from({length:n},(_,i)=>(i*31+n)%256));
    assert.deepEqual(Buffer.from(decode64(b.toString('base64'),n)),b);
    assert.equal(sha256(b),hash('sha256',b));
  }
  assert.equal(sha256(new Uint8Array()),hash('sha256',Buffer.alloc(0)));
  for(const s of ['AB==','A/==','AA=A','AA?=']) assert.throws(()=>decode64(s,1));
  assert.throws(()=>decode64('AAA=',1));
  assert.throws(()=>decode64('AAB=',2));
});
for(const name of ['signal-room-dark.webp','signal-room-light.webp']){
  test('exact original roundtrip: '+name,async t=>{
    const f=fixture(t,name);
    assert.equal(f.expected.sha256,hash('sha256',f.bytes));
    assert.equal(f.expected.git_blob,hash('sha1',Buffer.concat([Buffer.from('blob '+f.bytes.length+'\0'),f.bytes])));
    const result=await uploadTransport(f,{repository:f.repository,ref:f.ref,expected:f.expected});
    assert.equal(result.git_blob,f.expected.git_blob);
    assert.equal(result.bytes,f.bytes.length);
    assert.equal(f.calls(),1);
  });
}
test('encoder refuses overwrite and empty input',t=>{
  const f=fixture(t);
  const before=readFileSync(f.target);
  assert.throws(()=>execFileSync('python3',[python,f.source,f.target],{stdio:'pipe'}));
  assert.deepEqual(readFileSync(f.target),before);
  const empty=f.target+'.empty';
  writeFileSync(empty,'');
  assert.throws(()=>execFileSync('python3',[python,empty,f.target+'.txt'],{stdio:'pipe'}));
});
test('corrupt, missing or reordered chunks fail before any upload',async t=>{
  const f=fixture(t);
  const run=read=>uploadTransport({read,createBlob:f.createBlob},{repository:f.repository,ref:f.ref,expected:f.expected});
  const variants=[
    x=>{x.results[0].content[0]=x.results[0].content[0].replace(/^CHUNK 0000 /,'CHUNK 0001 ');return x;},
    x=>{x.results[0].end_line--;return x;},
    x=>{x.results[0].content[0]=x.results[0].content[0].replace(/^CHUNK 0000 ./,'CHUNK 0000 A');return x;},
    x=>{x.results[0].warnings=['truncated'];return x;},
    x=>{x.results[0].total_lines++;return x;}
  ];
  for(const mutate of variants) await assert.rejects(run(req=>mutate(f.read(req))));
  assert.equal(f.calls(),0);
  await assert.rejects(uploadTransport(f,{repository:f.repository,ref:f.ref,expected:{...f.expected,sha256:'0'.repeat(64)}}));
  assert.equal(f.calls(),0);
  await assert.rejects(uploadTransport({read:f.read,createBlob:async()=>({result:{sha:'0'.repeat(40)}})},{repository:f.repository,ref:f.ref,expected:f.expected}),/Git blob mismatch/);
});
