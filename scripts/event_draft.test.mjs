import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {labels,consent,parseOwnerForm,prepareEventDraft,buildEventPublication} from './prepare_event_draft.mjs';
import {validateEvents,syncResearchSections} from './build_research_catalog.mjs';
import {researchPublications} from '../docs/portal/content.mjs';

const read=p=>readFileSync(new URL('../'+p,import.meta.url),'utf8');
const repository='TalonSQU/21percent',baseSha='a'.repeat(40);
const owner={id:1234,login:'TalonSQU'};
const config={repository,baseSha,owner};
const values=['Синтетический тест <&>', '2027-01-17', '12:30-14:30', 'Europe/Moscow', 'Тестовая площадка', 'Короткий учебный текст', 'Только синтетические данные.\n\nВторой абзац <script>alert(1)</script>', 'Тема 1\nТема 2', '- [X] '+consent];
const form=(entries=values)=>labels.map((label,i)=>'### '+label+'\n\n'+entries[i]).join('\n\n')+'\n';
function payload(){
 return {action:'opened',repository:{full_name:repository,owner:{...owner}},sender:{...owner},issue:{number:999999,state:'open',repository_url:'https://api.github.com/repos/'+repository,author_association:'OWNER',user:{...owner},title:'[АНОНС] Синтетический тест',updated_at:'2027-01-01T10:00:00Z',body:form()}};
}
const fixtureRegistry=()=>JSON.parse(read('docs/portal/events.json'));
const home=()=>read('docs/index.html');
const change=(key,value)=>{const copy=[...values];copy[labels.indexOf(key)]=value;return form(copy);};

test('Issue form fields and approval text match the parser and read-only workflow',()=>{
 const yaml=read('.github/ISSUE_TEMPLATE/event.yml'), workflow=read('.github/workflows/event-draft.yml');
 for(const label of labels)assert.ok(yaml.includes('label: '+JSON.stringify(label)),label);
 assert.ok(yaml.includes(JSON.stringify(consent)));
 assert.ok(workflow.includes('contents: read')&&!workflow.includes('contents: write')&&!workflow.includes('pull-requests: write')&&!workflow.includes('issues: write'));
 assert.ok(workflow.includes("github.event.sender.login == github.repository_owner")&&workflow.includes("github.event.issue.user.login == github.repository_owner"));
 assert.ok(workflow.includes('persist-credentials: false')&&workflow.includes('node scripts/prepare_event_draft.mjs'));
 assert.ok(!workflow.includes('pull_request_target')&&!workflow.includes('git push'));
});

test('Owner form produces deterministic draft, calendar label and no publication date',()=>{
 const p=payload(),d=prepareEventDraft(p,config);
 assert.deepEqual(d,prepareEventDraft(p,config));
 assert.equal(d.state,'DRAFT');assert.equal(d.event.id,'event-999999-2027-01-17');
 assert.equal(d.event.approved,'2027-01-01');assert.equal(d.event.time,'12:30–14:30');
 assert.equal(d.event.dateLabel,'17 января, воскресенье');
 assert.equal(d.event.timezone,'Europe/Moscow');
 assert.equal(d.event.sourceIssue,999999);assert.equal(d.source.authorId,owner.id);
 assert.equal(d.source.sha256,createHash('sha256').update(p.issue.body).digest('hex'));
 assert.equal(d.event.sourceDigest,d.source.sha256);
 assert.equal(d.source.baseSha,baseSha);
 assert.ok(!Object.hasOwn(d.event,'published'));
 assert.deepEqual(d.event.topics,['Тема 1','Тема 2']);
 assert.deepEqual(parseOwnerForm(p.issue.body.replaceAll('\n','\r\n')),parseOwnerForm(p.issue.body));
});

test('Reject non-owner actions, foreign repositories, wrong association and closed issues',()=>{
 const mutations=[
  p=>p.sender.id++,p=>p.sender.login='outsider',p=>p.issue.user.id++,p=>p.issue.author_association='MEMBER',
  p=>p.repository.full_name='other/repo',p=>p.repository.owner.id++,p=>p.issue.repository_url='https://api.github.com/repos/other/repo',
  p=>p.issue.state='closed',p=>p.issue.pull_request={},p=>p.action='closed',p=>p.issue.title='Без префикса',
  p=>p.issue.number=0,p=>p.issue.updated_at='2027-02-30T10:00:00Z'
 ];
 for(const mutate of mutations){const p=payload();mutate(p);assert.throws(()=>prepareEventDraft(p,config));}
 assert.throws(()=>prepareEventDraft(payload(),{...config,baseSha:'not-a-sha'}));
 const edited=payload();edited.action='edited';assert.equal(prepareEventDraft(edited,config).state,'DRAFT');
});

