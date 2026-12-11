// Validate an owner-authored issue form. No network, repository mutations or publication.
import {createHash} from 'node:crypto';
import {isDeepStrictEqual} from 'node:util';
import {readFileSync,mkdirSync,writeFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {validateEvents,syncResearchSections} from './build_research_catalog.mjs';
export const labels=["Название встречи","Дата встречи","Время встречи","Часовой пояс","Место встречи","Короткий анонс","Подробности встречи","Темы встречи","Разрешение публикации"];
export const consent="Подтверждаю согласование анонса и разрешаю подготовить его к публикации; текст не содержит закрытых материалов и персональных данных участников.";
const sha=/^[a-f0-9]{40}$/;
const fail=message=>{throw new Error(message);};
function clean(value,max,singleLine=false){
 if(typeof value!=='string')fail('Некорректный текст формы');
 const s=value.trim();
 if(!s||s.length>max||/[\x00-\x08\x0b-\x1f\x7f]/.test(s)||(singleLine&&s.includes('\n'))||s==='_No response_')fail('Некорректный размер или формат поля');
 return s;
}
function dateLabel(date){
 const parts=new Intl.DateTimeFormat('ru-RU',{day:'numeric',month:'long',weekday:'long',timeZone:'UTC'}).formatToParts(new Date(date+'T12:00:00Z'));
 const get=type=>parts.find(p=>p.type===type)?.value;
 return get('day')+' '+get('month')+', '+get('weekday');
}
export function parseOwnerForm(body){
 if(typeof body!=='string'||body.length>9000)fail('Некорректный размер формы');
 const s=body.replace(/\r\n/g,'\n').trim();
 const headings=[...s.matchAll(/^### (.+)$/gm)];
 if(headings.length!==labels.length||headings.some((m,i)=>m[1]!==labels[i])||headings[0].index!==0)fail('Некорректная структура формы');
 const values=headings.map((m,i)=>s.slice(m.index+m[0].length,headings[i+1]?.index??s.length).trim());
 const [title,date,time,timezone,venue,invitation,intro,agenda,approval]=values;
 if(!new RegExp('^- \\[x\\] '+consent.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+'$','i').test(approval))fail('Нет подтверждения владельца');
 if(!/^\d{4}-\d{2}-\d{2}$/.test(date))fail('Некорректная дата встречи');
 const t=new Date(date+'T12:00:00Z');
 if(!Number.isFinite(t.getTime())||t.toISOString().slice(0,10)!==date)fail('Некорректная дата встречи');
 const interval=clean(time,11,true).replace(/[-—]/,'–');
 if(!/^([01]\d|2[0-3]):[0-5]\d–([01]\d|2[0-3]):[0-5]\d$/.test(interval)||interval.slice(0,5)>=interval.slice(6))fail('Некорректное время встречи');
 const topics=agenda.split('\n').map(x=>x.trim()).filter(Boolean).map(x=>clean(x,160,true));
 if(!topics.length||topics.length>8)fail('Некорректное число тем');
 return {date,dateLabel:dateLabel(date),time:interval,timezone:clean(timezone,80,true),venue:clean(venue,180,true),title:clean(title,120,true),intro:clean(intro,1000),invitation:clean(invitation,280),topics};
}
function normalizeDraft(issue,owner,{repository,baseSha}){
 if(repository!=='TalonSQU/21percent'||!sha.test(baseSha)||issue?.repository_url!=='https://api.github.com/repos/'+repository||issue?.state!=='open'||issue.pull_request||issue.author_association!=='OWNER'||!Number.isSafeInteger(owner?.id)||owner.id<1||issue.user?.id!==owner.id||issue.user?.login!==owner.login||owner.login!==repository.split('/')[0]||!Number.isSafeInteger(issue.number)||issue.number<1||typeof issue.title!=='string'||!issue.title.startsWith('[АНОНС] '))fail('Только открытая согласованная заявка владельца');
 const updatedAt=issue.updated_at;
 if(typeof updatedAt!=='string'||!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(updatedAt)||!Number.isFinite(Date.parse(updatedAt))||new Date(updatedAt).toISOString()!==updatedAt.replace('Z','.000Z'))fail('Некорректная дата согласования');
 const fields=parseOwnerForm(issue.body);
 const digest=createHash('sha256').update(issue.body,'utf8').digest('hex');
 const approved=updatedAt.slice(0,10);
 const event={id:'event-'+issue.number+'-'+fields.date,status:'planned',approved,...fields,sourceIssue:issue.number,sourceDigest:digest};
 // Temporary date solely for validating the complete publication schema.
 // No publication date is persisted in the draft.
 validateEvents([{...event,published:approved}]);
 return {schema:1,state:'DRAFT',source:{repository,issue:issue.number,author:owner.login,authorId:owner.id,title:issue.title,updatedAt,sha256:digest,baseSha},event};
}
export function prepareEventDraft(payload,config){
 const {issue,repository:repo,sender,action}=payload||{};
 const owner=repo?.owner;
 if(repo?.full_name!==config.repository||!['opened','edited'].includes(action)||!owner||sender?.id!==owner.id||sender?.login!==owner.login)fail('Только событие GitHub от владельца');
 return normalizeDraft(issue,owner,config);
}
// The caller must read the latest issue/owner from GitHub and verify the
// draft's trusted Actions run and exact base before invoking this pure function.
export function buildEventPublication(draft,latestIssue,config,registry,html,publications,published){
 const fresh=normalizeDraft(latestIssue,config.owner,config);
 if(!isDeepStrictEqual(draft,fresh))fail('Черновик устарел: изменена заявка или база');
 validateEvents(registry);
 if(registry.some(e=>e.id===fresh.event.id||e.sourceIssue===fresh.source.issue))fail('Заявка уже опубликована');
 const candidate=[...registry,{...fresh.event,published}];
 validateEvents(candidate);
 return {events:candidate,index:syncResearchSections(html,publications,candidate)};
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 const baseSha=execFileSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).trim();
 if(baseSha!==process.env.GITHUB_SHA)fail('Checkout не совпадает с GitHub SHA');
 const payload=JSON.parse(readFileSync(process.env.GITHUB_EVENT_PATH,'utf8'));
 const draft=prepareEventDraft(payload,{repository:process.env.GITHUB_REPOSITORY,baseSha});
 mkdirSync('event-draft',{recursive:true});
 writeFileSync('event-draft/draft.json',JSON.stringify(draft,null,2)+'\n',{encoding:'utf8',flag:'wx'});
 console.log('PASS: owner event draft #'+draft.source.issue+' '+draft.source.sha256);
}
