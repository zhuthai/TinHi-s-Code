#!/usr/bin/env python3
"""Build a self-contained HTML slide deck from a deck JSON file.

Usage:
    python3 build_deck.py deck.json -o output.html

Local images referenced by the "image" field are converted to inline
Base64 data URIs. Math written as $...$ / $$...$$ is rendered by KaTeX
in the generated HTML, with a plain-text fallback when offline.
"""

import argparse
import base64
import html
import json
import mimetypes
import re
import sys
from pathlib import Path

TEMPLATE_PATH = Path(__file__).resolve().parent.parent / "assets" / "slide_template.html"


def esc(value):
    return html.escape("" if value is None else str(value), quote=True)


def inline_image(value, base_dir):
    """Return a data URI for a local image, or pass through an existing one."""
    if not value:
        return ""
    src = str(value).strip()
    if src.startswith("data:image/"):
        return src
    path = Path(src)
    if not path.is_absolute():
        path = base_dir / path
    path = path.resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Image not found: {path}")
    mime, _ = mimetypes.guess_type(path.name)
    if not mime or not mime.startswith("image/"):
        mime = "image/png"
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def math_block(tex):
    return f'<div class="math-block">$$ {tex} $$</div>'


DURATION_UNITS = {
    "小时": 3600, "h": 3600,
    "分钟": 60, "分": 60, "min": 60,
    "秒": 1, "s": 1, "sec": 1,
}


def parse_duration_seconds(text):
    """Turn a human duration such as '8 分钟' / '90 秒' into seconds (0 if unknown)."""
    if not text:
        return 0
    match = re.search(r"(\d+(?:\.\d+)?)\s*(小时|分钟|分|秒|min|sec|h|s)", str(text), re.I)
    if not match:
        return 0
    unit = match.group(2).lower()
    return int(round(float(match.group(1)) * DURATION_UNITS.get(unit, 1)))


def task_minutes(task):
    """Turn a task's time into 1-9 minutes (default 5) for the floating countdown."""
    seconds = parse_duration_seconds((task or {}).get("time"))
    if seconds <= 0:
        return 5
    return max(1, min(9, round(seconds / 60)))


def render_bullets(items):
    if not items:
        return ""
    lis = "".join(f"<li>{esc(item)}</li>" for item in items)
    return f'<ul class="bullets">{lis}</ul>'


def render_task(task):
    task = task or {}
    parts = ['<div class="task-card">']
    if task.get("goal"):
        parts.append(
            '<div class="task-row"><span class="task-label">任务目标</span>'
            f'<div>{esc(task["goal"])}</div></div>'
        )
    requirements = task.get("requirements") or []
    if requirements:
        lis = "".join(f"<li>{esc(item)}</li>" for item in requirements)
        parts.append(
            '<div class="task-row"><span class="task-label">任务要求</span>'
            f'<ol>{lis}</ol></div>'
        )
    chips = ""
    if task.get("deliverable"):
        chips += f'<span class="chip">成果：{esc(task["deliverable"])}</span>'
    if chips:
        parts.append(f'<div class="chips">{chips}</div>')
    tips = task.get("tips") or []
    if tips:
        lis = "".join(f"<li>{esc(item)}</li>" for item in tips)
        parts.append(
            '<div class="task-row"><span class="task-label">教师点拨</span>'
            f'<ul class="bullets">{lis}</ul></div>'
        )
    parts.append("</div>")
    return "".join(parts)


def render_columns(columns):
    if not columns:
        return ""
    parts = ['<div class="columns">']
    for col in columns:
        parts.append('<div class="column">')
        parts.append(f'<h3>{esc(col.get("title", ""))}</h3>')
        parts.append(render_bullets(col.get("bullets")))
        if col.get("html"):
            parts.append(f'<div class="rich">{col["html"]}</div>')
        parts.append("</div>")
    parts.append("</div>")
    return "".join(parts)


