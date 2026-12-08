# 站点架构与内链检查 — 2026-12-08

## 范围与方法
- 从线上首页和线上 sitemap（102 个 URL）出发，跟随所有站内链接爬完全站：可抓取 URL 共 134 个（102 个 sitemap 页 + `/index.html` + 31 个 `/index.html?search=…`），另有 1 个 404。
- 每条链接按所在位置分类：**模板链接**（header / nav / footer，每页都一样）和**内容链接**（正文、"相关推荐"、面包屑）。入链数按“有多少个不同页面链过来”计算。
- 已删除的老网址用 curl 抽查状态。
- 每页明细见 `pages.csv`（点击深度、总入链、内容入链、同簇入链、正文词数、内容入链来源）。

> 线上网站来自 GitHub 上的 `main`。爬取时线上已是 2026-12-08 晚上的版本（102 页，全部 1500 词以上），本报告以它为准。

## 结论
层级很浅（所有页面离首页不超过 2 次点击），问题不在深度，在**权重怎么分**：
1. 链接权重主要靠全站导航和页脚分配，正文内链少（平均每页正文链接约 3.8 条、相关推荐约 4.9 条，其余是模板链接）。
2. 学校类 57 页（占全站 56%）只往外链，几乎没有回流。
3. 首页有大量重复网址；已删除的老网址目前返回 404，410 规则还没部署。

## 问题与改法（按优先级）

### P0 先修（影响抓取和权重回收）

**1. 已删除的老网址：部署已定的 410 规则**
团队已决定不做 301：129 个已删除或已并入的老网址统一返回 410，规则在 `seo-fix/rl_410.caddy`，清单在 `seo-fix/gone-urls.txt`，其中包括今天下线的 4 篇博文、4 个近似重复模板页和 `partners.html`。目前规则还没部署：抽查的老网址都是 404（`/letter-of-recommendation-template/`、`/schools/med/harvard-medical-school/`、`/pages/*.html`、下线博文等），`www.` 返回 200、没有跳转。按 `seo-fix/README.md` 部署即可，www → 非 www 也在同一个文件里。

**2. 首页有 30 多个副本**
- `/index.html` 返回 200（canonical 指向 `/`），但全站有 **582 处**内链指向它（含下面 135 处带参数的）：页头 logo、面包屑 "Home"、导航 "Letters of Recommendation"（`index.html#templates`）。
- 模板页的 "Edit a Template / Customize online" 按钮链到 `/index.html?search=teacher#templates` 之类，共 **30 个参数网址**、135 处链接，全都返回 200、可被抓取。

改法：全站内链统一写 `/`、`/#templates`；`/index.html` 做 301 到 `/`（和 www 一样属于站点规范化，不是老网址跳转；只匹配请求路径正好是 `/index.html`，避免和目录默认首页循环；要等编辑按钮改完再加，否则会丢掉 `?search=` 参数）；编辑按钮改成不产生新网址的写法，如 `/#templates` 加 `data-template="teacher"`，或 `/#edit=teacher` 由 `app.js` 读取。

**3. Cloudflare 邮箱混淆制造坏链**
4 个页面（immigration、recommendation-letter-from-employer-sample、structure、what-to-include）的样信邮箱被 Cloudflare 改写成 `/cdn-cgi/l/email-protection` 链接，返回 404。改法：Cloudflare 关掉 Scrape Shield → Email Address Obfuscation，或样信里用 `[email address]` 占位。

### P1 结构

**4. 学校簇是单向的**（内容链接矩阵，行 = 来源，列 = 目标）

| 来源 \ 目标 | 首页 | 模板 | 指南 | /schools/ | 本科学校页 | /medical-schools/ | 医学院页 |
|---|---|---|---|---|---|---|---|
| 首页 | – | 10 | 2 | **0** | **0** | **0** | **0** |
| 模板页 | 22 | 143 | 29 | 1 | **0** | 1 | **0** |
| 指南页 | 7 | 22 | 42 | 1 | **0** | 1 | **0** |
| 本科学校页 | 0 | 34 | 34 | 34 | 67 | 0 | 0 |
| 医学院页 | 0 | 26 | 16 | 0 | 0 | 21 | 42 |

学校页链出去 160 多条，链回来的内容链接是 0。同簇互链也很稀：本科学校页 1 页没有任何兄弟页链接、10 页只有 1 个；医学院页 3 页为 0。SDSU、Baylor、Indiana 全站只有枢纽页一条入链。

改法：
- **同簇“相关学校”块**：每页 4–6 所，按同州/同类型分组（UC/CSU、Florida 四校、Texas 两校、私立名校、公立旗舰），组内按顺序轮换，保证每页至少被 4 个兄弟页链接。医学院页同理（按地区或同类型）。
- **从模板和指南回流**：college-application、university-application、student、teacher、professor、scholarship 模板页加“各校推荐信要求”模块，链 `/schools/` 和 4–6 所热门学校；medical-school sample、residency 链 `/medical-schools/` 和几所医学院；首页正文加两个枢纽的入口段落。
- **命名统一**：导航里 "School Requirements" 实际指向医学院，改成 "Medical School Requirements"；本科枢纽在导航叫 "College Requirements"、面包屑叫 "Schools"，统一成一个名字。

