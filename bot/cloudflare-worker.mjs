// Cloudflare adapter. No external traffic other than Telegram's Bot API.
import {DurableObject} from 'cloudflare:workers';
import {createMaximusHandler} from './command-core.mjs';
import {webhookRequest,processDelivery,sendTelegram,tokenOK} from './webhook-core.mjs';
import {createLedger} from './delivery-ledger.mjs';
import registry from '../docs/portal/ecosystem.json' with {type:'json'};
import voice from '../docs/portal/maximus.json' with {type:'json'};
import eggs from '../docs/portal/easter-eggs.json' with {type:'json'};
import events from '../docs/portal/events.json' with {type:'json'};
const {replyTo}=createMaximusHandler({registry,voice,eggs,events});
export class MaximusDelivery extends DurableObject{
 constructor(ctx,env){super(ctx,env);this.ledger=createLedger(ctx.storage);}
 async fetch(request){
  if(this.env.MAXIMUS_ENABLED!=='1'||!tokenOK(this.env.MAXIMUS_BOT_TOKEN))return new Response('Unavailable',{status:503});
  try{
   const update=await request.json();
   return await processDelivery(update,{replyTo,ledger:this.ledger,send:reply=>sendTelegram(this.env.MAXIMUS_BOT_TOKEN,reply),report:code=>console.warn(code)});
  }catch{return new Response('Unavailable',{status:503});}
 }
 async alarm(){await this.ledger.cleanup(Date.now());}
}
export default {
 fetch(request,env){
  return webhookRequest(request,env,async update=>{
   const stub=env.DELIVERY.get(env.DELIVERY.idFromName('maximus-v1'));
   return await stub.fetch('https://internal.invalid/delivery',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(update)});
  });
 }
};
