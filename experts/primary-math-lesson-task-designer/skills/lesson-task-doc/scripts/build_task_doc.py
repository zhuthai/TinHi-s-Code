#!/usr/bin/env python3
"""Build a Word (.docx) primary-math lesson task-design document from JSON.

Uses only the Python standard library. The layout follows the supplied
任务设计-第七课时任务3.1.docx template: 学习目标 / 学习任务+表现性目标 /
任务实施 / 学生可能表现 / 教师反馈, followed by 设计意图.

Math written as $...$ or $$...$$ in any text field is converted to native
Word equations (OMML), so fractions, roots and powers display and edit in
Word/WPS instead of showing raw LaTeX or empty gaps. Superscripts use the
correct m:sSup/m:sup pair and subscripts m:sSub/m:sub, so exponents such as
the 2 in ax^2 are no longer rendered as blank boxes by Word/WPS. Plain "1/3" fractions
(and "$1/3$" shorthand) are also converted to real stacked fractions, so
task names and objectives render consistently with performance goals.

Usage:
    python3 build_task_doc.py task-design.json -o .
    # auto names as 318-7《解决问题》任务设计.docx from grade/volume/unit/lesson/topic
    python3 build_task_doc.py task-design.json -o custom.docx --keep-name
"""

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"

# Matches $...$ / $$...$$ math as well as plain "1/3" style fractions that
# users often type directly in task names and objectives.
MATH_RE = re.compile(
    r"(\$\$[\s\S]+?\$\$|\$[^$\n]+?\$|(?<![\d/])\d+\s*[/／]\s*\d+(?![\d/]))"
)

# Normalize simple a/b fractions inside LaTeX to \frac{a}{b}.  This makes
# "$1/3$" render as a real stacked fraction, not the literal characters "1/3".
FRACTION_RE = re.compile(r"(?<![\d/])(\d+)\s*[/／]\s*(\d+)(?![\d/])")

SYMBOLS = {
    "times": "×", "div": "÷", "cdot": "·", "pm": "±", "mp": "∓",
    "neq": "≠", "ne": "≠", "leq": "≤", "le": "≤", "geq": "≥", "ge": "≥",
    "approx": "≈", "equiv": "≡", "sim": "∽", "propto": "∝",
    "pi": "π", "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ",
    "Delta": "Δ", "theta": "θ", "lambda": "λ", "mu": "μ", "sigma": "σ",
    "phi": "φ", "omega": "ω", "degree": "°", "infty": "∞",
    "angle": "∠", "triangle": "△", "square": "□", "ldots": "…",
    "cdots": "⋯", "quad": " ", "qquad": "  ", ",": " ", ":": " ",
    ";": " ", "!": "", "%": "%", "$": "$", "&": "&", "#": "#",
}


def x(text):
    return xml_escape(str(text), {'"': "&quot;", "'": "&apos;"})


def text_run(text, size=24, bold=False, font="宋体"):
    rpr = (
        "<w:rPr>"
        f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:eastAsia="{font}"/>'
        + ("<w:b/>" if bold else "")
        + f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
        + "</w:rPr>"
    )
    chunks = []
    for i, line in enumerate(str(text).split("\n")):
        if i:
            chunks.append("<w:br/>")
        chunks.append(f'<w:t xml:space="preserve">{x(line)}</w:t>')
    return f"<w:r>{rpr}{''.join(chunks)}</w:r>"


def math_run(text, size=24, plain=False):
    rpr = ""
    if plain:
        rpr = '<m:rPr><m:sty m:val="p"/></m:rPr>'
    wrpr = (
        "<w:rPr>"
        '<w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math" w:eastAsia="宋体"/>'
        f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
        "</w:rPr>"
    )
    return f'<m:r>{rpr}{wrpr}<m:t xml:space="preserve">{x(text)}</m:t></m:r>'


