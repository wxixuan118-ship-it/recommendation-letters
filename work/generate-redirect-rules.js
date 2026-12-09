// Build the server's old-URL rules from one map.
//
//   seo-fix/redirect-map.tsv   every old URL: new URL + 301, or no new URL + 410
//   work/retired-pages.js      pages merged by the generators (added to the map as 301s)
//
// Writes seo-fix/redirect-map.tsv back (sorted, chains resolved, retired pages included;
// generate-sitemap.js reads it to keep old URLs out of the sitemap), seo-fix/rl_redirects.caddy
// (real 301/410s when the site runs as a container) and, for static hosting, an instant
// redirect page in public/ at every 301 URL. Fails if a target is missing from public/ or is
// itself old.
// Run after generate-retired-page-redirects.js, before generate-sitemap.js.
const fs = require("fs");
const path = require("path");
const { retiredPages } = require("./retired-pages");

const BASE = "https://recommendation-letters.com";
const root = path.join(__dirname, "..");
const publicDir = path.join(root, "public");
const mapPath = path.join(root, "seo-fix", "redirect-map.tsv");
const caddyPath = path.join(root, "seo-fix", "rl_redirects.caddy");
const HEADER = "旧网址\t新网址\t状态码\t原因";
// Redirect pages written into public/ for every 301 (see writeStubs below) carry this marker.
const STUB_MARK = "<!-- rl-redirect-stub:";
const fileFor = (p) => (p.endsWith("/") ? path.join(publicDir, p, "index.html") : path.join(publicDir, p));
const isRedirectStub = (file) => fs.readFileSync(file, "utf8").includes(STUB_MARK);

const rows = new Map(); // old path -> { to, code, why }
const lines = fs.existsSync(mapPath) ? fs.readFileSync(mapPath, "utf8").split("\n").slice(1) : [];
for (const line of lines.filter((l) => l.trim())) {
  const [from, to, code, why = ""] = line.split("\t");
  rows.set(from.replace(BASE, ""), { to: to.replace(BASE, ""), code, why });
}

const errors = [];
const retired = Object.entries(retiredPages).map(([key, to]) => [key.endsWith(".html") ? `/${key}` : `/${key}/`, to]);
for (const [from, to] of retired) {
  if (!rows.has(from)) rows.set(from, { to, code: "301", why: "并入其他页面（retired-pages.js）" });
}
// Where both files list a URL, they must end at the same live page (retired-pages.js wins).
const finalOf = (p) => { const seen = new Set(); while (rows.get(p)?.code === "301" && !seen.has(p)) { seen.add(p); p = rows.get(p).to; } return p; };
for (const [from, to] of retired) {
  const r = rows.get(from);
  if (r.code !== "301") r.code = "301";
  if (r.to !== to && finalOf(r.to) !== finalOf(to)) {
    errors.push(`${from}: redirect-map.tsv says ${r.to}, retired-pages.js says ${to}`);
  }
  r.to = to;
}

// Resolve chains so every old URL redirects once, straight to a live page.
for (const [from, r] of rows) {
  if (r.code !== "301") continue;
  const seen = new Set([from]);
  while (rows.has(r.to) && rows.get(r.to).code === "301") {
    if (seen.has(r.to)) { errors.push(`redirect loop at ${from}`); break; }
    seen.add(r.to);
    r.to = rows.get(r.to).to;
  }
  if (rows.has(r.to)) errors.push(`${from} -> ${r.to}, which returns ${rows.get(r.to).code}`);
  const file = r.to.endsWith("/") ? path.join(publicDir, r.to, "index.html") : path.join(publicDir, r.to);
  if (!fs.existsSync(file)) errors.push(`${from} -> ${r.to}, which is not in public/`);
}
for (const [from, r] of rows) {
  const file = fileFor(from);
  if (fs.existsSync(file) && !isRedirectStub(file)) errors.push(`${from} is listed as old but still exists in public/`);
  if (r.code !== "301" && r.code !== "410") errors.push(`${from}: unknown status ${r.code}`);
}
if (errors.length) {
  console.error(errors.join("\n"));
  process.exit(1);
}

