// Воспроизводимые PNG PIXEL SIGNAL. Геометрия берётся из утверждённого SVG.
import {readFileSync,writeFileSync} from 'node:fs';
function parseLogo(svg){
 const groups=[...svg.matchAll(/<path d="([^"]+)" fill="[^"]+"\/>/g)].map(m=>[...m[1].matchAll(/M(\d+) (\d+)h1v1h-1z/g)].map(p=>[+p[1],+p[2]]));
 if(groups.length!==5||groups.some(g=>!g.length||g.some(([x,y])=>x<0||x>=28||y<0||y>=7)))throw Error("Некорректная геометрия логотипа");
 return groups;
}
const glyphs={
 "1": "00100 01100 00100 00100 00100 00100 01110",
 "2": "01110 10001 00001 00110 01000 10000 11111",
 "А": "01110 10001 10001 11111 10001 10001 10001",
 "Б": "11111 10000 10000 11110 10001 10001 11110",
 "В": "11110 10001 10001 11110 10001 10001 11110",
 "Г": "11111 10000 10000 10000 10000 10000 10000",
 "Д": "01110 01010 01010 01010 10010 11111 10001",
 "Е": "11111 10000 10000 11110 10000 10000 11111",
 "И": "10001 10001 10011 10101 11001 10001 10001",
 "Й": "01010 00100 10001 10011 10101 11001 10001",
 "К": "10001 10010 10100 11000 10100 10010 10001",
 "Л": "00111 01001 01001 01001 01001 01001 10001",
 "Н": "10001 10001 10001 11111 10001 10001 10001",
 "О": "01110 10001 10001 10001 10001 10001 01110",
 "П": "11111 10001 10001 10001 10001 10001 10001",
 "Р": "11110 10001 10001 11110 10000 10000 10000",
 "С": "01111 10000 10000 10000 10000 10000 01111",
 "Т": "11111 00100 00100 00100 00100 00100 00100",
 "У": "10001 10001 01010 00100 00100 01000 10000",
 "Ф": "00100 01110 10101 10101 10101 01110 00100",
 "Ш": "10101 10101 10101 10101 10101 10101 11111",
 "Ы": "10001 10001 10001 11101 10101 10101 11101",
 "З": "11110 00001 00001 01110 00001 00001 11110",
 "Я": "01111 10001 10001 01111 00101 01001 10001",
 "/": "00001 00001 00010 00100 01000 10000 10000",
 "₽": "11110 10001 10001 11110 10000 11100 10000",
 " ": "00000 00000 00000 00000 00000 00000 00000"
};
function render(groups,glyphs,dark,avatar){
 const W=avatar?512:1280,H=avatar?512:640;
 const colors=(dark?["0B1016","F5F7FA","B5FF3D","161E2A","344153","B7C4D5","21D4DB","A970FF","FFC857","D8BCFF","7540D2","A6F5F5","078D9A","DAFF90","75A91C","1D2430"]:["F5F7FA","1D2430","476600","EEF2F7","CBD4E2","435167","21D4DB","A970FF","FFC857","D8BCFF","7540D2","A6F5F5","078D9A","DAFF90","75A91C","B5FF3D"]).map(s=>[0,2,4].map(i=>parseInt(s.slice(i,i+2),16)));
 const p=new Uint8Array(W*H);
 function rect(x,y,w,h,c){x=Math.round(x);y=Math.round(y);w=Math.round(w);h=Math.round(h);for(let j=Math.max(y,0);j<Math.min(y+h,H);j++){const l=Math.max(x,0),r=Math.min(x+w,W);if(r>l)p.fill(c,j*W+l,j*W+r);}}
 function polygon(points,c){const min=Math.max(0,Math.floor(Math.min(...points.map(q=>q[1])))),max=Math.min(H-1,Math.ceil(Math.max(...points.map(q=>q[1]))));for(let y=min;y<=max;y++){let xs=[];for(let i=0;i<points.length;i++){const a=points[i],b=points[(i+1)%points.length];if((a[1]<=y&&b[1]>y)||(b[1]<=y&&a[1]>y))xs.push(a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1]));}xs.sort((a,b)=>a-b);for(let i=0;i+1<xs.length;i+=2){const l=Math.ceil(xs[i]),r=Math.ceil(xs[i+1]);rect(l,y,r-l,1,c);}}}
 function sign(x,y,s){groups.forEach((g,i)=>g.forEach(([a,b])=>rect(x+a*s,y+b*s,s,s,i===0||i===4?2:1)));}
 function label(s,x,y,scale,c){for(const ch of s){const rows=glyphs[ch];if(!rows)throw Error("Неизвестный символ "+ch);rows.split(" ").forEach((r,j)=>[...r].forEach((v,i)=>{if(v==="1")rect(x+i*scale,y+j*scale,scale,scale,c);}));x+=6*scale;}}
 function cube(x,y,s,cols){
  const q=(a,b)=>[x+a*s,y+b*s];
  polygon([q(0,0),q(48,-26),q(96,0),q(48,26)],cols[0]);polygon([q(0,0),q(48,26),q(48,81),q(0,55)],cols[1]);polygon([q(48,26),q(96,0),q(96,55),q(48,81)],cols[2]);polygon([q(4,4),q(44,26),q(44,29),q(4,7)],cols[0]);polygon([q(52,26),q(92,4),q(92,7),q(52,29)],cols[0]);
 }
 if(avatar){sign(74,210,13);}
 else{
  rect(26,26,W-52,2,4);rect(26,H-28,W-52,2,4);rect(26,26,2,H-52,4);rect(W-28,26,2,H-52,4);
  rect(70,65,16,16,dark?2:15);label("ШКОЛА 21 / БЕЛГОРОД",102,64,3,5);sign(70,164,23);
  label("ФИНАНСОВЫЙ КЛУБ",70,370,6,1);rect(70,442,630,2,4);label("ЗНАНИЯ / ПРАКТИКА",70,478,4,5);
  cube(830,286,2.1,[13,dark?2:15,14]);cube(932,341,2.1,[11,6,12]);cube(932,166,2.1,[9,7,10]);
  label("₽",854,352,6,1);
  for(let i=0;i<3;i++)rect(956+i*17,247-i*12,10,26+i*12,1);
  for(let i=0;i<3;i++)rect(1036+i*13,401-i*13,10,10,1);
  for(let i=0;i<5;i++){rect(1090+i*19,61+i*19,12,12,[7,6,dark?2:15,7,6][i]);rect(740+i*15,526+i*9,8,8,[4,7,6,4,dark?2:15][i]);}
  rect(70,569,16,16,dark?2:15);rect(94,569,16,16,6);rect(118,569,16,16,7);rect(142,569,16,16,8);
 }
 return {W,H,p,colors};
}
function encodePNG({W,H,p,colors}){
 const bytes=[137,80,78,71,13,10,26,10],be=n=>[(n>>>24)&255,(n>>>16)&255,(n>>>8)&255,n&255];
 const table=Array.from({length:256},(_,i)=>{let c=i;for(let j=0;j<8;j++)c=c&1?0xedb88320^(c>>>1):c>>>1;return c>>>0;});
 function push(arr,data){for(const v of data)arr.push(v);}
 function chunk(name,data){const type=Array.from(name,s=>s.charCodeAt(0));push(bytes,be(data.length));push(bytes,type);push(bytes,data);let crc=0xffffffff;for(const v of type)crc=table[(crc^v)&255]^(crc>>>8);for(const v of data)crc=table[(crc^v)&255]^(crc>>>8);push(bytes,be((crc^0xffffffff)>>>0));}
 chunk("IHDR",[...be(W),...be(H),4,3,0,0,0]);chunk("PLTE",colors.flat());
 const stride=1+W/2,raw=new Uint8Array(H*stride);for(let y=0;y<H;y++)for(let x=0;x<W;x+=2)raw[y*stride+1+x/2]=(p[y*W+x]<<4)|p[y*W+x+1];
 // Fixed Huffman DEFLATE, with distance-one runs.
 const z=[0x78,0x01];let acc=0,bits=0;
 function write(v,n){acc|=v<<bits;bits+=n;while(bits>=8){z.push(acc&255);acc>>>=8;bits-=8;}}
 function rev(v,n){let o=0;for(let i=0;i<n;i++)o=(o<<1)|(v>>i&1);return o;}
 function code(v){if(v<144)write(rev(0x30+v,8),8);else if(v<256)write(rev(0x190+v-144,9),9);else if(v<280)write(rev(v-256,7),7);else write(rev(0xc0+v-280,8),8);}
 const lb=[3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258],le=[0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0];
 write(1,1);write(1,2);
 for(let i=0;i<raw.length;){let len=0;if(i>0&&raw[i]===raw[i-1])while(len<258&&i+len<raw.length&&raw[i+len]===raw[i-1])len++;if(len>=3){let k=lb.length-1;while(lb[k]>len)k--;code(257+k);if(le[k])write(len-lb[k],le[k]);write(0,5);i+=len;}else{code(raw[i]);i++;}}
 code(256);if(bits)z.push(acc&255);let a=1,b=0;for(const v of raw){a=(a+v)%65521;b=(b+a)%65521;}push(z,be((b<<16)|a));chunk("IDAT",z);chunk("IEND",[]);return new Uint8Array(bytes);
}
const files=[["docs/portal/social-preview.png",false,false],["docs/portal/social-preview-dark.png",true,false],["docs/portal/avatar-light.png",false,true],["docs/portal/avatar-dark.png",true,true]];
const groups=parseLogo(readFileSync(new URL('../assets/brand/logo-mono.svg',import.meta.url),'utf8'));
for(const [path,dark,avatar] of files){
 const target=new URL('../'+path,import.meta.url),bytes=Buffer.from(encodePNG(render(groups,glyphs,dark,avatar)));
 if(process.argv.includes('--check')){if(!readFileSync(target).equals(bytes))throw Error('PNG отличается от генератора: '+path);console.log('PASS: '+path+' '+bytes.length+' bytes');}else writeFileSync(target,bytes);
}
