#!/usr/bin/env python3
"""Build /schools/<slug>-letters-of-recommendation/ pages from hand-written content files.

Each school has its own file in work/school-content/<slug>.md, written from scratch so that
pages do not share template prose. Format:

    ---
    key: value            (name, short, state, title, description, h1, eyebrow, updated, published)
                          published = first publish date; set once, never bump
    summary: Label=Value | Label=Value | ...
    card: line | line | line          (text for the summary graphic)
    related: path=anchor | path=anchor
    source: https://...   (optional) the official page the facts were checked against
    verified: YYYY-MM-DD  (optional) the day they were checked; shown under the summary box
    ---
    Opening paragraph(s)...

    ## Section heading
    Paragraph text. Blank lines separate paragraphs.
    - bullet item

    ## FAQ: Heading for the FAQ block
    ### Question?
    Answer paragraph.

Inline markup: [text](href) links and **bold**.
Each school file also carries `group` (required | optional | program | none) and `verdict`
(one line), which feed the /schools/ directory page built from work/schools-index.md.

Output: public/schools/<slug>-letters-of-recommendation/index.html and summary.svg,
plus public/schools/index.html (rebuilt on every run)
Usage: python3 work/build-school-pages.py [slug ...]
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "work" / "school-content"
OUT = ROOT / "public" / "schools"
BASE = "https://recommendation-letters.com"

HEAD_TAIL = """    <!-- Google tag (gtag.js) -->
    <script async src="https://www.googletagmanager.com/gtag/js?id=G-DQYZ36HTRY"></script>
    <script>
      window.dataLayer = window.dataLayer || [];
      function gtag(){dataLayer.push(arguments);}
      gtag('js', new Date());

      gtag('config', 'G-DQYZ36HTRY');
    </script>
  </head>"""

TOPBAR = """    <header class="topbar">
      <a class="brand" href="../../" aria-label="Recommendation Templates home">
        <span class="brand-mark" aria-hidden="true">LR</span>
        <span>Recommendation Templates</span>
      </a>
      <nav class="topnav" aria-label="Primary navigation">
        <a href="../../#templates">Letters of Recommendation</a>
        <details class="nav-dropdown">
          <summary>Blog</summary>
          <div class="nav-menu">
            <a href="../../medical-schools/">School Requirements</a>
            <a href="../../schools/">College Requirements</a>
            <a href="../../blog.html">All Articles</a>
          </div>
        </details>
        <a href="../../recommendation-letter-faq/">FAQ</a>
        <a href="../../cover-letter.html">Cover Letter</a>
        <a href="../../resignation.html">Resignation</a>
      </nav>
    </header>"""

FOOTER = """    <footer class="site-footer">
      <div>
        <a class="brand footer-brand" href="../../" aria-label="Recommendation Templates home">
          <span class="brand-mark" aria-hidden="true">LR</span>
          <span>Recommendation Templates</span>
        </a>
        <p>Editable recommendation letter templates for school, scholarship, work, and personal references.</p>
      </div>
      <nav class="footer-links" aria-label="Footer navigation">
        <a href="../../about.html">About Us</a>
        <a href="../../recommendation-letter-faq/">FAQ</a>
        <a href="../../privacy.html">Privacy</a>
        <a href="../../blog.html">Blog</a>
        <a href="../../medical-school-recommendation-letter-sample/">Medical School Templates</a>
      </nav>
    </footer>"""


def esc(s):
    return html.escape(s, quote=True)


def inline(s):
    s = esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', s)
    return s


def plain(s):
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1", s)


def parse(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    meta = {}
    for line in m.group(1).splitlines():
        k, _, v = line.partition(":")
        meta[k.strip()] = v.strip()
    return meta, m.group(2).strip()


LETTER_RE = re.compile(r"^:::letter (.+?)\n(.*?)\n:::\s*$", re.S | re.M)
MODEL_LABEL = "Model letter · illustrative, not a real applicant"


def extract_letters(body):
    """Pull `:::letter Title ... :::` blocks out of the body.

    Returns (body with @@LETTERn@@ placeholders, [(title, text), ...]). Inside a block, a blank
    line separates paragraphs, single newlines become line breaks, and a paragraph starting
    with ">> " is a note on the paragraph above it (shown on the page, left out of the copied
    text and the Word file).
    """
    letters = []

    def grab(m):
        letters.append((m.group(1).strip(), m.group(2)))
        return f"\n\n@@LETTER{len(letters) - 1}@@\n\n"

    return LETTER_RE.sub(grab, body), letters


def letter_parts(text):
    """[(kind, [lines])] with kind 'p' or 'note'."""
    out = []
    for para in re.split(r"\n\s*\n", text.strip()):
        lines = [l.strip() for l in para.splitlines() if l.strip()]
        if not lines:
            continue
        if lines[0].startswith(">> "):
            out.append(("note", [" ".join(lines)[3:].strip()]))
        else:
            out.append(("p", lines))
    return out


def letter_file(slug, i):
    return f"{slug}-model-letter{'' if i == 0 else '-' + str(i + 1)}.docx"


def model_letter_html(i, title, text, slug):
    rows = []
    for kind, lines in letter_parts(text):
        if kind == "note":
            rows.append(f'              <p class="letter-note"><strong>Why this works:</strong> {inline(lines[0])}</p>')
        else:
            rows.append("              <p data-letter-line>" + "<br />".join(inline(l) for l in lines) + "</p>")
    body = "\n".join(rows)
    return f"""<div class="model-letter" data-letter>
            <p class="model-letter-label">{MODEL_LABEL}</p>
            <article class="letter-preview">
              <h3>{esc(title)}</h3>
{body}
            </article>
            <p class="letter-actions">
              <button class="button secondary" type="button" data-copy-letter>Copy letter text</button>
              <a class="button secondary" href="{letter_file(slug, i)}" download>Download as Word (.docx)</a>
            </p>
          </div>"""


def write_letter_docx(path, title, text, date):
    """Write the letter as a real .docx. Output is byte-stable: fixed document dates and zip
    timestamps, and the file is only rewritten when its bytes change."""
    import datetime
    import io
    import zipfile

    from docx import Document
    from docx.shared import Inches, Pt, RGBColor

    doc = Document()
    for s in doc.sections:
        s.top_margin = s.bottom_margin = s.left_margin = s.right_margin = Inches(1)
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)
    style.paragraph_format.space_after = Pt(12)
    note = doc.add_paragraph()
    run = note.add_run("Model letter from recommendation-letters.com. It is an illustration, not a real "
                       "applicant's letter. Replace every name and detail with your own.")
    run.italic = True
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
    for kind, lines in letter_parts(text):
        if kind != "p":
            continue
        para = doc.add_paragraph()
        for n, line in enumerate(lines):
            if n:
                para.add_run().add_break()
            para.add_run(plain(line))
    when = datetime.datetime.strptime(date, "%Y-%m-%d")
    cp = doc.core_properties
    cp.title, cp.author, cp.last_modified_by, cp.comments = title, "Recommendation Templates", "", ""
    cp.created = cp.modified = when
    raw = io.BytesIO()
    doc.save(raw)
    out = io.BytesIO()
    with zipfile.ZipFile(raw) as src, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as dst:
        for name in sorted(src.namelist()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            dst.writestr(info, src.read(name), compresslevel=9)
    data = out.getvalue()
    if not path.exists() or path.read_bytes() != data:
        path.write_bytes(data)


def school_search_box(base, heading=None):
    """The "find a school" box. `base` is the path from the page to the site root ("./", "../")."""
    head = f'\n        <h2 id="schoolSearchTitle">{esc(heading)}</h2>' if heading else ""
    return f"""<div class="school-search" data-school-search data-base="{base}">{head}
          <label class="sr-only" for="schoolSearchInput">Search by school name</label>
          <div class="search-wrap school-search-field">
            <input id="schoolSearchInput" type="search" placeholder="Type a school name: MIT, Yale, Harvard Medical…" autocomplete="off" role="combobox" aria-expanded="false" aria-controls="schoolSearchResults" />
          </div>
          <ul class="school-search-results" id="schoolSearchResults" role="listbox" hidden></ul>
        </div>"""


def build_search_index():
    """Write public/school-search.json: every college and medical school page, for the search box."""
    rows = []
    for p in sorted(SRC.glob("*.md")):
        m, body = parse(p)
        rows.append({"n": m["name"], "s": m["short"], "p": m["state"], "t": "College",
                     "u": f"schools/{p.stem}-letters-of-recommendation/", "v": m["verdict"],
                     "l": 1 if LETTER_RE.search(body) else 0})
    for p in sorted((ROOT / "work" / "med-school-content").glob("*.md")):
        m, body = parse(p)
        rows.append({"n": m["name"], "s": m["short"], "p": m["city"], "t": "Medical school",
                     "u": f"medical-schools/{p.stem}/letters-of-recommendation/", "v": m["verdict"],
                     "l": 1 if LETTER_RE.search(body) else 0})
    rows.sort(key=lambda r: r["n"].lower())
    out = ROOT / "public" / "school-search.json"
    out.write_text(json.dumps(rows, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    return out


def blocks(body):
    """Split body into (kind, payload) blocks."""
    out = []
    for chunk in re.split(r"\n\s*\n", body):
        lines = [l.rstrip() for l in chunk.strip().splitlines() if l.strip()]
        if not lines:
            continue
        i = 0
        while i < len(lines):
            l = lines[i]
            if l.startswith("## "):
                out.append(("h2", l[3:].strip()))
                i += 1
            elif l.startswith("### "):
                out.append(("h3", l[4:].strip()))
                i += 1
            elif l.startswith("- "):
                items = []
                while i < len(lines) and lines[i].startswith("- "):
                    items.append(lines[i][2:].strip())
                    i += 1
                out.append(("ul", items))
            else:
                para = []
                while i < len(lines) and not lines[i].startswith(("## ", "### ", "- ")):
                    para.append(lines[i].strip())
                    i += 1
                out.append(("p", " ".join(para)))
    return out


def render_article(bl, letters=None, slug=None):
    """Render blocks; returns (intro_html, article_html, faq_items, faq_heading).

    `## Heading {#some-id}` gives the heading that id. With `letters` (from extract_letters),
    @@LETTERn@@ placeholders become model letters.
    """
    intro, sections, faq, faq_heading = [], [], [], None
    current = None  # list of html strings for the open section
    in_faq = False
    q = None
    for kind, val in bl:
        if kind == "h2":
            if val.startswith("FAQ:"):
                in_faq = True
                faq_heading = val[4:].strip()
                current = None
                continue
            in_faq = False
            hid = re.match(r"(.*?)\s*\{#([a-z0-9-]+)\}$", val)
            current = [f'<h2 id="{hid.group(2)}">{inline(hid.group(1))}</h2>' if hid else f"<h2>{inline(val)}</h2>"]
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
        if letters and kind == "p" and val.startswith("@@LETTER"):
            n = int(re.search(r"\d+", val).group())
            target.append(model_letter_html(n, letters[n][0], letters[n][1], slug))
        elif kind == "h3":
            target.append(f"<h3>{inline(val)}</h3>")
        elif kind == "p":
            target.append(f"<p>{inline(val)}</p>")
        elif kind == "ul":
            target.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in val) + "</ul>")
    art = "\n".join(
        "        <section>\n          " + "\n          ".join(s) + "\n        </section>" for s in sections
    )
    return "\n        ".join(intro), art, faq, faq_heading


def svg_card(meta):
    lines = [x.strip() for x in meta["card"].split("|")]
    h = 110 + 44 * len(lines)
    rows = []
    for i, line in enumerate(lines):
        y = 104 + i * 44
        rows.append(
            f'<circle cx="44" cy="{y - 6}" r="7" fill="#1d4ed8"/>'
            f'<text x="62" y="{y}" font-size="19" fill="#111c33">{esc(line)}</text>'
        )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="760" height="{h}" viewBox="0 0 760 {h}" '
        f'role="img" aria-label="{esc(meta["short"])} letters of recommendation summary">'
        f'<rect width="760" height="{h}" rx="18" fill="#f3f6ff"/>'
        f'<rect x="0" y="0" width="760" height="62" rx="18" fill="#1d4ed8"/>'
        f'<rect x="0" y="40" width="760" height="22" fill="#1d4ed8"/>'
        f'<text x="30" y="40" font-size="22" font-weight="700" fill="#ffffff" '
        f'font-family="Helvetica, Arial, sans-serif">{esc(meta["short"])} letters of recommendation at a glance</text>'
        f'<g font-family="Helvetica, Arial, sans-serif">{"".join(rows)}</g></svg>\n'
    )


# Rough geographic order, so a school's neighbours in the ring are in the same or a nearby state.
REGION_ORDER = [
    "Washington", "California", "Arizona", "Texas", "Minnesota", "Wisconsin", "Illinois",
    "Michigan", "Indiana", "Ohio", "Pennsylvania", "New Jersey", "New York", "New Hampshire", "Connecticut",
    "Rhode Island", "Massachusetts", "Maryland", "Washington, D.C.", "Virginia", "North Carolina", "South Carolina",
    "Georgia", "Tennessee", "Florida",
]
STATE_ALIAS = {"DC": "Washington, D.C.", "Washington, DC": "Washington, D.C."}


def state_rank(state):
    state = STATE_ALIAS.get(state.strip(), state.strip())
    return (REGION_ORDER.index(state) if state in REGION_ORDER else len(REGION_ORDER), state)


def neighbours(entries, slug, n=2):
    """entries: (slug, state, name) for every page in one cluster. Returns the n pages on each
    side of `slug` in a ring ordered by region, so every page is linked from 2n siblings."""
    ring = sorted(entries, key=lambda e: (state_rank(e[1]), e[2].lower()))
    i = next(k for k, e in enumerate(ring) if e[0] == slug)
    picks = [ring[(i + k) % len(ring)] for k in [*range(-n, 0), *range(1, n + 1)]]
    return [e for e in dict.fromkeys(picks) if e[0] != slug]


def add_siblings(related, siblings):
    """Append sibling links the hand-written related list does not already have."""
    have = {p.strip() for p, _ in related}
    return related + [[p, a] for p, a in siblings if p not in have]


_ENTRIES = None


def school_entries():
    global _ENTRIES
    if _ENTRIES is None:
        _ENTRIES = []
        for p in sorted(SRC.glob("*.md")):
            m, _ = parse(p)
            _ENTRIES.append((p.stem, m["state"], m["short"]))
    return _ENTRIES


def build(slug):
    meta, body = parse(SRC / f"{slug}.md")
    url = f"{BASE}/schools/{slug}-letters-of-recommendation/"
    body, letters = extract_letters(body)
    intro, article, faq, faq_heading = render_article(blocks(body), letters, slug)
    summary = [x.split("=", 1) for x in meta["summary"].split("|")]
    related = [x.split("=", 1) for x in meta["related"].split("|")]
    related = add_siblings(related, [
        (f"../{s}-letters-of-recommendation/", f"{name} letters of recommendation")
        for s, _, name in neighbours(school_entries(), slug)
    ])
    lines = len(meta["card"].split("|"))
    svg_h = 110 + 44 * lines

    schemas = [
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{BASE}/"},
                {"@type": "ListItem", "position": 2, "name": "Schools", "item": f"{BASE}/schools/"},
                {"@type": "ListItem", "position": 3, "name": meta["name"], "item": url},
            ],
        },
        {
            "@context": "https://schema.org",
            "@type": "Article",
            "headline": meta["h1"],
            "description": meta["description"],
            "mainEntityOfPage": url,
            "datePublished": meta["published"],
            "dateModified": meta["updated"],
            "image": url + "summary.svg",
            "author": {"@type": "Organization", "name": "Recommendation Templates"},
        },
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": qq,
                    "acceptedAnswer": {"@type": "Answer", "text": " ".join(plain(a) for a in aa)},
                }
                for qq, aa in faq
            ],
        },
    ]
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
    related_html = "\n          ".join(f'<a href="{esc(p.strip())}">{esc(a.strip())}</a>' for p, a in related)
    # Pages with the newer blocks load the letter script and a fresh stylesheet URL; the rest
    # are left byte-for-byte as they were.
    new_blocks = bool(letters or meta.get("verified"))
    css = "../../styles.css?v=6" if new_blocks else "../../styles.css"
    letter_js = '\n    <script src="../../letter-tools.js?v=1" defer></script>' if letters else ""
    verified_html = ""
    if meta.get("verified"):
        import datetime
        day = datetime.datetime.strptime(meta["verified"], "%Y-%m-%d")
        verified_html = (
            f'\n\n      <p class="verified-line">The requirements above were checked against <a href="{esc(meta["source"])}">'
            f'{esc(meta["short"])}\'s official instructions</a> on {day.strftime("%B")} {day.day}, {day.year}.'
            + (' <a href="#sample-letter">Jump to the sample letter</a>.' if letters else "") + "</p>"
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
    <link rel="stylesheet" href="{css}" />
    <link rel="icon" href="../../favicon.ico" sizes="32x32" />
    <link rel="icon" href="../../favicon.svg" type="image/svg+xml" />
    <link rel="apple-touch-icon" href="../../apple-touch-icon.png" />{letter_js}
{ld}
{HEAD_TAIL}
  <body>
{TOPBAR}
    <main>
      <nav class="breadcrumbs" aria-label="Breadcrumb">
        <a href="../../">Home</a>
        <span aria-hidden="true">/</span>
        <a href="../../schools/">Schools</a>
        <span aria-hidden="true">/</span>
        <span>{esc(meta['name'])}</span>
      </nav>

      <section class="template-page-hero keyword-page-hero">
        <p class="eyebrow">{esc(meta['eyebrow'])}</p>
        <h1>{esc(meta['h1'])}</h1>
        {intro}
      </section>

      <section class="keyword-summary" aria-label="Requirements summary" id="requirements">
        {summary_html}
      </section>{verified_html}

      <article class="blog-article">
        <figure>
          <img src="summary.svg" width="760" height="{svg_h}" loading="lazy" alt="{esc(meta['short'])} letters of recommendation summary: {esc('; '.join(x.strip() for x in meta['card'].split('|')))}" style="max-width:100%;height:auto" />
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
{FOOTER}
  </body>
</html>
"""
    d = OUT / f"{slug}-letters-of-recommendation"
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.html").write_text(page, encoding="utf-8")
    (d / "summary.svg").write_text(svg_card(meta), encoding="utf-8")
    for i, (title, text) in enumerate(letters):
        write_letter_docx(d / letter_file(slug, i), title, text, meta["updated"])
    return d


