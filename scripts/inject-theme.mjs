import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

// 视觉层注入：只往 <head> 末尾追加样式表与字体，不改任何正文、图片、链接。
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const dist = path.join(root, 'dist');
const themeDir = path.join(root, 'theme');

const MARKER = 'data-frenchfriespro-theme="redesign-2026"';

const FONTS = `  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600;9..144,700&family=Inter:wght@400;500;600;700&display=swap">
`;

const HEAD_BLOCK = `  <!-- ${MARKER} -->
${FONTS}  <link rel="stylesheet" href="/theme/site.css" ${MARKER}>
  <script src="/theme/theme.js" defer ${MARKER}></script>
  <meta name="theme-color" content="#0f3d2e">
`;

function walk(dir) {
  const out = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) out.push(...walk(full));
    else if (entry.isFile() && entry.name.endsWith('.html')) out.push(full);
  }
  return out;
}

if (!fs.existsSync(dist)) {
  console.error('inject-theme: dist/ 不存在，先执行 build');
  process.exit(1);
}

// 主题静态文件：/theme/* 原样拷贝到 dist/theme/*
if (fs.existsSync(themeDir)) {
  fs.cpSync(themeDir, path.join(dist, 'theme'), { recursive: true });
}

let injected = 0;
let skipped = 0;
for (const file of walk(dist)) {
  let html = fs.readFileSync(file, 'utf8');
  if (html.includes(MARKER)) { skipped += 1; continue; }
  const headEnd = html.indexOf('</head>');
  if (headEnd === -1) { skipped += 1; continue; }
  html = html.slice(0, headEnd) + HEAD_BLOCK + html.slice(headEnd);
  // 自动生成的 404 页加一个作用域类，便于视觉层排版（不涉及任何原站内容）
  if (path.basename(file) === '404.html' && !html.includes('page-404')) {
    html = html.replace('<body', '<body class="page-404"');
  }
  fs.writeFileSync(file, html);
  injected += 1;
}

console.log(`Theme injection: ${injected} pages updated, ${skipped} skipped.`);
