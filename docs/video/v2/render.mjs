// Renders scene.html to explainer-v2.mp4. Usage (repo root):
//   node docs/video/v2/render.mjs            full video, 60 fps
//   node docs/video/v2/render.mjs 3.5 12 40  still frames into build/stills/
import { spawn } from 'node:child_process'; import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os';
const D = path.dirname(new URL(import.meta.url).pathname), B = D + '/build', FPS = 60, JOBS = 6;
fs.writeFileSync(B + '/timeline.js', 'window.TIMELINE=' + fs.readFileSync(B + '/timeline.json', 'utf8'));
const prof = fs.mkdtempSync(os.tmpdir() + '/scene-'), port = 9300 + Math.floor(Math.random() * 500);
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${prof}`, '--allow-file-access-from-files', '--no-first-run', 'about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));
async function page() {
  let t; for (let i = 0; i < 60 && !t; i++) { try { t = await (await fetch(`http://127.0.0.1:${port}/json/new?file://${D}/scene.html`, { method: 'PUT' })).json(); } catch { await sleep(200); } }
  const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r); let id = 0; const w = new Map();
  ws.onmessage = e => { const m = JSON.parse(e.data); if (w.has(m.id)) { w.get(m.id)(m); w.delete(m.id); } };
  const ev = async s => { const m = await new Promise(r => { w.set(++id, r); ws.send(JSON.stringify({ id, method: 'Runtime.evaluate', params: { expression: s, awaitPromise: true, returnByValue: true } })); }); if (m.result.exceptionDetails) throw Error(m.result.exceptionDetails.exception?.description || 'page error'); return m.result.result.value; };
  for (let i = 0; i < 50 && !(await ev('!!window.ready')); i++) await sleep(100);
  return { ev, dur: await ev('window.ready') };
}
const ff = a => spawn('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', ...a], { stdio: ['pipe', 'inherit', 'inherit'] }), done = p => new Promise((r, j) => p.on('close', c => c ? j(Error('ffmpeg ' + c)) : r()));
try {
  const st = process.argv.slice(2).map(Number);
  if (st.length) { const p = await page(); fs.mkdirSync(B + '/stills', { recursive: true }); for (const t of st) fs.writeFileSync(`${B}/stills/${t}.jpg`, Buffer.from(await p.ev(`grab(${t})`), 'base64')); }
  else {
    const t0 = Date.now(), ps = await Promise.all([...Array(JOBS)].map(page)), N = Math.round(ps[0].dur * FPS), per = Math.ceil(N / JOBS);
    await Promise.all(ps.map(async (p, j) => {
      const f = ff(['-f', 'image2pipe', '-framerate', FPS, '-c:v', 'mjpeg', '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-bf', '2', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', `${B}/part${j}.mp4`].map(String)), fin = done(f);
      for (let n = j * per; n < Math.min(N, (j + 1) * per); n++) if (!f.stdin.write(Buffer.from(await p.ev(`grab(${n / FPS})`), 'base64'))) await new Promise(r => f.stdin.once('drain', r));
      f.stdin.end(); await fin;
    }));
    fs.writeFileSync(B + '/parts.txt', [...Array(JOBS)].map((_, j) => `file part${j}.mp4`).join('\n'));
    await done(ff(['-f', 'concat', '-i', B + '/parts.txt', '-i', B + '/voice.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', D + '/explainer-v2.mp4']));
    console.log(N, 'frames', ((Date.now() - t0) / 1000).toFixed(0) + 's');
  }
} finally { chrome.kill(); await sleep(500); fs.rmSync(prof, { recursive: true, force: true }); }
