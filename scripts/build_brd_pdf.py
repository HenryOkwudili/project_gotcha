#!/usr/bin/env python3
"""Build resource/BRD.pdf from docs/BRD.md.

BRD.md is the source of truth; never edit the PDF by hand.

Needs: Python packages `markdown` and `pypdf`, and Google Chrome or Chromium 131+
(CSS page-margin boxes give the page numbers).

    pip install markdown pypdf
    python3 scripts/build_brd_pdf.py            # writes resource/BRD.pdf
    CHROME=/path/to/chrome python3 scripts/build_brd_pdf.py

Layout: cover page (title + document-control table from the top of BRD.md),
table of contents with page numbers (two render passes), then the body with
each numbered section on a new page.
"""

import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

import markdown
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "BRD.md"
OUT = ROOT / "resource" / "BRD.pdf"

CHROME_CANDIDATES = [
    os.environ.get("CHROME", ""),
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    shutil.which("google-chrome") or "",
    shutil.which("chromium") or "",
    shutil.which("chromium-browser") or "",
]

CSS = """
@page {
  size: A4;
  margin: 20mm 16mm 18mm 16mm;
  @top-left { content: "Gotcha: Business Requirements Document"; font: 8pt 'Helvetica Neue', Arial, sans-serif; color: #7a8394; }
  @top-right { content: "v__VERSION__ · __DATE__"; font: 8pt 'Helvetica Neue', Arial, sans-serif; color: #7a8394; }
  @bottom-center { content: "Page " counter(page) " of " counter(pages); font: 8pt 'Helvetica Neue', Arial, sans-serif; color: #7a8394; }
}
@page cover { margin: 0; @top-left { content: none } @top-right { content: none } @bottom-center { content: none } }
html { font-variant-ligatures: none; font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; font-size: 9.6pt; line-height: 1.45; color: #1d2433; }
body { margin: 0; }
.cover { page: cover; height: 297mm; box-sizing: border-box; padding: 42mm 22mm 20mm 22mm; background: #0f1b2d; color: #fff; break-after: page; position: relative; }
.cover .kicker { text-transform: uppercase; letter-spacing: .18em; font-size: 9pt; color: #7fb3ff; margin-bottom: 8mm; }
.cover h1 { font-size: 27pt; line-height: 1.15; margin: 0 0 6mm 0; font-weight: 700; color: #fff; border: 0; }
.cover .rule { width: 28mm; height: 2px; background: #7fb3ff; margin: 0 0 14mm 0; }
.cover table { width: 100%; border-collapse: collapse; font-size: 10pt; margin-top: 4mm; }
.cover th, .cover td { border: 0; border-bottom: 1px solid rgba(255,255,255,.14); padding: 3.2mm 2mm; color: #e7edf7; background: none; text-align: left; vertical-align: top; }
.cover tr td:first-child { width: 38mm; color: #9fb4d3; font-weight: 600; }
.cover thead { display: none; }
.cover code { background: rgba(255,255,255,.08); color: #fff; }
.cover strong, .cover em { color: inherit; }
.cover tr:nth-child(even) td { background: none; }
.cover td:first-child { white-space: normal; color: #9fb4d3; }
.cover .foot { position: absolute; bottom: 18mm; left: 22mm; right: 22mm; font-size: 8pt; color: #9fb4d3; }
.toc { break-after: page; }
.toc h2 { break-before: auto; }
.toc ol { list-style: none; padding: 0; margin: 0; }
.toc li { display: flex; align-items: baseline; margin: 1.1mm 0; }
.toc li.l3 { padding-left: 7mm; font-size: 8.8pt; color: #3a4456; margin: .6mm 0; }
.toc li.l2 { font-weight: 600; margin-top: 2.4mm; }
.toc .t { flex: 0 1 auto; }
.toc .dots { flex: 1 1 auto; border-bottom: 1px dotted #b9c1cf; margin: 0 2mm; transform: translateY(-1mm); }
.toc .p { flex: 0 0 auto; font-variant-numeric: tabular-nums; }
.toc a { color: inherit; text-decoration: none; }
h1, h2, h3, h4 { color: #0f1b2d; line-height: 1.25; break-after: avoid; }
h2 { font-size: 16pt; margin: 0 0 4mm 0; padding-bottom: 2mm; border-bottom: 2px solid #2f6fdb; break-before: page; }
h3 { font-size: 12pt; margin: 6mm 0 2.5mm 0; }
h4 { font-size: 10.2pt; margin: 5mm 0 2mm 0; color: #2f4a77; }
.intro h2 { break-before: auto; }
.intro + h2 { break-before: auto; margin-top: 6mm; }
p { margin: 0 0 2.6mm 0; orphans: 3; widows: 3; }
ul, ol { margin: 0 0 3mm 0; padding-left: 6mm; }
li { margin: .6mm 0; }
code { font-family: Menlo, Consolas, monospace; font-size: 8pt; background: #eef2f8; padding: .2mm 1mm; border-radius: 2px; overflow-wrap: anywhere; }
table { width: 100%; border-collapse: collapse; margin: 2mm 0 4mm 0; font-size: 8.2pt; line-height: 1.35; }
thead { display: table-header-group; }
th { background: #1f3354; color: #fff; text-align: left; font-weight: 600; padding: 1.6mm 1.8mm; vertical-align: bottom; }
td { padding: 1.4mm 1.8mm; border-bottom: 1px solid #dfe4ec; vertical-align: top; overflow-wrap: normal; word-break: normal; }
tr:nth-child(even) td { background: #f6f8fb; }
tr { break-inside: avoid; }
td:first-child { font-weight: 600; color: #1f3354; }
td.id, .nw { white-space: nowrap; }
h4 + table { break-inside: avoid; }
h4 + table td:first-child { width: 34mm; white-space: normal; }
strong { color: #0f1b2d; }
em { color: #3a4456; }
blockquote { margin: 0 0 3mm 0; padding: 2mm 4mm; border-left: 3px solid #2f6fdb; background: #f3f7fd; }
"""


