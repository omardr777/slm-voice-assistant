// node shot.mjs [N=64] [names...]  ->  <name>.png
import {launch,sleep} from './chrome.mjs';import fs from 'node:fs';const D=import.meta.dirname,a=process.argv.slice(2),N=+(a.find(x=>x.startsWith('N='))?.slice(2)||0),c=await launch(),p=await c.open(`file://${D}/backs.html`);await sleep(1200);await p.ev('window.ready');
const q=a.filter(x=>!x.includes('='));for(const k of q.length?q:await p.ev('names'))try{fs.writeFileSync(`${D}/bg/${k}.png`,Buffer.from(await p.ev(`frame('${k}',${N})`),'base64'));console.log(k)}catch(e){console.log(k,e.message)}await c.close();
