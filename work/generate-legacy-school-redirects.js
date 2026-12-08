// Removes the retired /schools/undergrad/ and /schools/med/ folders. Their URLs now
// return 410 Gone (seo-fix/rl_410.caddy); the current pages live at
// /schools/<slug>-letters-of-recommendation/ and /medical-schools/<slug>/letters-of-recommendation/.
// Only redirect stubs are deleted; any real page found there is left alone and reported.
const fs = require("fs");
const path = require("path");

const isStub = (html) => html.includes('http-equiv="refresh"');
for (const sub of ["undergrad", "med"]) {
  const root = path.join(__dirname, "..", "public", "schools", sub);
  if (!fs.existsSync(root)) continue;
  let removed = 0;
  const walk = (dir) => {
    for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
      const p = path.join(dir, e.name);
      if (e.isDirectory()) { walk(p); if (fs.readdirSync(p).length === 0) fs.rmdirSync(p); continue; }
      if (e.name.endsWith(".html") && isStub(fs.readFileSync(p, "utf8"))) { fs.unlinkSync(p); removed++; }
      else console.log(`kept (not a stub): ${path.relative(root, p)}`);
    }
  };
  walk(root);
  if (fs.readdirSync(root).length === 0) fs.rmdirSync(root);
  console.log(`schools/${sub}: removed ${removed} stub pages`);
}
