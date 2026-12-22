// Gramwise app capture: runs the real site build in a phone-sized browser and films it frame by frame (24fps, 1080 wide).
import { chromium } from 'playwright-core';
import http from 'http'; import fs from 'fs'; import path from 'path'; import { spawn } from 'child_process';
export const SITE = process.env.SITE || '/home/claude/app/site/gramwise/site';
const T = { '.html':'text/html','.js':'text/javascript','.css':'text/css','.woff2':'font/woff2','.svg':'image/svg+xml','.png':'image/png','.jpg':'image/jpeg','.webp':'image/webp','.json':'application/json','.wasm':'application/wasm','.webmanifest':'application/manifest+json','.mp4':'video/mp4' };
let srv, port, br;
export async function open() {
  srv = http.createServer((q, r) => { let p = decodeURIComponent(q.url.split('?')[0]); if (p.endsWith('/')) p += 'index.html'; const f = path.join(SITE, p); if (!f.startsWith(SITE) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': T[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); });
  await new Promise((k) => srv.listen(0, k)); port = srv.address().port;
  br = await chromium.launch({ executablePath: process.env.CHROME || '/usr/bin/google-chrome', args: ['--no-sandbox', '--font-render-hinting=none'] });
}
export async function close() { await br.close(); srv.close(); }
export const U = () => `http://localhost:${port}`;
export async function phone({ theme = 'dark', seed = {} } = {}) {
  const ctx = await br.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1080 / 390, hasTouch: true, serviceWorkers: 'block', colorScheme: theme, locale: 'en-GB', timezoneId: 'Europe/London' });
  await ctx.route((u) => u.hostname !== 'localhost', (r) => r.fulfill({ status: 200, contentType: 'application/json', headers: { 'access-control-allow-origin': '*' }, body: '{}' }));
  await ctx.route(/\/api\//, (r) => r.fulfill({ status: 404, contentType: 'application/json', body: '{}' }));
  await ctx.addInitScript((sd) => { try { if (!sessionStorage.getItem('x')) { sessionStorage.setItem('x', 1); localStorage.setItem('gramwise:v1', JSON.stringify({ stats: { tour: 1 }, appPop: { n: 3, t: Date.now() }, saveCard: { n: 3 }, installDismissed: true, waitDismissed: true, mailDismissed: true, ...sd })); } } catch {} }, { theme, ...seed });
  const pg = await ctx.newPage(); pg.errs = []; pg.on('pageerror', (e) => pg.errs.push(e.message)); return pg;
}
export const state = (pg) => pg.evaluate(() => JSON.parse(localStorage.getItem('gramwise:v1')));
