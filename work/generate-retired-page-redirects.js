// Replace retired pages with redirect stubs and point internal links at their targets.
// Run after any page generator, then run generate-sitemap.js.
const fs = require("fs");
const path = require("path");
const { retiredPages } = require("./retired-pages");
const redirectStub = require("./redirect-stub");

const publicDir = path.join(__dirname, "..", "public");
const isStub = (html) => html.includes('http-equiv="refresh"');

// 1. Stubs
for (const [slug, target] of Object.entries(retiredPages)) {
  const label0 = target === "/" ? "Letter of Recommendation Template" : "Recommendation letter template";
  // A key ending in .html names a legacy flat file (e.g. pages/x.html): stub that file only
  if (slug.endsWith(".html")) {
    fs.mkdirSync(path.dirname(path.join(publicDir, slug)), { recursive: true });
    fs.writeFileSync(path.join(publicDir, slug), redirectStub(target, label0));
    continue;
  }
  const dir = path.join(publicDir, slug);
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, "index.html"), redirectStub(target, label0));
  // Legacy flat copy (e.g. blog/<slug>.html) gets the same stub
  if (fs.existsSync(path.join(publicDir, `${slug}.html`))) {
    fs.writeFileSync(path.join(publicDir, `${slug}.html`), redirectStub(target, label0));
  }
}

// 2. Internal links
const reEsc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const byLength = (a, b) => b.length - a.length;
const dirKeys = Object.keys(retiredPages).filter((k) => !k.endsWith(".html"));
const htmlKeys = Object.keys(retiredPages).filter((k) => k.endsWith(".html"));
const PREFIX = `(?:(?:\\.\\./)+|\\./|/|https://recommendation-letters\\.com/)`;
// dir keys match "<slug>/" and "<slug>.html"; .html keys match only themselves
const alts = [
  ...dirKeys.sort(byLength).map((k) => `${reEsc(k)}(?:/|\\.html)`),
  ...htmlKeys.sort(byLength).map(reEsc),
].join("|");
const hrefRe = new RegExp(`href="${PREFIX}(${alts})"`, "g");
const targetFor = (matched) => retiredPages[matched] ?? retiredPages[matched.replace(/(?:\/|\.html)$/, "")];
const anchorLineRe = /^[ \t]*<a href="([^"]*)"[^>]*>[^<]*<\/a>[ \t]*$/;

let files = 0, dropped = 0;
function rewriteLinks(html, pageUrl) {
  // Within a run of one-anchor lines (a menu, footer or related-links list), keep only the
  // first link to each URL, so merged pages don't leave two links to the same target.
  const resolve = (href) => {
    try { return new URL(href, pageUrl).pathname.replace(/index\.html$/, ""); } catch { return href; }
  };
  const lines = html.split("\n");
  const out = [];
  let seen = new Set();
  for (const line of lines) {
    const m = line.match(anchorLineRe);
    if (!m) { seen = new Set(); out.push(line.replace(hrefRe, (_, x) => `href="${targetFor(x)}"`)); continue; }
    const fixed = line.replace(hrefRe, (_, x) => `href="${targetFor(x)}"`);
    const href = fixed.match(anchorLineRe)[1];
    if (!href.startsWith("#") && !href.includes("?")) {
      const key = resolve(href);
      if (seen.has(key)) { dropped++; continue; }
      seen.add(key);
    }
    out.push(fixed);
  }
  return out.join("\n");
}

function walk(dir) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) walk(p);
    else if (e.name.endsWith(".html")) {
      const html = fs.readFileSync(p, "utf8");
      if (isStub(html)) continue;
      const rel = path.relative(publicDir, p).split(path.sep).join("/");
      const out = rewriteLinks(html, "https://recommendation-letters.com/" + rel);
      if (out !== html) { fs.writeFileSync(p, out); files++; }
    }
  }
}
walk(publicDir);
console.log(`${Object.keys(retiredPages).length} stubs; ${files} files updated, ${dropped} duplicate links dropped`);
