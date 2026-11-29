// PIXEL SIGNAL: two reproducible one-shot GIFs, using the canonical vector logo.
import { readFileSync, writeFileSync } from 'node:fs';
function makeMotion(svg,theme){
 const W=640,H=144,N=28,delay=10;
 const groups=Array.from(svg.matchAll(/<path d="([^"]+)"/g),m=>Array.from(m[1].matchAll(/M(\d+) (\d+)h1v1h-1z/g),p=>[Number(p[1]),Number(p[2])]));
 if(groups.length!==5||groups.some(g=>!g.length))throw Error("Invalid canonical logo geometry");
 const palette=theme==="dark"?[[11,16,22],[245,247,250],[181,255,61],[91,126,37],[33,212,219],[169,112,255],[53,67,82]]:[[245,247,250],[29,36,48],[71,102,0],[162,190,108],[7,141,154],[117,64,210],[210,221,233]];
 const out=[],put=(...b)=>out.push(...b),word=v=>put(v&255,(v>>8)&255),ascii=s=>put(...Array.from(s,c=>c.charCodeAt(0)));
 ascii("GIF89a");word(W);word(H);put(0xf7,0,0);
 for(let i=0;i<256;i++)put(...(palette[i]||[0,0,0]));
 function frame(k){
  const a=new Uint8Array(W*H),x0=152,y0=26,s=12;
  function rect(x,y,w,h,c){for(let yy=y;yy<y+h;yy++)a.fill(c,yy*W+x,yy*W+x+w);}
  const stages=[0,5,7,10,0];
  for(let i=0;i<groups.length;i++){
   if(k<stages[i])continue;
   const color=i===0||i===4?(i===4&&((k>=3&&k<=5)||(k>=14&&k<=15))?3:2):1;
   for(const [x,y] of groups[i])rect(x0+x*s,y0+y*s,s,s,color);
  }
  if(k>=13&&k<=20){
   const x=x0+Math.round((k-13)*268/7);
   rect(x,118,68,2,3);rect(x+15,118,38,2,2);
  }
  if(k>=21&&k<=25){
   const n=8+Math.min(k-21,25-k)*4;
   for(const [x,y,dx,dy] of [[140,14,1,1],[500,14,-1,1],[140,122,1,-1],[500,122,-1,-1]]){
    rect(dx===1?x:x-n,y,n,2,4);rect(x,dy===1?y:y-n,2,n,4);
   }
  }
  return a;
 }
 function lzw(a){
  const bytes=[];let acc=0,bits=0;
  const emit=c=>{acc|=c<<bits;bits+=9;while(bits>=8){bytes.push(acc&255);acc>>>=8;bits-=8;}};
  let dict=new Map(),next=258,prefix=a[0];emit(256);
  for(let i=1;i<a.length;i++){
   const c=a[i],key=prefix*256+c;
   if(dict.has(key)){prefix=dict.get(key);continue;}
   emit(prefix);
   if(next<510){dict.set(key,next++);}else{emit(256);dict=new Map();next=258;}
   prefix=c;
  }
  emit(prefix);emit(257);if(bits)bytes.push(acc&255);
  return bytes;
 }
 for(let k=0;k<N;k++){
  put(0x21,0xf9,4,4);word(delay);put(0,0);
  put(0x2c);word(0);word(0);word(W);word(H);put(0,8);
  const b=lzw(frame(k));
  for(let j=0;j<b.length;j+=255){const z=b.slice(j,j+255);put(z.length,...z);}put(0);
 }
 put(0x3b);return new Uint8Array(out);
}
const svg=readFileSync(new URL('../assets/brand/logo-mono.svg',import.meta.url),'utf8');
for(const [theme,name] of [['dark','signal-motion.gif'],['light','signal-motion-light.gif']]){
 const path=new URL('../assets/brand/'+name,import.meta.url);
 const expected=Buffer.from(makeMotion(svg,theme));
 if(process.argv.includes('--check')){
  if(!readFileSync(path).equals(expected))throw new Error(name+' differs from generator');
  console.log('PASS: '+name+', '+expected.length+' bytes');
 }else writeFileSync(path,expected);
}
