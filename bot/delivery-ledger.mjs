// SQLite ledger: only update ID, claim timestamp, and delivery state.
// No chat ID, text, token, or participant profile is retained.
export const RETENTION_MS=48*60*60*1000;
export function createLedger(storage){
 const sql=storage.sql;
 sql.exec("CREATE TABLE IF NOT EXISTS delivery (id INTEGER PRIMARY KEY, claimed INTEGER NOT NULL, state TEXT NOT NULL CHECK(state IN ('claimed','sent','uncertain')))");
 sql.exec("CREATE INDEX IF NOT EXISTS delivery_claimed ON delivery(claimed)");
 async function schedule(){
  const rows=sql.exec('SELECT MIN(claimed) AS earliest FROM delivery').toArray();
  const earliest=rows[0]?.earliest;
  if(earliest===null||earliest===undefined){await storage.deleteAlarm();return;}
  await storage.setAlarm(earliest+RETENTION_MS);
 }
 return {
  async claim(id,now){
   const inserted=storage.transactionSync(()=>{
    sql.exec('DELETE FROM delivery WHERE claimed<=?',now-RETENTION_MS);
    if(sql.exec('SELECT id FROM delivery WHERE id=?',id).toArray().length)return false;
    sql.exec("INSERT INTO delivery(id,claimed,state) VALUES (?,?,'claimed')",id,now);
    return true;
   });
   // Never send before the durable write and cleanup schedule succeed.
   await schedule();await storage.sync();return inserted;
  },
  async finish(id,status){
   if(!['sent','uncertain'].includes(status))throw Error('INVALID_STATE');
   sql.exec("UPDATE delivery SET state=? WHERE id=? AND state='claimed'",status,id);
   await storage.sync();
  },
  async cleanup(now){
   sql.exec('DELETE FROM delivery WHERE claimed<=?',now-RETENTION_MS);
   await schedule();await storage.sync();
  }
 };
}
