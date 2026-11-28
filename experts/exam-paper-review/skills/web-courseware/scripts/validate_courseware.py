#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""web-courseware 产物校验脚本。

用法: python validate_courseware.py <课件.html> [--strict] [--ppt]

自动识别骨架类型：含 id="stage"（PPT 播放式）走 PPT 检查项，
否则走经典翻页式检查项；也可用 --ppt / --classic 强制指定。

检查项：
  1. 结构完整性：顶栏/进度条/封面/舞台等必需节点存在
  2. 翻页闭环：经典式检查 showPage('X') 目标页存在；PPT 式检查幻灯片 data-i 编号连续
  3. 计分闭环（仅经典式）：LEVELS 配置、renderScoreBoard 成绩条编号连续
  4. 残留占位符：未替换的【...】/TODO（--strict 时视为错误）
  5. 内联 JS 语法：提取 <script> 内容调用 node --check
  6. 公式闭环：{{m:id}} 引用的 id 必须在 MATH 中定义；MathML 片段成对；无未引用公式（警告）
  7. 外部依赖：http(s) 脚本/样式/字体（含 KaTeX CDN）一律报错
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REQUIRED_IDS = ["score", "topstars", "progressbar", "fsBtn", "fontModeBtn", "drawBtn",
                "drawPad", "drawCanvas", "dpBar", "dpPen", "dpEraser", "dpClear",
                "p-cover", "p-objectives", "p-errors", "p-score", "p-summary", "p-homework"]
REQUIRED_CLASSES = ["topbar", "progressline", "page", "scorebox", "fs-btn", "nav", "dp-bar"]

# PPT 播放式骨架（assets/skeleton-ppt.html 派生）的必需节点
PPT_REQUIRED_IDS = ["stage", "viewport", "sidebar", "thumbs", "cnt", "topbar", "bar",
                    "bPrev", "bNext", "ctr", "prog", "progf",
                    "fontModeBtn", "drawBtn", "drawPad", "drawCanvas",
                    "dpBar", "dpPen", "dpEraser", "dpClear", "dpPrev", "dpNext"]
