# 服务器端 301 跳转（2026-12-07）

线上由 Cloudflare → Caddy 提供服务，`public/_redirects`（Netlify 格式）不生效；
`work/retired-pages.js` 的静态壳页只是 meta-refresh，不是真正的 301。本目录给 Caddy 一份真正的服务器端跳转。

| 文件 | 用途 |
|---|---|
| `rl_redirects.caddy` | Caddy 规则：88 条 301 + 2 条 410 + www→非 www |
| `redirect-map.tsv` | 同一份规则的表格版（可导入 Cloudflare Bulk Redirects） |
| `sitemap-urls-remove.txt` | 当前 `public/sitemap.xml` 里还应删掉的 37 个网址（23 个 `/schools/med/`、11 个 `/pages/*.html`、3 个并入 FAQ 的问答页） |

覆盖范围：`/schools/med/*` → `/medical-schools/*/letters-of-recommendation/`；`/schools/undergrad/*` → 新本科页；
`/pages/*.html`；博文 `.html`；`retired-pages.js` 里的 11 个退役页；3 个问答页 → FAQ。
**不**跳转 `how-long-should-a-recommendation-letter-be` 和 `difference-between-reference-letter-and-recommendation-letter`（已重写为正式页面）。

## 部署
1. 规则文件放到服务器，如 `/etc/caddy/rl_redirects.caddy`。
2. Caddyfile 顶部 `import /etc/caddy/rl_redirects.caddy`，站点块内 `import rl_redirects`。已有 www 站点块的话删掉本文件末尾那段。
3. `caddy validate --config /etc/caddy/Caddyfile` 通过后 `caddy reload`。
4. 让 `work/generate-sitemap.js` 跳过 `sitemap-urls-remove.txt` 里的网址，重新生成 sitemap。
5. Cloudflare 清缓存。

www 也可以改用 Cloudflare Redirect Rule：Hostname 等于 `www.recommendation-letters.com` →
`concat("https://recommendation-letters.com", http.request.uri.path)`，301，保留查询字符串。

## 验收
```bash
for u in https://www.recommendation-letters.com/ https://recommendation-letters.com/schools/med/harvard-medical-school/ https://recommendation-letters.com/free-recommendation-letter-template/ https://recommendation-letters.com/schools/undergrad/stanford/ https://recommendation-letters.com/_redirects; do curl -s -o /dev/null -w "%{http_code} %{redirect_url}  $u\n" "$u"; done
```
期望：前四个 `301` 并带新地址，最后一个 `410`。

## 判断说明
- 原 `_redirects` 把两个 `/pages/*word|google-docs.html` 跳到 `/about.html`（内容不相关，易被当软 404），这里改为跳首页。
- UNC 医学院在新结构里没有对应页面，老网址返回 410。
