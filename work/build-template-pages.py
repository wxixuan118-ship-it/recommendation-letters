#!/usr/bin/env python3
"""Build the root template / sample / guide pages from hand-written content files.

Each page has its own file in work/template-content/<slug>.md, written from scratch so pages
do not share boilerplate. Navigation data that already existed on the live pages (breadcrumb
category, editor link, related links) lives in work/template-content/_site.json.

Format (same conventions as build-school-pages.py, plus letter blocks):

    ---
    title: ...            <title>, og:title
    description: ...      120-160 characters
    h1: ...
    eyebrow: ...
    updated: YYYY-MM-DD
    published: YYYY-MM-DD  first publish date (Article pages); set once, never bump
    summary: Label=Value | Label=Value | ...
    card: line | line | line      (text for the summary graphic)
    ---
    Opening paragraph(s)...

    ## Section heading
    Paragraph. - bullets. ### subheads.

    :::letter Letter title
    Dear [[Hiring Committee]],

    Paragraph with [[Field]] placeholders.

    Sincerely,
    [[Your Name]]
    :::

    ## FAQ: Heading
    ### Question?
    Answer.

Inside a letter block, single newlines become <br /> and [[x]] becomes a highlighted field.
Usage: python3 work/build-template-pages.py [slug ...]
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import importlib.util

_spec = importlib.util.spec_from_file_location("bsp", Path(__file__).resolve().parent / "build-school-pages.py")
bsp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bsp)
esc, inline, plain, parse, blocks = bsp.esc, bsp.inline, bsp.plain, bsp.parse, bsp.blocks

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "work" / "template-content"
OUT = ROOT / "public"
BASE = "https://recommendation-letters.com"
SITE = json.loads((SRC / "_site.json").read_text(encoding="utf-8"))


def at(s, root):
    """Re-root shared markup written for depth-2 pages (bsp.TOPBAR / FOOTER)."""
    return s.replace('"../../', '"' + root)


def where(slug):
    """Output file, canonical URL, prefix back to the site root, summary image file and src.

    "x" -> public/x/index.html; "blog/x" -> public/blog/x/index.html;
    a _site.json entry with "out": "about.html" -> public/about.html (image in public/images/).
    """
    site = SITE[slug]
    if site.get("out"):
        return (OUT / site["out"], f"{BASE}/{site['out']}", "./",
                OUT / "images" / f"{slug}-summary.svg", f"images/{slug}-summary.svg")
    d = OUT / slug
    return d / "index.html", f"{BASE}/{slug}/", "../" * (slug.count("/") + 1), d / "summary.svg", "summary.svg"


def field(s):
    return re.sub(r"\[\[(.+?)\]\]", r'<span class="field">[\1]</span>', s)


def letter_html(title, text, edit):
    paras = [p.strip() for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
    body = "\n".join(
        "            <p>" + "<br />".join(field(inline(l.strip())) for l in p.splitlines()) + "</p>" for p in paras
    )
    return f"""          <article class="letter-preview" style="min-height:auto;margin:20px 0 12px">
            <h3>{esc(title)}</h3>
{body}
          </article>""" + (f"""
          <p><a class="button secondary" href="{esc(edit)}">Customize this letter online</a></p>""" if edit else "")


def render(body, edit):
    letters = []

    def grab(m):
        letters.append((m.group(1).strip(), m.group(2)))
        return f"\n\n@@LETTER{len(letters) - 1}@@\n\n"

    body = re.sub(r"^:::letter (.+?)\n(.*?)\n:::\s*$", grab, body, flags=re.S | re.M)
    intro, sections, faq, faq_heading = [], [], [], None
    current, in_faq, q = None, False, None
    for kind, val in blocks(body):
        if kind == "h2":
            if val.startswith("FAQ:"):
                in_faq, faq_heading, current = True, val[4:].strip(), None
                continue
            in_faq = False
            current = [f"<h2>{inline(val)}</h2>"]
            sections.append(current)
            continue
        if in_faq:
            if kind == "h3":
                q = [val, []]
                faq.append(q)
            elif q is not None and kind == "p":
                q[1].append(val)
            continue
        target = current if current is not None else intro
        if kind == "p" and val.startswith("@@LETTER"):
            i = int(re.search(r"\d+", val).group())
            target.append(letter_html(letters[i][0], letters[i][1], edit))
        elif kind == "h3":
            target.append(f"<h3>{inline(val)}</h3>")
        elif kind == "p":
            target.append(f"<p>{inline(val)}</p>")
        elif kind == "ul":
            target.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in val) + "</ul>")
    art = "\n".join("        <section>\n          " + "\n          ".join(s) + "\n        </section>" for s in sections)
    return "\n        ".join(intro), art, faq, faq_heading, letters


def svg_card(meta):
    lines = [x.strip() for x in meta["card"].split("|")]
    h = 110 + 44 * len(lines)
    rows = "".join(
        f'<circle cx="44" cy="{98 + i * 44}" r="7" fill="#1d4ed8"/>'
        f'<text x="62" y="{104 + i * 44}" font-size="19" fill="#111c33">{esc(l)}</text>'
        for i, l in enumerate(lines)
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="760" height="{h}" viewBox="0 0 760 {h}" '
        f'role="img" aria-label="{esc(meta["h1"])} at a glance">'
        f'<rect width="760" height="{h}" rx="18" fill="#f3f6ff"/>'
        f'<rect x="0" y="0" width="760" height="62" rx="18" fill="#1d4ed8"/>'
        f'<rect x="0" y="40" width="760" height="22" fill="#1d4ed8"/>'
        f'<text x="30" y="40" font-size="22" font-weight="700" fill="#ffffff" '
        f'font-family="Helvetica, Arial, sans-serif">{esc(meta["h1"])}: at a glance</text>'
        f'<g font-family="Helvetica, Arial, sans-serif">{rows}</g></svg>\n'
    )


def build(slug):
    meta, body = parse(SRC / f"{slug}.md")
    site = SITE[slug]
    out, url, root, svg_file, svg_src = where(slug)
    img_url = BASE + "/" + (svg_src if site.get("out") else f"{slug}/{svg_src}")
    edit = site.get("edit", "")
    intro, article, faq, faq_heading, letters = render(body, edit)
    summary = [x.split("=", 1) for x in meta["summary"].split("|")]
    svg_h = 110 + 44 * len(meta["card"].split("|"))
    crumbs = [("Home", f"{BASE}/")]
    if site.get("crumb"):
        crumbs.append((site["crumb"], BASE + "/" + site["crumb_href"].replace("../", "").lstrip("./")))
    crumbs.append((meta["h1"], url))
    page_type = site.get("type", "Article")
    if page_type == "Article":
        main_ld = {
            "@context": "https://schema.org",
            "@type": "Article",
            "headline": meta["h1"],
            "description": meta["description"],
            "mainEntityOfPage": url,
            "datePublished": meta["published"],
            "dateModified": meta["updated"],
            "image": img_url,
            "author": {"@type": "Organization", "name": "Recommendation Templates"},
        }
    else:
        main_ld = {
            "@context": "https://schema.org",
            "@type": page_type,
            "name": meta["h1"],
            "description": meta["description"],
            "url": url,
            "dateModified": meta["updated"],
            "image": img_url,
        }
    schemas = [
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(crumbs)
            ],
        },
        main_ld,
    ]
    if faq:
        schemas.append(
            {
                "@context": "https://schema.org",
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": qq,
                     "acceptedAnswer": {"@type": "Answer", "text": " ".join(plain(a) for a in aa)}}
                    for qq, aa in faq
                ],
            }
        )
    ld = "\n".join(
        f'    <script type="application/ld+json">{json.dumps(s, ensure_ascii=False)}</script>' for s in schemas
    )
    faq_html = "\n".join(
        f"          <details>\n            <summary>{inline(qq)}</summary>\n"
        + "".join(f"            <p>{inline(a)}</p>\n" for a in aa)
        + "          </details>"
        for qq, aa in faq
    )
    summary_html = "\n        ".join(
        f"<div><span>{esc(k.strip())}</span><strong>{esc(v.strip())}</strong></div>" for k, v in summary
    )
    related_html = "\n          ".join(f'<a href="{esc(h)}">{esc(t)}</a>' for h, t in site.get("related", []))
    related_section = (
        f"""
      <section class="related-resources">
        <p class="eyebrow">Related resources</p>
        <h2>{esc(site.get('related_heading', 'Continue with the right recommendation letter page'))}</h2>
        <div class="related-link-grid">
          {related_html}
        </div>
      </section>"""
        if site.get("related")
        else ""
    )
    crumb_html = (
        f"""
        <a href="{esc(site['crumb_href'])}">{esc(site['crumb'])}</a>
        <span aria-hidden="true">/</span>"""
        if site.get("crumb")
        else ""
    )
    button_href = site.get("button_href", edit)
    button_html = (
        f"""
        <div class="hero-actions">
          <a class="button primary" href="{esc(button_href)}">{esc(site.get('button', 'Edit a Template'))}</a>
        </div>"""
        if button_href
        else ""
    )
    alt = meta["h1"] + ": " + "; ".join(x.strip() for x in meta["card"].split("|"))
    faq_section = (
        f"""
      <section class="seo-copy" id="faq">
        <p class="eyebrow">Common questions</p>
        <h2>{inline(faq_heading)}</h2>
        <div class="faq-list">
{faq_html}
        </div>
      </section>
