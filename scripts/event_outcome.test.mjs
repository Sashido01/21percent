import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {outcomeLabels,outcomeConsent,parseOutcomeForm,prepareOutcomeDraft,applyEventOutcome,archiveEntries,validateEventOutcome,validateOutcomeSources} from './event_outcome.mjs';
import {researchPublications} from '../docs/portal/content.mjs';
import {syncResearchSections,clubFeedEntries} from './build_research_catalog.mjs';
const read=p=>readFileSync(new URL('../'+p,import.meta.url),'utf8');
const registry=()=>[{id:'synthetic-2026-12-13',status:'planned',approved:'2026-12-07',published:'2026-12-07',date:'2026-12-13',dateLabel:'13 декабря, воскресенье',time:'12:30–14:30',venue:'Тестовая площадка',title:'Учебный анонс',intro:'Учебный текст',invitation:'Синтетический анонс',topics:['Тема 1']}];
const owner={id:1234,login:'TalonSQU'},repository='TalonSQU/21percent',baseSha='a'.repeat(40),config={owner,repository,baseSha};
const source=registry()[0],eventId=source.id;
const values=[eventId,'Проведена','2026-12-13','Подтверждённый синтетический итог <&>','ruble','- [X] '+outcomeConsent];
const form=(v=values)=>outcomeLabels.map((s,i)=>'### '+s+'\n\n'+v[i]).join('\n\n')+'\n';
const change=(i,value)=>{const copy=[...values];copy[i]=value;return form(copy);};
function payload(body=form()){
 return {action:'opened',repository:{full_name:repository,owner:{...owner}},sender:{...owner},issue:{number:999998,state:'open',repository_url:'https://api.github.com/repos/'+repository,author_association:'OWNER',user:{...owner},title:'[ИТОГ] Синтетическая проверка',updated_at:'2026-12-13T20:00:00Z',body}};
}
const draft=(p=payload(),rows=registry())=>prepareOutcomeDraft(p,config,rows,researchPublications);
test('Outcome form matches owner confirmation parser',()=>{
 const y=read('.github/ISSUE_TEMPLATE/event-outcome.yml');
 for(const label of outcomeLabels)assert.ok(y.includes('label: '+JSON.stringify(label)));
 assert.ok(y.includes(JSON.stringify(outcomeConsent)));
 assert.deepEqual(parseOutcomeForm(form()),{id:eventId,status:'held',statusDate:'2026-12-13',statusNote:values[3],materials:['ruble']});
});
test('Confirmed outcome preserves the original announcement, order and material identity',()=>{
 const rows=registry(),p=payload(),before=JSON.stringify(rows),d=draft(p,rows);
 const after=applyEventOutcome(d,p.issue,config,rows,researchPublications);
 assert.equal(JSON.stringify(rows),before);
 assert.equal(after.length,rows.length);
 assert.deepEqual(after.map(e=>e.id),rows.map(e=>e.id));
 const {status,statusDate,statusNote,statusIssue,statusDigest,statusConfirmedAt,materials,...original}=after[0];
 assert.deepEqual(original,Object.fromEntries(Object.entries(rows[0]).filter(([k])=>k!=='status')));
 assert.equal(status,'held');assert.equal(statusDate,'2026-12-13');assert.equal(statusIssue,999998);
 assert.equal(statusDigest,d.source.sha256);assert.deepEqual(materials,['ruble']);
 assert.equal(statusConfirmedAt,p.issue.updated_at);assert.equal(d.state,'DRAFT');
 assert.deepEqual(archiveEntries(after,researchPublications).map(x=>x.id),[eventId]);
 assert.deepEqual(archiveEntries(rows,researchPublications),[]);
 assert.throws(()=>applyEventOutcome(d,p.issue,config,after,researchPublications));
});
test('Cancellation is archived separately and needs no claim of attendance',()=>{
 const p=payload(form([eventId,'Отменена','2026-12-12','Отмена подтверждена','Нет','- [x] '+outcomeConsent]));
 const result=applyEventOutcome(draft(p),p.issue,config,registry(),researchPublications);
 assert.equal(result[0].status,'cancelled');assert.deepEqual(result[0].materials,[]);
 assert.equal(archiveEntries(result,researchPublications)[0].status,'cancelled');
});
test('Reject fabricated, future, premature, unlicensed, duplicate or unconfirmed outcomes',()=>{
 for(const b of [
  change(0,'unknown-event'),change(1,'Запланирована'),change(2,'2026-12-12'),change(2,'2026-12-14'),
  change(2,'2026-02-30'),change(3,' '),change(3,'x'.repeat(1201)),change(4,'unapproved'),
  change(4,'ruble\nruble'),change(4,'https://example.test/lecture'),change(5,'- [ ] '+outcomeConsent),
  form([eventId,'Отменена','2026-12-12','Отмена','ruble','- [X] '+outcomeConsent])
 ])assert.throws(()=>draft(payload(b)));
 for(const mutate of [p=>p.sender.id++,p=>p.issue.user.id++,p=>p.issue.author_association='MEMBER',p=>p.repository.full_name='other/repo',p=>p.issue.state='closed',p=>p.issue.title='Не итог',p=>p.issue.updated_at='2026-12-13T28:00:00Z']){
  const p=payload();mutate(p);assert.throws(()=>draft(p));
 }
 const p=payload(),d=draft(p);
 assert.throws(()=>applyEventOutcome(d,p.issue,{...config,baseSha:'b'.repeat(40)},registry(),researchPublications));
 assert.throws(()=>applyEventOutcome(d,{...p.issue,body:change(3,'Другой итог')},config,registry(),researchPublications));
 assert.throws(()=>applyEventOutcome({...d,update:{...d.update,statusNote:'Подмена'}},p.issue,config,registry(),researchPublications));
 assert.throws(()=>validateEventOutcome({...source,statusNote:'Неподтверждённый итог'},researchPublications));
 assert.throws(()=>validateEventOutcome({...source,status:'held',statusDate:'2026-12-13',statusNote:'Без источника'},researchPublications));
 const timed={...source,timezone:'Europe/Moscow'};
 const early=payload();early.issue.updated_at='2026-12-13T10:00:00Z';
 assert.throws(()=>draft(early,[timed]));
 const duplicate={...source,id:'other-2026-12-13',sourceIssue:999998};
 assert.throws(()=>draft(p,[source,duplicate]));
});

