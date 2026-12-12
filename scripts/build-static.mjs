import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const dist = path.join(root, 'dist');
const htmlDir = path.join(root, 'src/html');
const publicDir = path.join(root, 'public');
const pages = JSON.parse(fs.readFileSync(path.join(root, 'src/data/pages.json'), 'utf8'));

const firstUrl = pages.find((page) => page.url || page.source);
const base = new URL(firstUrl?.url || firstUrl?.source || 'https://example.invalid').origin;

fs.rmSync(dist, { recursive: true, force: true });
fs.mkdirSync(dist, { recursive: true });

let written = 0;
const sitemapUrls = [];
for (const page of pages) {
  const decodedPath = decodeURIComponent(page.path);
  const relative = decodedPath.replace(/^\/+/, '');
  const target = decodedPath.endsWith('/')
    ? path.join(dist, relative, 'index.html')
    : path.join(dist, `${relative}.html`);
  if (target !== dist && !target.startsWith(dist + path.sep)) {
    throw new Error(`Unsafe page path: ${page.path}`);
  }
  fs.mkdirSync(path.dirname(target), { recursive: true });
  fs.copyFileSync(path.join(htmlDir, page.file), target);
  written += 1;
  if (page.path !== '/404/') sitemapUrls.push(page.url || page.source || `${base}${page.path}`);
}

// Copy mirrored assets, headers, redirects and robots.txt.
fs.cpSync(publicDir, dist, { recursive: true });

const urls = sitemapUrls.map((url) => `  <url><loc>${url}</loc></url>`).join('\n');
const sitemap = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls}\n</urlset>\n`;
fs.writeFileSync(path.join(dist, 'sitemap-0.xml'), sitemap);
const index = `<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><sitemap><loc>${base}/sitemap-0.xml</loc></sitemap></sitemapindex>\n`;
fs.writeFileSync(path.join(dist, 'sitemap-index.xml'), index);
fs.writeFileSync(path.join(dist, 'sitemap_index.xml'), index);

if (!fs.existsSync(path.join(dist, '404.html'))) {
  fs.writeFileSync(
    path.join(dist, '404.html'),
    `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Page not found</title></head><body><main><h1>Page not found</h1><p>The requested page is not part of this static archive.</p><p><a href="/">Return to the home page</a></p></main></body></html>\n`,
  );
}

console.log(`Static export complete: ${written} HTML pages, ${pages.length} manifest entries.`);
