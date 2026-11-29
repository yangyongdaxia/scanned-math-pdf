#!/usr/bin/env python3
"""Render PDF pages to PNG and report text-layer quality.

Usage:
  python render_pdf.py paper.pdf .\work\pages --dpi 220
  python render_pdf.py paper.pdf .\work\pages --pages 1-3,7
  python render_pdf.py paper.pdf .\work\pages --figures .\work\figures.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys


def parse_pages(spec: str | None, total: int) -> list[int]:
    if not spec:
        return list(range(1, total + 1))
    out: set[int] = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            out.update(range(int(a), int(b) + 1))
        else:
            out.add(int(part))
    return sorted(p for p in out if 1 <= p <= total)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("out_dir")
    ap.add_argument("--dpi", type=int, default=220)
    ap.add_argument("--pages", help="e.g. 1-3,7 (1-based)")
    ap.add_argument("--figures", help="JSON file with figures: [{name,page,rect:[x0,y0,x1,y1]}]")
    args = ap.parse_args()

    try:
        import fitz  # PyMuPDF
    except ImportError:
        print("PyMuPDF is required: python -m pip install pymupdf", file=sys.stderr)
        return 2

    os.makedirs(args.out_dir, exist_ok=True)
    doc = fitz.open(args.pdf)
    pages = parse_pages(args.pages, doc.page_count)
    meta = {
        "pdf": os.path.abspath(args.pdf),
        "pageCount": doc.page_count,
        "dpi": args.dpi,
        "pages": [],
    }

    for pno in pages:
        page = doc[pno - 1]
        text = page.get_text() or ""
        png = os.path.join(args.out_dir, f"page-{pno:02d}.png")
        pix = page.get_pixmap(dpi=args.dpi)
        pix.save(png)
        meta["pages"].append(
            {
                "page": pno,
                "widthPt": round(page.rect.width, 1),
                "heightPt": round(page.rect.height, 1),
                "textChars": len(text),
                "images": len(page.get_images(full=True)),
                "png": png,
            }
        )
        print(f"page {pno}: {pix.width}x{pix.height} text={len(text)} chars images={len(page.get_images(full=True))}")

    with open(os.path.join(args.out_dir, "pages.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    if args.figures:
        with open(args.figures, encoding="utf-8-sig") as f:
            spec = json.load(f)
        figs = spec.get("figures", spec) if isinstance(spec, dict) else spec
        for fig in figs:
            page = doc[int(fig["page"]) - 1]
            rect = fitz.Rect(*fig["rect"])
            pix = page.get_pixmap(clip=rect, dpi=int(fig.get("dpi", 300)))
            name = fig.get("name") or f"fig-{fig['page']}"
            out = os.path.join(args.out_dir, name + ".png")
            pix.save(out)
            print(f"figure {name}: {pix.width}x{pix.height} -> {out}")

    print(f"wrote {os.path.join(args.out_dir, 'pages.json')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
