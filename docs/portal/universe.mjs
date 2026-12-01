import {setupThemeToggle} from './theme-controls.mjs';
setupThemeToggle(document.getElementById('theme-toggle'));
const button=document.getElementById('universe-motion'),preference=matchMedia('(prefers-reduced-motion: reduce)');
let manual=false;
function syncMotion(){
 const paused=manual||preference.matches;
 document.documentElement.dataset.motion=paused?'paused':'running';button.hidden=false;button.disabled=preference.matches;
 button.setAttribute('aria-pressed',String(paused));button.textContent=preference.matches?'Движение отключено системой':paused?'Возобновить движение':'Приостановить движение';
}
button.addEventListener('click',()=>{manual=!manual;syncMotion();});preference.addEventListener('change',syncMotion);syncMotion();
function reveal(){
 const id=location.hash.slice(1);if(!/^component-[a-z][a-z0-9-]*$/.test(id))return;
 const item=document.getElementById(id);if(item?.tagName==='DETAILS')item.open=true;
}
window.addEventListener('hashchange',reveal);
document.querySelectorAll('a[href^="#component-"]').forEach(a=>a.addEventListener('click',()=>{const item=document.getElementById(a.hash.slice(1));if(item?.tagName==='DETAILS')item.open=true;}));
reveal();document.body.dataset.universeReady='true';
