#!/usr/bin/env node
import fs from 'node:fs';
import katex from 'katex';

const file = process.argv[2];
if (!file) {
  console.error('usage: node validate_katex.mjs <note.md>');
  process.exit(2);
}

const text = fs.readFileSync(file, 'utf8');
const errors = [];
let display = 0;
let inline = 0;

for (const m of text.matchAll(/\$\$([\s\S]*?)\$\$/g)) {
  display++;
  const tex = m[1].trim();
  try {
    katex.renderToString(tex, { displayMode: true, throwOnError: true, strict: 'ignore', trust: true });
  } catch (err) {
    errors.push({ type: 'display', line: text.slice(0, m.index).split('\n').length, message: err.message, tex: tex.slice(0, 300) });
  }
}

const stripped = text.replace(/\$\$[\s\S]*?\$\$/g, '');
for (const m of stripped.matchAll(/(?<!\$)\$(?!\$)([^$\n]+?)\$(?!\$)/g)) {
  inline++;
  const tex = m[1].trim();
  if (!tex) continue;
  try {
    katex.renderToString(tex, { displayMode: false, throwOnError: true, strict: 'ignore', trust: true });
  } catch (err) {
    errors.push({ type: 'inline', line: stripped.slice(0, m.index).split('\n').length, message: err.message, tex });
  }
}

console.log(`display=${display} inline=${inline} errors=${errors.length}`);
for (const e of errors) {
  console.log(`\n[${e.type}] line ${e.line}: ${e.message}\n  ${e.tex}`);
}
process.exitCode = errors.length ? 1 : 0;
