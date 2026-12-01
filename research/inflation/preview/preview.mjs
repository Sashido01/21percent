import {createResearchSession,isResearchNodeVisible} from '../../../docs/portal/research-route.mjs';
import {matches} from '../../../docs/portal/research-search.mjs';
import {renderResearchVisual} from '../../../docs/portal/research-visuals.mjs';
import {calculateBasket,exampleBasket} from '../../../docs/portal/inflation-basket.mjs';
import {branches,sources} from './content.mjs';
const $=id=>document.getElementById(id);
const make=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n};
const button=(text,fn,cls)=>{const n=make('button',text,cls);n.type='button';n.onclick=fn;return n};
const session=createResearchSession(branches.map(b=>b.steps.length));
const coords=[[18,20],[50,15],[82,20],[12,53],[88,53],[26,83],[74,83]];
const stage=$('live-stage'),world=$('live-world'),lens=$('lens'),expanded=new Set(),model=exampleBasket('a').map(x=>({...x}));
let overview=false,question=null,lastDetail=null;
const nodes=[],edges=[];
const hash=id=>{history.replaceState(null,'',id?'#'+id:location.pathname+location.search)};
for(const [i,b] of branches.entries()){
 const [x,y]=coords[i],n=button(undefined,()=>jump(i),'preview-node');n.id=b.id;n.dataset.routeIndex=String(i);n.style.setProperty('--x',x+'%');n.style.setProperty('--y',y+'%');const copy=make('div',undefined,'preview-copy');copy.append(make('strong',b.title),make('small',b.lead));n.append(make('span',b.glyph),copy);$('live-nodes').append(n);nodes.push(n);
 const p=document.createElementNS('http://www.w3.org/2000/svg','path');p.setAttribute('d','M500 300 L'+x*10+' '+y*6);$('live-edges').append(p);edges.push(p);
}
function currentItem(){const f=session.frame;return f.b<0?null:question||branches[f.b].steps[Math.max(0,f.s)]}
function remember(){if(lastDetail){if($('detail-text').open)expanded.add(lastDetail);else expanded.delete(lastDetail)}}
function navigate(pos,focus=false){remember();overview=false;question=null;const f=session.go(pos);hash(f.mode==='focus'?branches[f.b].steps[f.s].id:f.mode==='final'?'final':'');render();if(focus&&f.mode==='focus')$('lens-title').focus({preventScroll:true})}
function jump(b,s){const shown=[...session.revealed[b]];navigate(session.focusIndex(b,s??(shown.length?Math.max(...shown):0)),true)}
function showQuestion(q){remember();question=q;expanded.add(q.id);hash(q.id);render();$('lens-title').focus({preventScroll:true})}
function appendSources(parent,ids){for(const i of ids||[]){const s=sources[i];const a=make('a',s[0]+' · '+s[2]);a.href=s[1];a.target='_blank';a.rel='noopener noreferrer';const p=make('p');p.append(a);parent.append(p)}}
function formatModel(){
 const out=$('model-result');try{const x=calculateBasket(model);const fmt=new Intl.NumberFormat('ru-RU',{maximumFractionDigits:2});out.textContent='База: '+fmt.format(x.base/100)+' ₽\nТа же корзина: '+fmt.format(x.fixed/100)+' ₽\nФактические траты: '+fmt.format(x.actual/100)+' ₽\nЛичный индекс: '+fmt.format(x.inflationPercent)+'%\nИзменение расходов: '+fmt.format(x.spendingPercent)+'%\nЭффект цены: '+fmt.format(x.priceEffect/100)+' ₽ · количества: '+fmt.format(x.quantityEffect/100)+' ₽';}catch{out.textContent='Проверьте количества: целые числа от 0 до 10 000, непустая базовая корзина.'}
}
function buildModel(){
 const form=make('form');form.noValidate=true;form.append(make('p','Условные цены за единицу: 100 → 120 ₽; 100 → 105 ₽; 100 → 90 ₽.'));
 model.forEach((r,i)=>{const row=make('div',undefined,'model-row');for(const [key,label] of [['quantity0','Базовое'],['quantity1','Новое']]){const wrap=make('label','Позиция '+(i+1)+' · '+label+' количество'),input=make('input');input.type='number';input.min='0';input.max='10000';input.step='1';input.required=true;input.value=String(r[key]);input.oninput=()=>{r[key]=input.validity.valid&&input.value!==''?Number(input.value):NaN;formatModel()};wrap.append(input);row.append(wrap)}form.append(row)});
 form.onsubmit=e=>{e.preventDefault();formatModel()};const out=make('output');out.id='model-result';out.setAttribute('aria-live','polite');form.append(out);$('lens-model').replaceChildren(form);formatModel();
}
function geometry(){
 const f=session.frame;
 if(stage.dataset.mode!=='focus'||matchMedia('(max-width:900px)').matches){world.style.width='';world.style.transform='none';return}
 const lane=$('map-window').clientWidth,w=stage.clientWidth,h=$('map-window').clientHeight,z=1.12,[x,y]=coords[f.b];
 world.style.width=w+'px';world.style.transform='translate('+(lane/2-x*w/100*z)+'px,'+(h*.47-y*h/100*z)+'px) scale('+z+')';
}
window.addEventListener('resize',geometry);
function render(){
 const f=session.frame,mode=overview?'overview':f.mode,focus=mode==='focus',isStart=mode==='start',final=mode==='final';stage.dataset.mode=mode;
 $('opening').hidden=!isStart;$('final').hidden=!final;lens.hidden=!focus;
 $('live-core').disabled=isStart;$('live-core').setAttribute('aria-pressed',String(overview));
 nodes.forEach((n,i)=>{const show=isResearchNodeVisible(mode,session.visited.has(i));n.hidden=!show;edges[i].style.display=show?'':'none';n.toggleAttribute('data-complete',session.complete.has(i));n.toggleAttribute('data-active',focus&&i===f.b);n.toggleAttribute('data-unvisited',!session.visited.has(i));n.tabIndex=show&&(!focus||i===f.b)?0:-1;n.setAttribute('aria-label',branches[i].title+' — '+(session.complete.has(i)?'изучено':session.visited.has(i)?'открыто':'ещё не изучено'))});
 geometry();
 $('live-title').textContent=isStart?'Личная инфляция':final?'Вся система':overview?'Общая картина':branches[f.b].title;
 $('progress-label').textContent=(session.pos+1)+' / '+session.route.length+' · '+session.complete.size+' из '+branches.length+' веток изучено';
 $('r-prev').disabled=isStart&&!overview;$('r-next').disabled=final&&!overview;$('r-next').textContent=overview||question?'К шагу →':isStart?'Начать →':mode==='map'?'Раскрыть →':mode==='return'?'Следующая связь →':'Далее →';
 $('show-all').textContent=final?'Вернуться в начало':overview?'К шагу':'Общая картина';$('show-all').setAttribute('aria-pressed',String(overview));
 if(!focus){lastDetail=null;return}
 const b=branches[f.b],s=b.steps[f.s],item=question||s;
 $('lens-status').textContent='ВЕТКА '+(f.b+1)+' / '+(question?'ВОПРОС':'ЗВЕНО '+(f.s+1));
 $('lens-title').textContent=item.title;$('step-links').replaceChildren();b.steps.forEach((v,i)=>{const n=button(session.revealed[f.b].has(i)?v.title:'Следующее звено',()=>jump(f.b,i));n.disabled=!session.revealed[f.b].has(i);if(!question&&i===f.s)n.setAttribute('aria-current','true');$('step-links').append(n)});
 $('lens-visual').replaceChildren(question?renderResearchVisual(['ВОПРОС / '+b.title,'rows',[['check','Короткий ответ',question.text]],'Вернитесь к текущему звену, чтобы продолжить.']):renderResearchVisual(s.visual));
 $('detail-body').replaceChildren(make('p',item.text));appendSources($('detail-body'),item.source);$('question-links').replaceChildren();
 for(const q of b.questions)$('question-links').append(button(q.title,()=>showQuestion(q)));
 if(question)$('question-links').append(button('← К звену',()=>{remember();question=null;hash(s.id);render()}));
 $('detail-text').open=expanded.has(item.id);lastDetail=item.id;
 const modelVisible=!question&&s.id==='practice-model';$('lens-model').hidden=!modelVisible;if(modelVisible)buildModel();else $('lens-model').replaceChildren();
}
function move(delta){if(overview){overview=false;render();return}if(question){remember();question=null;hash(branches[session.frame.b].steps[session.frame.s].id);render();return}navigate(session.pos+delta)}
function map(){remember();if(session.frame.mode==='final'&&!overview){session.reset();expanded.clear();lastDetail=null;model.splice(0,model.length,...exampleBasket('a'));navigate(0);$('opening-start').focus();return}overview=!overview;render()}
function read(){if(stage.dataset.mode==='focus'){$('detail-text').open=!$('detail-text').open;if($('detail-text').open)$('detail-text').querySelector('summary').focus();return}const body=$('reading-body');body.replaceChildren(make('p',stage.dataset.mode==='start'?'Одна инфляция, разные чеки. Сравним официальную статистику, личные веса, количество и цены.':stage.dataset.mode==='final'?'Сначала сопоставимые цены, затем веса и количество.':'Выберите ветку, откройте модель и подробности.'));appendSources(body,[0,1,2,3]);$('reading').showModal()}
function follow(){const id=location.hash.slice(1);if(!id){navigate(0);return}if(id==='final'){navigate(session.route.length-1);return}for(const [i,b] of branches.entries()){if(id===b.id){jump(i);return}const s=b.steps.findIndex(x=>x.id===id);if(s>=0){jump(i,s);return}const q=b.questions.find(x=>x.id===id);if(q){jump(i);showQuestion(q);return}}}
function renderFinder(){
 const query=$('question-search').value,results=$('question-results');results.replaceChildren();let count=0;
 branches.forEach((b,i)=>b.questions.forEach(q=>{if(!matches(b.title+' '+q.title+' '+q.text,query))return;count++;const n=button(b.title+' / '+q.title,()=>{$('finder').close();jump(i);showQuestion(q)},'button secondary');results.append(n)}));$('question-count').textContent='Найдено: '+count+' из '+branches.reduce((n,b)=>n+b.questions.length,0);
}
$('find-question').onclick=()=>{renderFinder();$('finder').showModal();$('question-search').focus()};$('question-search').oninput=renderFinder;$('finder-close').onclick=()=>$('finder').close();
$('show-all').onclick=map;$('live-core').onclick=map;$('opening-start').onclick=()=>move(1);$('r-next').onclick=()=>move(1);$('r-prev').onclick=()=>move(-1);$('live-text').onclick=read;$('reading-close').onclick=()=>$('reading').close();
const preference=matchMedia('(prefers-reduced-motion: reduce)');let paused=false;function syncMotion(){const p=paused||preference.matches;document.documentElement.dataset.motion=p?'paused':'running';$('motion-toggle').disabled=preference.matches;$('motion-toggle').setAttribute('aria-pressed',String(p));$('motion-toggle').textContent=preference.matches?'Движение отключено системой':p?'Возобновить движение':'Пауза движения'}$('motion-toggle').onclick=()=>{paused=!paused;syncMotion()};preference.addEventListener('change',syncMotion);syncMotion();window.addEventListener('hashchange',follow);render();follow();document.body.dataset.previewReady='true';