GROUPS = [
    ("required", "Schools that require letters of recommendation",
     "Every first-year applicant to these schools submits at least one letter or teacher evaluation."),
    ("optional", "Schools where letters are optional",
     "Your application is complete without a letter, but these schools will read one if you send it."),
    ("program", "Letters only for honors programs, invitations or special reviews",
     "General admission does not use letters here, but a specific program or an invitation step does."),
    ("none", "Schools that do not use letters of recommendation",
     "These schools make first-year decisions without reading letters."),
]
GROUP_LABEL = {"required": "Required", "optional": "Optional", "program": "Program-only", "none": "Not used"}


def index_svg(counts):
    total = sum(n for _, n in counts)
    colors = ["#1d4ed8", "#7ea2f5", "#f5a524", "#8a8f98"]
    bars = []
    for i, ((label, n), c) in enumerate(zip(counts, colors)):
        y = 96 + i * 46
        w = round(440 * n / total)
        bars.append(
            f'<text x="30" y="{y + 20}" font-size="18" fill="#111c33">{esc(label)}</text>'
            f'<rect x="190" y="{y}" width="{w}" height="28" rx="6" fill="{c}"/>'
            f'<text x="{200 + w}" y="{y + 20}" font-size="18" font-weight="700" fill="#111c33">{n} schools</text>'
        )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="760" height="300" viewBox="0 0 760 300" '
        'role="img" aria-label="Which colleges require letters of recommendation, by group">'
        '<rect width="760" height="300" rx="18" fill="#f3f6ff"/>'
        '<rect x="0" y="0" width="760" height="62" rx="18" fill="#1d4ed8"/>'
        '<rect x="0" y="40" width="760" height="22" fill="#1d4ed8"/>'
        f'<text x="30" y="40" font-size="22" font-weight="700" fill="#ffffff" font-family="Helvetica, Arial, sans-serif">'
        f'Letters of recommendation at {total} US universities</text>'
        f'<g font-family="Helvetica, Arial, sans-serif">{"".join(bars)}</g></svg>\n'
    )


