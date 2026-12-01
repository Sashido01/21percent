// Статический каталог и лента из общего реестра.
import {readFileSync,writeFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {researchPublications,recentResearch} from '../docs/portal/content.mjs';

const escapeHTML=value=>String(value).replace(/[&<>"']/g,char=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
const slug=/^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const sourceDomains={"cbr":"cbr.ru","habr":"habr.com","reddit":"reddit.com"};
function isCalendarDate(value){
 if(typeof value!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(value))return false;
 const date=new Date(value);
 return Number.isFinite(date.getTime())&&date.toISOString().slice(0,10)===value;
}
function isSourceLink(link,domain){
 // Only ordinary HTTPS DNS hosts, without userinfo, explicit ports or backslashes.
 if(typeof link!=='string'||/[\x00-\x20\x7f\\]/.test(link))return false;
 const match=link.match(/^https:\/\/([a-z0-9.-]+)(?:[/?#].*)?$/i);
 if(!match)return false;
 const host=match[1].toLowerCase();
 return host.split('.').every(label=>/^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(label))&&(host===domain||host.endsWith('.'+domain));
}
export function validateResearchPublications(items){
 if(!Array.isArray(items))throw Error('Реестр исследований должен быть массивом');
 const ids=new Set(),pages=new Set();
 for(const item of items){
  if(!item||typeof item.id!=='string'||!slug.test(item.id)||ids.has(item.id))throw Error('Некорректный или повторный ID исследования');
  if(typeof item.page!=='string'||!item.page.endsWith('/')||!slug.test(item.page.slice(0,-1))||pages.has(item.page))throw Error('Некорректный или повторный адрес исследования: '+item.id);
  if(!isCalendarDate(item.date))throw Error('Некорректная дата исследования: '+item.id);
  for(const key of ['title','description','category'])if(typeof item[key]!=='string'||!item[key].trim())throw Error('Не заполнено поле '+key+' исследования '+item.id);
  if(item.format!=='interactive')throw Error('Требуется интерактивный формат: '+item.id);
  if(item.questionAnchor!==undefined&&!/^#[a-zA-Z][a-zA-Z0-9_-]*$/.test(item.questionAnchor))throw Error('Некорректный якорь вопросов: '+item.id);
  const checks=item.sourceChecks;
  if(!Array.isArray(checks)||checks.length!==3||checks.some((check,i)=>check?.source!==Object.keys(sourceDomains)[i]))throw Error('Укажите ЦБ, Хабр и Reddit по порядку: '+item.id);
  for(const check of checks){
   if(!['reviewed','not-found','limited'].includes(check.status)||!isCalendarDate(check.date)||typeof check.query!=='string'||!check.query.trim())throw Error('Некорректная запись поиска: '+item.id+' / '+check.source);
   if(!Array.isArray(check.links)||new Set(check.links).size!==check.links.length||!check.links.every(link=>isSourceLink(link,sourceDomains[check.source])))throw Error('Некорректные ссылки: '+item.id+' / '+check.source);
   if(check.status==='reviewed'&&!check.links.length)throw Error('Нет проверенных ссылок: '+item.id+' / '+check.source);
   if(check.status!=='reviewed'&&(typeof check.note!=='string'||!check.note.trim()))throw Error('Не указано ограничение поиска: '+item.id+' / '+check.source);
  }
  ids.add(item.id);pages.add(item.page);
 }
}
// The generic schema validator remains usable by tests. Only the actual
// publication pipeline enforces the owner's approved topic/path pairs.
export function validateApprovedResearch(items,approved){
 if(!Array.isArray(approved)||!approved.length)throw Error('Нет реестра согласованных целей');
 const ids=new Set(),pages=new Set();
 for(const a of approved){
  if(!a||typeof a.id!=='string'||!slug.test(a.id)||typeof a.page!=='string'||!a.page.endsWith('/')||!slug.test(a.page.slice(0,-1))||!isCalendarDate(a.approved)||ids.has(a.id)||pages.has(a.page))throw Error('Некорректное согласование');
  ids.add(a.id);pages.add(a.page);
 }
 for(const item of items)if(!approved.some(a=>a.id===item.id&&a.page===item.page))throw Error('Исследование не согласовано: '+item.id);
}
export function validateResearchPages(items,readPage){
 validateResearchPublications(items);
 for(const item of items){
  const html=readPage(item.page+'index.html');
  if(typeof html!=='string')throw Error('Нет страницы исследования: '+item.id);
  const main=[...html.matchAll(/<main\b[^>]*>/gi)].map(m=>m[0]);
  if(main.length!==1||!/\bdata-research-presentation(?:\s|=|>)/.test(main[0])||!main[0].includes('data-presentation-mode="living-canvas"'))throw Error('Нет общего полотна: '+item.id);
  const ids=[...html.matchAll(/\sid="([^"]+)"/g)].map(m=>m[1]);
  const required=new Set(['live-stage','live-core','live-world','live-text','show-all','r-next','r-prev','final',...(item.questionAnchor?[item.questionAnchor.slice(1)]:[])]);
  for(const id of required)if(ids.filter(x=>x===id).length!==1)throw Error('Нет или повторяется элемент '+id+': '+item.id);
  if(!/\bdata-chapter="\d+"/.test(html)||!/\bdata-faq-item(?:\s|=|>)/.test(html))throw Error('Нет веток или встроенных вопросов: '+item.id);
 }
}
export function renderResearchCard(item,index,heading='h3'){
 const date=item.date.split('-').reverse().join('.');
 if(!['h2','h3'].includes(heading))throw Error('Некорректный заголовок');
 return '<article class="research-entry"><span class="research-glyph" aria-hidden="true">'+String(index+1).padStart(2,'0')+'</span><div><p class="micro">'+escapeHTML(item.category.toUpperCase())+' · <time datetime="'+escapeHTML(item.date)+'">'+date+'</time></p><'+heading+'>'+escapeHTML(item.title)+'</'+heading+'><p>'+escapeHTML(item.description)+'</p></div><a class="button primary" href="'+escapeHTML(item.page)+'">Открыть презентацию ↗</a></article>';
}
export function renderResearchLibraryCard(item){
 const question=item.questionAnchor?'<a href="'+escapeHTML(item.page+item.questionAnchor)+'">Найти вопрос ↗</a>':'';
 return '<article class="resource" data-kind="research"><div class="card-top"><img class="card-glyph" src="portal/icons/research.svg" alt="" width="64" height="64" aria-hidden="true"><span class="micro">ИССЛЕДОВАНИЯ</span></div><h3>'+escapeHTML(item.title)+'</h3><p>'+escapeHTML(item.description)+'</p><div class="card-actions"><a href="'+escapeHTML(item.page)+'">Открыть презентацию ↗</a>'+question+'</div></article>';
}
export function syncResearchSections(html,items=researchPublications){
 validateResearchPublications(items);
 for(const [id,body] of [['research-feed',recentResearch(3,items).map((item,index)=>renderResearchCard(item,index)).join('')],['research-catalog',recentResearch(items.length,items).map((item,index)=>renderResearchCard(item,index,'h2')).join('')],['research-library',items.map(renderResearchLibraryCard).join('\n   ')] ]){
  const start='<!-- '+id+':start -->',end='<!-- '+id+':end -->';
  if(html.split(start).length!==2||html.split(end).length!==2||html.indexOf(end)<html.indexOf(start))throw Error('Некорректные границы: '+id);
  const i=html.indexOf(start)+start.length,j=html.indexOf(end);
  html=html.slice(0,i)+body+html.slice(j);
 }
 return html;
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 const approved=JSON.parse(readFileSync(new URL('../research/approved.json',import.meta.url),'utf8'));
 validateApprovedResearch(researchPublications,approved);
 const root=fileURLToPath(new URL('../',import.meta.url));
 const files=execFileSync('git',['ls-files','-z'],{cwd:root,encoding:'utf8'}).split('\0').filter(Boolean);
 const generic=new Set(['research/README.md','research/METHOD.md','research/TEMPLATE.md','research/approved.json']);
 for(const path of files){
  if(path.startsWith('research/')&&!generic.has(path)&&!approved.some(a=>path==='research/'+a.id+'-version.txt'||path.startsWith('research/'+a.id+'/')))throw Error('Несогласованный материал: '+path);
  if(path.endsWith('.html')&&!approved.some(a=>path.startsWith('docs/'+a.page))){
   const html=readFileSync(resolve(root,path),'utf8');
   if(/<main\b[^>]*\bdata-research-presentation(?:\s|=|>)/i.test(html))throw Error('Несогласованная презентация: '+path);
  }
 }
 validateResearchPages(researchPublications,path=>readFileSync(new URL('../docs/'+path,import.meta.url),'utf8'));
 const path=new URL('../docs/index.html',import.meta.url),html=readFileSync(path,'utf8'),output=syncResearchSections(html);
 if(process.argv.includes('--check')){
  if(html!==output)throw Error('Обновите каталог: node scripts/build_research_catalog.mjs');
  console.log('PASS: research pages, mandatory search records, catalog, feed and library');
 }else writeFileSync(path,output,'utf8');
}
