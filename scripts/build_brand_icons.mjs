import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {brandIcons,iconSvg} from '../docs/portal/brand-icons.mjs';
const dir=new URL('../docs/portal/icons/',import.meta.url);
const check=process.argv.includes('--check');
if(!check)mkdirSync(dir,{recursive:true});
for(const key of Object.keys(brandIcons)){const target=new URL(key+'.svg',dir),expected=iconSvg(key);if(check){if(readFileSync(target,'utf8')!==expected)throw Error('Иконка отличается: '+key);}else writeFileSync(target,expected,'utf8');}
console.log('PASS: '+Object.keys(brandIcons).length+' pixel icons');
