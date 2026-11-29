#!/usr/bin/env python3
"""Transcribe rendered PDF pages with a vision model.

Default provider: Moonshot Kimi (KIMI_API_KEY).
Fallback provider: SiliconFlow Qwen3-VL (SILICONFLOW_API_KEY).

Examples:
  python transcribe_pages.py .\work\pages --max-tokens 32768
  python transcribe_pages.py .\work\pages .\work\pages --pages 1-3
  python transcribe_pages.py .\work\pages --split 7,8
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import sys
import time

DEFAULT_PROMPT = """你是严谨的学术论文排版与公式转写专家。请把所给扫描页完整转写为 Markdown：
- 按原版顺序保留标题、作者、单位、摘要、关键词、正文、公式、表格、图注、脚注、参考文献。
- 忽略页眉、页码等纯版式元素，但不要漏掉正文、脚注和参考文献。
- 所有数学公式转为 LaTeX：行内用 $...$，独立公式用 $$...$$；保留原公式编号（如 (1)），编号放在公式行末。
- 多行公式用 aligned 环境；上下标、希腊字母、矢量与张量、偏导、积分、求和、分式、矩阵、括号必须准确。
- 表格转 Markdown 表格；图注保留。
- 不要总结、不要改写、不要省略任何段落；不要添加原文没有的内容。
- 无法辨认的字符用 □ 表示。
只输出该页 Markdown 正文，不要代码围栏，不要解释。"""


def choose_provider(args):
    kimi = os.environ.get("KIMI_API_KEY")
    silicon = os.environ.get("SILICONFLOW_API_KEY")
    model = args.model
    base = args.base_url
    if not model:
        model = "kimi-k3" if kimi else "Qwen/Qwen3-VL-32B-Instruct" if silicon else ""
    if not base:
        base = "https://api.moonshot.cn/v1" if model.lower().startswith("kimi") else "https://api.siliconflow.cn/v1"
    key_env = args.api_key_env
    if not key_env:
        key_env = "KIMI_API_KEY" if "moonshot" in base else "SILICONFLOW_API_KEY"
    key = os.environ.get(key_env)
    if not key:
        raise SystemExit(f"missing API key: set {key_env}")
    return base.rstrip("/"), model, key, key_env


def image_data_url(path: str) -> str:
    with open(path, "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")


def call_vision(base: str, model: str, key: str, prompt: str, image_path: str, max_tokens: int, temperature: float):
    import requests
    payload = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": image_data_url(image_path)}},
                    {"type": "text", "text": prompt},
                ],
            }
        ],
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    r = requests.post(
        base + "/chat/completions",
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
        json=payload,
        timeout=900,
    )
    try:
        data = r.json()
    except Exception:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:500]}")
    if r.status_code != 200:
        msg = json.dumps(data, ensure_ascii=False)[:800]
        if r.status_code == 402 or "balance" in msg.lower() or "30001" in msg:
            raise RuntimeError("provider balance insufficient (402). Switch provider or top up.\n" + msg)
        raise RuntimeError(f"HTTP {r.status_code}: {msg}")
    try:
        content = data["choices"][0]["message"].get("content") or ""
    except Exception:
        content = ""
    usage = data.get("usage", {})
    return content, usage


def transcribe(pages_dir, out_dir, page_no, image_path, args, prompt):
    label = f"{page_no:02d}" if isinstance(page_no, int) else str(page_no)
    out = os.path.join(out_dir, f"page-{label}.md")
    if os.path.exists(out) and os.path.getsize(out) > 200 and not args.force:
        print(f"page {page_no}: skip existing")
        return True
    for attempt in range(1, args.retries + 1):
        start = time.time()
        try:
            content, usage = call_vision(
                args.base, args.model_id, args.key, prompt, image_path, args.max_tokens, args.temperature
            )
            if content.strip():
                with open(out, "w", encoding="utf-8") as f:
                    f.write(content)
                print(f"page {page_no}: ok {len(content)} chars in {time.time()-start:.0f}s usage={usage.get('completion_tokens')}")
                return True
            print(
                f"page {page_no}: EMPTY content (attempt {attempt}); "
                f"completion_tokens={usage.get('completion_tokens')} "
                f"reasoning_tokens={(usage.get('completion_tokens_details') or {}).get('reasoning_tokens')}. "
                "Raise --max-tokens or use --split."
            )
        except Exception as e:
            print(f"page {page_no}: attempt {attempt} failed: {e}")
        time.sleep(args.retry_delay * attempt)
    return False


def split_page(image_path, out_dir, page_no, overlap=0.1):
    from PIL import Image
    im = Image.open(image_path)
    w, h = im.size
    mid = int(h * 0.5)
    overlap_px = int(h * overlap)
    top = im.crop((0, 0, w, min(h, mid + overlap_px)))
    bottom = im.crop((0, max(0, mid - overlap_px), w, h))
    a = os.path.join(out_dir, f"page-{page_no:02d}-a.png")
    b = os.path.join(out_dir, f"page-{page_no:02d}-b.png")
    top.save(a)
    bottom.save(b)
    return a, b


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pages_dir")
    ap.add_argument("out_dir", nargs="?")
    ap.add_argument("--pages", help="e.g. 1-3,7")
    ap.add_argument("--model")
    ap.add_argument("--base-url")
    ap.add_argument("--api-key-env")
    ap.add_argument("--max-tokens", type=int, default=32768)
    ap.add_argument("--temperature", type=float, default=1.0)
    ap.add_argument("--prompt-file")
    ap.add_argument("--retries", type=int, default=3)
    ap.add_argument("--retry-delay", type=float, default=4.0)
    ap.add_argument("--force", action="store_true")
    ap.add_argument(
        "--split",
        help="comma-separated page numbers to transcribe as top/bottom halves, e.g. 7,8",
    )
    args = ap.parse_args()
    args.out_dir = args.out_dir or args.pages_dir
    os.makedirs(args.out_dir, exist_ok=True)

    args.base, args.model_id, args.key, key_env = choose_provider(args)
    print(f"provider={args.base} model={args.model_id} key={key_env}")

    if args.prompt_file:
        with open(args.prompt_file, encoding="utf-8-sig") as f:
            prompt = f.read()
    else:
        prompt = DEFAULT_PROMPT

    all_pngs = sorted(
        f for f in os.listdir(args.pages_dir) if f.startswith("page-") and f.endswith(".png")
    )
    page_map = {}
    for name in all_pngs:
        stem = name[len("page-") : -len(".png")]
        if stem.isdigit():
            page_map[int(stem)] = os.path.join(args.pages_dir, name)

    if args.pages:
        wanted = set()
        for part in args.pages.split(","):
            part = part.strip()
            if "-" in part:
                a, b = part.split("-", 1)
                wanted.update(range(int(a), int(b) + 1))
            elif part:
                wanted.add(int(part))
        page_map = {k: v for k, v in page_map.items() if k in wanted}

    split_pages = set()
    if args.split:
        for part in args.split.split(","):
            if part.strip():
                split_pages.add(int(part.strip()))

    ok = True
    for pno in sorted(page_map):
        if pno in split_pages:
            a, b = split_page(page_map[pno], args.out_dir, pno)
            ok &= transcribe(args.pages_dir, args.out_dir, f"{pno:02d}-a", a, args, prompt)
            ok &= transcribe(args.pages_dir, args.out_dir, f"{pno:02d}-b", b, args, prompt)
        else:
            ok &= transcribe(args.pages_dir, args.out_dir, pno, page_map[pno], args, prompt)

    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
