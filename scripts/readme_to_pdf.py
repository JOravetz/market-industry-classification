#!/usr/bin/env python3
"""Convert README.md to a Bloomberg-terminal-styled dark PDF."""

import re
from pathlib import Path

import markdown
from weasyprint import HTML

PROJECT_ROOT = Path(__file__).resolve().parent.parent
README_PATH = PROJECT_ROOT / "README.md"
OUTPUT_PATH = PROJECT_ROOT / "README.pdf"

# ─── Bloomberg "Terminal Luxe" Theme ─────────────────────────────────────────
#
# Palette:
#   Background:  #0a0e17 (deep void), #111827 (panel), #1a2035 (elevated)
#   Amber:       #f59e0b (primary accent -- Bloomberg signature)
#   Green:       #10b981 (positive/data -- terminal green)
#   Cyan:        #06b6d4 (links/interactive)
#   Red:         #ef4444 (alerts)
#   Text:        #e2e8f0 (primary), #94a3b8 (muted), #64748b (dimmed)
#
# Typography:
#   Headings:    "Barlow Condensed" -- industrial, compressed, authoritative
#   Body:        "Source Serif 4" -- refined serif for dense reading
#   Data/Code:   "IBM Plex Mono" -- the professional monospace
# ─────────────────────────────────────────────────────────────────────────────

CSS = r"""
@import url('https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@400;500;600;700;800&family=Source+Serif+4:opsz,wght@8..60,300;8..60,400;8..60,600;8..60,700&family=IBM+Plex+Mono:wght@400;500;600&display=swap');

/* ═══════════════════════════════════════════════════
   PAGE SETUP
   ═══════════════════════════════════════════════════ */

@page {
    size: A4;
    margin: 22mm 18mm 22mm 18mm;
    background: #0a0e17;

    @bottom-right {
        content: counter(page) " / " counter(pages);
        font-family: "IBM Plex Mono", monospace;
        font-weight: 500;
        font-size: 7pt;
        color: #64748b;
    }
}

@page :first {
    margin-top: 18mm;
}

/* ═══════════════════════════════════════════════════
   FOUNDATION
   ═══════════════════════════════════════════════════ */

:root {
    --bg-void: #0a0e17;
    --bg-panel: #111827;
    --bg-elevated: #1a2035;
    --bg-surface: #1e293b;

    --amber: #f59e0b;
    --amber-dim: #b45309;
    --amber-glow: #fbbf24;
    --green: #10b981;
    --green-dim: #065f46;
    --cyan: #06b6d4;
    --cyan-dim: #0e7490;
    --red: #ef4444;
    --magenta: #d946ef;

    --text-primary: #e2e8f0;
    --text-secondary: #94a3b8;
    --text-dimmed: #64748b;
    --text-muted: #475569;

    --border-subtle: #1e293b;
    --border-medium: #334155;
    --border-accent: #f59e0b;
}

* {
    box-sizing: border-box;
}

body {
    font-family: "Source Serif 4", "Georgia", "Times New Roman", serif;
    font-size: 9.5pt;
    font-weight: 400;
    line-height: 1.7;
    color: var(--text-primary);
    background: var(--bg-void);
    orphans: 3;
    widows: 3;
    font-optical-sizing: auto;
}

/* ═══════════════════════════════════════════════════
   TITLE BLOCK -- first page hero treatment
   ═══════════════════════════════════════════════════ */

h1 {
    font-family: "Barlow Condensed", "Arial Narrow", sans-serif;
    font-weight: 800;
    text-transform: uppercase;
    margin: 0 0 4pt 0;
    padding: 0 0 14pt 0;
    border-bottom: 2.5pt solid var(--amber);
    page-break-after: avoid;
    line-height: 1.0;
    font-size: 0; /* collapse -- children carry their own sizes */
}

h1 .title-stock {
    font-size: 42pt;
    color: var(--amber);
    letter-spacing: -0.01em;
}

h1 .title-miner {
    font-size: 42pt;
    color: var(--cyan);
    letter-spacing: -0.01em;
}

h1 .title-subtitle {
    display: block;
    font-size: 20pt;
    font-weight: 600;
    color: var(--text-secondary);
    letter-spacing: 0.06em;
    margin-top: 4pt;
}

/* ═══════════════════════════════════════════════════
   SECTION HEADINGS
   ═══════════════════════════════════════════════════ */

h2 {
    font-family: "Barlow Condensed", "Arial Narrow", sans-serif;
    font-size: 18pt;
    font-weight: 700;
    color: var(--amber);
    text-transform: uppercase;
    letter-spacing: 0.04em;
    margin: 30pt 0 8pt 0;
    padding: 0 0 6pt 0;
    border-bottom: 1pt solid var(--border-medium);
    page-break-after: avoid;
    line-height: 1.15;
}

h3 {
    font-family: "Barlow Condensed", "Arial Narrow", sans-serif;
    font-size: 13pt;
    font-weight: 600;
    color: var(--cyan);
    letter-spacing: 0.02em;
    margin: 22pt 0 6pt 0;
    page-break-after: avoid;
    line-height: 1.2;
}

h4 {
    font-family: "IBM Plex Mono", monospace;
    font-size: 9pt;
    font-weight: 600;
    color: var(--green);
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin: 16pt 0 5pt 0;
    page-break-after: avoid;
}

/* ═══════════════════════════════════════════════════
   PARAGRAPHS, LINKS, EMPHASIS
   ═══════════════════════════════════════════════════ */

p {
    margin: 0 0 8pt 0;
    color: var(--text-primary);
}

a {
    color: var(--cyan);
    text-decoration: none;
    border-bottom: 0.5pt dotted var(--cyan-dim);
}

strong {
    font-weight: 700;
    color: #ffffff;
}

em {
    font-style: italic;
    color: var(--text-secondary);
}

/* ═══════════════════════════════════════════════════
   INLINE CODE -- amber terminal chip
   ═══════════════════════════════════════════════════ */

code {
    font-family: "IBM Plex Mono", "Fira Code", Consolas, monospace;
    font-size: 8pt;
    font-weight: 500;
    background: var(--bg-elevated);
    color: var(--amber-glow);
    padding: 1.5pt 5pt;
    border-radius: 2pt;
    border: 0.5pt solid var(--border-medium);
    letter-spacing: 0.01em;
}

/* ═══════════════════════════════════════════════════
   CODE BLOCKS -- deep terminal panel
   ═══════════════════════════════════════════════════ */

pre {
    background: #060a12;
    border: 1pt solid var(--border-medium);
    border-left: 3pt solid var(--green-dim);
    padding: 12pt 14pt;
    border-radius: 3pt;
    margin: 8pt 0 14pt 0;
    line-height: 1.55;
    page-break-inside: avoid;
    overflow-x: auto;
}

pre code {
    background: none;
    color: var(--green);
    padding: 0;
    border: none;
    font-size: 7.5pt;
    font-weight: 400;
    border-radius: 0;
    letter-spacing: 0;
}

/* ═══════════════════════════════════════════════════
   TABLES -- Bloomberg data grid
   ═══════════════════════════════════════════════════ */

table {
    width: 100%;
    border-collapse: collapse;
    margin: 8pt 0 14pt 0;
    font-size: 8.5pt;
    page-break-inside: auto;
    border: 1pt solid var(--border-medium);
    border-radius: 3pt;
}

thead {
    display: table-header-group;
}

tr {
    page-break-inside: avoid;
    page-break-after: auto;
}

th {
    background: var(--bg-surface);
    color: var(--amber);
    font-family: "Barlow Condensed", "Arial Narrow", sans-serif;
    font-weight: 600;
    font-size: 7.5pt;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    text-align: left;
    padding: 6pt 10pt;
    border-bottom: 1.5pt solid var(--amber-dim);
}

td {
    padding: 5pt 10pt;
    border-bottom: 0.5pt solid var(--border-subtle);
    vertical-align: top;
    color: var(--text-primary);
    text-align: right;
}

/* Last column is typically the description -- left-align */
td:last-child,
th:last-child {
    text-align: left;
}

/* First column: right-aligned label/number */
td:first-child {
    text-align: right;
    font-weight: 600;
    white-space: nowrap;
    color: #ffffff;
}

/* Zebra rows -- subtle panel alternation */
tr:nth-child(even) {
    background: var(--bg-panel);
}

tr:nth-child(odd) {
    background: var(--bg-void);
}

/* ═══════════════════════════════════════════════════
   LISTS
   ═══════════════════════════════════════════════════ */

ul, ol {
    margin: 4pt 0 10pt 0;
    padding-left: 16pt;
    color: var(--text-primary);
}

li {
    margin-bottom: 3pt;
}

li > p {
    margin: 0;
}

/* List markers in amber */
li::marker {
    color: var(--amber);
    font-weight: 700;
}

/* ═══════════════════════════════════════════════════
   BLOCKQUOTES -- accent sidebar
   ═══════════════════════════════════════════════════ */

blockquote {
    border-left: 3pt solid var(--amber);
    background: var(--bg-panel);
    margin: 10pt 0;
    padding: 10pt 14pt;
    border-radius: 0 3pt 3pt 0;
    color: var(--text-secondary);
}

blockquote p {
    margin: 0;
}

/* ═══════════════════════════════════════════════════
   HORIZONTAL RULES
   ═══════════════════════════════════════════════════ */

hr {
    border: none;
    border-top: 1pt solid var(--border-medium);
    margin: 20pt 0;
}

/* ═══════════════════════════════════════════════════
   BADGES & IMAGES
   ═══════════════════════════════════════════════════ */

img[src*="shields.io"],
img[src*="badge"] {
    display: none;
}

img {
    max-width: 100%;
}

/* ═══════════════════════════════════════════════════
   UTILITY
   ═══════════════════════════════════════════════════ */

.page-break {
    page-break-before: always;
}
"""


