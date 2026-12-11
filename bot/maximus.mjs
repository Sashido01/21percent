// Pure command handling. No network, user storage or credentials here.
import {readFileSync} from 'node:fs';
const read=name=>JSON.parse(readFileSync(new URL('../docs/portal/'+name,import.meta.url),'utf8'));
const registry=read('ecosystem.json'),voice=read('maximus.json'),eggs=read('easter-eggs.json'),events=read('events.json');
const component=registry.components.find(c=>c.id===voice.component);
export const username=component.bot.slice(1);
export const publicCommands=Object.freeze(voice.commands.map(c=>Object.freeze({...c})));
export const portal=registry.portalUrl;
const welcome=eggs.entries.find(e=>e.id==='welcome'&&e.component==='maximus');
const secret=eggs.entries.find(e=>e.id==='answer-42'&&e.component==='42');
function commandOf(message){
 if(message?.chat?.type!=='private'||!Number.isSafeInteger(message.chat.id)||message.chat.id<=0||message.from?.is_bot||typeof message.text!=='string'||message.text.length>4096)return null;
 if(!Array.isArray(message.entities))return null;
 const entity=message.entities.find(e=>e?.type==='bot_command'&&e.offset===0);
 if(!entity||!Number.isSafeInteger(entity.length)||entity.length<2||entity.length>80||entity.length>message.text.length)return null;
 const token=message.text.slice(0,entity.length),rest=message.text.slice(entity.length);
 if(rest&&!/^\s/.test(rest))return null;
 const m=token.match(/^\/([a-z0-9_]+)(?:@([A-Za-z0-9_]+))?$/);
 if(!m||(m[2]&&m[2].toLowerCase()!==username.toLowerCase()))return null;
 if(m[1]!=='start'&&rest.trim())return null;
 return m[1];
}
export function replyTo(update,now=new Date()){
 const m=update?.message,command=commandOf(m);
 if(!command)return null;
 let text;
 if(command==='start')text=voice.states.find(s=>s.id===welcome.voiceState).text;
 else if(command==='help')text=voice.help;
 else if(command==='42'&&secret?.status==='implemented-offline'&&secret.publicMenu===false){
  text=secret.response+'\n\nСкрытое достижение: «'+secret.achievement.title+'». Символическое, без денежной ценности; постоянный учёт пока не реализован.';
 }else return null;
 if(command==='start'||command==='help'){
  const today=now.toISOString().slice(0,10);
  const event=events.find(e=>e.status==='planned'&&e.approved<=today&&today<=e.date);
  if(event)text+='\n\n'+[event.title,event.intro,event.invitation,'О чём поговорим:',...event.topics,event.details,event.emphasis,'📅 '+event.dateLabel,'⏰ '+event.time+(event.timezone?' ('+event.timezone+')':''),'📍 '+event.venue,event.audience,event.closing,portal+'#'+event.id].filter(Boolean).join('\n\n');
 }
 const reply={chat_id:m.chat.id,text,link_preview_options:{is_disabled:true}};
 if(command!=='42')reply.reply_markup={inline_keyboard:[[{text:'Лекции и практикум',web_app:{url:portal}}]]};
 return reply;
}
