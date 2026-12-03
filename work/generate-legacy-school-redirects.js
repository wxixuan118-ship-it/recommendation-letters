// Writes static redirect stubs for retired /schools/undergrad/<name>/ URLs.
// The live host (Caddy behind Cloudflare) ignores _redirects, so each old URL
// gets an instant meta refresh + canonical pointing at the current school page.
const fs = require("fs");
const path = require("path");
const { undergradSchools } = require("./school-data");

const BASE_URL = "https://recommendation-letters.com";
const outRoot = path.join(__dirname, "..", "public", "schools", "undergrad");
const slugify = s => s.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");

const stub = (target, name) => `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>${name} Letters of Recommendation</title>
<link rel="canonical" href="${BASE_URL}${target}">
<meta http-equiv="refresh" content="0; url=${target}">
<script>location.replace(${JSON.stringify(target)});</script>
</head>
<body>
<p>This page has moved to <a href="${target}">${name} Letters of Recommendation</a>.</p>
</body>
</html>
`;

let count = 0;
for (const s of undergradSchools) {
  const target = `/schools/${s.slug}-letters-of-recommendation/`;
  for (const old of new Set([slugify(s.name), s.slug])) {
    const dir = path.join(outRoot, old);
    fs.mkdirSync(dir, { recursive: true });
    fs.writeFileSync(path.join(dir, "index.html"), stub(target, s.name));
    count++;
  }
}

// Hub for /schools/undergrad/ itself
fs.writeFileSync(path.join(outRoot, "index.html"), stub("/schools/", "College"));
console.log(`Wrote ${count} school stubs + hub to ${outRoot}`);
