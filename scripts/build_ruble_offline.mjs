// Генерация автономной копии из исходной презентации. Без внешних зависимостей.
import {readFileSync,writeFileSync} from 'node:fs';
function buildOffline(read,version){
 const online='https://sashido01.github.io/21percent/';
 const base='docs/ruble/';
 function once(s,a,b){if(s.split(a).length!==2)throw Error('Missing or repeated source marker: '+a.slice(0,100));return s.replace(a,()=>b);}
 let html=read(base+'index.html');
 const styles={'../portal/style.css':'docs/portal/style.css','ruble.css':base+'ruble.css','questions/questions.css':base+'questions/questions.css','../portal/research-canvas.css':'docs/portal/research-canvas.css','opening.css':base+'opening.css','responsive.css':base+'responsive.css'};
 for(const [href,path] of Object.entries(styles)){const css=read(path);if(/<\/style|@import|url\s*\(/i.test(css))throw Error('Review CSS dependencies: '+path);html=once(html,'<link rel="stylesheet" href="'+href+'">','<style data-bundle="'+href+'">\n'+css+'\n</style>');}
 function svg(path){return 'data:image/svg+xml;charset=utf-8,'+encodeURIComponent(read(path));}
 html=once(html,'href="../portal/icon.svg"','href="'+svg('docs/portal/icon.svg')+'"');
 if(html.split('src="research-qr.svg"').length!==3)throw Error('Expected two QR codes');
 html=html.replaceAll('src="research-qr.svg"','src="'+svg(base+'research-qr.svg')+'"');
 const modules=[
  ['docs/portal/research-search.mjs',[],['normalize','queryTokens','matches']],
  ['docs/portal/research-visuals.mjs',[],['renderResearchVisual']],
  ['docs/portal/research-route.mjs',["import {matches} from './research-search.mjs';","import {renderResearchVisual} from './research-visuals.mjs';"],['buildResearchRoute','isResearchNodeVisible','createResearchSession','initResearchRoute']],
  [base+'visuals.mjs',[],['rubleVisuals']],
  [base+'ruble.mjs',["import {initResearchRoute} from '../portal/research-route.mjs';","import {rubleVisuals} from './visuals.mjs';"],['rub','transferCost','businessCost']]
 ];
 const js=modules.map(([path,imports,names])=>{let src=read(path);for(const statement of imports)src=once(src,statement,'');const declared=[...src.matchAll(/^export (?:const|function) (\w+)/gm)].map(m=>m[1]);if(declared.join(',')!==names.join(',')||/^\s*import\b|import\s*\(|import\.meta|<\/script/im.test(src))throw Error('Review module dependencies/exports: '+path);src=src.replace(/^export (?=(?:const|function) )/gm,'');return 'const {'+names.join(',')+'}=(()=>{\n'+src+'\nreturn {'+names.join(',')+'};\n})();';}).join('\n');
 html=once(html,'<script type="module" src="ruble.mjs"></script>','');
 html=once(html,'</body>','<script>\n(()=>{"use strict";\n'+js+'\n})();\n</script></body>');
 html=once(html,'<head>','<head><meta name="robots" content="noindex"><meta name="offline-version" content="'+version+'"><link rel="canonical" href="'+online+'ruble/">');
 html=html.replaceAll('href="../"','href="'+online+'"');html=once(html,'href="../#research"','href="'+online+'#research"');
 html=once(html,'<a class="opening-download" id="opening-download" href="offline.html" download="digital-ruble.html">Скачать HTML · офлайн <span aria-hidden="true">↓</span></a>','<p class="offline-note">Автономная версия '+version+' · внешние ссылки требуют интернет</p>');
 if(/<(?:script|img|link)\b[^>]*(?:src|href)="(?!data:|https:)/i.test(html))throw Error('Unexpected relative asset in offline HTML');
 return html;
}
const read=path=>readFileSync(new URL('../'+path,import.meta.url),'utf8').replace(/\r\n/g,'\n');
const version=read('research/ruble-version.txt').trim();
if(!/^\d+\.\d+\.\d+$/.test(version))throw Error('Invalid digital ruble research version');
const file=new URL('../docs/ruble/offline.html',import.meta.url),html=buildOffline(read,version);
if(process.argv.includes('--check')){if(read('docs/ruble/offline.html')!==html)throw Error('Обновите автономную копию: node scripts/build_ruble_offline.mjs');console.log('PASS: offline HTML matches source '+version);}else{writeFileSync(file,html);console.log('Built offline HTML '+version);}