"""
        if faq
        else ""
    )

    page = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="description" content="{esc(meta['description'])}" />
    <meta property="og:title" content="{esc(meta['title'])}" />
    <meta property="og:description" content="{esc(meta['description'])}" />
    <meta property="og:type" content="{'article' if page_type == 'Article' else 'website'}" />
    <meta property="og:url" content="{url}" />
    <meta property="og:image" content="{img_url}" />
    <title>{esc(meta['title'])}</title>
    <link rel="canonical" href="{url}" />
    <link rel="stylesheet" href="{root}styles.css" />
    <link rel="icon" href="{root}favicon.ico" sizes="32x32" />
    <link rel="icon" href="{root}favicon.svg" type="image/svg+xml" />
    <link rel="apple-touch-icon" href="{root}apple-touch-icon.png" />
{ld}
{bsp.HEAD_TAIL}
  <body>
{at(bsp.TOPBAR, root)}
    <main>
      <nav class="breadcrumbs" aria-label="Breadcrumb">
        <a href="{root}">Home</a>
        <span aria-hidden="true">/</span>{crumb_html}
        <span>{esc(meta['h1'])}</span>
      </nav>

      <section class="template-page-hero keyword-page-hero">
        <p class="eyebrow">{esc(meta['eyebrow'])}</p>
        <h1>{esc(meta['h1'])}</h1>
        {intro}{button_html}
      </section>

      <section class="keyword-summary" aria-label="Page summary">
        {summary_html}
      </section>

      <article class="seo-copy keyword-article" id="guide">
        <figure>
          <img src="{svg_src}" width="760" height="{svg_h}" loading="lazy" alt="{esc(alt)}" style="max-width:100%;height:auto" />
        </figure>
{article}
      </article>
{faq_section}{related_section}
    </main>
{at(bsp.FOOTER, root)}
  </body>
</html>
"""
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    svg_file.write_text(svg_card(meta), encoding="utf-8")
    return out


if __name__ == "__main__":
    slugs = sys.argv[1:] or sorted(p.relative_to(SRC).with_suffix("").as_posix() for p in SRC.rglob("*.md"))
    for s in slugs:
        print("built", build(s).relative_to(ROOT))
