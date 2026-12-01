import {comparePortfolioStrategies} from './oasis-model.mjs';
import {setupThemeToggle} from './theme-controls.mjs';
const $=id=>document.getElementById(id);
const money=new Intl.NumberFormat('ru-RU',{style:'currency',currency:'RUB',minimumFractionDigits:2,maximumFractionDigits:2});
const percent=new Intl.NumberFormat('ru-RU',{maximumFractionDigits:2,minimumFractionDigits:2});
const form=$('oasis-form'),field=$('oasis-exposure'),error=$('oasis-error'),result=$('oasis-result');
function update(){
 try{
  if(!field.validity.valid)throw new RangeError('Введите целую долю от 0 до 100%.');
  const {rebalanced:r,hold,delta}=comparePortfolioStrategies(field.valueAsNumber);
  for(const row of r.rows)$('oasis-balance-'+row.period).textContent=money.format(row.balance/100);
  $('oasis-final').textContent=money.format(r.balance/100);
  $('oasis-return').textContent=percent.format(r.returnPercent)+'%';
  $('oasis-drawdown').textContent=percent.format(r.drawdown)+'%';
  $('oasis-selected').textContent=String(field.valueAsNumber)+'%';
  for(const row of hold.rows)$('oasis-hold-'+row.period).textContent=money.format(row.balance/100);
  $('oasis-hold-final').textContent=money.format(hold.balance/100);
  $('oasis-hold-return').textContent=percent.format(hold.returnPercent)+'%';
  $('oasis-hold-drawdown').textContent=percent.format(hold.drawdown)+'%';
  $('oasis-delta').textContent=(delta>0?'+':'')+money.format(delta/100);
  result.hidden=false;error.hidden=true;field.removeAttribute('aria-invalid');field.removeAttribute('aria-describedby');
  result.dataset.exposure=field.value;
 }catch(e){
  result.hidden=true;error.textContent=e instanceof RangeError?e.message:'Не удалось выполнить расчёт.';
  error.hidden=false;field.setAttribute('aria-invalid','true');field.setAttribute('aria-describedby',error.id);
 }
}
form.noValidate=true;
form.addEventListener('submit',e=>{e.preventDefault();update();if(!error.hidden)field.focus();});
field.addEventListener('input',update);
form.addEventListener('reset',e=>requestAnimationFrame(()=>{if(!e.defaultPrevented)update();}));
setupThemeToggle($('theme-toggle'));
update();form.hidden=false;document.body.dataset.oasisReady='true';