PPT_REQUIRED_CLASSES = ["slide", "p-btn", "dp-bar", "dp-tool"]
PLACEHOLDER_PAT = re.compile(r"【[^】]*】|TODO(?!\S*?)|【课件标题】")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    path = Path(sys.argv[1])
    strict = "--strict" in sys.argv
    if not path.exists():
        print(f"❌ 文件不存在: {path}")
        sys.exit(1)
    html = path.read_text(encoding="utf-8")
    errors, warns = [], []

    # 骨架类型：--ppt / --classic 强制；否则按 id="stage" 自动识别
    is_ppt = "--ppt" in sys.argv or ("--classic" not in sys.argv and 'id="stage"' in html)

    # 1. 必需节点
    req_ids = PPT_REQUIRED_IDS if is_ppt else REQUIRED_IDS
    req_classes = PPT_REQUIRED_CLASSES if is_ppt else REQUIRED_CLASSES
    for rid in req_ids:
        if f'id="{rid}"' not in html:
            errors.append(f'缺少必需节点 id="{rid}"')
    for cls in req_classes:
        if not re.search(r'class="[^"]*\b' + cls + r'\b', html):
            errors.append(f'缺少必需样式类 class="{cls}"')

    # 2. 翻页闭环
    if is_ppt:
        slides = re.findall(r'<section[^>]*class="slide[^"]*"[^>]*>.*?</section>', html, re.S)
        idxs = [int(m.group(1)) for m in
                (re.search(r'data-i="(\d+)"', s) for s in slides) if m]
        if not slides:
            errors.append("没有任何 <section class=\"slide\"> 幻灯片")
        elif idxs != list(range(len(slides))):
            errors.append(f"幻灯片 data-i 编号应从 0 连续递增，实际为: {idxs}")
        if 'window.__ppt' not in html:
            errors.append("缺少 PPT 放映核心（window.__ppt）——翻页/键盘/缩略图将失效")
        # 分层练习：课堂小结（最后一页）之前必须至少有一页 .slide.practice
        practice = [i for i, s in enumerate(slides) if 'practice' in re.search(r'class="([^"]*)"', s).group(1)]
        if not practice:
            warns.append("未发现分层练习页（class=\"slide practice\"）——PPT 讲评课件应在课堂小结前安排选择/填空/解答分层练习")
        elif practice[-1] >= len(slides) - 1:
            errors.append("分层练习页出现在最后一页——课堂小结必须排在分层练习之后")
        # 悬浮倒计时核心必须在（右下角 ⏱ 开关 + #ftCd 卡片）
        if 'id="ftCd"' not in html or 'id="cdBtn"' not in html:
            errors.append("缺少悬浮倒计时（#ftCd 卡片 + #cdBtn 右下角开关）——请整块保留骨架的悬浮倒计时结构")
        # 任务设计/活动设计页：应标注建议时长 data-cd-min（1~9 分钟），且全部排在分层练习之前
        for i, s in enumerate(slides):
            if 'data-kind="task"' in s:
                if 'data-cd-min' not in s:
                    warns.append(f"任务/活动设计页（data-i={i}）缺少 data-cd-min——悬浮倒计时需要建议时长（1~9 分钟）")
                else:
                    m = re.search(r'data-cd-min="([\d.]+)"', s)
                    if m and not (1 <= float(m.group(1)) <= 9):
                        errors.append(f"任务/活动设计页（data-i={i}）data-cd-min={m.group(1)} 超出 1~9 分钟范围")
        if practice:
            bad_task = [i for i, s in enumerate(slides)
                        if 'data-kind="task"' in s and i > practice[0]]
            if bad_task:
                errors.append(f"任务/活动设计页（data-i={bad_task}）出现在分层练习之后——任务/活动设计必须排在分层练习之前（活动设计紧贴练习页）")
        # 数字键盘完整性：引用 numkeyboard.js 时，同目录必须是完整版（含字母/分数模式）
        if re.search(r'<script src="[^"]*numkeyboard\.js', html):
            nk = path.parent / 'numkeyboard.js'
            if nk.exists():
                txt = nk.read_text(encoding='utf-8', errors='ignore')
                if 'nkMode' not in txt or len(txt.splitlines()) < 500:
                    errors.append("同目录 numkeyboard.js 是旧版纯数字键盘——请覆盖复制 assets/numkeyboard.js（v4 完整版：字母/分数/√/对数模式 + 物理键盘兼容）")
            else:
                warns.append("引用了 numkeyboard.js 但同目录未找到该文件——填空键盘将降级为普通输入框，请复制 assets/numkeyboard.js 到输出同目录")
        pages = set()
        bars = []
    else:
        pages = set(re.findall(r'<section[^>]*class="page[^"]*"[^>]*id="([^"]+)"', html))
        targets = set(re.findall(r"showPage\('([^']+)'\)", html))
        missing = targets - pages
        if missing:
            errors.append(f"showPage 指向不存在的页面: {sorted(missing)}")
        if not pages:
            errors.append("没有任何 <section class=\"page\"> 页面")

    # 3. 计分闭环（仅经典式；PPT 播放式以「显示答案」为主，不计分）
    if is_ppt:
        if "function toggleAns" not in html:
            errors.append("缺少答案显隐函数 toggleAns（A 键 / 显示答案按钮）")
    else:
        if "function addScore" not in html or "function recordWrong" not in html:
            errors.append("缺少计分核心函数 addScore/recordWrong")
        bars = sorted(set(re.findall(r'id="bar(\d+)"', html)), key=int)
        if not bars:
            warns.append("成绩单没有进度条（bar0/bar1...）——纯讲解课可接受")
        elif "LEVELS" not in html:
            errors.append("有成绩条但没有 LEVELS 配置")

    # 4. 占位符残留
    leftovers = PLACEHOLDER_PAT.findall(html)
    # 排除 JS 字符串中的合法用法（无【】则忽略）
    cn_leftovers = [m for m in leftovers if m.startswith("【")]
    if cn_leftovers:
        msg = f"残留未替换占位符 {len(cn_leftovers)} 处，例如: {cn_leftovers[:5]}"
        (errors if strict else warns).append(msg)

    # 5. 内联 JS 语法检查
    scripts = re.findall(r"<script(?![^>]*src)[^>]*>(.*?)</script>", html, re.S)
    node = None
    try:
        subprocess.run(["node", "--version"], capture_output=True, check=True)
        node = "node"
    except Exception:
        warns.append("未找到 node，跳过 JS 语法检查")
    if node:
        for i, code in enumerate(scripts):
            with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
                f.write(code)
                tmp = f.name
            r = subprocess.run([node, "--check", tmp], capture_output=True, text=True)
            Path(tmp).unlink(missing_ok=True)
            if r.returncode != 0:
                errors.append(f"<script> #{i + 1} 语法错误: {r.stderr.strip()[:300]}")

    # 6. 公式闭环（理科课件）：MATH 定义的 id 与正文 {{m:id}} 引用必须对得上
    scan = re.sub(r"/\*.*?\*/", "", html, flags=re.S)          # CSS / JS 块注释
    scan = re.sub(r"<!--.*?-->", "", scan, flags=re.S)          # HTML 注释
    scan = re.sub(r"^[ \t]*//.*$", "", scan, flags=re.M)        # JS 行注释
    math_ids = set(re.findall(r'"([A-Za-z0-9_-]+)"\s*:\s*"<math', html))
    used_ids = re.findall(r"\{\{\s*m(?:ath)?\s*:\s*([A-Za-z0-9_-]+)\s*\}\}", scan)
    used_set = set(used_ids)
    undefined = sorted(used_set - math_ids)
    if undefined:
        errors.append(f"{{{{m:id}}}} 引用了 MATH 中不存在的公式: {undefined}")
    unused = sorted(math_ids - used_set)
    if unused:
        warns.append(f"MATH 中定义了但正文未引用（可删以免体积膨胀）: {unused}")
    if math_ids:
        for mid in sorted(math_ids):
            mv = re.search(r'"' + re.escape(mid) + r'"\s*:\s*("(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\')', html)
            if not mv:
                errors.append(f'MATH 条目 "{mid}" 不是字符串字面量（应形如 "f1": "<math…>…</math>"）')
                continue
            raw = mv.group(1)
            try:
                frag = json.loads(raw) if raw.startswith('"') else raw[1:-1].replace("\\'", "'")
            except Exception:
                errors.append(f'MATH 条目 "{mid}" 的字符串转义有误')
                continue
            if frag.count("<math") != frag.count("</math>") or frag.count("<math") == 0:
                errors.append(f'MATH 条目 "{mid}" 的 MathML 片段不成对')

    # 7. 外部依赖（离线红线）
    ext = re.findall(r'<script[^>]+src="(https?://[^"]+)"', html)
    ext += re.findall(r'<link[^>]+href="(https?://[^"]+)"', html)
    ext += re.findall(r'url\(\s*["\']?(https?://[^)"\']+)', html)
    if ext:
        errors.append(f"存在外部 http(s) 依赖（课件须离线可用，KaTeX/CDN 一律禁止）: {sorted(set(ext))[:3]}")

    print(f"检查: {path.name}  [骨架: {'PPT播放式' if is_ppt else '经典翻页式'}]")
    print(f"页面数: {len(pages) if not is_ppt else len(slides)}  计分环节条: {len(bars)}  内联脚本: {len(scripts)}  "
          f"公式: {len(math_ids)} 条 / 引用 {len(used_set)} 处")
    for w in warns:
        print(f"⚠️  {w}")
    for e in errors:
        print(f"❌ {e}")
    if errors:
        sys.exit(1)
    print("✅ 校验通过")


if __name__ == "__main__":
    main()