def find_chrome():
    for c in CHROME_CANDIDATES:
        if c and Path(c).exists():
            return c
    sys.exit("Chrome/Chromium not found; set CHROME=/path/to/chrome")


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def split_source(md_text):
    """Return (title, cover_table_md, body_md). Cover = H1 + the first table under it."""
    lines = md_text.splitlines()
    assert lines[0].startswith("# "), "BRD.md must start with an H1 title"
    title = lines[0][2:].strip()
    i = 1
    while i < len(lines) and not lines[i].startswith("|"):
        i += 1
    start = i
    while i < len(lines) and lines[i].startswith("|"):
        i += 1
    return title, "\n".join(lines[start:i]), "\n".join(lines[i:]).strip() + "\n"


def meta(cover_md, key):
    m = re.search(r"\|\s*\*\*" + re.escape(key) + r"\*\*\s*\|\s*(.+?)\s*\|", cover_md)
    return re.sub(r"[*_`]", "", m.group(1)) if m else ""


def headings(body_md):
    out = []
    for line in body_md.splitlines():
        m = re.match(r"^(##|###) (.+)$", line)
        if m:
            out.append((len(m.group(1)), m.group(2).strip()))
    return out


def plain(text):
    return re.sub(r"[`*_]", "", text)


def build_html(title, cover_md, body_md, pages):
    md = markdown.Markdown(extensions=["tables", "sane_lists", "attr_list"])
    cover_html = md.convert(cover_md)
    md.reset()
    # split body: text before the first "## " is an intro shown after the TOC
    m = re.search(r"^## ", body_md, flags=re.M)
    intro_md, sections_md = body_md[: m.start()], body_md[m.start():]
    intro_html = md.convert(intro_md)
    md.reset()
    # anchor every h2/h3 so the TOC can link to it
    def anchor(mt):
        level, text = len(mt.group(1)), mt.group(2).strip()
        return f"{mt.group(1)} {text} {{#{slug(plain(text))}}}"
    sections_md = re.sub(r"^(##|###) (.+)$", anchor, sections_md, flags=re.M)
    body_html = md.convert(sections_md)
    # keep short IDs (FR-001, OBJ-1, A-1, P8) on one line
    body_html = re.sub(r"<td>([A-Z]{1,5}-\d{1,3})</td>", r'<td class="id">\1</td>', body_html)
    # never break an ID such as FR-010 at its hyphen
    body_html = re.sub(r"(?<![\w-])([A-Z]{1,5}-\d{1,3})(?!\w)", r'<span class="nw">\1</span>', body_html)

    items = []
    for (level, text), page in zip(headings(body_md), pages):
        t = html.escape(plain(text))
        items.append(
            f'<li class="l{level}"><a class="t" href="#{slug(plain(text))}">{t}</a>'
            f'<span class="dots"></span><span class="p">{page}</span></li>'
        )
    version, date = meta(cover_md, "Version").split(" ")[0], meta(cover_md, "Date")
    css = CSS.replace("__VERSION__", html.escape(version)).replace("__DATE__", html.escape(date))
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{html.escape(title)}</title>
<style>{css}</style></head><body>
<section class="cover"><div class="kicker">Business Requirements Document</div>
<h1>{html.escape(title)}</h1><div class="rule"></div>{cover_html}
<div class="foot">Generated from docs/BRD.md, the editable source of truth. Do not edit this PDF.</div></section>
<section class="toc"><h2>Contents</h2><ol>{''.join(items)}</ol></section>
<section class="intro">{intro_html}</section>
{body_html}
</body></html>"""


def render(chrome, html_text, pdf_path):
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "brd.html"
        src.write_text(html_text, encoding="utf-8")
        subprocess.run(
            [chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
             f"--user-data-dir={tmp}/profile", f"--print-to-pdf={pdf_path}", src.as_uri()],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )


def norm(s):
    """Letters and digits only: PDF text extraction varies in spacing, hyphens and ligatures."""
    s = unicodedata.normalize("NFKC", s).lower()
    return re.sub(r"[^a-z0-9]+", "", s)


def locate_pages(pdf_path, heads, body_start):
    """Page number (1-based) of each heading, searched in order from the first body page.

    body_start is text that opens the body (after the TOC), so TOC pages are skipped.
    """
    texts = [norm(p.extract_text() or "") for p in PdfReader(str(pdf_path)).pages]
    marker = norm(body_start)
    cursor = next(i for i, t in enumerate(texts) if i > 1 and marker in t)
    pages = []
    for level, text in heads:
        needle = norm(plain(text))
        found = None
        for i in range(cursor, len(texts)):
            if needle in texts[i]:
                found = i
                break
        if found is None:
            sys.exit(f"heading not found in PDF: {text!r}")
        pages.append(found + 1)
        cursor = found
    return pages


def main():
    chrome = find_chrome()
    title, cover_md, body_md = split_source(SRC.read_text(encoding="utf-8"))
    heads = headings(body_md)
    with tempfile.TemporaryDirectory() as tmp:
        draft = Path(tmp) / "draft.pdf"
        render(chrome, build_html(title, cover_md, body_md, ["00"] * len(heads)), draft)
        intro = body_md[: re.search(r"^## ", body_md, flags=re.M).start()].strip()
        first_line = plain(intro.splitlines()[0])[:60] if intro else plain(heads[0][1])
        pages = locate_pages(draft, heads, first_line)
    OUT.parent.mkdir(exist_ok=True)
    render(chrome, build_html(title, cover_md, body_md, pages), OUT)
    n = len(PdfReader(str(OUT)).pages)
    print(f"wrote {OUT.relative_to(ROOT)} ({n} pages, {len(heads)} TOC entries)")


if __name__ == "__main__":
    main()
