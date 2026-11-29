#!/usr/bin/env node
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import MarkdownIt from 'markdown-it';
import markdownItKatex from 'markdown-it-katex';
import { chromium } from 'playwright-core';

function arg(name, fallback) {
  const i = process.argv.indexOf(name);
  return i >= 0 ? process.argv[i + 1] : fallback;
}

const mdPath = process.argv[2];
if (!mdPath || mdPath.startsWith('-')) {
  console.error('usage: node measure_overflow.mjs <note.md> [--widths 600,560,520] [--edge <path>]');
  process.exit(2);
}

const widths = (arg('--widths', '600,560,520') || '600,560,520').split(',').map((x) => Number(x.trim()));
const edgeCandidates = [
  process.env.EDGE_PATH,
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium'
].filter(Boolean);
const executablePath = arg('--edge', edgeCandidates.find((p) => { try { return fs.existsSync(p); } catch { return false; } }));
if (!executablePath) {
  console.error('No Edge/Chrome found. Pass --edge <path> or set EDGE_PATH.');
  process.exit(2);
}

const md = new MarkdownIt({ html: true, linkify: true }).use(markdownItKatex, { throwOnError: false, errorColor: '#cc0000' });
let src = fs.readFileSync(mdPath, 'utf8').replace(/^---[\s\S]*?\n---\n/, '');
const body = md.render(src);
const htmlPath = path.join(os.tmpdir(), `scanned-math-pdf-${process.pid}.html`);
const here = path.dirname(fileURLToPath(import.meta.url));
const katexCss = path.join(here, '..', 'node_modules', 'katex', 'dist', 'katex.min.css').replace(/\\/g, '/');
const html = `<!doctype html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="file:///${katexCss}">
<style>
html,body{margin:0;padding:0}
body{width:600px;padding:24px;box-sizing:border-box;font:16px/1.65 "Microsoft YaHei","Segoe UI",sans-serif}
.katex-display{overflow-x:auto;overflow-y:hidden}
img{max-width:100%}
pre{overflow-x:auto}
</style></head><body>${body}</body></html>`;
fs.writeFileSync(htmlPath, html, 'utf8');

const browser = await chromium.launch({ executablePath, headless: true });
const page = await browser.newPage({ viewport: { width: 1200, height: 900 } });
await page.goto('file:///' + htmlPath.replace(/\\/g, '/'));

let failed = false;
for (const width of widths) {
  await page.evaluate((w) => { document.body.style.width = `${w}px`; }, width);
  await page.waitForTimeout(200);
  const data = await page.evaluate(() => {
    const out = [];
    document.querySelectorAll('.katex-display').forEach((el, i) => {
      const text = el.textContent || '';
      const tag = (text.match(/\((\d+(?:\.\d+)?)\)/) || [])[1] || null;
      out.push({ i, tag, sw: el.scrollWidth, cw: el.clientWidth, text: text.slice(0, 70) });
    });
    return { body: document.body.scrollWidth, client: document.body.clientWidth, equations: out };
  });
  const bad = data.equations.filter((e) => e.sw - e.cw > 2);
  console.log(`width=${width} body=${data.body}/${data.client} overflowing=${bad.length}`);
  for (const e of bad) {
    failed = true;
    console.log(`  [${e.tag || e.i}] +${e.sw - e.cw}px ${e.text}`);
  }
}

await browser.close();
fs.unlinkSync(htmlPath);
process.exitCode = failed ? 1 : 0;
