# 旧网址规则：301 为主，410 兜底（2026-12-09）

旧网址只要有对应的新页面，就 **301 永久跳转**过去，保留外链权重和收藏夹流量；只有找不到对应新页的网址才返回 **410 Gone**。
这取代 2026-12-08 的“全部 410”方案。

| 文件 | 用途 |
|---|---|
| `redirect-map.tsv` | 所有旧网址的总表：旧网址、新网址、状态码（301 / 410）、原因。`generate-sitemap.js` 也读它 |
| `rl_redirects.caddy` | 由 `work/generate-redirect-rules.js` 生成的 Caddy 规则，**不要手改** |

当前：**130 个 301**，**3 个 410**（`/_redirects`、`/partners.html`、`/schools/med/university-of-north-carolina-school-of-medicine/`，后者没有对应的新医学院页，跳到医学院总览页会被谷歌当成软 404）。

## 301 包括哪些

- 88 个旧学校页：`/schools/undergrad/…` → `/schools/<学校>-letters-of-recommendation/`，`/schools/med/…` → `/medical-schools/<学校>/letters-of-recommendation/`
- `/pages/*.html`、模板重复页、合并的博文和问答页 → 各自并入的页面
- 2026-12-09 新合并的 4 页（搜索意图相同，独有内容已并入目标页）：
  - `/recommendation-letter-example/` → `/letter-of-recommendation-sample/`
  - `/recommendation-letter-from-employer-sample/` → `/recommendation-letter-for-employee-template/`
  - `/recommendation-letter-writing-guide/` → `/how-to-write-a-letter-of-recommendation/`
  - `/blog/how-to-ask-for-a-letter-of-recommendation-via-email/` → `/how-to-ask-for-a-recommendation-letter/`

每条都直接跳到最终页面，没有跳转链；生成脚本会检查目标页确实存在于 `public/`、且本身不是旧网址。

## 以后再合并页面

1. 把旧页 slug 和目标页加进 `work/retired-pages.js`，把旧页独有的内容并进目标页的源文件。
2. 依次运行：

```bash
python3 work/build-template-pages.py && python3 work/build-school-pages.py && python3 work/build-medical-school-pages.py
node work/generate-retired-page-redirects.js   # 删除旧页文件，站内链接改指向新页
node work/generate-redirect-rules.js           # 更新 redirect-map.tsv 和 rl_redirects.caddy
node work/generate-sitemap.js
```

3. 把新的 `rl_redirects.caddy` 部署到服务器（见下）。**先部署规则再上线删页的代码**，否则旧网址会先返回一段时间 404。

## 在 Caddy 上部署

1. 把 `rl_redirects.caddy` 放到服务器，例如 `/etc/caddy/rl_redirects.caddy`。
2. Caddyfile 最顶部（所有站点块之外）写 `import /etc/caddy/rl_redirects.caddy`，在 `recommendation-letters.com { … }` 站点块里写 `import rl_redirects`。
   如果之前已经导入了 `rl_410.caddy`，把那两行删掉（两个文件定义的是同一批网址）。
   如果 www 已经由 Cloudflare 或别的站点块处理，删掉文件末尾的 www 那一段。
3. `caddy validate --config /etc/caddy/Caddyfile` 通过后执行 `caddy reload`。
4. 在 Cloudflare 清一下缓存。

## 验收

```bash
for u in /recommendation-letter-example/ /schools/undergrad/mit/ /letter-of-recommendation-template/ /pages/letter-of-recommendation-template-word.html /index.html; do curl -s -o /dev/null -w "%{http_code} %{redirect_url}  $u\n" "https://recommendation-letters.com$u"; done
```

期望前四个都是 `301` 并跳到对应新页，`/index.html` 是 `301 https://recommendation-letters.com/`。
`curl -s -o /dev/null -w "%{http_code}\n" https://recommendation-letters.com/partners.html` 期望 `410`。

## Search Console

- 重新提交 `https://recommendation-letters.com/sitemap.xml`（98 个网址）。
- 旧网址不需要逐个处理，谷歌重新抓取到 301 后会把权重和索引转到新页。