def strip_badges(md_text: str) -> str:
    """Remove shield.io badge markdown lines."""
    return re.sub(
        r"\[!\[.*?\]\(https?://img\.shields\.io/.*?\)\]\(.*?\)\s*", "", md_text
    )


def convert():
    """Read README.md, render to HTML with Bloomberg-dark CSS, write PDF."""
    md_text = README_PATH.read_text(encoding="utf-8")
    md_text = strip_badges(md_text)

    extensions = [
        "tables",
        "fenced_code",
        "codehilite",
        "toc",
        "smarty",
        "attr_list",
    ]
    extension_configs = {
        "codehilite": {"css_class": "highlight", "guess_lang": False},
    }

    html_body = markdown.markdown(
        md_text,
        extensions=extensions,
        extension_configs=extension_configs,
    )

    # Replace plain h1 with two-color STOCK|MINER + subtitle on second line
    html_body = re.sub(
        r"<h1[^>]*>StockMiner Industry Classification System</h1>",
        "<h1>"
        '<span class="title-stock">Stock</span>'
        '<span class="title-miner">Miner</span>'
        '<span class="title-subtitle">Industry Classification System</span>'
        "</h1>",
        html_body,
    )

    full_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <style>{CSS}</style>
</head>
<body>
{html_body}
</body>
</html>"""

    HTML(string=full_html, base_url=str(PROJECT_ROOT)).write_pdf(str(OUTPUT_PATH))
    print(f"PDF written to {OUTPUT_PATH}")
    print(f"Size: {OUTPUT_PATH.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    convert()
