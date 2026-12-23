// Used by film.py: build/subtitles.txt -> build/<shot>-sub.png (transparent, same font as the slides)
import { launch, sleep } from '../presentation/src/chrome.mjs'; import fs from 'node:fs';
const D = import.meta.dirname, c = await launch(), p = await c.open(`file://${D}/frames.html`);
for (let i = 0; i < 50 && !await p.ev('!!window.ready'); i++) await sleep(200); await p.ev('window.ready');
for (const l of fs.readFileSync(D + '/build/subtitles.txt', 'utf8').split(/\r?\n/)) { const [shot, text] = l.split('\t'); fs.writeFileSync(`${D}/build/${shot}-sub.png`, Buffer.from(await p.big(`subtitle(${JSON.stringify(text)})`), 'base64')); }
await c.close();
