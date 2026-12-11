// Event outcomes: pure, owner-confirmed transitions and stable archive index.
import {createHash} from 'node:crypto';
import {isDeepStrictEqual} from 'node:util';
import {readFileSync,mkdirSync,writeFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {researchPublications,resolveEventSchedule} from '../docs/portal/content.mjs';
export const outcomeLabels=["ID встречи","Статус встречи","Дата подтверждения","Подтверждённый итог","Материалы","Разрешение публикации"];
export const outcomeConsent="Подтверждаю указанный статус и факты; разрешаю публикацию текста и перечисленных материалов без закрытых данных и персональных данных участников.";
const repoName='TalonSQU/21percent';
const sha=/^[a-f0-9]{40}$/;
const digest=/^[a-f0-9]{64}$/;
const slug=/^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const keys=['statusDate','statusNote','statusIssue','statusDigest','statusConfirmedAt','materials'];
function dateOK(s){
 if(typeof s!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(s))return false;
 const n=Date.parse(s);return Number.isFinite(n)&&new Date(n).toISOString().slice(0,10)===s;
}
function timestampOK(s){
 return typeof s==='string'&&/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(s)&&Number.isFinite(Date.parse(s))&&new Date(s).toISOString()===s.replace('Z','.000Z');
}
function clean(s,max){
 if(typeof s!=='string'||!s.trim()||s!==s.trim()||s.length>max||/[\x00-\x08\x0b-\x1f\x7f]/.test(s)||s==='_No response_')throw Error('Некорректный текст итога');
 return s;
}
export function validateEventOutcome(e,publications){
 if(e.status==='planned'){
  if(keys.some(k=>Object.hasOwn(e,k)))throw Error('Неподтверждённый итог');
  return;
 }
 if(!['held','cancelled'].includes(e.status)||!dateOK(e.statusDate)||e.statusDate<e.published||!timestampOK(e.statusConfirmedAt)||e.statusDate>e.statusConfirmedAt.slice(0,10)||!Number.isSafeInteger(e.statusIssue)||e.statusIssue<1||e.statusIssue===e.sourceIssue||typeof e.statusDigest!=='string'||!digest.test(e.statusDigest))throw Error('Нет подтверждённого источника итога');
 clean(e.statusNote,1200);
 if(e.status==='held'){
  const schedule=resolveEventSchedule(e);
  if(schedule?(Date.parse(e.statusConfirmedAt)<schedule.end||e.statusDate<new Date(schedule.end).toISOString().slice(0,10)):e.statusDate<e.date)throw Error('Интервал встречи ещё не завершён');
  // A legacy record without a time zone cannot prove the exact end time.
  // An explicit owner confirmation on/after its calendar date is required.
 }
 if(!Array.isArray(e.materials)||e.materials.length>8||new Set(e.materials).size!==e.materials.length||e.materials.some(id=>typeof id!=='string'||!slug.test(id)||!publications.some(p=>p.id===id&&dateOK(p.date)&&p.date<=e.statusConfirmedAt.slice(0,10)))||(e.status==='cancelled'&&e.materials.length))throw Error('Материалы не разрешены или не опубликованы');
}
export function validateOutcomeSources(events,publications){
 const used=new Set();
 for(const e of events){
  validateEventOutcome(e,publications);
  for(const n of [e.sourceIssue,e.statusIssue]){
   if(n===undefined)continue;
   if(used.has(n))throw Error('Повторный источник мероприятия');
   used.add(n);
  }
 }
}
export function archiveEntries(events,publications){
 validateOutcomeSources(events,publications);
 return events.filter(e=>e.status==='held'||e.status==='cancelled').slice().sort((a,b)=>b.date.localeCompare(a.date)||b.statusDate.localeCompare(a.statusDate)||a.id.localeCompare(b.id,'en'));
}
export function parseOutcomeForm(body){
 if(typeof body!=='string'||body.length>7000)throw Error('Некорректный размер формы');
 const s=body.replace(/\r\n/g,'\n').trim(),h=[...s.matchAll(/^### (.+)$/gm)];
 if(h.length!==outcomeLabels.length||h[0].index!==0||h.some((m,i)=>m[1]!==outcomeLabels[i]))throw Error('Некорректная структура формы итога');
 const [id,status,statusDate,note,materials,approval]=h.map((m,i)=>s.slice(m.index+m[0].length,h[i+1]?.index??s.length).trim());
 if(approval!=='- [X] '+outcomeConsent&&approval!=='- [x] '+outcomeConsent)throw Error('Нет разрешения владельца');
 if(!slug.test(id)||id.length>120||!dateOK(statusDate)||!['Проведена','Отменена'].includes(status))throw Error('Некорректный статус или дата');
 const ids=materials==='Нет'?[]:materials.split('\n').map(s=>s.trim()).filter(Boolean);
 if((materials!=='Нет'&&!ids.length)||ids.length>8||new Set(ids).size!==ids.length||ids.some(id=>!slug.test(id)||id.length>80))throw Error('Укажите ID разрешённых лекций или Нет');
 return {id,status:status==='Проведена'?'held':'cancelled',statusDate,statusNote:clean(note,1200),materials:ids};
}
function normalizeOutcome(issue,owner,{repository,baseSha},events,publications){
 if(repository!==repoName||!sha.test(baseSha)||issue?.repository_url!=='https://api.github.com/repos/'+repository||issue?.state!=='open'||issue.pull_request||issue.author_association!=='OWNER'||owner?.login!==repository.split('/')[0]||!Number.isSafeInteger(owner?.id)||owner.id<1||issue.user?.id!==owner.id||issue.user?.login!==owner.login||!Number.isSafeInteger(issue.number)||issue.number<1||typeof issue.title!=='string'||!issue.title.startsWith('[ИТОГ] ')||!timestampOK(issue.updated_at))throw Error('Только открытая заявка владельца');
 validateOutcomeSources(events,publications);
 const fields=parseOutcomeForm(issue.body),event=events.find(e=>e.id===fields.id);
 if(!event||event.status!=='planned'||events.some(e=>[e.sourceIssue,e.statusIssue].includes(issue.number)))throw Error('Встреча не найдена или итог уже подтверждён');
 const hash=createHash('sha256').update(issue.body,'utf8').digest('hex');
 const {id,...changes}=fields;
 const update={...changes,statusIssue:issue.number,statusDigest:hash,statusConfirmedAt:issue.updated_at};
 validateEventOutcome({...event,...update},publications);
 return {schema:1,state:'DRAFT',kind:'event-outcome',source:{repository,issue:issue.number,author:owner.login,authorId:owner.id,title:issue.title,updatedAt:issue.updated_at,sha256:hash,baseSha},eventId:id,update};
}
export function prepareOutcomeDraft(payload,config,events,publications){
 const {issue,repository:repo,sender,action}=payload||{},owner=repo?.owner;
 if(repo?.full_name!==config.repository||!['opened','edited'].includes(action)||!owner||sender?.id!==owner.id||sender?.login!==owner.login)throw Error('Только событие GitHub от владельца');
 return normalizeOutcome(issue,owner,config,events,publications);
}
// Caller verifies the trusted Actions artifact and the latest GitHub issue/owner
// and exact main SHA. Never change original announcement fields.
export function applyEventOutcome(draft,latestIssue,config,events,publications){
 const fresh=normalizeOutcome(latestIssue,config.owner,config,events,publications);
 if(!isDeepStrictEqual(fresh,draft))throw Error('Черновик итога устарел или изменён');
 const next=events.map(e=>e.id===fresh.eventId?{...e,...fresh.update}:e);
 validateOutcomeSources(next,publications);
 return next;
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 const baseSha=execFileSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).trim();
 if(baseSha!==process.env.GITHUB_SHA)throw Error('Checkout не совпадает с GitHub SHA');
 const payload=JSON.parse(readFileSync(process.env.GITHUB_EVENT_PATH,'utf8'));
 const events=JSON.parse(readFileSync(new URL('../docs/portal/events.json',import.meta.url),'utf8'));
 const draft=prepareOutcomeDraft(payload,{repository:process.env.GITHUB_REPOSITORY,baseSha},events,researchPublications);
 mkdirSync('event-draft',{recursive:true});
 writeFileSync('event-draft/draft.json',JSON.stringify(draft,null,2)+'\n',{encoding:'utf8',flag:'wx'});
 console.log('PASS: owner event outcome draft #'+draft.source.issue+' '+draft.source.sha256);
}