**5. 首页和内页导航不一致**
首页导航是 21 个模板的分组菜单，内页导航只有一个 "Letters of Recommendation"。所以只出现在首页菜单里的页面入链极少：ask-for-a-letter-of-recommendation-template 2、army 3、mba 4、residency 4、recommendation-letter-example 4、difference 4、immigration 5、landlord 5、how-long 5。

改法：内页用同一套分组菜单（学业 / 职场 / 个人与法律三组，每组 6–8 个）。同时全站导航里的 Cover Letter、Resignation 与主题无关、各拿 102 条入链，页脚 "Medical School Templates" 全站只指向一个页面——都挪到页脚“其他工具”，把导航位置让给模板分组。

**6. 面包屑中间层不是真实页面**
模板页面包屑是 Home › "By recommender"，后者指向 `/index.html#templates`。先改成两级 Home › 当前页；如果关键词数据支持“学业类 / 职场类”这种分类词，再考虑建真正的分类页。

**7. 指南没有成体系**
how-to-write-a-letter-of-recommendation（37 个内容入链）已经是事实上的支柱页，但 writing-guide 6、structure 10、what-to-include 12、tips 12、how-long 5、difference 4 之间缺少系列关系。改法：加“写作指南系列”块（全系列目录 + 上一篇/下一篇），所有指南链回 how-to-write；“请求推荐信”做成子簇：how-to-ask 为支柱，ask-for…template 和 blog via-email 互链并链回支柱。

**8. 正文内链偏少**
每页正文里加 3–6 条描述性锚文本链接，指向同簇页面和支柱页，不要只靠相关推荐块。

### P2 意图重叠（先用 GSC 看查询词再决定是否合并）
| 候选组 | 建议 |
|---|---|
| letter-of-recommendation-sample / recommendation-letter-example | 同一意图，保留表现好的，另一页并入（按现有做法返回 410） |
| letter-of-recommendation-template-for-college-application / university-application-recommendation-letter | 同一意图，同上 |
| recommendation-letter-for-employee-template / recommendation-letter-from-employer-sample / professional-recommendation-letter-sample | 前两个高度重叠，professional 可区分保留 |
| how-to-write-a-letter-of-recommendation / recommendation-letter-writing-guide / tips-for-writing | writing-guide 与 how-to-write 重叠最大 |
| immigration / visa；personal / character-reference | 有各自搜索需求，保留但拉开内容并互链 |

合并后把指向旧页的内链全部改到新页。

### P3 流程
**9. 改生成脚本，不直接改 HTML**：导航、页脚、相关推荐的代码现在分散在 `work/` 里的多个脚本中（`build-template-pages.py`、`build-school-pages.py`、`build-medical-school-pages.py`，以及旧的 `generate-*.js`、`update_nav_footer.py`）。第 5、6 条要改的全站导航最好先收拢成一份共用配置，再由各脚本读取；直接改 `public/` 的 HTML 会在下次生成时被覆盖。

**10. 内链检查放进构建流程**：导航、页脚、相关推荐由一份配置生成；每次构建检查坏链、指向跳转/404 的链接、指向 `index.html` 和参数网址的链接、sitemap 里没有内容入链的页面、每页内容入链下限。

## 目标结构
```
/  首页（主词 letter of recommendation template）
├─ 模板（分组菜单，全站一致）
│  ├─ 学业：student、college application、graduate school、scholarship、professor、teacher、law school、MBA、medical school、residency
│  ├─ 职场：employee、manager、coworker、professional、job application、internship、reference letter
│  └─ 个人与法律：personal、character reference、landlord、immigration、visa、army
├─ 写作指南（支柱 how-to-write）
│  ├─ what-to-include、structure、how-long、tips、difference、FAQ
│  └─ 请求推荐信（支柱 how-to-ask）：ask template、via email
├─ /schools/  本科学校要求（按州/类型分组，组内互链，相关模板回链）
└─ /medical-schools/  医学院要求（同上）
页脚：About、Privacy、Blog、其他工具（Cover Letter、Resignation）
```

## 建议顺序与验收
1. 部署 `seo-fix/rl_410.caddy`（含 www 跳转）。验收：`gone-urls.txt` 里的网址返回 410，www 返回 301。
2. 改全站模板：内链写 `/`、编辑按钮不再产生参数网址、内页统一分组菜单、Cover Letter/Resignation 下移、面包屑两级、关掉邮箱混淆，最后加 `/index.html` → `/`。验收：重爬后指向 `index.html` 和 `?search=` 的链接为 0，404 链接为 0。
3. 学校簇：相关学校块 + 模板回流。验收：每个学校页内容入链 ≥ 5，同簇入链 ≥ 4。
4. 指南系列块。验收：每篇指南被同系列至少 4 篇链接。
5. 用 GSC 判断 P2 的重叠组，再合并。
6. 把内链检查接进构建。
