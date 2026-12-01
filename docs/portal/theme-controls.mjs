// Same control contract for each portal route.
export function setupThemeToggle(theme){
 function sync(){const dark=document.documentElement.dataset.theme==='dark';theme.setAttribute('aria-pressed',String(dark));theme.textContent=dark?'Светлая тема':'Тёмная тема';theme.setAttribute('aria-label',theme.textContent);}
 theme.hidden=false;
 theme.addEventListener('click',()=>{window.clubTheme.save(document.documentElement.dataset.theme==='dark'?'light':'dark');sync();});
 window.addEventListener('storage',event=>{if(event.key===window.clubTheme.key||event.key===null){window.clubTheme.apply(window.clubTheme.read());sync();}});
 sync();
}
