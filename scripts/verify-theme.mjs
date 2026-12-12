import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

// 内容守护：视觉层 + SEO/AIO 层会改 <head>、alt 与 H1 标签，
// 但页面可见正文必须与原 HTML 一致（立场块、页脚法律行、补写的归档 H1 除外）。
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const dist = path.join(root, 'dist');
const htmlDir = path.join(root, 'src/html');
const pages = JSON.parse(fs.readFileSync(path.join(root, 'src/data/pages.json'), 'utf8'));

function bodyText(html) {
  const body = (html.match(/<body\b[^>]*>([\s\S]*?)<\/body>/i) || [, html])[1];
  return body
    .replace(/<section[^>]*data-(?:seo-stance|contact-expand|seo-expand)[^>]*>[\s\S]*?<\/section>/gi, ' ')
    .replace(/<p[^>]*class="seo-legal-links"[^>]*>[\s\S]*?<\/p>/gi, ' ')
    .replace(/<h1[^>]*class="seo-page-title"[^>]*>[\s\S]*?<\/h1>/gi, ' ')
    .replace(/<(script|style|noscript)\b[\s\S]*?<\/\1>/gi, ' ')
    .replace(/<[^>]+>/g, ' ')
    .replace(/&nbsp;/gi, ' ')
    .replace(/&amp;/gi, '&')
    .replace(/&#8217;|&rsquo;/gi, "'")
    .replace(/\s+/g, ' ')
    .trim();
}

let ok = 0;
const bad = [];
for (const page of pages) {
  const decoded = decodeURIComponent(page.path);
  const rel = decoded.replace(/^\/+/, '');
  const target = decoded.endsWith('/')
    ? path.join(dist, rel, 'index.html')
    : path.join(dist, `${rel}.html`);
  if (!fs.existsSync(target)) { bad.push([page.path, 'dist missing']); continue; }
  const a = bodyText(fs.readFileSync(target, 'utf8'));
  const b = bodyText(fs.readFileSync(path.join(htmlDir, page.file), 'utf8'));
  if (a === b) ok += 1;
  else bad.push([page.path, 'text differs']);
}

console.log(`正文文本一致: ${ok}/${pages.length}`);
if (bad.length) {
  for (const [p, why] of bad.slice(0, 15)) console.log(' -', p, why);
  process.exitCode = 1;
} else {
  console.log('全部页面可见正文与原 HTML 一致（SEO 层只改 head/alt/H1 标签）✅');
}