test('Static archive contains only confirmed records, source and approved material links',()=>{
 const rows=registry(),p=payload(),d=draft(p,rows),after=applyEventOutcome(d,p.issue,config,rows,researchPublications);
 const home=read('docs/index.html');
 const rendered=syncResearchSections(home,researchPublications,after);
 const block=html=>html.split('<!-- club-event-archive:start -->')[1].split('<!-- club-event-archive:end -->')[0];
 assert.ok(block(rendered).includes('data-archive-id="'+eventId+'"'));
 assert.ok(block(rendered).includes('Проведено'));
 assert.ok(block(rendered).includes('href="#'+eventId+'"'));
 assert.ok(rendered.includes('https://github.com/TalonSQU/21percent/issues/999998'));
 assert.ok(rendered.includes('Подтверждённый синтетический итог &lt;&amp;&gt;')&&!rendered.includes('Подтверждённый синтетический итог <&>'));
 const details=rendered.split('<!-- club-event-detail:start -->')[1].split('<!-- club-event-detail:end -->')[0];
 assert.ok(details.includes('href="ruble/"')&&details.includes('Цифровой рубль'));
 assert.deepEqual(clubFeedEntries(researchPublications,after).map(e=>[e.id,e.published]),clubFeedEntries(researchPublications,rows).map(e=>[e.id,e.published]));
 assert.equal(syncResearchSections(rendered,researchPublications,after),rendered);
 assert.ok(block(syncResearchSections(home,researchPublications,rows)).includes('Подтверждённых итогов пока нет.'));
 const second={...after[0],id:'second-2026-12-12',date:'2026-12-12',statusIssue:999997};
 assert.deepEqual(archiveEntries([second,after[0]],researchPublications).map(x=>x.id),[eventId,second.id]);
 const latePublications=[{...researchPublications.find(p=>p.id==='ruble'),date:'2026-12-14'}];
 assert.throws(()=>validateEventOutcome(after[0],latePublications));
});
