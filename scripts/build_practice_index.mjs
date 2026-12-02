// Оглавление практикума и карточки без JavaScript из общего реестра.
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {BASE,practiceCalculators,calculatorHref,calculatorCountLabel} from '../docs/portal/content.mjs';
import {iconPath} from '../docs/portal/brand-icons.mjs';
import {practiceExercises,renderPracticeExercise,renderExerciseTemplate} from './practice_exercises.mjs';

const escapeHTML=value=>String(value).replace(/[&<>"']/g,char=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
export function validatePracticeCalculators(items){
 const ids=new Set(),paths=new Set();
 for(const item of items){
  if(item.category!=='practice'||typeof item.id!=='string'||!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(item.id)||ids.has(item.id))throw Error('Некорректный или повторный ID калькулятора: '+item.id);
  if(typeof item.path!=='string'||!/^practice\/[a-z0-9-]+\.md$/.test(item.path)||paths.has(item.path))throw Error('Некорректный или повторный путь: '+item.path);
  for(const key of ['title','description','calculatorLabel'])if(typeof item[key]!=='string'||!item[key].trim())throw Error('Не заполнено поле '+key+' калькулятора '+item.id);
  ids.add(item.id);paths.add(item.path);
 }
}
export function renderPracticeLink(item){
 return '<a class="button secondary" href="'+escapeHTML(calculatorHref(item))+'">'+escapeHTML(item.calculatorLabel)+'</a>';
}
export function renderPracticeCard(item){
 return '<article class="resource" data-kind="practice"><div class="card-top"><img class="card-glyph" src="'+escapeHTML(iconPath(item.icon))+'" alt="" width="64" height="64" aria-hidden="true"><span class="micro">ПРАКТИКА</span></div><h3>'+escapeHTML(item.title)+'</h3><p>'+escapeHTML(item.description)+'</p><div class="card-actions"><a href="'+escapeHTML(calculatorHref(item))+'" aria-label="'+escapeHTML('Рассчитать: '+item.title)+'">Рассчитать ↗</a><a href="'+escapeHTML(BASE+item.path)+'">Открыть материал ↗</a></div></article>';
}
export function syncPracticeIndex(html,items=practiceCalculators){
 validatePracticeCalculators(items);
 const labs=[...html.matchAll(/<article class="lab" aria-labelledby="([^"]+)">[\s\S]*?<\/article>/g)];
 if(labs.length!==items.length)throw Error('Количество калькуляторов не совпадает с реестром');
 for(let i=0;i<items.length;i++){
  const id=items[i].id,lab=labs[i];
  if(lab[1]!==id+'-title'||!lab[0].includes('<h3 id="'+id+'-title" tabindex="-1">')||!lab[0].includes('<form id="'+id+'-form"')||!lab[0].includes('href="#practice-index"')||!lab[0].includes('type="reset" aria-label="Вернуть пример:'))throw Error('Некорректная разметка калькулятора '+id);
 }
 for(const [id,body] of [['practice-links',items.map(renderPracticeLink).join('')],['practice-cards',items.map(renderPracticeCard).join('\n   ')],['matrix-attempt-template',renderExerciseTemplate()] ]){
  const start='<!-- '+id+':start -->',end='<!-- '+id+':end -->';
  if(html.split(start).length!==2||html.split(end).length!==2||html.indexOf(end)<html.indexOf(start))throw Error('Некорректные границы: '+id);
  const i=html.indexOf(start)+start.length,j=html.indexOf(end);
  html=html.slice(0,i)+body+html.slice(j);
 }
 if(practiceExercises.length!==items.length||new Set(practiceExercises.map(e=>e.id)).size!==items.length||items.some(item=>!practiceExercises.some(e=>e.id===item.id)))throw Error('Самопроверки не совпадают с реестром калькуляторов');
 for(const exercise of practiceExercises){
  const start='<!-- practice-exercise:'+exercise.id+':start -->',end='<!-- practice-exercise:'+exercise.id+':end -->';
  const lab=labs.find(entry=>entry[1]===exercise.id+'-title')?.[0];
  if(!lab||!lab.includes(start)||!lab.includes(end)||html.split(start).length!==2||html.split(end).length!==2||html.indexOf(end)<html.indexOf(start))throw Error('Некорректные границы самопроверки: '+exercise.id);
  const form=lab.match(/<form\b[\s\S]*?<\/form>/)?.[0]||'';
  const fields=[...form.matchAll(/<input id="([^"]+)" type="number"/g)].map(m=>m[1]);
  if(!Array.isArray(exercise.fields)||!Array.isArray(exercise.args)||fields.length!==exercise.fields.length||fields.length!==exercise.args.length||new Set(fields).size!==fields.length||fields.some((id,i)=>id!==exercise.fields[i]||!Number.isFinite(exercise.args[i])))throw Error('Некорректные параметры самопроверки: '+exercise.id);
  const i=html.indexOf(start)+start.length,j=html.indexOf(end);
  html=html.slice(0,i)+renderPracticeExercise(exercise)+html.slice(j);
 }
 const count=/(<strong id="calculator-count">)[^<]*(<\/strong>)/g;
 if([...html.matchAll(count)].length!==1)throw Error('Некорректный счётчик калькуляторов');
 return html.replace(count,(_,start,end)=>start+calculatorCountLabel(items.length)+end);
}

if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 const path=new URL('../docs/index.html',import.meta.url),html=readFileSync(path,'utf8'),output=syncPracticeIndex(html);
 if(process.argv.includes('--check')){
  if(html!==output)throw Error('Обновите практикум: node scripts/build_practice_index.mjs');
  console.log('PASS: practice index, cards and count match registry');
 }else writeFileSync(path,output,'utf8');
}
