// Educational fixed-basket index. Prices are integer kopecks per comparable unit.
// Quantity units can be packages, grams or another consistently defined unit.
const MAX_ROWS=100,MAX_PRICE=100_000_000,MAX_QUANTITY=10_000;
const integer=(value,min,max)=>Number.isSafeInteger(value)&&value>=min&&value<=max;
export function calculateBasket(rows){
 if(!Array.isArray(rows)||rows.length<1||rows.length>MAX_ROWS)throw new RangeError('От 1 до 100 сопоставимых позиций.');
 let base=0,fixed=0,actual=0;
 const contributions=[];
 for(const row of rows){
  if(!row||!integer(row.price0,1,MAX_PRICE)||!integer(row.price1,1,MAX_PRICE)
      ||!integer(row.quantity0,0,MAX_QUANTITY)||!integer(row.quantity1,0,MAX_QUANTITY))
   throw new RangeError('Цены в копейках и количества должны быть целыми числами в допустимых пределах.');
  const before=row.price0*row.quantity0,constant=row.price1*row.quantity0,after=row.price1*row.quantity1;
  base+=before;fixed+=constant;actual+=after;
  contributions.push({before,fixed:constant,actual:after,priceEffect:constant-before,quantityEffect:after-constant});
 }
 if(base===0)throw new RangeError('Базовая корзина не может быть пустой.');
 // Integer monetary totals remain below 100 * 100,000,000 * 10,000.
 return {base,fixed,actual,priceEffect:fixed-base,quantityEffect:actual-fixed,
  spendingEffect:actual-base,inflationPercent:(fixed-base)/base*100,
  spendingPercent:(actual-base)/base*100,
  contributions:contributions.map(r=>({...r,weightPercent:r.before/base*100,contributionPP:r.priceEffect/base*100}))};
}
export function exampleBasket(scenario){
 const prices=[12000,10500,9000],quantities={a:[60,30,10],b:[20,30,50],reference:[40,30,30],less:[60,30,10]};
 if(!Object.hasOwn(quantities,scenario))throw new RangeError('Неизвестный сценарий.');
 return quantities[scenario].map((quantity0,i)=>({price0:10000,price1:prices[i],quantity0,
  quantity1:scenario==='less'&&i===0?40:quantity0}));
}
// Approximate historical group-price example, not reconstruction of official CPI.
// CBR December 2025 / December 2024 table, rounded group growth rates.
export const historicalGroupRates=Object.freeze([5.2,3.0,9.3]);
export function historicalBasket(weights){
 if(!Array.isArray(weights)||weights.length!==3||!weights.every(x=>integer(x,0,100))||weights.reduce((a,b)=>a+b,0)!==100)
  throw new RangeError('Три целых веса, сумма 100%.');
 return weights.map((quantity0,i)=>({price0:10000,price1:10000+Math.round(historicalGroupRates[i]*100),quantity0,quantity1:quantity0}));
}
