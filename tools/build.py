#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""LEGACY: build the first version of the guide pages from Word exports.

The guides were first generated from the author's Google Docs. Since December
2026 the Markdown files in docs/ are the source of truth and are edited by hand.
Running this script overwrites them, so it refuses to run unless you pass
--overwrite-guides. Do not use it on the published guides.

Usage: python tools/build.py SOURCE_DIR --overwrite-guides

SOURCE_DIR holds one <google-doc-id>.docx for every guide in tools/guides.json
that is marked "published". The script writes the guide pages, the phase index
pages and the roadmap block in README.md. It uses only the standard library.
"""
import json
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
MONO = ("courier", "mono", "consolas")

DATA = json.loads((ROOT / "tools" / "guides.json").read_text(encoding="utf-8"))
SITE = DATA["site"]
DOCS_SITE = "https://developerbayazid.github.io/devops-aws"
PHASES = DATA["phases"]
FLAT = [(p, g) for p in PHASES for g in p["guides"]]
BY_DOC = {g["doc"]: (p, g) for p, g in FLAT}


def guide_path(phase, guide):
    return ROOT / "docs" / phase["dir"] / f"{guide['num']:02d}-{guide['slug']}.md"


def rel(target, start_file):
    return os.path.relpath(target, start_file.parent).replace("\\", "/")


def lesson_url(guide):
    return f"{SITE}/lessons/{guide['lesson']}/" if guide["lesson"] else f"{SITE}/"


def practice_url(guide):
    """The website's quick-setup practice guide. It exists for every guide that has a lesson, under the same slug."""
    return f"{SITE}/practice/{guide['lesson']}/" if guide["lesson"] else None


# ---------------------------------------------------------------- docx parsing

class Doc:
    def __init__(self, path, page):
        self.page = page
        z = zipfile.ZipFile(path)
        self.body = ET.fromstring(z.read("word/document.xml")).find(W + "body")
        self.links = {}
        if "word/_rels/document.xml.rels" in z.namelist():
            for r in ET.fromstring(z.read("word/_rels/document.xml.rels")):
                self.links[r.get("Id")] = r.get("Target")
        self.ordered = {}
        self.start = {}
        if "word/numbering.xml" in z.namelist():
            num = ET.fromstring(z.read("word/numbering.xml"))
            abstract = {}
            for a in num.findall(W + "abstractNum"):
                for lvl in a.findall(W + "lvl"):
                    fmt = lvl.find(W + "numFmt")
                    first = lvl.find(W + "start")
                    abstract[a.get(W + "abstractNumId"), lvl.get(W + "ilvl")] = (
                        fmt is not None and fmt.get(W + "val") != "bullet",
                        int(first.get(W + "val")) if first is not None else 1)
            for n in num.findall(W + "num"):
                aid = n.find(W + "abstractNumId").get(W + "val")
                for (a, lvl), (is_ordered, first) in abstract.items():
                    if a == aid:
                        self.ordered[n.get(W + "numId"), lvl] = is_ordered
                        self.start[n.get(W + "numId"), lvl] = first


def is_mono(run):
    f = run.find(f"{W}rPr/{W}rFonts")
    return f is not None and any(m in (f.get(W + "ascii") or "").lower() for m in MONO)


def flag(run, name):
    e = run.find(f"{W}rPr/{W}{name}")
    return e is not None and e.get(W + "val") not in ("0", "false")


def run_text(run):
    out = []
    for c in run:
        if c.tag == W + "t":
            out.append(c.text or "")
        elif c.tag == W + "br":
            out.append("\n")
        elif c.tag == W + "tab":
            out.append("\t")
    return "".join(out)


def raw_text(el):
    return "".join(run_text(r) for r in el.iter(W + "r"))


def escape(text):
    return re.sub(r"([\\`*\[\]<>]|(?<![A-Za-z0-9])_|_(?![A-Za-z0-9]))", r"\\\1", text)


def code_span(text):
    fence = "``" if "`" in text else "`"
    pad = " " if text.startswith("`") or text.endswith("`") else ""
    return f"{fence}{pad}{text}{pad}{fence}"


def link_target(doc, url):
    """Turn links between source documents into relative links."""
    m = re.search(r"docs\.google\.com/document/d/([\w-]+)", url)
    if m:
        hit = BY_DOC.get(m.group(1))
        if not hit:
            return None
        phase, guide = hit
        target = guide_path(phase, guide) if guide["published"] else ROOT / "docs" / phase["dir"] / "README.md"
        return rel(target, doc.page)
    if "drive.google.com" in url:
        return None
    return url


