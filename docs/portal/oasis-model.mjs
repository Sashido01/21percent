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

// Same starting allocation and path, without restoring weights between periods.
export function comparePortfolioStrategies(exposure){
 const rebalanced=simulatePortfolio(exposure);
 const cash=INITIAL_CENTS*(100-exposure)/100;
 let risky=INITIAL_CENTS*exposure/100,peak=INITIAL_CENTS,drawdown=0;
 const rows=[{period:0,marketMove:0,balance:INITIAL_CENTS}];
 for(const [i,move] of MARKET_MOVES.entries()){
  risky=Math.round(risky*(100+move)/100);
  const balance=cash+risky;
  peak=Math.max(peak,balance);
  drawdown=Math.max(drawdown,(peak-balance)/peak*100);
  rows.push({period:i+1,marketMove:move,balance});
 }
 const balance=rows.at(-1).balance;
 const hold={rows,balance,returnPercent:(balance-INITIAL_CENTS)/INITIAL_CENTS*100,drawdown};
 return {rebalanced,hold,delta:rebalanced.balance-hold.balance};
}