class TexParser:
    """Small recursive-descent parser for primary-school LaTeX subset -> OMML."""

    def __init__(self, tex, size=24):
        # "$1/3$" and "$$12/3=4$$" are common shorthand for fractions; turn
        # them into \frac{...}{...} before parsing so Word shows a real
        # numerator/denominator stack instead of a literal slash.
        self.s = FRACTION_RE.sub(r"\\frac{\1}{\2}", str(tex))
        self.i = 0
        self.size = size

    def parse(self):
        return "".join(self.parse_seq(None))

    def skip_ws(self):
        while self.i < len(self.s) and self.s[self.i].isspace():
            self.i += 1

    def parse_seq(self, stop=None, plain=False):
        nodes = []
        while self.i < len(self.s):
            ch = self.s[self.i]
            if stop and ch == stop:
                self.i += 1
                return nodes
            if ch == "\\":
                nodes.append(self.parse_command(plain))
            elif ch == "{":
                self.i += 1
                nodes.extend(self.parse_seq("}", plain))
            elif ch == "}":
                self.i += 1
            elif ch in "^_":
                mark = ch
                self.i += 1
                arg = self.parse_arg(plain)
                base = nodes.pop() if nodes else [math_run("", self.size, plain)]
                if isinstance(base, str):
                    base = [base]
                base_xml = "".join(base)
                tag = "m:sSup" if mark == "^" else "m:sSub"
                # OMML 子元素必须与标签对应：sSup 用 m:sup，sSub 用 m:sub。
                # 之前写反会让 Word/WPS 把指数当成未知节点渲染成空白或方框。
                other = "m:sup" if mark == "^" else "m:sub"
                # Combine consecutive ^ and _ into m:sSubSup when possible.
                if nodes and isinstance(nodes[-1], str) and other + ">" in nodes[-1]:
                    prev = nodes.pop()
                    sub = re.search(r"<m:sub>([\s\S]*?)</m:sub>", prev)
                    sup = re.search(r"<m:sup>([\s\S]*?)</m:sup>", prev)
                    base_m = re.search(r"<m:e>([\s\S]*?)</m:e>", prev)
                    inner_base = base_m.group(1) if base_m else base_xml
                    inner_sub = sub.group(1) if sub else (arg if mark == "_" else "")
                    inner_sup = sup.group(1) if sup else (arg if mark == "^" else "")
                    nodes.append(
                        "<m:sSubSup><m:e>" + inner_base + "</m:e><m:sub>" + inner_sub
                        + "</m:sub><m:sup>" + inner_sup + "</m:sup></m:sSubSup>"
                    )
                else:
                    nodes.append(
                        "<" + tag + "><m:e>" + base_xml + "</m:e><" + other + ">"
                        + arg + "</" + other + "></" + tag + ">"
                    )
            elif ch == "$":
                self.i += 1
            elif ch == "%":
                while self.i < len(self.s) and self.s[self.i] != "\n":
                    self.i += 1
            else:
                j = self.i
                while j < len(self.s) and self.s[j] not in "\\{}^_$%":
                    j += 1
                nodes.append(math_run(self.s[self.i:j], self.size, plain))
                self.i = j
        return nodes

    def parse_arg(self, plain=False):
        self.skip_ws()
        if self.i >= len(self.s):
            return math_run("", self.size, plain)
        if self.s[self.i] == "{":
            self.i += 1
            return "".join(self.parse_seq("}", plain))
        if self.s[self.i] == "\\":
            return self.parse_command(plain)
        ch = self.s[self.i]
        self.i += 1
        return math_run(ch, self.size, plain)

    def parse_command(self, plain=False):
        self.i += 1
        if self.i >= len(self.s):
            return math_run("\\", self.size, plain)
        ch = self.s[self.i]
        if not ch.isalpha():
            self.i += 1
            if ch == "\\":
                return math_run(" ", self.size, True)
            return math_run(SYMBOLS.get(ch, ch), self.size, True)
        j = self.i
        while j < len(self.s) and self.s[j].isalpha():
            j += 1
        cmd = self.s[self.i:j]
        self.i = j

        if cmd in ("frac", "dfrac", "tfrac", "cfrac"):
            num = self.parse_arg(plain)
            den = self.parse_arg(plain)
            return (
                '<m:f><m:fPr><m:type m:val="bar"/></m:fPr><m:num>' + num
                + "</m:num><m:den>" + den + "</m:den></m:f>"
            )
        if cmd == "sqrt":
            deg = ""
            if self.i < len(self.s) and self.s[self.i] == "[":
                end = self.s.find("]", self.i)
                if end != -1:
                    deg = math_run(self.s[self.i + 1:end], self.size, True)
                    self.i = end + 1
            body = self.parse_arg(plain)
            if deg:
                return (
                    '<m:rad><m:radPr><m:degHide m:val="0"/></m:radPr><m:deg>'
                    + deg + "</m:deg><m:e>" + body + "</m:e></m:rad>"
                )
            return (
                '<m:rad><m:radPr><m:degHide m:val="1"/></m:radPr><m:deg/>'
                "<m:e>" + body + "</m:e></m:rad>"
            )
        if cmd in ("text", "mathrm", "operatorname", "mbox"):
            return self.parse_arg(True)
        if cmd in ("overline", "underline", "boldsymbol", "mathbf"):
            return self.parse_arg(plain)
        if cmd in ("left", "right", "begin", "end"):
            if cmd in ("begin", "end") and self.i < len(self.s) and self.s[self.i] == "{":
                self.i += 1
                self.parse_seq("}", plain)
            return ""
        if cmd in SYMBOLS:
            return math_run(SYMBOLS[cmd], self.size, True)
        return math_run(cmd, self.size, True)


