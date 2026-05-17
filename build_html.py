#!/usr/bin/env python3
"""Convert the talking-head guide markdown into a single-file, offline-friendly,
mobile-optimized HTML document."""

import re
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "tiktok-talking-head-guide.md"
OUT = ROOT / "tiktok-talking-head-guide.html"

md_text = SRC.read_text(encoding="utf-8")

# Extract the H1 title (first "# " line) for <title> and header
title_match = re.search(r"^#\s+(.+)$", md_text, re.MULTILINE)
title = title_match.group(1).strip() if title_match else "Talking-Head Guide"

html_body = markdown.markdown(
    md_text,
    extensions=["extra", "toc", "sane_lists", "smarty"],
    extension_configs={"toc": {"permalink": False}},
)

CSS = """
:root {
  --bg: #fdfcf9;
  --fg: #1d1d1f;
  --muted: #6b6b70;
  --accent: #b3261e;
  --accent-soft: #fdecec;
  --border: #e5e3dd;
  --code-bg: #f4f1ea;
  --table-stripe: #f7f5ef;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #15161a;
    --fg: #ececec;
    --muted: #9a9aa2;
    --accent: #ff6b5e;
    --accent-soft: #2a1817;
    --border: #2a2b31;
    --code-bg: #1d1e23;
    --table-stripe: #1a1b20;
  }
}
* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body {
  margin: 0;
  padding: 0;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI",
    Roboto, "Helvetica Neue", Arial, sans-serif;
  font-size: 17px;
  line-height: 1.6;
  color: var(--fg);
  background: var(--bg);
  text-rendering: optimizeLegibility;
  -webkit-font-smoothing: antialiased;
}
.wrap {
  max-width: 760px;
  margin: 0 auto;
  padding: 24px 18px 96px;
}
h1, h2, h3, h4 {
  line-height: 1.25;
  font-weight: 700;
  letter-spacing: -0.01em;
  margin: 1.8em 0 0.6em;
}
h1 {
  font-size: 1.9em;
  margin-top: 0.4em;
  border-bottom: 2px solid var(--accent);
  padding-bottom: 0.3em;
}
h2 {
  font-size: 1.45em;
  border-bottom: 1px solid var(--border);
  padding-bottom: 0.25em;
}
h3 { font-size: 1.18em; color: var(--accent); }
h4 { font-size: 1.0em; }
p { margin: 0.7em 0; }
a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; }
hr { border: 0; border-top: 1px solid var(--border); margin: 2em 0; }
ul, ol { padding-left: 1.4em; }
li { margin: 0.25em 0; }
strong { color: var(--fg); }
em { color: var(--muted); }
code {
  background: var(--code-bg);
  padding: 2px 6px;
  border-radius: 4px;
  font-family: "SF Mono", Menlo, Consolas, monospace;
  font-size: 0.9em;
}
pre {
  background: var(--code-bg);
  padding: 14px 16px;
  border-radius: 8px;
  overflow-x: auto;
  font-size: 0.85em;
  line-height: 1.5;
}
pre code { background: transparent; padding: 0; }
blockquote {
  border-left: 3px solid var(--accent);
  background: var(--accent-soft);
  margin: 1em 0;
  padding: 0.6em 1em;
  border-radius: 0 6px 6px 0;
}
table {
  width: 100%;
  border-collapse: collapse;
  margin: 1.2em 0;
  font-size: 0.92em;
  display: block;
  overflow-x: auto;
  white-space: nowrap;
}
th, td {
  padding: 8px 12px;
  border: 1px solid var(--border);
  text-align: left;
  vertical-align: top;
  white-space: normal;
}
th { background: var(--accent-soft); font-weight: 600; }
tr:nth-child(even) td { background: var(--table-stripe); }

/* Floating TOC button + drawer */
#toc-btn {
  position: fixed;
  bottom: 22px;
  right: 22px;
  width: 56px;
  height: 56px;
  border-radius: 50%;
  background: var(--accent);
  color: #fff;
  border: none;
  font-size: 22px;
  font-weight: 700;
  box-shadow: 0 6px 20px rgba(0,0,0,0.25);
  cursor: pointer;
  z-index: 100;
  display: flex;
  align-items: center;
  justify-content: center;
}
#toc-drawer {
  position: fixed;
  top: 0;
  right: 0;
  width: 86%;
  max-width: 340px;
  height: 100%;
  background: var(--bg);
  border-left: 1px solid var(--border);
  box-shadow: -8px 0 24px rgba(0,0,0,0.2);
  padding: 22px 18px;
  overflow-y: auto;
  transform: translateX(100%);
  transition: transform 0.25s ease;
  z-index: 99;
}
#toc-drawer.open { transform: translateX(0); }
#toc-drawer h3 { margin-top: 0; color: var(--accent); }
#toc-drawer ol, #toc-drawer ul { padding-left: 1.1em; }
#toc-drawer a { display: block; padding: 6px 0; color: var(--fg); }
#toc-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(0,0,0,0.4);
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.2s ease;
  z-index: 98;
}
#toc-backdrop.open { opacity: 1; pointer-events: auto; }

/* "Back to top" subtle */
#top-btn {
  position: fixed;
  bottom: 22px;
  left: 22px;
  background: var(--code-bg);
  color: var(--fg);
  border: 1px solid var(--border);
  border-radius: 50%;
  width: 44px;
  height: 44px;
  font-size: 18px;
  cursor: pointer;
  display: none;
  z-index: 100;
}
#top-btn.show { display: block; }

/* Tweak heading anchor scroll offset for fixed elements */
:target { scroll-margin-top: 12px; }

@media (max-width: 480px) {
  body { font-size: 16px; }
  .wrap { padding: 18px 14px 96px; }
  h1 { font-size: 1.6em; }
  h2 { font-size: 1.3em; }
}
"""