const sorted = [...rows.entries()].sort(([a], [b]) => a.localeCompare(b));
fs.writeFileSync(mapPath, [HEADER, ...sorted.map(([from, r]) =>
  [BASE + from, r.code === "301" ? BASE + r.to : "", r.code, r.why].join("\t"))].join("\n") + "\n");

const moved = sorted.filter(([, r]) => r.code === "301");
const gone = sorted.filter(([, r]) => r.code === "410").map(([from]) => from);
const width = Math.max(...moved.map(([from]) => from.length)) + 2;
const caddy = `# ===== recommendation-letters.com 旧网址规则（由 work/generate-redirect-rules.js 生成，不要手改）=====
# 数据来源：seo-fix/redirect-map.tsv + work/retired-pages.js
# ${moved.length} 个旧网址 301 到对应的新页面；${gone.length} 个没有对应新页的网址返回 410。
# 用法：网站容器（仓库根目录的 Dockerfile + deploy/Caddyfile）已经导入这个文件，推送到 main 就生效。
#       自己的 Caddy 服务器：Caddyfile 最顶部写 \`import /etc/caddy/rl_redirects.caddy\`，
#       再在站点块里写一行 \`import rl_redirects\`。
# 规则只命中精确路径；route 块里按书写顺序执行，都在 file_server 之前。

(rl_redirects) {
	map {path} {rl_target} {
${moved.map(([from, r]) => `\t\t${from.padEnd(width)}${r.to}`).join("\n")}
		default ""
	}
	@rl_www_moved {
		host www.recommendation-letters.com
		expression \`{rl_target} != ""\`
	}
	@rl_www host www.recommendation-letters.com
	@rl_moved expression \`{rl_target} != ""\`
	# 已删除、没有对应新页的网址：410 告诉搜索引擎永久移除
	@rl_gone path ${gone.join(" ")}
	@rl_index_html path /index.html

	route {
		# www → 非 www；www 上的旧网址直接跳到最终页面，不经过两次跳转
		redir @rl_www_moved https://recommendation-letters.com{rl_target} permanent
		redir @rl_www https://recommendation-letters.com{uri} permanent
		redir @rl_moved {rl_target} permanent
		respond @rl_gone 410
		# 首页规范化：/index.html → /（站内已不再链接 /index.html）
		redir @rl_index_html / permanent
	}
}
`;
fs.writeFileSync(caddyPath, caddy);

// Static hosting (AnySites "Static" projects) can't send a 301, so every moved URL also gets a
// page that refreshes instantly to its new home and names it as canonical. Google treats an
// instant meta refresh as a permanent redirect. On a host that runs rl_redirects.caddy the real
// 301 answers first and these pages are never served. 410 URLs get no page (they stay 404).
const escapeHtml = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const titleOf = (p) => (fs.readFileSync(fileFor(p), "utf8").match(/<title>([^<]*)<\/title>/) || [, ""])[1].trim();
const stubFor = (to) => {
  const url = BASE + to;
  const title = titleOf(to) || "Page moved";
  return `<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    ${STUB_MARK} written by work/generate-redirect-rules.js from seo-fix/redirect-map.tsv, do not edit -->
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>${title}</title>
    <link rel="canonical" href="${escapeHtml(url)}" />
    <meta http-equiv="refresh" content="0; url=${escapeHtml(to)}" />
  </head>
  <body>
    <p>This page has moved to <a href="${escapeHtml(to)}">${title}</a>.</p>
  </body>
</html>
`;
};
const wanted = new Set(moved.map(([from]) => fileFor(from)));
let stale = 0;
(function sweep(dir) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) { sweep(p); if (fs.readdirSync(p).length === 0) fs.rmdirSync(p); }
    else if (e.name.endsWith(".html") && !wanted.has(p) && isRedirectStub(p)) { fs.unlinkSync(p); stale++; }
  }
})(publicDir);
for (const [from, r] of moved) {
  const file = fileFor(from);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, stubFor(r.to));
}

console.log(`redirect rules: ${moved.length} x 301, ${gone.length} x 410 -> seo-fix/rl_redirects.caddy; ` +
  `${moved.length} redirect pages in public/${stale ? `, ${stale} stale removed` : ""}`);
