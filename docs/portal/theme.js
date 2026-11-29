// Restore before styles are loaded; storage can be disabled by the browser.
(function(){
 const key='21percent.theme';
 function normalize(value){return value==='dark'?'dark':'light';}
 function read(){try{return normalize(window.localStorage.getItem(key));}catch{return 'light';}}
 function apply(value){const theme=normalize(value);document.documentElement.dataset.theme=theme;document.querySelector('meta[name="theme-color"]').content=theme==='dark'?'#0B1016':'#F5F7FA';return theme;}
 function save(value){const theme=apply(value);try{window.localStorage.setItem(key,theme);}catch{}return theme;}
 window.clubTheme=Object.freeze({key,read,apply,save});
 apply(read());
})();