JS = """
(function(){
  var btn = document.getElementById('toc-btn');
  var drawer = document.getElementById('toc-drawer');
  var backdrop = document.getElementById('toc-backdrop');
  function close(){ drawer.classList.remove('open'); backdrop.classList.remove('open'); }
  function open(){ drawer.classList.add('open'); backdrop.classList.add('open'); }
  btn.addEventListener('click', function(){
    drawer.classList.contains('open') ? close() : open();
  });
  backdrop.addEventListener('click', close);
  drawer.addEventListener('click', function(e){
    if (e.target.tagName === 'A') close();
  });

  var topBtn = document.getElementById('top-btn');
  window.addEventListener('scroll', function(){
    if (window.scrollY > 600) topBtn.classList.add('show');
    else topBtn.classList.remove('show');
  });
  topBtn.addEventListener('click', function(){
    window.scrollTo({top: 0, behavior: 'smooth'});
  });
})();
"""

# Build a TOC by scanning the markdown for h2 headings.
toc_items = []
for m in re.finditer(r"^##\s+(.+)$", md_text, re.MULTILINE):
    heading = m.group(1).strip()
    # Mirror python-markdown's default slug generation (lowercase, replace
    # non-alphanumerics with hyphens)
    slug = re.sub(r"[^\w\s-]", "", heading.lower()).strip()
    slug = re.sub(r"[\s_-]+", "-", slug)
    toc_items.append((heading, slug))

toc_html = "<ol>" + "".join(
    f'<li><a href="#{slug}">{heading}</a></li>' for heading, slug in toc_items
) + "</ol>"

HTML = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#b3261e">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="Cut30 Guide">
<title>{title}</title>
<link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>🎬</text></svg>">
<style>{CSS}</style>
</head>
<body>
<main class="wrap">
{html_body}
</main>

<button id="toc-btn" aria-label="Table of contents">☰</button>
<button id="top-btn" aria-label="Back to top">↑</button>
<div id="toc-backdrop"></div>
<aside id="toc-drawer">
<h3>Contents</h3>
{toc_html}
</aside>

<script>{JS}</script>
</body>
</html>
"""

OUT.write_text(HTML, encoding="utf-8")
size_kb = OUT.stat().st_size / 1024
print(f"Wrote {OUT.name} ({size_kb:.1f} KB)")