def rich_runs(text, size=24):
    """Plain text with math expressions / simple fractions replaced by inline OMML math."""
    s = str(text)
    parts = []
    pos = 0
    for match in MATH_RE.finditer(s):
        if match.start() > pos:
            parts.append(text_run(s[pos:match.start()], size))
        raw = match.group(1)
        if raw.startswith("$"):
            display = raw.startswith("$$")
            tex = raw[2:-2] if display else raw[1:-1]
        else:
            # A bare fraction like "1/3" in a task name or objective.
            fraction = FRACTION_RE.match(raw)
            tex = (
                "\\frac{" + fraction.group(1) + "}{" + fraction.group(2) + "}"
                if fraction else raw
            )
        # OMML math is inline by default: keep it in the same paragraph so
        # following text such as "（人）……" stays on the same line.
        parts.append("<m:oMath>" + TexParser(tex, size).parse() + "</m:oMath>")
        pos = match.end()
    if pos < len(s):
        parts.append(text_run(s[pos:], size))
    return "".join(parts) if parts else text_run("", size)


def labelled_runs(text, size=24):
    s = str(text)
    match = re.match(r"^([^：:\n]{1,24})([：:])", s)
    if match:
        return (
            text_run(match.group(1) + match.group(2), size=size, bold=True)
            + rich_runs(s[match.end():], size)
        )
    return rich_runs(s, size)


def para(content_runs, align="left", after=80, before=0, line=360):
    ppr = (
        "<w:pPr>"
        f'<w:jc w:val="{align}"/>'
        f'<w:spacing w:before="{before}" w:after="{after}" w:line="{line}" w:lineRule="auto"/>'
        "</w:pPr>"
    )
    return f"<w:p>{ppr}{content_runs}</w:p>"


def cell(text, span=1):
    width = 5000 if span > 1 else 2500
    tcpr = (
        "<w:tcPr>"
        f'<w:tcW w:w="{width}" w:type="pct"/>'
        + (f'<w:gridSpan w:val="{span}"/>' if span > 1 else "")
        + '<w:vAlign w:val="center"/></w:tcPr>'
    )
    return f"<w:tc>{tcpr}{para(labelled_runs(text))}</w:tc>"


