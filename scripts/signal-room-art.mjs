// Deterministic original SVG artwork; no external resources or runtime dependencies.
export function signalRoomArt(){
 const svg=(title,desc,view,art)=>`<svg xmlns="http://www.w3.org/2000/svg" viewBox="${view}" role="img" aria-labelledby="title desc"><title id="title">${title}</title><desc id="desc">${desc}</desc>${art}</svg>\n`;
 const n=v=>Math.round(v*10)/10;
 const poly=(pts,fill,stroke="")=>`<polygon points="${pts.map(p=>p.map(n).join(",")).join(" ")}" fill="${fill}"${stroke?` stroke="${stroke}" stroke-width="1"`:""}/>`;
 const rect=(x,y,w,h,fill,extra="")=>`<rect x="${n(x)}" y="${n(y)}" width="${n(w)}" height="${n(h)}" fill="${fill}"${extra?" "+extra:""}/>`;
 const ellipse=(x,y,rx,ry,fill,extra="")=>`<ellipse cx="${n(x)}" cy="${n(y)}" rx="${n(rx)}" ry="${n(ry)}" fill="${fill}"${extra?" "+extra:""}/>`;
 const path=(d,fill,extra="")=>`<path d="${d}" fill="${fill}"${extra?" "+extra:""}/>`;
 const shades=(c,f)=>"#"+[1,3,5].map(i=>Math.max(0,Math.min(255,Math.round(parseInt(c.slice(i,i+2),16)*f))).toString(16).padStart(2,"0")).join("");
 const cube=(x,y,w,h,d,c)=>poly([[x-w,y],[x,y-d],[x+w,y],[x,y+d]],shades(c,1.3))+poly([[x-w,y],[x,y+d],[x,y+d+h],[x-w,y+h]],c)+poly([[x,y+d],[x+w,y],[x+w,y+h],[x,y+d+h]],shades(c,.56));
 const glow=(id,color)=>`<radialGradient id="${id}"><stop stop-color="${color}" stop-opacity=".85"/><stop offset="1" stop-color="${color}" stop-opacity="0"/></radialGradient>`;
 const grad=(id,colors)=>`<linearGradient id="${id}" x1="0" x2="0" y1="0" y2="1">${colors.map(([o,c])=>`<stop offset="${o}" stop-color="${c}"/>`).join("")}</linearGradient>`;
 const star=(x,y,c)=>rect(x,y,3,3,c)+rect(x-2,y+1,7,1,c);
 const band=(cx,cy,rx,ry,depth,top,face,dark)=>{
   let a=ellipse(cx,cy+depth,rx,ry,dark)+rect(cx-rx,cy,2*rx,depth,face);
   for(let j=0;j<12;j++){const x=cx-rx+j*2*rx/12,w=2*rx/12;const shade=j%3===0?1.18:j%3===1?.86:.64;a+=rect(x,cy,w-.8,depth,shades(face,shade));}
   a+=ellipse(cx,cy,rx,ry,top);return a;
 };
 let core=`<defs>${glow("a","#B5FF3D")}${glow("b","#65FFBE")}${grad("metal",[[0,"#9BADBC"],[.21,"#596F87"],[.5,"#202E44"],[.77,"#111C2C"],[1,"#425A70"]])}${grad("brain",[[0,"#FFE3D8"],[.33,"#FF99B5"],[.7,"#DB5987"],[1,"#71355F"]])}<linearGradient id="glass"><stop stop-color="#122D32"/><stop offset=".18" stop-color="#23734B"/><stop offset=".48" stop-color="#12382D"/><stop offset=".82" stop-color="#286B49"/><stop offset="1" stop-color="#0C2633"/></linearGradient></defs>`;
 core+=ellipse(120,277,113,22,"url(#a)")+ellipse(120,270,99,16,"#122231")+band(120,255,104,23,17,"#667E8D","#2F4157","#172334")+band(120,245,94,20,16,"#44576E","#223247","#101B28")+ellipse(120,245,81,15,"#12382D")+ellipse(120,242,65,13,"url(#a)");
 for(let j=0;j<11;j++){const x=37+j*16.5,y=254+Math.sin(j*Math.PI/10)*10;core+=rect(x,y,12,8,"#101C2B")+rect(x+2,y+2,8,3,j===5?"#FF7656":"#C8FF4D")+rect(x+2,y+5,8,1,"#86C532");}
 core+=path("M37 67Q19 89 19 127T10 205Q11 231 33 240M203 67Q221 89 221 127T230 205Q229 231 207 240","none",'stroke="#111D2D" stroke-width="13"')+path("M37 67Q19 89 19 127T10 205Q11 231 33 240M203 67Q221 89 221 127T230 205Q229 231 207 240","none",'stroke="#D49D35" stroke-width="5" stroke-dasharray="3 3"');
 core+=path("M39 75Q120 97 201 75V224Q120 256 39 224Z","url(#glass)",'stroke="#5ED49D" stroke-width="2"')+ellipse(120,153,83,94,"url(#b)","opacity=\".58\"")+ellipse(120,222,70,19,"url(#a)");
 for(let j=0;j<13;j++){const x=48+(j*37%145),y=93+(j*49%126);core+=rect(x,y,3+j%3,3+j%3,j%2?"#A9FF55":"#65EBA5",'opacity=".65"');}
 // Layered lobes: angular symmetry gives a pixel-illustrated neural lattice, not a character.
 core+=path("M120 111L109 101 89 101 79 108 66 111 57 125 55 142 62 153 59 169 68 187 84 193 102 190 120 201 138 190 156 193 172 187 181 169 178 153 185 142 183 125 174 111 161 108 151 101 131 101Z","#522748",'stroke="#241C36" stroke-width="5"');
 const lobes=[[100,111,12,9],[83,118,14,10],[69,131,12,12],[74,148,15,12],[70,168,12,13],[85,181,14,9],[103,183,12,11],[95,135,13,14],[91,158,13,12],[108,153,12,13],[109,125,10,10],[108,171,10,10]];
 for(const [x,y,rx,ry] of lobes)for(const cx of [x,240-x]){
   core+=path(`M${cx-rx} ${y-ry*.25}Q${cx-rx} ${y-ry} ${cx-3} ${y-ry}L${cx+rx*.5} ${y-ry}Q${cx+rx} ${y-ry*.6} ${cx+rx} ${y+2}L${cx+rx*.7} ${y+ry*.75} ${cx-2} ${y+ry}Q${cx-rx} ${y+ry} ${cx-rx} ${y-ry*.25}Z`,"url(#brain)",'stroke="#8B3E70" stroke-width="1.7"');
   core+=path(`M${cx-rx*.63} ${y-ry*.44}Q${cx-2} ${y-ry*.74} ${cx+rx*.37} ${y-ry*.42}`,"none",'stroke="#FFD7D5" stroke-width="2" stroke-linecap="round" opacity=".8"');
 }
 core+=path("M120 108V194M110 196l-7 12v13m27-25 7 12v13M83 193l-10 14v13m84-27 10 14v13","none",'stroke="#9B4273" stroke-width="4" stroke-linecap="square"')+path("M103 220h-18v9m52-9h18v9M120 201v27","none",'stroke="#B5FF3D" stroke-width="2"');
 core+=path("M44 98V211M196 98V211","none",'stroke="#8BFFAD" stroke-width="3" opacity=".78"')+path("M53 109V142M53 175V208M187 109V142M187 175V208","none",'stroke="#E5FFAB" stroke-width="2" opacity=".45"');
 core+=band(120,75,92,19,17,"#778B99","#344B60","#192838")+ellipse(120,75,70,11,"#A6FF4C","opacity=\".8\"")+band(120,54,102,24,18,"#7E91A3","#2F4359","#152337")+band(120,40,90,20,12,"#4C657C","#26394D","#152132")+ellipse(120,37,48,9,"#142634")+ellipse(120,34,32,8,"url(#a)");
 for(let j=0;j<7;j++){const x=46+j*23;core+=poly([[x,37],[x+10,29],[x+20,34],[x+19,50],[x+6,53]],"url(#metal)","#162332")+rect(x+8,40,8,5,"#071625");}
 core+=rect(79,54,82,28,"#101C27",'rx="3" stroke="#718493" stroke-width="2"')+rect(85,59,70,18,"#182A1C")+`<text x="120" y="73" font-family="monospace" font-size="17" font-weight="bold" text-anchor="middle" fill="#D9FF4C">21%</text>`+rect(113,18,14,14,"#C5FF38")+rect(118,7,4,12,"#B5FF3D")+ellipse(120,13,17,12,"url(#a)");
 core+=rect(33,81,8,145,"#31465A")+rect(199,81,8,145,"#31465A")+rect(35,101,4,32,"#5DF4D2")+rect(201,101,4,32,"#5DF4D2")+rect(35,183,4,25,"#AFFF46")+rect(201,183,4,25,"#AFFF46");
 let arena=`<defs>${glow("a","#FFC857")}</defs>`+ellipse(80,111,75,15,"url(#a)")+cube(80,99,66,8,24,"#80502F");
 arena+=ellipse(80,91,60,25,"#9C582F")+rect(20,66,120,24,"#8D4B2D")+ellipse(80,65,60,25,"#FFD08A")+ellipse(80,65,45,17,"#7B462D")+ellipse(80,70,35,12,"#D39854");
 for(let j=0;j<12;j++){let t=Math.PI*j/11,x=80+55*Math.cos(t),y=65+22*Math.sin(t);arena+=rect(x-4,y,8,24,"#AD662E")+rect(x-5,y-2,10,5,"#F6CB80")+path(`M${n(x-3)} ${n(y+21)}v-11q3-6 6 0v11Z`,"#512D23")+rect(x-5,y+22,10,3,"#F4B25E");}
 arena+=ellipse(80,45,51,19,"#9F592E")+rect(29,38,102,10,"#A96431")+ellipse(80,38,51,20,"#FFD89B")+ellipse(80,38,38,12,"#5E3C2E")+ellipse(80,41,31,9,"#BF833F");
 for(let j=0;j<10;j++){let t=Math.PI*j/9,x=80+47*Math.cos(t),y=38+18*Math.sin(t);arena+=rect(x-3,y,6,16,"#CE8B43")+rect(x-4,y-2,8,3,"#FFE0A8")+path(`M${n(x-2)} ${n(y+14)}v-7q2-4 4 0v7Z`,"#653A2A");}
 for(const [x,y] of [[37,29],[80,22],[124,30]])arena+=rect(x,y-20,2,23,"#F9D7A2")+path(`M${x+2} ${y-20}h15l-4 5 4 5h-15Z`,"#E96B3A")+rect(x+2,y-20,7,2,"#FFB65A");
 let endurance=`<defs>${glow("a","#21D4DB")}</defs>`+ellipse(80,109,75,18,"url(#a)")+path("M8 106 18 98 32 99 40 93 58 96 74 87 90 91 103 85 120 95 134 95 151 105 130 117 45 122Z","#236F9A")+path("M18 98 32 99 40 93 58 96 74 87 90 91 103 85 120 95 134 95 151 105 123 104 99 99 79 104 55 102 32 110Z","#6BBDEA");
 endurance+=`<g transform="translate(80 58) rotate(-25) scale(1 .92)">`;
 for(let j=0;j<12;j++){let a=j*Math.PI/6,b=a+.46;let ps=(r,t,y=0)=>[r*Math.cos(t),r*Math.sin(t)+y];endurance+=poly([ps(47,a,7),ps(47,b,7),ps(35,b,7),ps(35,a,7)],"#28384D")+poly([ps(47,a),ps(47,b),ps(35,b),ps(35,a)],j%3===0?"#C9E6EC":"#8BA8BC","#25384C")+poly([ps(47,a),ps(47,b),ps(47,b,7),ps(47,a,7)],"#4E667B")+poly([ps(35,a),ps(35,b),ps(35,b,4),ps(35,a,4)],"#516E83");}
 endurance+=rect(-7,-41,14,82,"#90AABD",'stroke="#34485C" stroke-width="2"')+rect(-39,-6,78,12,"#7C98A9",'stroke="#34485C" stroke-width="2"')+rect(-14,-14,28,28,"#DAE6E7",'stroke="#3E596D" stroke-width="3"')+rect(-6,-6,12,12,"#21D4DB")+rect(-2,-30,4,13,"#E97B4A")+rect(25,-3,13,5,"#E97B4A")+rect(-38,-3,13,5,"#E97B4A")+rect(-2,17,4,13,"#E97B4A")+"</g>"+star(18,26,"#A0F6FF")+star(144,39,"#B6F7FF");
 let matrix=`<defs>${glow("a","#50FF72")}<linearGradient id="veil" x2="0" y2="1"><stop stop-color="#0C352C"/><stop offset="1" stop-color="#041B20"/></linearGradient></defs>`+rect(8,10,144,107,"url(#veil)",'rx="7" stroke="#35A65A" stroke-width="1"')+ellipse(80,93,76,45,"url(#a)");
 for(let j=0;j<15;j++){const x=14+j*9;for(let k=0;k<8;k++){const y=12+k*10+(j*3%7);matrix+=rect(x,y,2+(j+k)%2,4,["#3BDA7A","#A3FF68","#128D57"][(j+k)%3],`opacity="${n(.2+((j*7+k*3)%8)/10)}"`);}}
 matrix+=path("M10 105 80 75 150 105V116H10Z","#125C3D")+path("M80 76V116M49 89l-16 27m78-27 16 27M26 98h108M14 109h132","none",'stroke="#78F484" stroke-width="1" opacity=".6"');
 for(const [x,y,s] of [[59,44,1],[95,48,.94]])matrix+=`<g transform="translate(${x} ${y}) scale(${s})">`+path("M-6 0h12v13H-6Z M-9 13h18l6 23-6 5-4-16v33h-6l-2-26-2 26h-6V25l-4 16-6-5Z","#102720",'stroke="#A0FF81" stroke-width="1.4"')+rect(-5,2,10,3,"#69B75A")+"</g>";
 let zion=`<defs>${glow("a","#A970FF")}</defs>`+ellipse(80,106,77,18,"url(#a)");
 for(let y=0;y<4;y++)for(let x=0;x<5;x++){if((x===0||x===4)&&(y===0||y===3))continue;const px=80+(x-y-0.5)*15,py=64+(x+y)*5.5;zion+=cube(px,py,15,12+(x+y)%3*4,7,["#836246","#9C724F","#617A59"][(x+y)%3]);}
 const buildings=[[47,79,9,38,7,"#7FABB2"],[70,76,10,59,7,"#A6C8CE"],[90,87,9,69,7,"#8DB1BA"],[112,91,9,40,7,"#698A9B"],[62,96,9,26,6,"#9FB3C7"],[86,105,10,30,7,"#87AAB0"],[109,103,7,24,5,"#7598A4"],[35,88,7,25,5,"#91B5AD"]];
 buildings.sort((a,b)=>a[1]-b[1]);for(const [x,y,w,h,d,c] of buildings){zion+=cube(x,y-h,w,h,d,c);for(let z=y-h+d+7;z<y;z+=9){zion+=rect(x-w+3,z,3,4,"#D8FF76")+rect(x+3,z+d/2,3,4,"#9D70F5");}}
 zion+=rect(89,9,2,15,"#B5FF3D")+star(90,8,"#C7FF54")+star(19,47,"#A970FF")+star(142,27,"#B5FF3D");
 let oasis=`<defs>${glow("a","#A970FF")}${glow("b","#21D4DB")}${grad("visor",[[0,"#4A73D3"],[.35,"#172F6B"],[1,"#2A1659"]])}</defs>`+ellipse(80,107,78,20,"url(#a)");
 for(let j=0;j<11;j++){const x=9+j*14,h=13+(j*17%43);oasis+=rect(x,110-h,10,h,["#263870","#3156A1","#49377D"][j%3])+rect(x+1,110-h,8,2,"#BB6BFF");for(let y=113-h;y<105;y+=7)oasis+=rect(x+3,y,2,3,j%2?"#53F4FF":"#CA7BFF");}
 oasis+=path("M29 119 35 102 58 91 62 76 100 76 104 91 129 104 137 119Z","#182D50",'stroke="#327AA1" stroke-width="2"')+path("M42 111 61 98 78 109 98 98 118 111 125 119H35Z","#2B5487")+path("M54 31 66 19 94 18 110 30 116 52 108 81 93 96 70 89 57 75 51 51Z","#45617D",'stroke="#1D2D4D" stroke-width="3"')+path("M61 60H105L101 77 91 89 75 86 65 75Z","#C7A1B5")+path("M69 68h25v7H69Z","#9A7199")+path("M60 26 72 17h27l16 16-9 9-21-9-24 8Z","#297DB2")+path("M40 43 48 32 109 34 125 45 123 65 109 75 49 69 40 58Z","#23365B",'stroke="#21D4DB" stroke-width="3"')+path("M51 40 108 41 117 49 116 61 106 68 51 62Z","url(#visor)",'stroke="#BA77FF" stroke-width="2"')+rect(57,46,48,4,"#A970FF",'opacity=".8"')+`<text x="83" y="60" font-family="monospace" font-size="13" font-weight="bold" text-anchor="middle" fill="#A8F5FF">OASIS</text>`+rect(40,44,7,16,"#6CE7F7")+rect(118,46,6,16,"#A970FF")+star(22,21,"#21D4DB")+star(137,27,"#A970FF");
 const files={core:svg("Signal core","Original neural lattice in a layered energy chamber.","0 0 240 300",core),arena:svg("Arena","Original tiered voxel arena.","0 0 160 128",arena),endurance:svg("Endurance","Original segmented orbital research station.","0 0 160 128",endurance),matrix:svg("Matrix","Original green knowledge space with geometric figures.","0 0 160 128",matrix),zion:svg("Zion","Original voxel community skyline.","0 0 160 128",zion),oasis:svg("Oasis","Original virtual simulation headset and skyline.","0 0 160 128",oasis)};
 // Trim accidental long floating-point strings in hand-authored curve data.
 for(const id of Object.keys(files))files[id]=files[id].replace(/-?\d+\.\d{3,}/g,x=>String(n(Number(x))));
 return files;
}
