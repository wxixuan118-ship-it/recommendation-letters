const fs = require("fs");
const path = require("path");

const BASE_URL = "https://recommendation-letters.com";
const publicDir = path.join(__dirname, "..", "public");
const outputPath = path.join(publicDir, "sitemap.xml");

// Files/dirs to skip
const SKIP_FILES = new Set([
  "sitemap.xml", "robots.txt", "styles.css", "app.js", "template-page.js",
  "letter-of-recommendation-template-prd.md",
]);
const SKIP_DIRS = new Set(["pages"]);

const urls = [];

// <lastmod> comes from the page's own JSON-LD dateModified (set from each source file's
// `updated:` date), so it only moves when the content does. Pages without one get no lastmod.
function lastmodOf(file) {
  if (!fs.existsSync(file)) return null;
  const m = fs.readFileSync(file, "utf8").match(/"dateModified":\s*"(\d{4}-\d{2}-\d{2})/);
  return m ? m[1] : null;
}

// 1. Root index.html → /
urls.push({ loc: `${BASE_URL}/`, priority: "1.0", changefreq: "weekly",
  lastmod: lastmodOf(path.join(publicDir, "index.html")) });

// 2. Top-level .html files (skip index.html, skip files in SKIP_FILES)
const topLevel = fs.readdirSync(publicDir).filter(
  (f) => f.endsWith(".html") && f !== "index.html" && !SKIP_FILES.has(f)
);
for (const f of topLevel) {
  const slug = f; // e.g. blog.html
  urls.push({ loc: `${BASE_URL}/${slug}`, priority: "0.7", changefreq: "monthly",
    lastmod: lastmodOf(path.join(publicDir, f)) });
}

// 3. /pages/ directory — .html files
const pagesDir = path.join(publicDir, "pages");
if (fs.existsSync(pagesDir)) {
  for (const f of fs.readdirSync(pagesDir).filter((f) => f.endsWith(".html"))) {
    urls.push({ loc: `${BASE_URL}/pages/${f}`, priority: "0.5", changefreq: "yearly" });
  }
}

// 4. Walk subdirectories looking for index.html → pretty URL
function walkDir(dir, relBase) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (!entry.isDirectory()) continue;
    if (SKIP_DIRS.has(entry.name)) continue;
    const fullPath = path.join(dir, entry.name);
    const relPath = relBase ? `${relBase}/${entry.name}` : entry.name;
    const indexPath = path.join(fullPath, "index.html");
    const isRedirectStub = fs.existsSync(indexPath) &&
      fs.readFileSync(indexPath, "utf8").includes('http-equiv="refresh"');
    if (fs.existsSync(indexPath) && !isRedirectStub) {
      // Assign priority by section
      let priority = "0.6";
      let changefreq = "monthly";
      if (relPath.startsWith("medical-schools/") || relPath.startsWith("schools/")) {
        priority = "0.8";
      } else if (relPath.startsWith("blog/")) {
        priority = "0.7";
      } else if (relPath === "recommendation-letter-faq") {
        priority = "0.7";
      }
      urls.push({ loc: `${BASE_URL}/${relPath}/`, priority, changefreq, lastmod: lastmodOf(indexPath) });
    }
    // Recurse
    walkDir(fullPath, relPath);
  }
}

walkDir(publicDir, "");

// 5. Drop URLs that are 301/410'd at the edge (seo-fix/redirect-map.tsv is the
//    single source of truth). A redirected URL in the sitemap wastes crawl budget
//    and sends Google conflicting signals.
const redirectMapPath = path.join(__dirname, "..", "seo-fix", "redirect-map.tsv");
const redirected = new Set(
  fs.existsSync(redirectMapPath)
    ? fs.readFileSync(redirectMapPath, "utf8").split("\n").slice(1)
        .map((line) => line.split("\t")[0].trim()).filter(Boolean)
    : []
);
const dropped = [];
for (let i = urls.length - 1; i >= 0; i--) {
  if (redirected.has(urls[i].loc)) dropped.push(urls.splice(i, 1)[0].loc);
}

// Build XML
const urlEntries = urls.map(
  ({ loc, priority, changefreq, lastmod }) =>
    `  <url>\n    <loc>${loc}</loc>\n` +
    (lastmod ? `    <lastmod>${lastmod}</lastmod>\n` : "") +
    `    <changefreq>${changefreq}</changefreq>\n    <priority>${priority}</priority>\n  </url>`
).join("\n");

const xml = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${urlEntries}
</urlset>
`;

fs.writeFileSync(outputPath, xml);
console.log(`Sitemap generated: ${urls.length} URLs → ${outputPath}`);
console.log(`  skipped ${dropped.length} redirected URLs (seo-fix/redirect-map.tsv)`);

// Summary by section
const sections = {};
for (const { loc } of urls) {
  const u = loc.replace(BASE_URL + "/", "");
  const section = u.split("/")[0] || "home";
  sections[section] = (sections[section] || 0) + 1;
}
for (const [s, count] of Object.entries(sections).sort((a, b) => b[1] - a[1])) {
  console.log(`  ${s}: ${count}`);
}
