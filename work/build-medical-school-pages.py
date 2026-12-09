#!/usr/bin/env python3
"""Build /medical-schools/<slug>/letters-of-recommendation/ pages and the /medical-schools/ hub
from hand-written files in work/med-school-content/<slug>.md.

Same Markdown format as work/school-content (see build-school-pages.py), with these front-matter keys:
    name, short, city, updated, published (first publish date; never bump), title, description, h1, eyebrow,
    summary (Label=Value | ...), card (line | line), related (path=anchor | ...),
    service (AMCAS / TMDSAS), letters (individual-letter rule), committee (committee-letter policy),
    deadline (letter deadline or "See school"), verdict (one line for the hub)
The hub page is built from work/medical-schools-index.md plus every school's front matter.

Usage: python3 work/build-medical-school-pages.py [slug ...]
"""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("bsp", ROOT / "work" / "build-school-pages.py")
bsp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bsp)
esc, inline, plain, parse, blocks, render_article, svg_card = (
    bsp.esc, bsp.inline, bsp.plain, bsp.parse, bsp.blocks, bsp.render_article, bsp.svg_card)

SRC = ROOT / "work" / "med-school-content"
OUT = ROOT / "public" / "medical-schools"
BASE = bsp.BASE


def depth(s, prefix):
    """School-page chrome uses ../../ for the site root; rewrite it for another depth."""
    return s.replace('"../../', '"' + prefix)


def page_url(slug):
    return f"{BASE}/medical-schools/{slug}/letters-of-recommendation/"


_ENTRIES = None


def med_entries():
    global _ENTRIES
    if _ENTRIES is None:
        _ENTRIES = []
        for p in sorted(SRC.glob("*.md")):
            m, _ = parse(p)
            _ENTRIES.append((p.stem, m["city"].rsplit(",", 1)[-1], m["short"]))
    return _ENTRIES


def build(slug):
    meta, body = parse(SRC / f"{slug}.md")
    url = page_url(slug)
    intro, article, faq, faq_heading = render_article(blocks(body))
    summary = [x.split("=", 1) for x in meta["summary"].split("|")]
    related = [x.split("=", 1) for x in meta["related"].split("|")]
    related = bsp.add_siblings(related, [
        (f"../../{s}/letters-of-recommendation/", f"{name} letters of recommendation")
        for s, _, name in bsp.neighbours(med_entries(), slug)
    ])
    svg_h = 110 + 44 * len(meta["card"].split("|"))
    R = "../../../"
    schemas = [
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{BASE}/"},
            {"@type": "ListItem", "position": 2, "name": "Medical Schools", "item": f"{BASE}/medical-schools/"},
            {"@type": "ListItem", "position": 3, "name": meta["name"], "item": url}]},
        {"@context": "https://schema.org", "@type": "Article", "headline": meta["h1"],
         "description": meta["description"], "mainEntityOfPage": url,
         "datePublished": meta["published"], "dateModified": meta["updated"],
         "image": url + "summary.svg", "author": {"@type": "Organization", "name": "Recommendation Templates"}},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": " ".join(plain(a) for a in aa)}}
            for q, aa in faq]},
    ]
    ld = "\n".join(f'    <script type="application/ld+json">{json.dumps(s, ensure_ascii=False)}</script>' for s in schemas)
    faq_html = "\n".join(
        f"          <details>\n            <summary>{inline(q)}</summary>\n"
        + "".join(f"            <p>{inline(a)}</p>\n" for a in aa) + "          </details>" for q, aa in faq)
    summary_html = "\n        ".join(
        f"<div><span>{esc(k.strip())}</span><strong>{esc(v.strip())}</strong></div>" for k, v in summary)
    related_html = "\n          ".join(f'<a href="{esc(p.strip())}">{esc(a.strip())}</a>' for p, a in related)
    card_alt = "; ".join(x.strip() for x in meta["card"].split("|"))
    page = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="description" content="{esc(meta['description'])}" />
    <meta property="og:title" content="{esc(meta['title'])}" />
    <meta property="og:description" content="{esc(meta['description'])}" />
    <meta property="og:type" content="article" />
    <meta property="og:url" content="{url}" />
    <meta property="og:image" content="{url}summary.svg" />
    <title>{esc(meta['title'])}</title>
    <link rel="canonical" href="{url}" />
    <link rel="stylesheet" href="{R}styles.css" />
    <link rel="icon" href="{R}favicon.ico" sizes="32x32" />
    <link rel="icon" href="{R}favicon.svg" type="image/svg+xml" />
    <link rel="apple-touch-icon" href="{R}apple-touch-icon.png" />
{ld}
{bsp.HEAD_TAIL}
  <body>
{depth(bsp.TOPBAR, R)}
    <main>
      <nav class="breadcrumbs" aria-label="Breadcrumb">
        <a href="{R}">Home</a>
        <span aria-hidden="true">/</span>
        <a href="../../">Medical Schools</a>
        <span aria-hidden="true">/</span>
        <span>{esc(meta['name'])}</span>
      </nav>

      <section class="template-page-hero keyword-page-hero">
        <p class="eyebrow">{esc(meta['eyebrow'])}</p>
        <h1>{esc(meta['h1'])}</h1>
        {intro}
      </section>

      <section class="keyword-summary" aria-label="Letter requirements summary" id="requirements">
        {summary_html}
      </section>

      <article class="blog-article">
        <figure>
          <img src="summary.svg" width="760" height="{svg_h}" loading="lazy" alt="{esc(meta['short'])} letters of recommendation summary: {esc(card_alt)}" style="max-width:100%;height:auto" />
        </figure>
{article}
      </article>

      <section class="seo-copy" id="faq">
        <p class="eyebrow">Common questions</p>
        <h2>{inline(faq_heading)}</h2>
        <div class="faq-list">
{faq_html}
        </div>
      </section>

      <section class="seo-copy">
        <p class="eyebrow">Keep reading</p>
        <h2>Related guides</h2>
        <div class="related-link-grid">
          {related_html}
        </div>
      </section>
    </main>
{depth(bsp.FOOTER, R)}
  </body>
