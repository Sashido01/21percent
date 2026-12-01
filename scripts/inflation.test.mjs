import test from 'node:test';
import assert from 'node:assert/strict';
import {calculateBasket,exampleBasket,historicalBasket} from '../docs/portal/inflation-basket.mjs';
const close=(a,b)=>assert.ok(Math.abs(a-b)<1e-9,JSON.stringify({actual:a,expected:b}));
test('same prices, different base baskets',()=>{
 const a=calculateBasket(exampleBasket('a')),b=calculateBasket(exampleBasket('b')),ref=calculateBasket(exampleBasket('reference'));
 close(a.inflationPercent,12.5);close(b.inflationPercent,.5);close(ref.inflationPercent,6.5);
 assert.equal(a.base,b.base);assert.equal(a.quantityEffect,0);
});
test('spending may decline while fixed basket becomes more expensive',()=>{
 const x=calculateBasket(exampleBasket('less'));
 assert.deepEqual([x.base,x.fixed,x.actual,x.priceEffect,x.quantityEffect,x.spendingEffect],[1000000,1125000,885000,125000,-240000,-115000]);
 close(x.inflationPercent,12.5);close(x.spendingPercent,-11.5);
});
test('base weights and signed contributions',()=>{
 const x=calculateBasket(exampleBasket('a'));
 assert.deepEqual(x.contributions.map(r=>r.weightPercent),[60,30,10]);
 assert.deepEqual(x.contributions.map(r=>r.contributionPP),[12,1.5,-1]);
 close(x.contributions.reduce((a,b)=>a+b.contributionPP,0),x.inflationPercent);
});
test('historical group proxy with explicitly hypothetical weights',()=>{
 close(calculateBasket(historicalBasket([50,20,30])).inflationPercent,5.99);
 close(calculateBasket(historicalBasket([20,60,20])).inflationPercent,4.7);
 assert.throws(()=>historicalBasket([20,20,20]),RangeError);
});
test('zero quantity in base is not a price contribution',()=>{
 const x=calculateBasket([{price0:100,price1:100,quantity0:1,quantity1:1},
  {price0:100,price1:200,quantity0:0,quantity1:3}]);
 close(x.inflationPercent,0);assert.equal(x.quantityEffect,600);
});
test('unchanged, deflation, and no new purchases',()=>{
 for(const [p1,q1,want] of [[100,1,0],[90,1,-10],[90,0,-10]]){
  const x=calculateBasket([{price0:100,price1:p1,quantity0:1,quantity1:q1}]);
  close(x.inflationPercent,want);assert.equal(x.priceEffect+x.quantityEffect,x.spendingEffect);
 }
});
test('invalid input and bounded integer arithmetic',()=>{
 for(const rows of [[],[{}],[{price0:0,price1:10,quantity0:1,quantity1:1}],
  [{price0:100,price1:100,quantity0:0,quantity1:0}],
  [{price0:100,price1:NaN,quantity0:1,quantity1:1}],
  [{price0:100,price1:100,quantity0:1.5,quantity1:1}],
  Array(101).fill({price0:100,price1:100,quantity0:1,quantity1:1})])assert.throws(()=>calculateBasket(rows),RangeError);
 const x=calculateBasket(Array(100).fill({price0:100000000,price1:100000000,quantity0:10000,quantity1:10000}));
 assert.equal(x.base,100000000000000);assert.ok(Number.isSafeInteger(x.base));
});
test('deterministic decomposition on varied baskets',()=>{
 for(let i=1;i<=200;i++){
  const rows=Array.from({length:10},(_,j)=>({price0:100+i*j,price1:80+i+j*19,quantity0:(i+j)%17+1,quantity1:(i*3+j)%23}));
  const x=calculateBasket(rows);
  assert.equal(x.priceEffect+x.quantityEffect,x.spendingEffect);
  close(x.contributions.reduce((a,b)=>a+b.weightPercent,0),100);
  close(x.contributions.reduce((a,b)=>a+b.contributionPP,0),x.inflationPercent);
 }
});
