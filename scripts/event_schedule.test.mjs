import test from 'node:test';
import assert from 'node:assert/strict';
import {resolveEventSchedule,selectUpcomingEvent} from '../docs/portal/content.mjs';
import {validateEvents} from './build_research_catalog.mjs';
import {readFileSync} from 'node:fs';
const ms=s=>Date.parse(s);
const ev=(id,date,time,timezone,status='planned',published='2026-01-01')=>({id,date,time,timezone,status,published});
const timed=e=>({...e,...resolveEventSchedule(e)});
test('Explicit zone resolves local time to UTC, including fractional offsets',()=>{
 assert.deepEqual(resolveEventSchedule(ev('a','2026-12-13','12:30–14:30','Europe/Moscow')),{start:ms('2026-12-13T09:30:00Z'),end:ms('2026-12-13T11:30:00Z')});
 assert.deepEqual(resolveEventSchedule(ev('a','2026-12-13','09:00–10:00','Asia/Kathmandu')),{start:ms('2026-12-13T03:15:00Z'),end:ms('2026-12-13T04:15:00Z')});
 assert.equal(resolveEventSchedule(ev('a','2026-12-13','12:30–14:30',undefined)),null);
});
test('Reject nonexistent and ambiguous DST times, accept unique times on either side',()=>{
 assert.throws(()=>resolveEventSchedule(ev('a','2026-03-29','02:15–03:15','Europe/Paris')));
 assert.throws(()=>resolveEventSchedule(ev('a','2026-10-25','02:15–03:15','Europe/Paris')));
 assert.deepEqual(resolveEventSchedule(ev('a','2026-03-29','01:30–03:30','Europe/Paris')),{start:ms('2026-03-29T00:30:00Z'),end:ms('2026-03-29T01:30:00Z')});
 assert.throws(()=>resolveEventSchedule(ev('a','2026-12-13','14:30–12:30','UTC')));
 assert.throws(()=>resolveEventSchedule(ev('a','2026-02-30','12:30–14:30','UTC')));
});
test('Order actual UTC instants, skip cancelled, held, unpublished and expired',()=>{
 const first=timed(ev('first','2026-12-14','01:00–02:00','Asia/Tokyo'));
 const second=timed(ev('second','2026-12-13','20:00–21:00','UTC'));
 const cancelled=timed(ev('cancelled','2026-12-13','15:00–16:00','UTC','cancelled'));
 const held=timed(ev('held','2026-12-13','15:00–16:00','UTC','held'));
 const unpublished=timed(ev('future','2026-12-13','15:00–16:00','UTC','planned','2026-12-14'));
 const expired=timed(ev('expired','2026-12-13','10:00–11:00','UTC'));
 const rows=[second,expired,cancelled,unpublished,held,first];
 const copy=JSON.stringify(rows);
 assert.equal(selectUpcomingEvent(rows,ms('2026-12-13T12:00:00Z')).id,'first');
 assert.equal(selectUpcomingEvent(rows,ms('2026-12-13T16:30:00Z')).mode,'scheduled-now');
 assert.equal(selectUpcomingEvent(rows,ms('2026-12-13T17:00:00Z')).id,'second');
 assert.equal(selectUpcomingEvent(rows,ms('2026-12-13T21:00:00Z')),null);
 assert.equal(JSON.stringify(rows),copy);
});
test('Legacy date only never infers an offset or changes status',()=>{
 const legacy=ev('legacy','2026-12-13','12:30–14:30',undefined);
 assert.equal(selectUpcomingEvent([legacy],ms('2026-12-13T23:59:59Z')).mode,'date-only');
 assert.equal(selectUpcomingEvent([legacy],ms('2026-12-14T00:00:00Z')),null);
 assert.equal(legacy.status,'planned');
 assert.equal(selectUpcomingEvent([{...legacy,status:'cancelled'}],ms('2026-12-12T00:00:00Z')),null);
 assert.equal(selectUpcomingEvent([{...legacy,id:'b'},{...legacy,id:'a'}],ms('2026-12-12T00:00:00Z')).id,'a');
 assert.equal(selectUpcomingEvent([],ms('2026-12-12T00:00:00Z')),null);
});
test('Registry validation enforces unique UTC schedule for new explicitly zoned records',()=>{
 const source=JSON.parse(readFileSync(new URL('../docs/portal/events.json',import.meta.url),'utf8'));
 const base={id:'synthetic-2027-03-28',status:'planned',approved:'2026-12-11',published:'2026-12-11',date:'2027-03-28',dateLabel:'28 марта',timezone:'Europe/Paris',venue:'Тест',title:'Синтетика',intro:'Текст',invitation:'Анонс',topics:['Тема']};
 assert.throws(()=>validateEvents([{...base,time:'02:10–03:10'}]));
 assert.doesNotThrow(()=>validateEvents([{...base,time:'01:10–03:10'}]));
 assert.doesNotThrow(()=>validateEvents(source));
});