</html>
"""
    d = OUT / slug / "letters-of-recommendation"
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.html").write_text(page, encoding="utf-8")
    (d / "summary.svg").write_text(svg_card(meta), encoding="utf-8")
    return d


def hub_svg(chart):
    """Bar chart of minimum individual letters, from the hub's `chart: Label=N | ...` line."""
    items = [(k.strip(), int(v)) for k, v in (x.split("=") for x in chart.split("|"))]
    total = sum(n for _, n in items)
    colors = ["#7ea2f5", "#1d4ed8", "#f5a524", "#8a8f98"]
    bars = []
    for i, ((label, n), c) in enumerate(zip(items, colors)):
        y = 96 + i * 46
        w = max(6, round(420 * n / total))
        bars.append(
            f'<text x="30" y="{y + 20}" font-size="18" fill="#111c33">{esc(label)}</text>'
            f'<rect x="200" y="{y}" width="{w}" height="28" rx="6" fill="{c}"/>'
            f'<text x="{210 + w}" y="{y + 20}" font-size="18" font-weight="700" fill="#111c33">{n} schools</text>')
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="760" height="300" viewBox="0 0 760 300" role="img" '
        'aria-label="Minimum individual letters of recommendation at 21 medical schools">'
        '<rect width="760" height="300" rx="18" fill="#f3f6ff"/>'
        '<rect x="0" y="0" width="760" height="62" rx="18" fill="#1d4ed8"/><rect x="0" y="40" width="760" height="22" fill="#1d4ed8"/>'
        f'<text x="30" y="40" font-size="22" font-weight="700" fill="#ffffff" font-family="Helvetica, Arial, sans-serif">'
        f'Minimum individual letters at {total} medical schools</text>'
        f'<g font-family="Helvetica, Arial, sans-serif">{"".join(bars)}</g></svg>\n')


