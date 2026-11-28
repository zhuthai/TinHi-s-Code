#!/usr/bin/env python3
r"""Build a self-contained HTML teaching slide deck from a deck JSON file.

Local images referenced by "image" are converted to inline Base64 data URIs.
Math written as $...$ / $$...$$ (also \(...\) / \[...\], loose \frac{}{},
and plain "1/3" fractions) is rendered by KaTeX 0.16.11 on both the slides and
the floating problem panel. KaTeX CSS, JS and fonts are INLINED in the template
(zero external requests, fully offline); no CDN link is emitted. The generated
template enforces 36px titles, 32px+
body text, 28px notes, icon controls, a 1600x720 slide canvas, a toggleable
floating draggable countdown panel (1-9 min), fullscreen toggle, a
draggable pen/eraser panel with saved ink, a toggleable floating per-slide
problem panel whose 提示 hint stays folded until 显示提示 (H), and click-to-edit
images with crop / zoom / rotate /
replace-upload saved locally, and one-click PDF export of every slide (with
ink) via the browser print dialog.

Usage:
    python3 build_deck.py deck.json -o output.html [--task-docx task.docx]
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


def render_bullets(items):
    if not items:
        return ""
    lis = "".join(f"<li>{esc(item)}</li>" for item in items)
    return f'<ul class="bullets">{lis}</ul>'


def timer_minutes(value):
    """Extract 1-9 minutes from task.time (e.g. '约8分钟'), default 5."""
    match = re.search(r"(\d+)\s*(?:分钟|分|min|minutes?)", str(value or ""), re.IGNORECASE)
    if not match:
        return 5
    return max(1, min(9, int(match.group(1))))


HINT_PREFIX_RE = re.compile(r"^\s*(?:【?提示】?|小提示|思考|想一想)\s*[：:]\s*")


def hint_label(text):
    """Keep the hint readable: prefix 提示： unless the author already wrote it."""
    value = str(text or "").strip()
    if not value:
        return ""
    if HINT_PREFIX_RE.match(value):
        return value
    return "提示：" + value


def feedback_text(feedback):
    """把结构化教师反馈拼成与 Word 技能 feedback_text() 完全相同的文本。

    这是 HTML 与 Word「教师反馈逐字一致」的唯一来源：两边都用同一份
    task.feedback / teacherFeedback 对象与同一套拼接规则，禁止人工压缩改写。
    """
    feedback = feedback or {}
    lines = []
    if feedback.get("sequence"):
        lines.append(str(feedback["sequence"]))
    if feedback.get("support"):
        lines.append(str(feedback["support"]))
    for item in feedback.get("keyQuestions") or []:
        stage = str(item.get("stage", ""))
        question = str(item.get("question", ""))
        if stage and question:
            lines.append(stage + question)
        elif stage or question:
            lines.append(stage or question)
        if item.get("clarification"):
            lines.append("明确：" + str(item["clarification"]))
    if feedback.get("summary"):
        lines.append(str(feedback["summary"]))
    return "\n".join(lines) if lines else "教师反馈："


def render_task(task, problem=""):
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
    if problem:
        chips += (
            '<button type="button" class="chip problem-chip" data-problem-open '
            'title="显示或隐藏本页题目（Q）">查看题目</button>'
        )
    if chips:
        parts.append(f'<div class="chips">{chips}</div>')
    tips = task.get("tips") or []
    if tips:
        lis = "".join(f"<li>{esc(item)}</li>" for item in tips)
        parts.append(
            '<div class="task-row"><span class="task-label">教师点拨</span>'
            f'<ul class="bullets">{lis}</ul></div>'
        )
    # 教师反馈：与 Word 侧 teacherFeedback 用同一套拼接规则，逐字一致。
    # 用原生 <details> 默认折叠，既不挤占学生视图，又保证完整文本进入 DOM，
    # 绝不为塞进备注而压缩成短句。
    feedback = task.get("feedback")
    if feedback:
        parts.append(
            '<details class="feedback-details">'
            '<summary>教师反馈（点击展开，与 Word 文档逐字一致）</summary>'
            f'<div class="feedback-full" style="white-space:pre-line;font-size:28px;line-height:1.5;margin-top:8px">'
            f'{esc(feedback_text(feedback))}</div>'
            '</details>'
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
    task_data = slide.get("task") or {}
    problem = str(slide.get("problem") or task_data.get("problem") or "").strip()
    hint = str(slide.get("hint") or task_data.get("hint") or "").strip()
    figure = ""
    if image:
        figure = (
            f'<figure><img src="{image}" alt="{caption}">'
            f'{f"<figcaption>{caption}</figcaption>" if caption else ""}</figure>'
        )

    task_minutes = ""
    if layout == "task":
        task_minutes = f' data-task-minutes="{timer_minutes(task_data.get("time"))}"'
    parts = [f'<section class="slide slide-{esc(layout)}"{task_minutes}>']

    if layout == "cover":
        parts.append(f'<div class="cover-badge">{esc(slide.get("tag", "数学 · 任务驱动课堂"))}</div>')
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
            parts.append(render_task(task_data, problem or hint))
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

    if problem or hint:
        # The problem stays attached to its own slide; the floating panel
        # clones this hidden source and never mixes questions across pages.
        # "hint" is folded behind the panel's 显示提示 button by default.
        if hint:
            parts.append('<div class="problem-source" hidden>')
            if problem:
                parts.append(f'<div class="problem-stem">{esc(problem)}</div>')
            parts.append(f'<div class="problem-hint">{esc(hint_label(hint))}</div>')
            parts.append("</div>")
        else:
            parts.append(f'<div class="problem-source" hidden>{esc(problem)}</div>')

    if slide.get("notes"):
        parts.append(f'<aside class="notes"><strong>教师备注：</strong>{esc(slide["notes"])}</aside>')
    parts.append("</section>")
    return "".join(parts)


def check_template(template):
    required = [
        "font-size: 36px", "font-size: 32px", "font-size: 28px",
        'id="inkCanvas"', 'id="full"', 'id="pen"', 'id="eraser"', 'id="clearInk"',
        'id="inkToolbar"', 'id="inkDrag"', 'id="saveInk"', 'id="penToggle"', 'function toggleInkPanel',
        'id="timerToolbar"', 'id="timerDrag"', 'id="timerToggle"',
        'id="problemPanel"', 'id="problemBody"', 'id="problemToggle"',
        'id="problemDrag"', 'id="problemCollapse"', 'id="problemClose"',
        'function syncProblemToSlide', 'function toggleProblemPanel',
        'id="problemHintToggle"', 'function toggleProblemHint', 'HINT_LINE_RE',
        'function normalizeMathTree', 'function typesetMath', 'plainMathFallback',
        'function wrapMathSegments', 'math-raw', 'id="editToggle"',
        'function enterTextEdit', 'function exitTextEdit', 'function toggleTextEdit',
        'wb-math-slide-text-',
        'PLAIN_FRACTION_RE', 'MATH_DELIMITERS', "ignoredClasses: ['problem-source', 'katex'",
        'wb-math-problem-pos', '[data-problem-open]',
        '.timer-toolbar {', 'timer-minutes', 'width: 1600px; height: 720px',
        'id="inkCanvas" width="1600"',
        'id="penWidth"', 'penWidthKey', 'syncPenWidth', 'ink-width-value',
        'function fitSlideContent', 'minFitScale', 'body.doc-scroll',
        '.math-block .katex-display', 'overflow-wrap: anywhere',
        'id="imgEditor"', 'id="imgEditorHead"', 'id="imgEditorToggle"',
        'id="imgCrop"', 'id="imgZoomIn"', 'id="imgZoomOut"', 'id="imgRotate"',
        'id="imgReplace"', 'id="imgReset"',
        'id="cropOverlay"', 'id="cropBox"', 'id="imgCropApply"',
        'wb-slide-change', 'wbImageEdits', 'wb-math-image-editor-pos',
        'id="exportPdf"', 'function exportPdf', 'function renderPrintInk',
        'body.pdf-ready', '@page { size: 16.667in 7.5in; margin: 0; }',
    ]
    missing = [token for token in required if token not in template]
    if missing:
        raise ValueError("Slide template is missing required features: " + ", ".join(missing))


def build(deck, template, base_dir, word_href="", word_name=""):
    slides = deck.get("slides")
    if not isinstance(slides, list) or not slides:
        raise ValueError('deck JSON must contain a non-empty "slides" array')
    check_template(template)

    slides_html = "\n".join(render_slide(s, base_dir) for s in slides)
    theme = str(deck.get("theme", "#2b6cb0"))
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", theme):
        theme = "#2b6cb0"
    ink_key = json.dumps(str(deck.get("title", "教学课件")), ensure_ascii=False)

    replacements = {
        "{{DECK_TITLE}}": esc(deck.get("title", "教学课件")),
        "{{DECK_SUBTITLE}}": esc(deck.get("subtitle", "")),
        "{{THEME_COLOR}}": theme,
        "{{FOOTER}}": esc(deck.get("footer", "数学课堂任务师 · 网页授课PPT")),
        "{{SLIDES_HTML}}": slides_html,
        "{{WORD_EXPORT_HREF}}": word_href,
        "{{WORD_EXPORT_NAME}}": esc(word_name),
        "{{INK_KEY}}": ink_key,
    }
    output = template
    for token, value in replacements.items():
        output = output.replace(token, value)
    return output


def main():
    parser = argparse.ArgumentParser(description="Build a single-file HTML teaching slide deck.")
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
    print("   Fonts: title 36px / body 32px+ / notes 28px")
    print("   Canvas: 1600x720 | Controls: icon buttons")
    print("   Timer: toggleable floating draggable panel (1-9 min) | Ink: pen 2-16px, draggable panel, save/export")
    print("   Problem: per-task source retained | Q toggles floating problem panel, draggable/collapsible")
    print("   Hint: folded by default | 显示提示 button or H reveals it")
    print("   Images: click to crop / zoom / rotate / replace, edits saved locally")
    print("   PDF: export all slides via print dialog or append ?pdf=1 to share")
    print("   Layout: no inner scrollbars; content auto-fits slide, falls back to page scroll")
    if word_href:
        print(f"   Word export button embedded: {word_name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
