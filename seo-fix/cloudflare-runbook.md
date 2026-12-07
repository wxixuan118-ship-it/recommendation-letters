# Cloudflare 跳转配置操作手册

适用站点：`recommendation-letters.com`　｜　编写日期：2026-12-07　｜　预计耗时：15–20 分钟

做完以后：
- `www` 开头的网址 301 跳到不带 www 的网址；
- 88 个老网址或重复网址 301 跳到新网址（`/schools/med/…`、`/schools/undergrad/…`、`/pages/*.html`、退役模板页、博文 `.html`、3 个问答页）。

> Cloudflare 后台的菜单名称偶尔会调整。如果和本文对不上，按意思找最接近的入口即可。

---

## 第 0 步：准备

- [ ] 用能管理这个站点的账号登录 https://dash.cloudflare.com
- [ ] 准备好文件 `seo-fix/cloudflare-bulk-redirects.csv`（88 行，没有表头）
- [ ] 先记一下现状，方便做完后对比。在终端运行：

```bash
for u in https://www.recommendation-letters.com/ https://recommendation-letters.com/schools/med/harvard-medical-school/ https://recommendation-letters.com/free-recommendation-letter-template/ https://recommendation-letters.com/schools/undergrad/stanford/; do curl -s -o /dev/null -w "%{http_code} %{redirect_url}  $u\n" "$u"; done
```

现在这四个网址应该都返回 `200`。

---

## 第 1 步：检查 www 的 DNS 记录

1. 在账户首页点 **recommendation-letters.com**，进入站点。
2. 左侧菜单选 **DNS → Records**。
3. 找名称为 `www` 的记录：
   - **有这条记录**：确认 Proxy status 是**橙色云朵（Proxied）**。如果是灰色，点 Edit 改成 Proxied 再保存。
   - **没有这条记录**：点 **Add record**，Type 选 `CNAME`，Name 填 `www`，Target 填 `recommendation-letters.com`，Proxy 选 **Proxied**，保存。

> 为什么要这样：www 的请求必须先经过 Cloudflare，下一步的跳转规则才会生效。

---

## 第 2 步：www 跳到不带 www 的网址（Single Redirect）

1. 仍在站点内，左侧选 **Rules → Overview**（有的账号显示为 **Rules → Redirect Rules**）。
2. 点 **Create rule → Redirect Rule**。如果出现模板选择，选「从空白创建」或 **Custom filter expression**。
3. 填写：

| 项目 | 填写 |
|---|---|
| Rule name | `www to apex` |
| When incoming requests match | **Custom filter expression** |
| Field / Operator / Value | `Hostname` / `equals` / `www.recommendation-letters.com` |
| Then → Type | **Dynamic** |
| Expression | `concat("https://recommendation-letters.com", http.request.uri.path)` |
| Status code | **301** |
| Preserve query string | **勾选** |

4. 点 **Deploy**（或 Save）。

---

## 第 3 步：88 条老网址跳转（Bulk Redirects）

Bulk Redirects 是**账户级别**的功能，不在站点菜单里，要先退回账户首页。

### 3a. 创建跳转列表

1. 点左上角 Cloudflare 图标，回到**账户首页**。
2. 左侧选 **Manage Account → Configurations → Lists**（新版界面可能在 **Bulk Redirects** 页面里直接有「Create a list」）。
3. 点 **Create new list**：
   - Name：`rl_redirects`（只能用小写字母、数字和下划线）
   - Description：`old school/pages/retired URLs 2026-12-07`
   - Content type：**Redirect**
4. 进入这个列表后，点 **Upload CSV**，选择 `cloudflare-bulk-redirects.csv`。
5. 预览时检查：
   - 一共 **88** 条；
   - Source URL 形如 `recommendation-letters.com/schools/med/harvard-medical-school/`；
   - Target URL 形如 `https://recommendation-letters.com/medical-schools/harvard-medical-school/letters-of-recommendation/`；
   - Status 都是 301。
6. 点 **Add items** 或 **Save**。

> CSV 每行的列依次是：来源网址、目标网址、状态码 301、保留查询参数 TRUE、包含子域名 FALSE、子路径匹配 FALSE、保留路径后缀 FALSE。如果上传报格式错误，可以在列表页点「Add items」手动加一两条试试，确认格式后再上传。

### 3b. 创建规则，启用这个列表

1. 账户首页左侧选 **Bulk Redirects**。
2. 点 **Create Bulk Redirect Rule**：
   - Rule name：`rl_redirects rule`
   - Redirect list：选 `rl_redirects`
   - 其他保持默认
3. 点 **Save and Deploy**。确认这条规则的状态是 **Enabled**。

---

## 第 4 步：清缓存

1. 回到站点 → **Caching → Configuration**。
2. 点 **Purge Everything**，然后确认。

---

## 第 5 步：验收

等 1–2 分钟，再运行第 0 步的那条命令。期望结果：

| 网址 | 期望 |
|---|---|
| `https://www.recommendation-letters.com/` | `301` → `https://recommendation-letters.com/` |
| `/schools/med/harvard-medical-school/` | `301` → `/medical-schools/harvard-medical-school/letters-of-recommendation/` |
| `/free-recommendation-letter-template/` | `301` → `/` |
| `/schools/undergrad/stanford/` | `301` → `/schools/stanford-letters-of-recommendation/` |

再确认这两页**没有**被跳走，应该返回 `200`：

```bash
for u in https://recommendation-letters.com/how-long-should-a-recommendation-letter-be/ https://recommendation-letters.com/difference-between-reference-letter-and-recommendation-letter/ https://recommendation-letters.com/; do curl -s -o /dev/null -w "%{http_code}  $u\n" "$u"; done
```

**全部符合 → 完成。** 有不符合的，看下面的排查表。

| 现象 | 原因和处理 |
|---|---|
| www 仍然返回 200 | 检查第 1 步：DNS 是不是橙色云朵；检查第 2 步的规则是否已 Deploy |
| 老网址仍然返回 200 | 检查第 3b 步的规则是不是 Enabled；回到第 3a 步，核对 Source URL 是否带结尾的 `/` |
| 跳转后打不开（404） | 在 CSV 里找到对应那一行，用浏览器打开 Target URL 看看是否存在 |
| 跳转循环 | 一般是 Caddy 或页面里另有反向跳转。先把第 3b 步的规则停用，再来找我 |

---

## 第 6 步：后续（不在 Cloudflare 里做）

- [ ] **sitemap**：让 `work/generate-sitemap.js` 跳过 `seo-fix/sitemap-urls-remove.txt` 里的 37 个网址，重新生成 sitemap 并部署。
- [ ] **删两个文件**：从仓库里删除 `public/_redirects`（线上不读它，留着还能被人直接打开），以及 `public/schools/med/university-of-north-carolina-school-of-medicine/`（新结构里没有这所学校的页面，删除后返回 404）。
- [ ] **GSC**：重新提交 sitemap。**不要**点「验证修复」。2–4 周后看「已发现 - 尚未编入索引」的数量是否下降。

## 回滚

- 撤销 www 跳转：站点 → Rules → 把 `www to apex` 规则关掉或删除。
- 撤销老网址跳转：账户首页 → Bulk Redirects → 把 `rl_redirects rule` 停用。列表可以保留，以后重新启用即可。
- 做完回滚后，都要再清一次缓存（第 4 步）。
