import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

// 校验视觉层只注入了 <head> 资源，正文与原 HTML 逐字节一致。
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const dist = path.join(root, 'dist');
const htmlDir = path.join(root, 'src/html');
const publicDir = path.join(root, 'public');
const pages = JSON.parse(fs.readFileSync(path.join(root, 'src/data/pages.json'), 'utf8'));

const INJECTED = /  <!-- data-frenchfriespro-theme="redesign-2026" -->[\s\S]*?<meta name="theme-color" content="#0f3d2e">\n?/;
const sha = (s) => crypto.createHash('sha256').update(s).digest('hex');

let ok = 0;
const bad = [];
for (const page of pages) {
  const decoded = decodeURIComponent(page.path);
  const rel = decoded.replace(/^\/+/, '');
  const target = decoded.endsWith('/')
    ? path.join(dist, rel, 'index.html')
    : path.join(dist, `${rel}.html`);
  if (!fs.existsSync(target)) { bad.push([page.path, 'dist missing']); continue; }
  const rendered = fs.readFileSync(target, 'utf8').replace(INJECTED, '');
  const source = fs.readFileSync(path.join(htmlDir, page.file), 'utf8');
  if (sha(rendered) === sha(source)) ok += 1;
  else bad.push([page.path, 'content differs']);
}

// 纯跳转页来自 public/，同样校验
function walk(dir, out = []) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const f = path.join(dir, e.name);
    if (e.isDirectory()) walk(f, out);
    else if (e.name.endsWith('.html')) out.push(f);
  }
  return out;
}
let publicOk = 0;
for (const srcFile of walk(publicDir)) {
  const rel = path.relative(publicDir, srcFile);
  const target = path.join(dist, rel);
  if (!fs.existsSync(target)) continue;
  const rendered = fs.readFileSync(target, 'utf8').replace(INJECTED, '');
  if (sha(rendered) === sha(fs.readFileSync(srcFile, 'utf8'))) publicOk += 1;
  else bad.push([rel, 'public content differs']);
}

console.log(`manifest pages: ${ok}/${pages.length} 内容一致`);
console.log(`public pages: ${publicOk} 内容一致`);
if (bad.length) {
  console.log('不一致：');
  for (const [p, why] of bad.slice(0, 20)) console.log(' -', p, why);
  process.exitCode = 1;
} else {
  console.log('全部页面正文与原文件逐字节一致 ✅');
}
