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
  const dir = path.join(publicDir, slug);
  fs.mkdirSync(dir, { recursive: true });
  const label = target === "/" ? "Letter of Recommendation Template" : "Recommendation letter template";
  fs.writeFileSync(path.join(dir, "index.html"), redirectStub(target, label));
  // Legacy flat copy (e.g. blog/<slug>.html) gets the same stub
  if (fs.existsSync(path.join(publicDir, `${slug}.html`))) {
    fs.writeFileSync(path.join(publicDir, `${slug}.html`), redirectStub(target, label));
  }
}

// 2. Internal links
const slugAlt = Object.keys(retiredPages).sort((a, b) => b.length - a.length).join("|");
const PREFIX = `(?:(?:\\.\\./)+|\\./|/|https://recommendation-letters\\.com/)`;
const hrefRe = new RegExp(`href="${PREFIX}(${slugAlt})(?:/|\\.html)"`, "g");
const anchorLineRe = /^[ \t]*<a href="([^"]*)"[^>]*>[^<]*<\/a>[ \t]*$/;
const homeHref = new RegExp(`^(?:/|\\./|(?:\\.\\./)+|https://recommendation-letters\\.com/)$`);

let files = 0, dropped = 0;
function rewriteLinks(html) {
  // Within a run of one-anchor lines (a menu or related-links list), keep only the first
  // link to the homepage, so several merged pages don't leave identical links to "/".
  const lines = html.split("\n");
  const out = [];
  let homeSeenInRun = false;
  for (const line of lines) {
    const m = line.match(anchorLineRe);
    if (!m) { homeSeenInRun = false; out.push(line.replace(hrefRe, (_, slug) => `href="${retiredPages[slug]}"`)); continue; }
    const fixed = line.replace(hrefRe, (_, slug) => `href="${retiredPages[slug]}"`);
    const href = fixed.match(anchorLineRe)[1];
    if (homeHref.test(href)) {
      if (homeSeenInRun) { dropped++; continue; }
      homeSeenInRun = true;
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
      const out = rewriteLinks(html);
      if (out !== html) { fs.writeFileSync(p, out); files++; }
    }
  }
}
walk(publicDir);
console.log(`${Object.keys(retiredPages).length} stubs; ${files} files updated, ${dropped} duplicate home links dropped`);
