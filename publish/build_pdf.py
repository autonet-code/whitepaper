"""Build the whole paper as one PDF from the README files that hold it.

The paper is edited in its READMEs (the Google Doc it was drafted in is
gone):

- this repo's README.md: the overview, up to "The sections below take each
  module in turn.", then the glossary;
- each module's chapter, between <!-- paper:start --> and <!-- paper:end -->
  in the README of the repo that holds its code: Governance and Projects in
  governance, Autonet in node.

The PDF is the overview, the chapters in that order, then the glossary,
rendered to HTML (python-markdown) and printed by headless Chrome.

Usage:
    python publish/build_pdf.py [--version 4] [--date "November 2026"]
        [--node PATH] [--governance PATH] [--chrome PATH] [--html OUT.html]

Writes the_on_chain_jurisdiction_v<version>.pdf next to this repo's README.
Nothing is committed.
"""
import argparse
import os
import re
import subprocess
import sys
import tempfile

import markdown

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPLIT = "The sections below take each module in turn."
START, END = "<!-- paper:start -->", "<!-- paper:end -->"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

CSS = """
@page { size: A4; margin: 22mm 20mm; }
body { font-family: Georgia, 'Times New Roman', serif; font-size: 10.5pt; line-height: 1.45;
       color: #111; }
h1 { font-size: 20pt; margin: 1.4em 0 0.4em; page-break-before: always; }
h1:first-of-type { page-break-before: avoid; }
h2 { font-size: 14pt; margin: 1.2em 0 0.3em; }
h3 { font-size: 12pt; margin: 1em 0 0.3em; }
p, li { text-align: justify; }
table { border-collapse: collapse; width: 100%; font-size: 9.5pt; }
th, td { border: 0.5pt solid #999; padding: 3pt 5pt; vertical-align: top; text-align: left; }
code { font-family: Consolas, monospace; font-size: 9pt; }
a { color: #1a4c8b; text-decoration: none; }
img { max-width: 100%; }
.title { text-align: center; margin-bottom: 2em; }
.title .sub { font-size: 11pt; color: #444; }
"""


def between(text, path):
    if START not in text or END not in text:
        sys.exit(f"{path}: no {START} ... {END} block")
    chapter = text.split(START, 1)[1].split(END, 1)[0].strip("\n")
    # The README's own pointer back to the paper is not part of the chapter.
    lines = chapter.split("\n")
    if lines and lines[0].startswith("*A chapter of"):
        lines = lines[1:]
    return "\n".join(lines).strip("\n")


def split_wrapper(text):
    """(overview, glossary) from this repo's README."""
    if SPLIT not in text:
        sys.exit(f"README.md: the line {SPLIT!r} is missing")
    overview = text.split(SPLIT, 1)[0] + SPLIT
    m = re.search(r"^# Glossary\s*$", text, flags=re.M)
    if not m:
        sys.exit("README.md: no '# Glossary' heading")
    glossary = text[m.start():]
    # Up to the rule before "Earlier versions" (the repo's own footer).
    glossary = re.split(r"^---\s*$", glossary, maxsplit=1, flags=re.M)[0]
    return overview.strip("\n"), glossary.strip("\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="4")
    ap.add_argument("--date", default="November 2026")
    ap.add_argument("--node", default=r"C:\code\autonet")
    ap.add_argument("--governance", default=r"C:\code\dao\trustless-contracts")
    ap.add_argument("--chrome", default=CHROME)
    ap.add_argument("--html", help="also keep the rendered HTML here")
    a = ap.parse_args()

    read = lambda p: open(p, encoding="utf-8").read()  # noqa: E731
    overview, glossary = split_wrapper(read(os.path.join(HERE, "README.md")))
    gov_path = os.path.join(a.governance, "README.md")
    node_path = os.path.join(a.node, "README.md")
    parts = [overview, between(read(gov_path), gov_path),
             between(read(node_path), node_path), glossary]
    body_md = "\n\n".join(parts)
    body = markdown.markdown(body_md, extensions=["tables", "fenced_code", "toc", "sane_lists"])
    # The version under the paper's title (its first heading).
    body = body.replace("</h1>", f'</h1><p class="title sub">Version {a.version}, {a.date}</p>', 1)
    html = (f"<!doctype html><html><head><meta charset='utf-8'>"
            f"<title>The On-Chain Jurisdiction</title><style>{CSS}</style></head>"
            f"<body>{body}</body></html>")

    out_pdf = os.path.join(HERE, f"the_on_chain_jurisdiction_v{a.version}.pdf")
    with tempfile.TemporaryDirectory() as tmp:
        page = a.html or os.path.join(tmp, "paper.html")
        open(page, "w", encoding="utf-8").write(html)
        r = subprocess.run([a.chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                            f"--print-to-pdf={out_pdf}", "file:///" + os.path.abspath(page).replace("\\", "/")],
                           capture_output=True, text=True)
        if r.returncode != 0 or not os.path.exists(out_pdf):
            sys.exit(f"chrome failed ({r.returncode}): {r.stderr[-2000:]}")
    print(f"{out_pdf}: {os.path.getsize(out_pdf)} bytes, {len(body_md.split())} words")


if __name__ == "__main__":
    main()