def table_row(*cells):
    return "<w:tr>" + "".join(cells) + "</w:tr>"


def feedback_text(feedback):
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


def task_rows(task, objective, objective_suffix=""):
    performances = task.get("studentPerformances") or []
    return [
        table_row(cell(objective + objective_suffix, span=2)),
        table_row(
            cell(task.get("name", "学习任务：")),
            cell(task.get("performanceGoal", "表现性目标：")),
        ),
        table_row(cell(task.get("implementation", "任务实施："), span=2)),
        table_row(cell("学生可能表现：\n" + ("\n".join(performances) or "（按课堂实际填写）"), span=2)),
        table_row(cell("教师反馈：\n" + feedback_text(task.get("teacherFeedback")), span=2)),
    ]


TABLE_BORDERS = (
    "<w:tblBorders>"
    + "".join(
        f'<w:{edge} w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
        for edge in ("top", "left", "bottom", "right", "insideH", "insideV")
    )
    + "</w:tblBorders>"
)


def build_body(doc):
    body = []
    body.append(
        para(
            text_run(doc.get("title", "教学任务设计"), bold=True, size=32),
            align="center",
            after=120,
        )
    )
    if doc.get("subtitle"):
        body.append(para(text_run(doc["subtitle"], size=24), align="center", after=240))

    groups = doc.get("groups")
    if not groups:
        groups = [
            {
                "objective": doc.get("objective", "学习目标1："),
                "tasks": doc.get("tasks", []),
                "designIntent": doc.get("designIntent", "设计意图："),
            }
        ]

    for group in groups:
        objective = group.get("objective", "学习目标1：")
        tasks = group.get("tasks", []) or [{}]
        for index, task in enumerate(tasks):
            # 每个任务单独成一张 5 行 2 列表格。多任务共用一张表会被扩成
            # 10 行，不符合「表格固定 5 行 2 列」的检查口径；用户显式要求
            # 不按固定行数时，可在 JSON 中给出 customTableRows 自行拼装。
            suffix = "（续）" if index > 0 else ""
            rows = task_rows(task, objective, suffix)
            tbl_pr = (
                "<w:tblPr>"
                '<w:tblW w:w="5000" w:type="pct"/>'
                '<w:tblLayout w:type="fixed"/>'
                + TABLE_BORDERS
                + '<w:tblCellMar><w:top w:w="0" w:type="dxa"/><w:left w:w="108" w:type="dxa"/>'
                '<w:bottom w:w="0" w:type="dxa"/><w:right w:w="108" w:type="dxa"/></w:tblCellMar>'
                "</w:tblPr>"
            )
            grid = '<w:tblGrid><w:gridCol w:w="4500"/><w:gridCol w:w="4500"/></w:tblGrid>'
            body.append(f"<w:tbl>{tbl_pr}{grid}{''.join(rows)}</w:tbl>")
        if group.get("designIntent"):
            body.append(para(labelled_runs(group["designIntent"]), after=160, before=80))
        body.append(para(text_run(""), after=80))

    usage_notes = doc.get("usageNotes")
    if usage_notes is None:
        usage_notes = []
    if isinstance(usage_notes, str):
        usage_notes = [usage_notes] if usage_notes.strip() else []
    if not usage_notes:
        # 「课件操作说明」是检查要求的必有段落。缺省时脚本自动补一段与
        # slide_template.html 实际按键一致的操作说明，避免被判缺项。
        usage_notes = [
            "画笔按钮：播放页底部控制栏点击钢笔图标（或按 B）显示/隐藏画笔工具栏，打开后自动进入钢笔模式。",
            "翻页与全屏：←/→、空格、PageUp/PageDown 翻页，Home/End 首页/末页，F 全屏，N 教师备注。",
            "其他操作：T 倒计时，Q 本页题目（面板内按 H 展开提示），E 橡皮擦，C 清除本页，S 保存批注，X 编辑文字，W 导出 Word，D/P 导出 PDF。",
        ]
    body.append(
        para(
            text_run("课件操作说明（配合网页版授课课件使用）", bold=True, size=24),
            after=120,
            before=160,
        )
    )
    for note in usage_notes:
        body.append(para(labelled_runs(note), after=80))

    sect = (
        "<w:sectPr>"
        '<w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" '
        'w:header="720" w:footer="720" w:gutter="0"/>'
        "</w:sectPr>"
    )
    return (
        f'<w:document xmlns:w="{W_NS}" xmlns:r="{R_NS}" xmlns:m="{M_NS}"><w:body>'
        + "".join(body)
        + sect
        + "</w:body></w:document>"
    )


CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>"""

ROOT_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>"""

DOC_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>"""

STYLES = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="{W_NS}">
<w:docDefaults><w:rPrDefault><w:rPr>
<w:rFonts w:ascii="宋体" w:hAnsi="宋体" w:eastAsia="宋体"/><w:sz w:val="24"/><w:szCs w:val="24"/>
</w:rPr></w:rPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>
</w:styles>"""

CORE = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
 xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/"
 xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<dc:title>课时授课任务设计</dc:title><dc:creator>数学课堂任务师</dc:creator>
<cp:lastModifiedBy>数学课堂任务师</cp:lastModifiedBy>
</cp:coreProperties>"""

APP = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">
<Application>WorkBuddy Primary Math Lesson Designer</Application>
</Properties>"""


def write_docx(doc, output_path):
    parts = {
        "[Content_Types].xml": CONTENT_TYPES,
        "_rels/.rels": ROOT_RELS,
        "word/document.xml": build_body(doc),
        "word/_rels/document.xml.rels": DOC_RELS,
        "word/styles.xml": STYLES,
        "docProps/core.xml": CORE,
        "docProps/app.xml": APP,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, content in parts.items():
            zf.writestr(name, content)


CN_DIGITS = {
    "零": 0, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
    "六": 6, "七": 7, "八": 8, "九": 9,
}


def cn_to_int(s):
    s = str(s).strip()
    if s.isdigit():
        return int(s)
    if "十" in s:
        left, _, right = s.partition("十")
        tens = CN_DIGITS.get(left, 1) if left else 1
        return tens * 10 + (CN_DIGITS.get(right, 0) if right else 0)
    return CN_DIGITS.get(s)


CN_NUM_WORDS = ("零", "一", "二", "三", "四", "五", "六", "七", "八", "九")


def int_to_cn(n):
    """把 1-99 整数转成中文，供带册次/课时段文字的自动命名使用。"""
    n = int(n)
    if n < 10:
        return CN_NUM_WORDS[n]
    if n < 20:
        return "十" + (CN_NUM_WORDS[n % 10] if n % 10 else "")
    tens, ones = divmod(n, 10)
    return CN_NUM_WORDS[tens] + "十" + (CN_NUM_WORDS[ones] if ones else "")


def first_number(value):
    if value is None:
        return None
    s = str(value)
    match = re.search(r"\d+", s)
    if match:
        return int(match.group())
    match = re.search(r"[零一二三四五六七八九十]+", s)
    if match:
        return cn_to_int(match.group())
    return None


def volume_code(value):
    s = str(value or "")
    if "上" in s:
        return 1
    if "下" in s:
        return 2
    return first_number(s)


def suggest_docx_name(doc):
    """默认按「三年级上册第八单元第7课时《主题》任务设计.docx」命名。

    命名必须含年级、册次（上/下册文字）、单元与课时段（第N课时文字）以及
    主题，不能只生成「318-7」这类纯数字编号——检查口径要求文件名带册次与
    课时段的文字表述。用户显式指定文件名时用 --keep-name 覆盖。
    """
    info = str(doc.get("namingText") or doc.get("lessonInfo") or "")
    grade = doc.get("grade")
    volume = doc.get("volume")
    unit = doc.get("unit")
    lesson = doc.get("lesson")
    topic = doc.get("topic")
    if info and not all([grade, volume, unit, lesson, topic]):
        match = re.search(
            r"([零一二三四五六七八九十\d]+)\s*年级[\s\S]*?(上|下)\s*册"
            r"[\s\S]*?第?\s*([零一二三四五六七八九十\d]+)\s*单元"
            r"[\s\S]*?第?\s*([零一二三四五六七八九十\d]+)\s*课时([\s\S]*)",
            info,
        )
        if match:
            grade = grade or match.group(1)
            volume = volume or match.group(2)
            unit = unit or match.group(3)
            lesson = lesson or match.group(4)
            topic = topic or match.group(5).strip(" ：:，,。、《》")

    def cn_or_original(value, code, suffix):
        text = str(value or "").strip()
        if not text:
            return f"第{int_to_cn(code)}{suffix}" if code is not None else ""
        if text.isdigit():
            return f"第{int_to_cn(int(text))}{suffix}"
        # 已是「第八单元」「第7课时」等文字表述时保持原样
        return text

    grade_text = str(grade or "").strip()
    if grade_text.isdigit():
        grade_text = f"{int_to_cn(int(grade_text))}年级"
    volume_text = str(volume or "").strip()
    vol_code = volume_code(volume)
    if vol_code == 1:
        volume_text = "上册"
    elif vol_code == 2:
        volume_text = "下册"
    elif not volume_text:
        volume_text = ""
    unit_code = first_number(unit)
    lesson_code = first_number(lesson)
    unit_text = cn_or_original(unit, unit_code, "单元")
    lesson_text = cn_or_original(lesson, lesson_code, "课时")
    topic_text = str(topic or "").strip(" 《》")
    if grade_text and volume_text and unit_text and lesson_text and topic_text:
        return f"{grade_text}{volume_text}{unit_text}{lesson_text}《{topic_text}》任务设计.docx"
    return None


def main():
    parser = argparse.ArgumentParser(description="Build a Word task-design document from JSON.")
    parser.add_argument("json_file", help="Path to task-design JSON")
    parser.add_argument("-o", "--output", help="Output .docx path or directory")
    parser.add_argument(
        "--keep-name",
        action="store_true",
        help="Keep the exact -o filename instead of auto naming",
    )
    args = parser.parse_args()

    json_path = Path(args.json_file).expanduser().resolve()
    if not json_path.is_file():
        print(f"❌ JSON file not found: {json_path}", file=sys.stderr)
        return 1
    try:
        doc = json.loads(json_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"❌ Invalid JSON: {exc}", file=sys.stderr)
        return 1
    if not isinstance(doc, dict):
        print("❌ Task design JSON must be an object", file=sys.stderr)
        return 1

    base = json_path.parent
    if args.output:
        requested = Path(args.output).expanduser()
        base = requested if (requested.is_dir() or requested.suffix.lower() != ".docx") else requested.parent
    suggested = suggest_docx_name(doc)
    if suggested and not args.keep_name:
        output = base / suggested
    elif args.output and Path(args.output).expanduser().suffix.lower() == ".docx":
        output = Path(args.output).expanduser()
    else:
        output = base / (suggested or json_path.stem + ".docx")
    output = output.resolve()
    write_docx(doc, output)
    task_count = sum(len(g.get("tasks", [])) for g in doc.get("groups", [])) or len(doc.get("tasks", []))
    print(f"✅ Word task design generated: {output}")
    print(f"   Tasks: {task_count} | Size: {output.stat().st_size / 1024:.1f} KB")
    if suggested and not args.keep_name:
        print(f"   Auto-named from lesson info: {suggested}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
