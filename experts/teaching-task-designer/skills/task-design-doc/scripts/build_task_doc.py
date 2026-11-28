#!/usr/bin/env python3
"""Build a Word (.docx) teaching task-design document from JSON.

Uses only the Python standard library, so it works without python-docx.
The layout follows the supplied 任务设计.docx template:
  学习目标 / 学习任务 + 表现性目标 / 任务实施 / 学生可能表现 / 教师反馈
  followed by 设计意图, written in the 研师三人行 style.

Usage:
    python3 build_task_doc.py task-design.json -o 教学任务设计.docx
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


def x(text):
    return xml_escape(str(text), {'"': "&quot;", "'": "&apos;"})


def run(text, bold=False, size=24, font="宋体"):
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


def labelled_runs(text, size=24):
    """Render a leading '标签：' in bold, the rest in normal weight."""
    s = str(text)
    match = re.match(r"^([^：:\n]{1,24})([：:])", s)
    if match:
        return run(match.group(1) + match.group(2), bold=True, size=size) + run(
            s[match.end():], size=size
        )
    return run(s, size=size)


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
        lines.append(feedback["sequence"])
    if feedback.get("support"):
        lines.append(feedback["support"])
    for item in feedback.get("keyQuestions") or []:
        stage = str(item.get("stage", ""))
        question = str(item.get("question", ""))
        if stage and question:
            lines.append(stage + question)
        elif stage or question:
            lines.append(stage or question)
        if item.get("clarification"):
            lines.append("明确：" + item["clarification"])
    if feedback.get("summary"):
        lines.append(feedback["summary"])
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
            run(doc.get("title", "教学任务设计"), bold=True, size=32),
            align="center",
            after=120,
        )
    )
    if doc.get("subtitle"):
        body.append(
            para(run(doc["subtitle"], size=24), align="center", after=240)
        )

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
        tasks = group.get("tasks", [])
        rows = []
        for index, task in enumerate(tasks):
            suffix = "（续）" if index > 0 else ""
            rows.extend(task_rows(task, objective, suffix))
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
            body.append(
                para(labelled_runs(group["designIntent"]), after=160, before=80)
            )
        body.append(para(run(""), after=80))

    sect = (
        "<w:sectPr>"
        '<w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" '
        'w:header="720" w:footer="720" w:gutter="0"/>'
        "</w:sectPr>"
    )
    return (
        f'<w:document xmlns:w="{W_NS}" xmlns:r="{R_NS}"><w:body>'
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
<dc:title>教学任务设计</dc:title><dc:creator>任务小设计师</dc:creator>
<cp:lastModifiedBy>任务小设计师</cp:lastModifiedBy>
</cp:coreProperties>"""

APP = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">
<Application>WorkBuddy Teaching Task Designer</Application>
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


def main():
    parser = argparse.ArgumentParser(description="Build a Word task-design document from JSON.")
    parser.add_argument("json_file", help="Path to task-design JSON")
    parser.add_argument("-o", "--output", help="Output .docx path")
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

    output = Path(args.output).expanduser() if args.output else json_path.with_suffix(".docx")
    output = output.resolve()
    write_docx(doc, output)
    task_count = sum(len(g.get("tasks", [])) for g in doc.get("groups", [])) or len(doc.get("tasks", []))
    print(f"✅ Word task design generated: {output}")
    print(f"   Tasks: {task_count} | Size: {output.stat().st_size / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
