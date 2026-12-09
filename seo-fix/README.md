# 旧网址规则：301 为主，410 兜底（2026-12-09）

旧网址只要有对应的新页面，就 **301 永久跳转**过去，保留外链权重和收藏夹流量；只有找不到对应新页的网址才返回 **410 Gone**。
这取代 2026-12-08 的“全部 410”方案。

| 文件 | 用途 |
|---|---|
| `redirect-map.tsv` | 所有旧网址的总表：旧网址、新网址、状态码（301 / 410）、原因。`generate-sitemap.js` 也读它 |
| `rl_redirects.caddy` | 由 `work/generate-redirect-rules.js` 生成的 Caddy 规则，**不要手改**；网站容器（根目录 `Dockerfile` + `deploy/Caddyfile`）直接导入它 |
| `public/<旧网址>` | 同一个脚本在每个 301 旧网址写一个即时跳转页（meta refresh 0 秒 + canonical 指向新页），静态托管时靠它跳转；文件里有 `rl-redirect-stub` 标记，**不要手改** |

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
node work/generate-redirect-rules.js           # 更新 redirect-map.tsv、rl_redirects.caddy 和 public/ 里的跳转页
node work/generate-sitemap.js
```

3. 提交并推送到 `main`。跳转页和删页的代码一起上线，不会出现旧网址先 404 的空档。

## 怎么上线

这个网站在 AnySites 上是 **Static 项目**：AnySites 的边缘 Caddy 直接提供 `public/`，推送到 `main` 后几秒内更新。Static 项目**不读** `_redirects`、`_headers`、Caddyfile，也**不构建** `Dockerfile`（2026-12-09 实测：合并 Dockerfile 后线上仍是静态方式）。所以现在：

- **301 旧网址**：`public/` 里对应位置放一个即时跳转页（`<meta http-equiv="refresh" content="0; url=新页">` + `rel=canonical` 指向新页）。谷歌把 0 秒的 meta refresh 当作永久跳转处理，权重和索引会转到新页；访客会立刻被带到新页。HTTP 状态码是 200，不是 301。
- **410 旧网址**：静态托管发不了 410，这 3 个网址返回 404，谷歌对 404 和 410 的处理基本一样。
- **www → 非 www**：静态托管做不了；各页面的 canonical 已指向非 www 网址。

### 想要真正的 301/410

在 AnySites 控制台为这个仓库新建一个 **Container** 项目（端口填 3000），把自定义域名从 Static 项目移过去，然后停用 Static 项目。Container 项目会用仓库根目录的 `Dockerfile`：官方 Caddy 2.11（ECR Public 镜像源）+ `public/` + `deploy/Caddyfile` + `rl_redirects.caddy`，返回真正的 301/410，www 也会跳到非 www。规则在 `file_server` 之前执行，`public/` 里的跳转页不会被用到，不需要删除。注意：Container 项目占用套餐里的 container app 名额。

本地按 Container 方式试跑：

```bash
docker build -t rl-site . && docker run --rm -p 8780:3000 rl-site
curl -sI -H 'Host: recommendation-letters.com' http://127.0.0.1:8780/recommendation-letter-example/
```

自己的 Caddy 服务器也能直接用 `rl_redirects.caddy`：Caddyfile 最顶部写 `import /etc/caddy/rl_redirects.caddy`，站点块里写 `import rl_redirects`。

## 验收

Static 项目（现在）：旧网址返回 200，页面里有指向新页的 meta refresh 和 canonical，浏览器打开会立刻到新页：

```bash
for u in /recommendation-letter-example/ /schools/undergrad/mit/ /letter-of-recommendation-template/ /pages/letter-of-recommendation-template-word.html; do printf "%s  %s\n" "$(curl -s "https://recommendation-letters.com$u" | grep -o 'url=[^"]*')" "$u"; done
```

Container 项目：上面四个网址返回 `301` 并跳到对应新页，`/index.html` 是 `301 /`，`/partners.html` 是 `410`，www 跳到非 www。

## Search Console

- 重新提交 `https://recommendation-letters.com/sitemap.xml`（98 个网址）。
- 旧网址不需要逐个处理，谷歌重新抓取到 301 后会把权重和索引转到新页。