test('Reject malformed or unapproved form, invalid calendar, time, zone and oversized text',()=>{
 const bad=[
  change('Разрешение публикации','- [ ] '+consent),
  change('Разрешение публикации','- [X] Другая формулировка'),
  form().replace('### Название встречи','### Неизвестное поле'),
  form()+'\n### Дата встречи\n2027-01-18',
  change('Дата встречи','2027-02-30'),change('Дата встречи','2026-12-31'),
  change('Время встречи','25:00–26:00'),change('Время встречи','14:30–12:30'),change('Время встречи','12:99–14:30'),
  change('Часовой пояс','Invalid/Timezone'),change('Короткий анонс','x'.repeat(281)),
  change('Подробности встречи','x'.repeat(1001)),change('Название встречи','_No response_'),
  change('Темы встречи',''),change('Темы встречи',Array(9).fill('Тема').join('\n')),
  change('Место встречи','\u0000bad'),change('Название встречи','Две\nстроки'),
  form()+'x'.repeat(9000)
 ];
 for(const body of bad){const p=payload();p.issue.body=body;assert.throws(()=>prepareEventDraft(p,config));}
});

test('Publication candidate is explicit, escaped, ordered and preserves existing events',()=>{
 const p=payload(),draft=prepareEventDraft(p,config),registry=fixtureRegistry(),html=home();
 const result=buildEventPublication(draft,p.issue,config,registry,html,researchPublications,'2027-01-02');
 assert.equal(result.events.length,registry.length+1);assert.deepEqual(result.events.slice(0,-1),registry);
 assert.equal(result.events.at(-1).published,'2027-01-02');
 assert.ok(result.index.includes('data-feed-id="event:event-999999-2027-01-17"'));
 assert.ok(result.index.includes('id="event-999999-2027-01-17"'));
 assert.ok(result.index.includes('Синтетический тест &lt;&amp;&gt;')&&result.index.includes('&lt;script&gt;alert(1)&lt;/script&gt;'));
 assert.ok(!result.index.includes('<script>alert(1)</script>')&&!result.index.includes('>undefined<'));
 assert.ok(result.index.indexOf('data-feed-id="event:event-999999-2027-01-17"')<result.index.indexOf('data-feed-id="event:skills-business-2026-12-13"'));
 assert.ok(result.index.includes('12:30–14:30 (Europe/Moscow)'));
 assert.equal(syncResearchSections(result.index,researchPublications,result.events),result.index);
 assert.equal(registry.length,fixtureRegistry().length);assert.deepEqual(registry,fixtureRegistry());
 assert.ok(!Object.hasOwn(draft.event,'published'));
 for(const date of [undefined,'2026-12-31','2027-01-18','2027-02-30'])assert.throws(()=>buildEventPublication(draft,p.issue,config,registry,html,researchPublications,date));
});

test('Stale, tampered, moved-base and repeated drafts fail closed',()=>{
 const p=payload(),draft=prepareEventDraft(p,config),registry=fixtureRegistry(),html=home();
 const call=(d,i,c=config,rows=registry)=>buildEventPublication(d,i,c,rows,html,researchPublications,'2027-01-02');
 for(const issue of [{...p.issue,body:change('Название встречи','Изменённый заголовок')},{...p.issue,updated_at:'2027-01-02T10:00:00Z'},{...p.issue,title:'[АНОНС] Другая заявка'},{...p.issue,state:'closed'}])assert.throws(()=>call(draft,issue));
 assert.throws(()=>call(draft,p.issue,{...config,baseSha:'b'.repeat(40)}));
 assert.throws(()=>call(draft,p.issue,{...config,owner:{...owner,id:999}}));
 assert.throws(()=>call({...draft,event:{...draft.event,title:'Подменённый текст'}},p.issue));
 const applied=call(draft,p.issue);
 assert.throws(()=>call(draft,p.issue,config,applied.events));
 const moved=payload();moved.issue.body=change('Дата встречи','2027-01-18');
 const newDraft=prepareEventDraft(moved,config);
 assert.throws(()=>call(newDraft,moved.issue,config,applied.events));
 assert.throws(()=>validateEvents([...applied.events,{...applied.events.at(-1),id:'event-999999-2027-01-18',date:'2027-01-18'}]));
});