def segments(doc, para):
    """Yield (text, mono, bold, italic, url) for each run of a paragraph."""
    for child in para:
        if child.tag == W + "r":
            yield run_text(child), is_mono(child), flag(child, "b"), flag(child, "i"), None
        elif child.tag == W + "hyperlink":
            url = doc.links.get(child.get(R + "id"))
            url = link_target(doc, url) if url else None
            for r in child.iter(W + "r"):
                yield run_text(r), is_mono(r), flag(r, "b"), flag(r, "i"), url


def inline(doc, para, bold_ok=True, newline="\\\n"):
    merged = []
    for text, mono, bold, italic, url in segments(doc, para):
        if not text:
            continue
        key = (mono, bold and bold_ok, italic and not mono, url)
        if merged and merged[-1][1] == key:
            merged[-1][0] += text
        else:
            merged.append([text, key])
    out, i = [], 0
    while i < len(merged):
        url = merged[i][1][3]
        group = []
        while i < len(merged) and merged[i][1][3] == url:
            group.append(merged[i])
            i += 1
        piece = ""
        for text, (mono, bold, italic, _) in group:
            lead = text[:len(text) - len(text.lstrip())]
            trail = text[len(text.rstrip()):]
            core = text.strip()
            if core:
                if mono:
                    core = "\n".join(code_span(x) if x else "" for x in core.split("\n"))
                else:
                    core = escape(core)
                if italic:
                    core = f"*{core}*"
                if bold:
                    core = f"**{core}**"
            piece += lead + core + trail
        if url:
            piece = f"[{piece.strip()}]({url})" + (" " if piece.endswith(" ") else "")
        out.append(piece)
    text = "".join(out).strip()
    return text.replace("\n", newline)


def shaded(para):
    s = para.find(f"{W}pPr/{W}shd")
    return s is not None and (s.get(W + "fill") or "auto").lower() not in ("auto", "ffffff")


def is_code(para):
    runs = [r for r in para.iter(W + "r") if run_text(r).strip()]
    if not runs:
        return False
    if all(is_mono(r) for r in runs):
        return para.find(f"{W}pPr/{W}numPr") is None
    return shaded(para) and any(is_mono(r) for r in runs)


def fence(lines):
    body = "\n".join(lines).replace(" ", " ").strip("\n")
    first = body.lstrip().split("\n")[0]
    if re.match(r"(aws |sudo |cd |git |curl |echo |nano |mkdir |\./|ssm |sh |bash |systemctl |tail |grep |find |crontab |ssh-keygen |shellcheck |#!|docker |kubectl |terraform |ls |cat |chmod |ssh |scp )", first):
        lang = "bash"
    elif first.startswith(("{", "[{")):
        lang = "json"
    else:
        lang = ""
    ticks = "````" if "```" in body else "```"
    return f"{ticks}{lang}\n{body}\n{ticks}"


def table(doc, tbl):
    rows = [r.findall(W + "tc") for r in tbl.findall(W + "tr")]
    if all(len(r) == 1 for r in rows):
        paras = [p for r in rows for p in r[0].findall(W + "p")]
        texts = [p for p in paras if raw_text(p).strip()]
        if texts and all(is_code(p) or shaded(p) for p in texts):
            return fence([raw_text(p) for p in paras])
        if texts and all(all(is_mono(r) for r in p.iter(W + "r") if run_text(r).strip()) for p in texts):
            return fence([raw_text(p) for p in paras])
        return "\n>\n".join("> " + inline(doc, p, newline="\\\n> ") for p in texts)
    out = []
    for n, cells in enumerate(rows):
        values = []
        for c in cells:
            parts = [inline(doc, p, bold_ok=n > 0, newline="<br>") for p in c.findall(W + "p")]
            values.append("<br>".join(x for x in parts if x).replace("|", "\\|"))
        if n == 0 and not any(values):
            values = [" "] * len(values)
        out.append("| " + " | ".join(values) + " |")
        if n == 0:
            out.append("|" + " --- |" * len(cells))
    return "\n".join(out)


def heading_level(para):
    s = para.find(f"{W}pPr/{W}pStyle")
    m = re.match(r"Heading(\d)", s.get(W + "val")) if s is not None else None
    return int(m.group(1)) if m else 0


