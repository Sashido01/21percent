// Node adapter: existing optional polling runtime; do not run while webhook is active.
import {readFileSync} from 'node:fs';
import {createMaximusHandler} from './command-core.mjs';
export {nearestEvent} from './command-core.mjs';
const read=name=>JSON.parse(readFileSync(new URL('../docs/portal/'+name,import.meta.url),'utf8'));
export const {username,publicCommands,portal,replyTo}=createMaximusHandler({registry:read('ecosystem.json'),voice:read('maximus.json'),eggs:read('easter-eggs.json'),events:read('events.json')});
