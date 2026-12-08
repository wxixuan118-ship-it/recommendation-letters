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


def up(s):
    return s.replace('"../../', '"../')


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
          </article>
          <p><a class="button secondary" href="{esc(edit)}">Customize this letter online</a></p>"""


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
        f'<circle cx="44" cy="{98 + i * 44}" r="7" fill="#2f6f5e"/>'
        f'<text x="62" y="{104 + i * 44}" font-size="19" fill="#1f2933">{esc(l)}</text>'
        for i, l in enumerate(lines)
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="760" height="{h}" viewBox="0 0 760 {h}" '
        f'role="img" aria-label="{esc(meta["h1"])} at a glance">'
        f'<rect width="760" height="{h}" rx="18" fill="#f6f4ee"/>'
        f'<rect x="0" y="0" width="760" height="62" rx="18" fill="#2f6f5e"/>'
        f'<rect x="0" y="40" width="760" height="22" fill="#2f6f5e"/>'
        f'<text x="30" y="40" font-size="22" font-weight="700" fill="#ffffff" '
        f'font-family="Georgia, serif">{esc(meta["h1"])}: at a glance</text>'
        f'<g font-family="Helvetica, Arial, sans-serif">{rows}</g></svg>\n'
    )


def build(slug):
    meta, body = parse(SRC / f"{slug}.md")
    site = SITE[slug]
    url = f"{BASE}/{slug}/"
    edit = site["edit"]
    intro, article, faq, faq_heading, letters = render(body, edit)
    summary = [x.split("=", 1) for x in meta["summary"].split("|")]
    svg_h = 110 + 44 * len(meta["card"].split("|"))
    crumb_item = BASE + "/" + site["crumb_href"].replace("../", "")

    schemas = [
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{BASE}/"},
                {"@type": "ListItem", "position": 2, "name": site["crumb"], "item": crumb_item},
                {"@type": "ListItem", "position": 3, "name": meta["h1"], "item": url},
            ],
        },
        {
            "@context": "https://schema.org",
            "@type": "Article",
            "headline": meta["h1"],
            "description": meta["description"],
            "mainEntityOfPage": url,
            "dateModified": meta["updated"],
            "image": url + "summary.svg",
            "author": {"@type": "Organization", "name": "Recommendation Templates"},
        },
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
    related_html = "\n          ".join(f'<a href="{esc(h)}">{esc(t)}</a>' for h, t in site["related"])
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
    <meta property="og:type" content="article" />
    <meta property="og:url" content="{url}" />
    <meta property="og:image" content="{url}summary.svg" />
    <title>{esc(meta['title'])}</title>
    <link rel="canonical" href="{url}" />
    <link rel="stylesheet" href="../styles.css" />
{ld}
{bsp.HEAD_TAIL}
  <body>
{up(bsp.TOPBAR)}
    <main>
      <nav class="breadcrumbs" aria-label="Breadcrumb">
        <a href="../index.html">Home</a>
        <span aria-hidden="true">/</span>
        <a href="{esc(site['crumb_href'])}">{esc(site['crumb'])}</a>
        <span aria-hidden="true">/</span>
        <span>{esc(meta['h1'])}</span>
      </nav>

      <section class="template-page-hero keyword-page-hero">
        <p class="eyebrow">{esc(meta['eyebrow'])}</p>
        <h1>{esc(meta['h1'])}</h1>
        {intro}
        <div class="hero-actions">
          <a class="button primary" href="{esc(edit)}">Edit a Template</a>
        </div>
      </section>

      <section class="keyword-summary" aria-label="Page summary">
        {summary_html}
      </section>

      <article class="seo-copy keyword-article" id="guide">
        <figure>
          <img src="summary.svg" width="760" height="{svg_h}" loading="lazy" alt="{esc(alt)}" style="max-width:100%;height:auto" />
        </figure>
{article}
      </article>
{faq_section}
      <section class="related-resources">
        <p class="eyebrow">Related resources</p>
        <h2>Continue with the right recommendation letter page</h2>
        <div class="related-link-grid">
          {related_html}
        </div>
      </section>
    </main>
{up(bsp.FOOTER)}
  </body>
</html>
"""
    d = OUT / slug
    (d / "index.html").write_text(page, encoding="utf-8")
    (d / "summary.svg").write_text(svg_card(meta), encoding="utf-8")
    return d


if __name__ == "__main__":
    slugs = sys.argv[1:] or sorted(p.stem for p in SRC.glob("*.md"))
    for s in slugs:
        print("built", build(s).relative_to(ROOT))
