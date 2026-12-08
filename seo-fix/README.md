# 旧网址统一返回 410（2026-12-08）

不再做 301 跳转。所有已删除或已并入其他页面的旧网址，统一返回 **410 Gone**，告诉搜索引擎这些网址已永久删除。
这些网址对应的文件已经从 `public/` 删掉，所以在下面的规则生效之前，它们返回 **404**。Google 对 404 和 410 的处理基本相同，410 只是让网址从索引里消失得更快一点。

| 文件 | 用途 |
|---|---|
| `rl_410.caddy` | Caddy 规则：129 个旧网址返回 410，外加 www → 非 www、`/index.html` → `/` |
| `gone-urls.txt` | 这 129 个网址的完整列表 |

## 包含哪些网址（129 个）

- 88 个旧学校页：`/schools/undergrad/…`（65 个）和 `/schools/med/…`（23 个），包括两个旧总览页
- 11 个 `/pages/*.html`
- 10 个博客网址：4 篇并入其他页面的博文（各有目录版和 `.html` 版），以及另外 2 篇博文的 `.html` 旧副本
- 18 个并入其他页面的根目录页面（模板重复页、3 个问答页等）
- `/partners.html`（已删除）和 `/_redirects`（Netlify 配置文件，这里不起作用）

现在的 sitemap 里不包含这些网址。站内也已经没有链接指向它们。

## 在 Caddy 上部署（推荐，任何 Cloudflare 套餐都可以）

1. 把 `rl_410.caddy` 放到服务器上，例如 `/etc/caddy/rl_410.caddy`。
2. 在 Caddyfile 最顶部（所有站点块之外）加一行 `import /etc/caddy/rl_410.caddy`，再在 `recommendation-letters.com { … }` 站点块里加一行 `import rl_410`。
   如果 www 已经由 Cloudflare 或别的站点块处理，删掉文件末尾的 www 那一段。
3. `caddy validate --config /etc/caddy/Caddyfile` 通过后执行 `caddy reload`。
4. 在 Cloudflare 清一下缓存。

## 只用 Cloudflare 的话

WAF 自定义规则的拦截响应可以设成 410，但这需要 **Pro 及以上套餐**。免费套餐的拦截只会返回 403，不适合这个用途；免费套餐就用上面的 Caddy 方案，或者保持现在的 404。

## 验收

```bash
for u in https://recommendation-letters.com/partners.html https://recommendation-letters.com/schools/med/harvard-medical-school/ https://recommendation-letters.com/letter-of-recommendation-template/ https://recommendation-letters.com/pages/letter-of-recommendation-template-word.html; do curl -s -o /dev/null -w "%{http_code}  $u\n" "$u"; done
```

规则生效后，期望四个都是 `410`；生效之前是 `404`。

首页规范化：`curl -s -o /dev/null -w "%{http_code} %{redirect_url}\n" https://recommendation-letters.com/index.html` 期望 `301 https://recommendation-letters.com/`；`https://recommendation-letters.com/` 本身仍是 `200`。

## Search Console

- 重新提交 `https://recommendation-letters.com/sitemap.xml`（102 个网址）。
- 旧网址不需要逐个提交删除，Google 重新抓取到 410 或 404 后会自行移出索引。