def render_slide(slide, base_dir):
    layout = slide.get("layout", "content") or "content"
    title = esc(slide.get("title", ""))
    subtitle = esc(slide.get("subtitle", ""))
    image = inline_image(slide.get("image"), base_dir)
    caption = esc(slide.get("imageCaption", ""))
    figure = ""
    if image:
        figure = (
            f'<figure><img src="{image}" alt="{caption}">'
            f'{f"<figcaption>{caption}</figcaption>" if caption else ""}</figure>'
        )

    task_min = ""
    if layout == "task":
        task_min = f' data-task-min="{task_minutes(slide.get("task"))}"'
    parts = [f'<section class="slide slide-{esc(layout)}"{task_min}>']

    if layout == "cover":
        parts.append(f'<div class="cover-badge">{esc(slide.get("tag", "教学任务 · 任务驱动课堂"))}</div>')
        parts.append(f"<h1>{title}</h1>")
        if subtitle:
            parts.append(f'<p class="lead">{subtitle}</p>')
        if figure:
            parts.append(f'<div class="cover-figure">{figure}</div>')
    else:
        parts.append('<div class="slide-inner">')
        parts.append('<header class="slide-header">')
        parts.append(f"<h2>{title}</h2>")
        if subtitle:
            parts.append(f'<p class="sub">{subtitle}</p>')
        parts.append("</header>")
        parts.append('<div class="slide-body">')

        if layout == "task":
            parts.append(render_task(slide.get("task")))
        elif layout == "two-col":
            parts.append(render_columns(slide.get("columns")))
        else:
            if figure:
                parts.append(figure)
            parts.append(render_bullets(slide.get("bullets")))
            for tex in slide.get("math") or []:
                parts.append(math_block(str(tex)))
            if slide.get("html"):
                parts.append(f'<div class="rich">{slide["html"]}</div>')

        parts.append("</div>")
        parts.append("</div>")

    if slide.get("notes"):
        parts.append(f'<aside class="notes"><strong>教师备注：</strong>{esc(slide["notes"])}</aside>')
    parts.append("</section>")
    return "".join(parts)


def build(deck, template, base_dir, word_href="", word_name=""):
    slides = deck.get("slides")
    if not isinstance(slides, list) or not slides:
        raise ValueError('deck JSON must contain a non-empty "slides" array')

    slides_html = "\n".join(render_slide(s, base_dir) for s in slides)
    theme = str(deck.get("theme", "#2b6cb0"))
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", theme):
        theme = "#2b6cb0"

    replacements = {
        "{{DECK_TITLE}}": esc(deck.get("title", "教学课件")),
        "{{DECK_SUBTITLE}}": esc(deck.get("subtitle", "")),
        "{{THEME_COLOR}}": theme,
        "{{FOOTER}}": esc(deck.get("footer", "教学任务设计 · 网页PPT")),
        "{{SLIDES_HTML}}": slides_html,
        "{{WORD_EXPORT_HREF}}": word_href,
        "{{WORD_EXPORT_NAME}}": esc(word_name),
    }
    output = template
    for token, value in replacements.items():
        output = output.replace(token, value)
    return output


def main():
    parser = argparse.ArgumentParser(description="Build a single-file HTML slide deck.")
    parser.add_argument("json_file", help="Path to deck JSON")
    parser.add_argument("-o", "--output", help="Output HTML path (default: <json stem>.html)")
    parser.add_argument(
        "--task-docx",
        help="Optional Word task-design .docx to embed for the bottom '导出 Word' button",
    )
    args = parser.parse_args()

    json_path = Path(args.json_file).expanduser().resolve()
    if not json_path.is_file():
        print(f"❌ JSON file not found: {json_path}", file=sys.stderr)
        return 1

    try:
        deck = json.loads(json_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"❌ Invalid deck JSON: {exc}", file=sys.stderr)
        return 1
    if not isinstance(deck, dict):
        print("❌ Deck JSON must be an object", file=sys.stderr)
        return 1

    output_path = Path(args.output).expanduser() if args.output else json_path.with_suffix(".html")
    output_path = output_path.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    word_href = ""
    word_name = ""
    if args.task_docx:
        docx_path = Path(args.task_docx).expanduser().resolve()
        if not docx_path.is_file():
            print(f"❌ Word file not found: {docx_path}", file=sys.stderr)
            return 1
        encoded_docx = base64.b64encode(docx_path.read_bytes()).decode("ascii")
        word_href = (
            "data:application/vnd.openxmlformats-officedocument."
            "wordprocessingml.document;base64," + encoded_docx
        )
        word_name = docx_path.name

    try:
        html_content = build(
            deck, TEMPLATE_PATH.read_text(encoding="utf-8"), json_path.parent,
            word_href, word_name,
        )
    except (FileNotFoundError, ValueError) as exc:
        print(f"❌ Build failed: {exc}", file=sys.stderr)
        return 1

    output_path.write_text(html_content, encoding="utf-8")
    size_kb = output_path.stat().st_size / 1024
    print(f"✅ Deck generated: {output_path}")
    print(f"   Slides: {len(deck.get('slides', []))} | Size: {size_kb:.1f} KB")
    if word_href:
        print(f"   Word export button embedded: {word_name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