def convert(doc):
    """Return (markdown, [(level, heading text)])."""
    items = [c for c in doc.body if c.tag in (W + "p", W + "tbl")]
    # The first paragraph with text is the document title; the page header replaces it.
    for i, el in enumerate(items):
        if el.tag == W + "p" and raw_text(el).strip():
            items = items[i + 1:]
            break
    levels = [heading_level(e) for e in items if e.tag == W + "p" and heading_level(e) and raw_text(e).strip()]
    top = min(levels) if levels else 1

    blocks, headings, code, counters = [], [], [], {}
    previous_list = False

    def flush():
        if code:
            if any(x.strip() for x in code):
                blocks.append(fence(code))
            code.clear()

    for el in items:
        if el.tag == W + "tbl":
            flush()
            blocks.append(table(doc, el))
            previous_list = False
            continue
        text = raw_text(el)
        level = heading_level(el)
        num = el.find(f"{W}pPr/{W}numPr")
        if not level and is_code(el):
            code.append(text)
            previous_list = False
            continue
        if code and not text.strip() and shaded(el):
            code.append("")
            continue
        flush()
        if not text.strip():
            continue
        # Lines that only point at the private diagram folder are replaced by the walkthrough.
        if any("drive.google.com" in (doc.links.get(h.get(R + "id")) or "") for h in el.findall(W + "hyperlink")):
            if re.match(r"\s*(Diagrams?|Picture)\b", text):
                continue
        if level:
            depth = min(level - top + 2, 5)
            title = " ".join(text.split())
            headings.append((depth, title))
            blocks.append("#" * depth + " " + escape(title))
            counters.clear()
            previous_list = False
        elif num is not None:
            nid = num.find(W + "numId").get(W + "val")
            lvl = num.find(W + "ilvl").get(W + "val")
            key = (nid, lvl)
            if doc.ordered.get(key):
                counters[key] = counters[key] + 1 if key in counters else doc.start.get(key, 1)
                marker = f"{counters[key]}."
            else:
                marker = "-"
            indent = "   " * int(lvl)
            item = f"{indent}{marker} " + inline(doc, el, newline="\\\n" + indent + "   ")
            if previous_list:
                blocks[-1] += "\n" + item
            else:
                blocks.append(item)
            previous_list = True
        else:
            line = inline(doc, el)
            line = re.sub(r"^(#|\+ |- |\d+(?=\. ))", lambda m: "\\" + m.group(1) if not m.group(1)[0].isdigit() else m.group(1), line)
            line = re.sub(r"^(\d+)\. ", r"\1\\. ", line)
            blocks.append(line)
            previous_list = False
    flush()
    return "\n\n".join(blocks), headings


# ---------------------------------------------------------------- page assembly

def anchors(headings):
    seen = {}
    for depth, title in headings:
        a = re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")
        n = seen.get(a, 0)
        seen[a] = n + 1
        yield depth, title, a if n == 0 else f"{a}-{n}"


def nav(index, page):
    published = [(p, g) for p, g in FLAT if g["published"]]
    i = next(n for n, (_, g) in enumerate(published) if g is FLAT[index][1])
    parts = []
    if i:
        p, g = published[i - 1]
        parts.append(f"[← Previous: {g['title']}]({rel(guide_path(p, g), page)})")
    parts.append(f"[Phase index](README.md)")
    if i + 1 < len(published):
        p, g = published[i + 1]
        parts.append(f"[Next: {g['title']} →]({rel(guide_path(p, g), page)})")
    return " · ".join(parts)


def site_hidden(text):
    """Navigation the documentation site already provides; shown on GitHub only."""
    return f"<!-- github-only -->\n\n{text}\n\n<!-- /github-only -->"


