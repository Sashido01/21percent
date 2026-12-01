// Explicitly fictional stress scenario. Integer kopecks, fixed target allocation.
export const INITIAL_CENTS=10000000;
export const MARKET_MOVES=Object.freeze([20,-25,20]);
export function simulatePortfolio(exposure){
 if(!Number.isInteger(exposure)||exposure<0||exposure>100)throw new RangeError('Доля рискованного актива должна быть целым числом от 0 до 100.');
 let balance=INITIAL_CENTS,peak=balance,drawdown=0;
 const rows=[{period:0,marketMove:0,balance}];
 for(const [i,move] of MARKET_MOVES.entries()){
  // 10000 + exposure * move is the portfolio multiplier in basis points.
  balance=Math.round(balance*(10000+exposure*move)/10000);
  peak=Math.max(peak,balance);
  drawdown=Math.max(drawdown,(peak-balance)/peak*100);
  rows.push({period:i+1,marketMove:move,balance});
 }
 return {rows,balance,returnPercent:(balance-INITIAL_CENTS)/INITIAL_CENTS*100,drawdown};
}