def build_index():
    """Build public/schools/index.html from the same per-school sources plus work/schools-index.md."""
    meta, body = parse(ROOT / "work" / "schools-index.md")
    url = f"{BASE}/schools/"
    intro, article, faq, faq_heading = render_article(blocks(body))
    schools = []
    for p in sorted(SRC.glob("*.md")):
        m, _ = parse(p)
        m["slug"] = p.stem
        schools.append(m)
    order = [g for g, _, _ in GROUPS]
    schools.sort(key=lambda m: (order.index(m["group"]), m["short"].lower()))

    def href(m):
        return f"./{m['slug']}-letters-of-recommendation/"

    rows = "\n".join(
        f'              <tr><td><a href="{href(m)}">{esc(m["short"])}</a></td><td>{esc(m["state"])}</td>'
        f"<td>{GROUP_LABEL[m['group']]}</td><td>{esc(m['verdict'])}</td></tr>"
        for m in schools
    )
    group_html = []
    for g, h2, lead in GROUPS:
        cards = "\n".join(
            f"""          <article class="blog-card">
            <p class="eyebrow">{esc(m['state'])}</p>
            <h3><a href="{href(m)}">{esc(m['short'])} letters of recommendation</a></h3>
            <p>{esc(m['verdict'])}.</p>
          </article>"""
            for m in schools if m["group"] == g
        )
        n = sum(1 for m in schools if m["group"] == g)
        group_html.append(f"""      <section class="seo-copy" id="{g}">
        <p class="eyebrow">{GROUP_LABEL[g]} &middot; {n} schools</p>
        <h2>{esc(h2)}</h2>
        <p>{esc(lead)}</p>
        <div class="blog-grid">
{cards}
        </div>
      </section>""")

    schemas = [
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{BASE}/"},
                {"@type": "ListItem", "position": 2, "name": "Schools", "item": url},
            ],
        },
        {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "name": meta["h1"],
            "description": meta["description"],
            "url": url,
            "dateModified": meta["updated"],
            "mainEntity": {
                "@type": "ItemList",
                "numberOfItems": len(schools),
                "itemListElement": [
                    {"@type": "ListItem", "position": i + 1, "name": m["name"],
                     "url": f"{BASE}/schools/{m['slug']}-letters-of-recommendation/"}
                    for i, m in enumerate(schools)
                ],
            },
        },
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": qq,
                 "acceptedAnswer": {"@type": "Answer", "text": " ".join(plain(a) for a in aa)}}
                for qq, aa in faq
            ],
        },
    ]
    ld = "\n".join(
        f'    <script type="application/ld+json">{json.dumps(s, ensure_ascii=False)}</script>' for s in schemas
    )
    faq_html = "\n".join(
        f"          <details>\n            <summary>{inline(qq)}</summary>\n"
        + "".join(f"            <p>{inline(a)}</p>\n" for a in aa)
        + "          </details>"
        for qq, aa in faq
    )
    counts = [(GROUP_LABEL[g], sum(1 for m in schools if m["group"] == g)) for g, _, _ in GROUPS]
    alt = "Which colleges require letters of recommendation: " + "; ".join(f"{l}: {n} schools" for l, n in counts)
    up = lambda s: s.replace('"../../', '"../')  # index lives one level higher than school pages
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
    <link rel="stylesheet" href="../styles.css?v=6" />
    <link rel="icon" href="../favicon.ico" sizes="32x32" />
    <link rel="icon" href="../favicon.svg" type="image/svg+xml" />
    <link rel="apple-touch-icon" href="../apple-touch-icon.png" />
    <script src="../school-search.js?v=1" defer></script>
{ld}
{HEAD_TAIL}
  <body>
{up(TOPBAR)}
    <main>
      <nav class="breadcrumbs" aria-label="Breadcrumb">
        <a href="../">Home</a>
        <span aria-hidden="true">/</span>
        <span>Schools</span>
      </nav>

      <section class="template-page-hero">
        <p class="eyebrow">{esc(meta['eyebrow'])}</p>
        <h1>{esc(meta['h1'])}</h1>
        {intro}
        {school_search_box("../")}
      </section>

      <section class="seo-copy" id="at-a-glance">
        <p class="eyebrow">At a glance</p>
        <h2>Which colleges require letters of recommendation: all {len(schools)} schools</h2>
        <figure>
          <img src="summary.svg" width="760" height="300" loading="lazy" alt="{esc(alt)}" style="max-width:100%;height:auto" />
        </figure>
        <div class="table-scroll">
          <table class="length-table">
            <thead><tr><th>School</th><th>State</th><th>Letters</th><th>What to send</th></tr></thead>
            <tbody>
{rows}
            </tbody>
          </table>
        </div>
      </section>

{chr(10).join(group_html)}

      <article class="blog-article">
{article}
      </article>

      <section class="seo-copy" id="faq">
        <p class="eyebrow">Common questions</p>
        <h2>{inline(faq_heading)}</h2>
        <div class="faq-list">
{faq_html}
        </div>
      </section>
    </main>
{up(FOOTER)}
  </body>
</html>
"""
    (OUT / "index.html").write_text(page, encoding="utf-8")
    (OUT / "summary.svg").write_text(index_svg(counts), encoding="utf-8")
    return OUT / "index.html"


if __name__ == "__main__":
    slugs = sys.argv[1:] or sorted(p.stem for p in SRC.glob("*.md"))
    for s in slugs:
        print("built", build(s).relative_to(ROOT))
    print("built", build_index().relative_to(ROOT))
    print("built", build_search_index().relative_to(ROOT))
