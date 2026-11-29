// Статический каталог и лента из общего реестра.
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {researchPublications,recentResearch} from '../docs/portal/content.mjs';

const escapeHTML=value=>String(value).replace(/[&<>"']/g,char=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
const slug=/^[a-z0-9]+(?:-[a-z0-9]+)*$/;
export function validateResearchPublications(items){
 const ids=new Set(),pages=new Set();
 for(const item of items){
  if(typeof item.id!=='string'||!slug.test(item.id)||ids.has(item.id))throw Error('Некорректный или повторный ID исследования: '+item.id);
  if(typeof item.page!=='string'||!item.page.endsWith('/')||!slug.test(item.page.slice(0,-1))||pages.has(item.page))throw Error('Некорректный или повторный адрес исследования: '+item.page);
  const date=new Date(item.date);
  if(typeof item.date!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(item.date)||!Number.isFinite(date.getTime())||date.toISOString().slice(0,10)!==item.date)throw Error('Некорректная дата исследования: '+item.date);
  for(const key of ['title','description','category'])if(typeof item[key]!=='string'||!item[key].trim())throw Error('Не заполнено поле '+key+' исследования '+item.id);
  ids.add(item.id);pages.add(item.page);
 }
}
export function renderResearchCard(item,index){
 const date=item.date.split('-').reverse().join('.');
 return '<article class="research-entry"><span class="research-glyph" aria-hidden="true">'+String(index+1).padStart(2,'0')+'</span><div><p class="micro">'+escapeHTML(item.category.toUpperCase())+' · <time datetime="'+escapeHTML(item.date)+'">'+date+'</time></p><h3>'+escapeHTML(item.title)+'</h3><p>'+escapeHTML(item.description)+'</p></div><a class="button primary" href="'+escapeHTML(item.page)+'">Открыть презентацию ↗</a></article>';
}
export function syncResearchSections(html,items=researchPublications){
 validateResearchPublications(items);
 for(const [id,limit] of [['research-feed',3],['research-catalog',items.length]]){
  const start='<!-- '+id+':start -->',end='<!-- '+id+':end -->';
  if(html.split(start).length!==2||html.split(end).length!==2||html.indexOf(end)<html.indexOf(start))throw Error('Некорректные границы: '+id);
  const cards=recentResearch(limit,items).map(renderResearchCard).join('');
  const i=html.indexOf(start)+start.length,j=html.indexOf(end);
  html=html.slice(0,i)+cards+html.slice(j);
 }
 return html;
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 const path=new URL('../docs/index.html',import.meta.url),html=readFileSync(path,'utf8'),output=syncResearchSections(html);
 if(process.argv.includes('--check')){
  if(html!==output)throw Error('Обновите каталог: node scripts/build_research_catalog.mjs');
  console.log('PASS: research catalog and feed match registry');
 }else writeFileSync(path,output,'utf8');
}
