#!/usr/bin/env python3
"""Assemble cleaned page transcriptions into one Markdown note.

Usage:
  python assemble_md.py .\work\pages .\work\spec.json .\work\note.md

The spec format is documented in references/example-spec.json.
"""
from __future__ import annotations

import argparse
import json
import os
import re

DEFAULT_STRIP = [
    r"^\s*第\s*\d+\s*期",
    r"^\s*\d{3,4}\s*$",
    r"^\s*©\s*1994-2009",
    r"cnki\.net",
    r"^#\s*页面(转录|内容)",
    r"^\s*```",
    r"^\s*---\s*$",
]

META_MARKERS = ("**说明:**", "**转录说明:**", "**转录说明：**")


def clean(text: str, strip_patterns: list[str]) -> str:
    text = text.replace("\ufeff", "")
    kept = []
    for line in text.splitlines():
        if any(re.search(p, line, re.I) for p in strip_patterns):
            continue
        kept.append(line)
    text = "\n".join(kept)
    for marker in META_MARKERS:
        i = text.find(marker)
        if i >= 0:
            text = text[:i]
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text


def figure_block(path: str, caption: str) -> str:
    return (
        f"\n\n![{caption}]({path})\n\n"
        f'<div align="center">{caption}</div>\n'
    )


def insert_figure(body: str, fig: dict) -> str:
    block = figure_block(fig["path"], fig.get("caption", ""))
    anchor = fig["anchor"]
    i = body.find(anchor)
    if i < 0:
        raise SystemExit(f"figure anchor not found: {anchor!r}")
    placement = fig.get("placement", "before_next_display")
    if placement == "before_anchor":
        return body[:i].rstrip() + block + "\n" + body[i:]
    if placement == "after_paragraph":
        end = body.find("\n\n", i)
        if end < 0:
            return body.rstrip() + block
        return body[:end].rstrip() + block + body[end:]
    j = body.find("$$", i)
    if j < 0:
        raise SystemExit(f"next display math not found after anchor: {anchor!r}")
    return body[:j].rstrip() + block + "\n" + body[j:]


def shrink_math(text: str) -> str:
    def repl(m):
        inner = m.group(1).strip()
        if inner.startswith(r"\small"):
            return m.group(0)
        return "$$\\small\n" + inner + "\n$$"

    return re.sub(r"\$\$([\s\S]*?)\$\$", repl, text)


def yaml_scalar(value) -> str:
    return json.dumps(str(value), ensure_ascii=False)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pages_dir")
    ap.add_argument("spec")
    ap.add_argument("out")
    args = ap.parse_args()

    with open(args.spec, encoding="utf-8-sig") as f:
        spec = json.load(f)

    pages = spec.get("pages") or sorted(
        int(n[5:-3]) for n in os.listdir(args.pages_dir) if n.startswith("page-") and n.endswith(".md") and n[5:-3].isdigit()
    )
    parts = []
    for pno in pages:
        path = os.path.join(args.pages_dir, f"page-{int(pno):02d}.md")
        if not os.path.exists(path):
            raise SystemExit(f"missing page transcription: {path}")
        with open(path, encoding="utf-8") as f:
            parts.append(clean(f.read(), spec.get("stripPatterns", DEFAULT_STRIP)))

    body = "\n\n".join(parts)

    for join in spec.get("joins", []):
        before, after = join["before"], join["after"]
        for sep in ("\n\n", "\n", " "):
            if before + sep + after in body:
                body = body.replace(before + sep + after, before + after, 1)
                break
        else:
            print(f"warning: join not found: {before!r} + {after!r}")

    for fig in spec.get("figures", []):
        body = insert_figure(body, fig)

    for old, new in spec.get("replacements", {}).items():
        body = body.replace(old, new)

    if spec.get("shrink_math", True):
        body = shrink_math(body)

    front = ["---"]
    for key in ("title", "source", "source_path", "converted"):
        if spec.get(key):
            front.append(f"{key}: {yaml_scalar(spec[key])}")
    if spec.get("authors"):
        front.append("authors:")
        front.extend(f"  - {yaml_scalar(a)}" for a in spec["authors"])
    if spec.get("tags"):
        front.append("tags:")
        front.extend(f"  - {yaml_scalar(t)}" for t in spec["tags"])
    front.append("---")

    out = "\n".join(front) + "\n\n" + body.strip()
    if spec.get("notes"):
        out += "\n\n## 注释\n\n"
        out += "\n".join(f"> {n}" if not n.startswith("[^") else n for n in spec["notes"])
    if spec.get("deliveryNotes"):
        out += "\n\n## 转写说明\n\n"
        out += "\n".join(f"- {n}" for n in spec["deliveryNotes"])
    out += "\n"

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(out)
    print(f"wrote {args.out} ({len(out)} chars)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