def build_index():
    meta, body = parse(ROOT / "work" / "medical-schools-index.md")
    url = f"{BASE}/medical-schools/"
    intro, article, faq, faq_heading = render_article(blocks(body))
    schools = []
    for p in sorted(SRC.glob("*.md")):
        m, _ = parse(p)
        m["slug"] = p.stem
        schools.append(m)
    schools.sort(key=lambda m: m["name"].lower())
    href = lambda m: f"./{m['slug']}/letters-of-recommendation/"
    rows = "\n".join(
        f'              <tr><td><a href="{href(m)}">{esc(m["name"])}</a></td><td>{esc(m["service"])}</td>'
        f'<td>{esc(m["letters"])}</td><td>{esc(m["committee"])}</td><td>{esc(m["deadline"])}</td></tr>'
        for m in schools)
    cards = "\n".join(
        f"""          <article class="blog-card">
            <p class="eyebrow">{esc(m['city'])}</p>
            <h3><a href="{href(m)}">{esc(m['short'])} letters of recommendation</a></h3>
            <p>{esc(m['verdict'])}.</p>
          </article>""" for m in schools)
    schemas = [
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{BASE}/"},
            {"@type": "ListItem", "position": 2, "name": "Medical Schools", "item": url}]},
        {"@context": "https://schema.org", "@type": "CollectionPage", "name": meta["h1"],
         "description": meta["description"], "url": url, "dateModified": meta["updated"],
         "mainEntity": {"@type": "ItemList", "numberOfItems": len(schools), "itemListElement": [
             {"@type": "ListItem", "position": i + 1, "name": m["name"], "url": page_url(m["slug"])}
             for i, m in enumerate(schools)]}},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": " ".join(plain(a) for a in aa)}}
            for q, aa in faq]},
    ]
    ld = "\n".join(f'    <script type="application/ld+json">{json.dumps(s, ensure_ascii=False)}</script>' for s in schemas)
    faq_html = "\n".join(
        f"          <details>\n            <summary>{inline(q)}</summary>\n"
        + "".join(f"            <p>{inline(a)}</p>\n" for a in aa) + "          </details>" for q, aa in faq)
    alt = "Minimum individual letters of recommendation: " + "; ".join(
        f"{k.strip()}: {v.strip()} schools" for k, v in (x.split("=") for x in meta["chart"].split("|")))
    R = "../"
    page = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="description" content="{esc(meta['description'])}" />
    <meta property="og:title" content="{esc(meta['title'])}" />
    <meta property="og:description" content="{esc(meta['description'])}" />
    <meta property="og:type" content="website" />
    <meta property="og:url" content="{url}" />
    <title>{esc(meta['title'])}</title>
    <meta property="og:image" content="{url}summary.svg" />
    <link rel="canonical" href="{url}" />
    <link rel="stylesheet" href="{R}styles.css?v=6" />
    <link rel="icon" href="{R}favicon.ico" sizes="32x32" />
    <link rel="icon" href="{R}favicon.svg" type="image/svg+xml" />
    <link rel="apple-touch-icon" href="{R}apple-touch-icon.png" />
    <script src="{R}school-search.js?v=1" defer></script>
{ld}
{bsp.HEAD_TAIL}
  <body>
{depth(bsp.TOPBAR, R)}
    <main>
      <nav class="breadcrumbs" aria-label="Breadcrumb">
        <a href="{R}">Home</a>
        <span aria-hidden="true">/</span>
        <span>Medical Schools</span>
      </nav>

      <section class="template-page-hero">
        <p class="eyebrow">{esc(meta['eyebrow'])}</p>
        <h1>{esc(meta['h1'])}</h1>
        {intro}
        {bsp.school_search_box(R)}
      </section>

      <section class="seo-copy" id="at-a-glance">
        <p class="eyebrow">At a glance</p>
        <h2>Medical school letter of recommendation requirements at {len(schools)} schools</h2>
        <figure>
          <img src="summary.svg" width="760" height="300" loading="lazy" alt="{esc(alt)}" style="max-width:100%;height:auto" />
        </figure>
        <div class="table-scroll">
          <table class="length-table">
            <thead><tr><th>School</th><th>Service</th><th>Individual letters</th><th>Committee letter</th><th>Letter deadline</th></tr></thead>
            <tbody>
{rows}
            </tbody>
          </table>
        </div>
      </section>

      <article class="blog-article">
{article}
      </article>

      <section class="seo-copy" id="schools">
        <p class="eyebrow">School guides</p>
        <h2>Letters of recommendation by medical school</h2>
        <div class="blog-grid">
{cards}
        </div>
      </section>

      <section class="seo-copy" id="faq">
        <p class="eyebrow">Common questions</p>
        <h2>{inline(faq_heading)}</h2>
        <div class="faq-list">
{faq_html}
        </div>
      </section>
    </main>
{depth(bsp.FOOTER, R)}
  </body>
</html>
"""
    (OUT / "index.html").write_text(page, encoding="utf-8")
    (OUT / "summary.svg").write_text(hub_svg(meta["chart"]), encoding="utf-8")
    return OUT / "index.html"


if __name__ == "__main__":
    slugs = sys.argv[1:] or sorted(p.stem for p in SRC.glob("*.md"))
    for s in slugs:
        print("built", build(s).relative_to(ROOT))
    if (ROOT / "work" / "medical-schools-index.md").exists() and len(list(SRC.glob("*.md"))) == 21:
        print("built", build_index().relative_to(ROOT))
    print("built", bsp.build_search_index().relative_to(ROOT))
