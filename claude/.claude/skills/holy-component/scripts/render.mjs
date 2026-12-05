#!/usr/bin/env node
// Render a holy-component stage (an HTML page exposing seek(t), DURATION, BPM, BARS, stageReady).
// Playwright is resolved from the CURRENT directory's node_modules (the project), not this script's.
//
//   node render.mjs stage.html --beats [--phase 0.45]   one still per beat + out/beats/sheet.png (row = bar)
//   node render.mjs stage.html --at 0,1.25,3            stills at given seconds -> out/stills/
//   node render.mjs stage.html --stateless              seek order must not change the picture
//   node render.mjs stage.html --loopcheck [--fps 60]   t=0 vs t=T and t=1/fps vs T+1/fps must be identical
//   node render.mjs stage.html --video [--fps 60] [--sub 4] [--workers 4] [--audio out/mix.wav] [--crf 12]
//
// Options: --out DIR (default ./out), --size 1440x1440 (default: page body size).
import { createRequire } from 'node:module';
import { execFileSync, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const require = createRequire(path.join(process.cwd(), 'noop.js'));
let chromium;
try { ({ chromium } = require('playwright')); }
catch { console.error('playwright not found in ./node_modules. Run: npm i -D playwright && npx playwright install chromium'); process.exit(1); }

const argv = process.argv.slice(2);
const html = argv.find(a => !a.startsWith('--') && a.endsWith('.html'));
const flag = n => argv.includes(`--${n}`);
const opt = (n, d) => { const i = argv.indexOf(`--${n}`); return i >= 0 && argv[i + 1] && !argv[i + 1].startsWith('--') ? argv[i + 1] : d; };
if (!html) { console.error('usage: node render.mjs stage.html --beats|--at|--stateless|--loopcheck|--video'); process.exit(1); }

const OUT = path.resolve(opt('out', 'out'));
const FPS = Number(opt('fps', 60)), SUB = Number(opt('sub', 4)), WORKERS = Number(opt('workers', 4));
const url = pathToFileURL(path.resolve(html)).href;

const ff = args => execFileSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', ...args], { stdio: 'inherit' });
const mkdir = d => { fs.rmSync(d, { recursive: true, force: true }); fs.mkdirSync(d, { recursive: true }); };

async function openPage(browser, size) {
  const page = await browser.newPage({ viewport: size, deviceScaleFactor: 1 });
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', e => errors.push(String(e)));
  await page.goto(url, { waitUntil: 'load' });
  await page.evaluate(() => window.stageReady);
  const fontOk = await page.evaluate(() => document.fonts.check('500 16px Geist'));
  if (!fontOk) console.warn('WARNING: Geist is not loaded; frames will use a fallback font.');
  page.errors = errors;
  return page;
}
async function shot(page, t, file) {
  await page.evaluate(tt => window.seek(tt), t);
  return page.screenshot({ path: file, type: 'png', animations: 'disabled', caret: 'hide' });
}
// PSNR between two images; "inf" means identical pixels.
const psnrText = (a, b) => ((spawnSync('ffmpeg', ['-hide_banner', '-i', a, '-i', b, '-lavfi', 'psnr', '-f', 'null', '-'], { encoding: 'utf8' }).stderr || '').match(/PSNR.*$/m) || ['PSNR ?'])[0];
const samePixels = (a, b) => /average:inf/.test(psnrText(a, b));

const browser = await chromium.launch();
try {
  const probe = await browser.newPage();
  await probe.goto(url, { waitUntil: 'load' });
  const meta = await probe.evaluate(() => ({ T: window.DURATION, bpm: window.BPM, bars: window.BARS,
    w: document.body.clientWidth, h: document.body.clientHeight, hasSeek: typeof window.seek === 'function' }));
  await probe.close();
  if (!meta.hasSeek || !meta.T) throw new Error('page must define window.seek and window.DURATION');
  const [sw, sh] = (opt('size') || `${meta.w}x${meta.h}`).split('x').map(Number);
  const size = { width: sw, height: sh };
  const beat = 60 / meta.bpm;
  console.log(`stage ${sw}x${sh}  T=${meta.T.toFixed(3)}s  ${meta.bpm} BPM  ${meta.bars} bars`);

  if (flag('beats')) {
    const dir = path.join(OUT, 'beats'); mkdir(dir);
    const page = await openPage(browser, size);
    const phase = Number(opt('phase', 0.45));     // fraction of a beat after the hit: the settled look
    const n = Math.round(meta.T / beat);
    for (let k = 0; k < n; k++) {
      const name = `${Math.floor(k / 4) + 1}-${(k % 4) + 1}.png`;
      await shot(page, (k + phase) * beat, path.join(dir, name));
      fs.copyFileSync(path.join(dir, name), path.join(dir, `seq_${String(k).padStart(3, '0')}.png`));
    }
    ff(['-framerate', '1', '-i', path.join(dir, 'seq_%03d.png'), '-vf', `scale=360:-1,pad=iw+8:ih+8:4:4:white,tile=4x${Math.ceil(n / 4)}`, '-frames:v', '1', path.join(dir, 'sheet.png')]);
    for (const f of fs.readdirSync(dir)) if (f.startsWith('seq_')) fs.rmSync(path.join(dir, f));
    console.log(`${n} beat frames (at +${phase} beat) -> ${dir}/<bar>-<beat>.png, sheet -> ${dir}/sheet.png (one row per bar)`);
    if (page.errors.length) console.log('page errors:\n  ' + [...new Set(page.errors)].join('\n  '));
  }

  if (opt('at')) {
    const dir = path.join(OUT, 'stills'); fs.mkdirSync(dir, { recursive: true });
    const page = await openPage(browser, size);
    for (const t of opt('at').split(',').map(Number)) await shot(page, t, path.join(dir, `t${t.toFixed(3)}.png`));
    console.log(`stills -> ${dir}`);
  }

  if (flag('stateless')) {
    const dir = path.join(OUT, 'checks'); fs.mkdirSync(dir, { recursive: true });
    const page = await openPage(browser, size);
    const t = meta.T * 0.37;
    await shot(page, t, path.join(dir, 'stateless-a.png'));
    for (const u of [meta.T * 0.9, 0.01, meta.T * 0.5]) await page.evaluate(x => window.seek(x), u);
    await shot(page, t, path.join(dir, 'stateless-b.png'));
    const ok = samePixels(path.join(dir, 'stateless-a.png'), path.join(dir, 'stateless-b.png'));
    console.log(ok ? 'stateless: PASS' : `stateless: FAIL (seek order changed the frame) ${psnrText(path.join(dir, 'stateless-a.png'), path.join(dir, 'stateless-b.png'))}`);
    if (!ok) process.exitCode = 1;
  }

  if (flag('loopcheck')) {
    const dir = path.join(OUT, 'checks'); fs.mkdirSync(dir, { recursive: true });
    const page = await openPage(browser, size);
    let ok = true;
    for (const [i, dt] of [0, 1 / FPS, 2 / FPS].entries()) {
      const a = path.join(dir, `loop-${i}-start.png`), b = path.join(dir, `loop-${i}-end.png`);
      await shot(page, dt, a); await shot(page, meta.T + dt, b);
      const same = samePixels(a, b); ok = ok && same;
      console.log(`  t=${dt.toFixed(4)} vs T+${dt.toFixed(4)}: ${same ? 'identical' : 'DIFFERENT ' + psnrText(a, b)}`);
    }
    console.log(ok ? 'loopcheck: PASS (position and speed match across the wrap)' : 'loopcheck: FAIL. Fix tracks whose last key != first, or non-periodic paths.');
    if (page.errors.length) console.log('page errors:\n  ' + [...new Set(page.errors)].join('\n  '));
    if (!ok) process.exitCode = 1;
  }

  if (flag('video')) {
    const frames = path.join(OUT, 'frames'); mkdir(frames);
    const N = Math.round(meta.T * FPS), total = N * SUB;
    const pages = await Promise.all(Array.from({ length: WORKERS }, () => openPage(browser, size)));
    const t0 = Date.now(); let done = 0;
    await Promise.all(pages.map(async (page, w) => {
      for (let i = w; i < total; i += WORKERS) {
        const k = Math.floor(i / SUB), j = i % SUB;
        // Subframes are centered on the frame time; times wrap into [0, T).
        let t = (k + (j + 0.5) / SUB - 0.5) / FPS;
        t = ((t % meta.T) + meta.T) % meta.T;
        await shot(page, t, path.join(frames, `${String(i).padStart(7, '0')}.png`));
        if (++done % 200 === 0) process.stdout.write(`\r  ${done}/${total} subframes  ${((Date.now() - t0) / 1000).toFixed(0)}s`);
      }
    }));
    console.log(`\r  ${total} subframes in ${((Date.now() - t0) / 1000).toFixed(0)}s`);
    const audio = opt('audio');
    const out = path.join(OUT, 'video.mp4');
    const vf = SUB > 1 ? `tmix=frames=${SUB},select='eq(mod(n\\,${SUB})\\,${SUB - 1})',setpts=N/(${FPS}*TB)` : 'null';
    ff(['-framerate', String(FPS * SUB), '-i', path.join(frames, '%07d.png'),
      ...(audio ? ['-i', audio] : []),
      '-vf', vf, '-r', String(FPS), '-c:v', 'libx264', '-preset', 'slow', '-crf', opt('crf', '12'),
      '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
      ...(audio ? ['-c:a', 'aac', '-b:a', '320k', '-t', meta.T.toFixed(4)] : []), out]);
    console.log(`video -> ${out}  (${N} frames @ ${FPS} fps, ${SUB} subframes each${audio ? ', with audio' : ''})`);
    const errs = [...new Set(pages.flatMap(p => p.errors))];
    if (errs.length) console.log('page errors:\n  ' + errs.join('\n  '));
    if (!flag('keep-frames')) fs.rmSync(frames, { recursive: true, force: true });
  }
} finally {
  await browser.close();
}