def build_guide(index, source):
    phase, guide = FLAT[index]
    page = guide_path(phase, guide)
    body, headings = convert(Doc(source / f"{guide['doc']}.docx", page))
    total = len(phase["guides"])
    web = (f"🎬 **[Open the visual lesson]({lesson_url(guide)})** (animated diagrams)"
           if guide["lesson"] else
           f"🎬 **Visual lessons:** browse the [handbook website]({SITE}/)")
    info = [web]
    if practice_url(guide):
        info.append(f"⚡ **[Quick setup: open the practice guide]({practice_url(guide)})** "
                    "(the short steps for this topic; this page is the full A to Z guide)")
    info.append(f"**Guide {guide['num']} of {total}** in {phase['title']}")
    if guide["know_first"]:
        info.append(f"**Know first:** {guide['know_first']}")
    if guide["hourly"]:
        info.append("**Cost warning:** this lab has resources that bill by the hour. Do the clean-up the same day.")
    info.append("**Author:** [Bayazid Hasan](https://bayazid.xyz/)")
    entries = list(anchors(headings))
    deepest = 3 if sum(d <= 3 for d, _, _ in entries) <= 40 else 2
    toc = "\n".join("  " * (d - 2) + f"- [{escape(t)}](#{a})"
                    for d, t, a in entries if d <= deepest)
    top = min((d for d, _, _ in entries), default=2)
    guide["sections"] = [(t, a) for d, t, a in entries if d == top]
    parts = [
        site_hidden(f"[Home]({rel(ROOT / 'README.md', page)}) / [{phase['title']}](README.md) / "
                    f"{guide['title']}\n\n{nav(index, page)}"),
        f"# {guide['title']}",
        "> " + "\\\n> ".join(info),
        site_hidden("## Contents\n\n" + toc),
        body,
        "---",
        f"Prefer pictures? [Open the handbook website]({lesson_url(guide)}). "
        + (f"Want only the short steps? [Quick setup]({practice_url(guide)}). " if practice_url(guide) else "")
        + f"Found a mistake? "
        f"See [Contributing]({rel(ROOT / 'CONTRIBUTING.md', page)}).",
        f"License: text [CC BY 4.0]({rel(ROOT / 'LICENSE', page)}), commands and code "
        f"[MIT]({rel(ROOT / 'LICENSE-CODE', page)}). See [Licensing]({rel(ROOT / 'LICENSING.md', page)}).",
        site_hidden(nav(index, page)),
    ]
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text("\n\n".join(x for x in parts if x) + "\n", encoding="utf-8", newline="\n")
    print("wrote", page.relative_to(ROOT))


def guide_rows(phase, start, docs_column=False):
    """A table of the guides in a phase. The root README also links the documentation site."""
    head = ["#", "Guide"] + (["Documentation"] if docs_column else []) + ["Visual lesson", "Quick setup"]
    rows = ["| " + " | ".join(head) + " |", "|" + " --- |" * len(head)]
    for g in phase["guides"]:
        name = f"[{g['title']}]({rel(guide_path(phase, g), start)})" if g["published"] else g["title"]
        row = [str(g["num"]), name]
        if docs_column:
            url = f"{DOCS_SITE}/{phase['dir']}/{g['num']:02d}-{g['slug']}.html"
            row.append(f"[Read]({url})" if g["published"] else "")
        row.append(f"[Watch]({lesson_url(g)})" if g["lesson"] else f"[Website]({SITE}/)")
        row.append(f"[Practice]({practice_url(g)})" if practice_url(g) else "–")
        rows.append("| " + " | ".join(row) + " |")
    return "\n".join(rows)


def build_indexes():
    for i, phase in enumerate(PHASES):
        page = ROOT / "docs" / phase["dir"] / "README.md"
        page.parent.mkdir(parents=True, exist_ok=True)
        links = []
        if i:
            links.append(f"[← {PHASES[i - 1]['title']}](../{PHASES[i - 1]['dir']}/README.md)")
        links.append("[Home](../../README.md)")
        if i + 1 < len(PHASES):
            links.append(f"[{PHASES[i + 1]['title']} →](../{PHASES[i + 1]['dir']}/README.md)")
        page.write_text("\n\n".join([
            " · ".join(links), f"# {phase['title']}", phase["goal"], guide_rows(phase, page),
            f"Visual lessons with diagrams and quick-setup practice guides: [handbook website]({SITE}/).",
        ]) + "\n", encoding="utf-8", newline="\n")
    readme = ROOT / "README.md"
    roadmap = []
    for phase in PHASES:
        roadmap.append(f"### [{phase['title']}](docs/{phase['dir']}/README.md)")
        roadmap.append(phase["goal"])
        roadmap.append(guide_rows(phase, readme, docs_column=True))
        for g in phase["guides"]:
            if g.get("sections"):
                path = rel(guide_path(phase, g), readme)
                items = "\n".join(f"- [{escape(t)}]({path}#{a})" for t, a in g["sections"])
                roadmap.append(f"<details>\n<summary>{g['num']}. {g['title']}: all sections</summary>\n\n"
                               f"{items}\n\n</details>")
    block = "<!-- roadmap:start -->\n\n" + "\n\n".join(roadmap) + "\n\n<!-- roadmap:end -->"
    text = readme.read_text(encoding="utf-8")
    text = re.sub(r"<!-- roadmap:start -->.*<!-- roadmap:end -->", lambda _: block, text, flags=re.S)
    readme.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[2] != "--overwrite-guides":
        sys.exit(__doc__)
    src = Path(sys.argv[1])
    for n, (_, g) in enumerate(FLAT):
        if g["published"]:
            build_guide(n, src)
    build_indexes()
