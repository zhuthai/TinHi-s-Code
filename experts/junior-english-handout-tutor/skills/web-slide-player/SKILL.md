---
name: web-slide-player
description: "Build a single-file interactive HTML slide player synchronized with an English tutoring handout. Includes pen, eraser, color/width, clear, per-slide annotation memory, countdown timer, fullscreen toggle, download-Word button and in-place text editing. Use when asked for a web version of a lesson, an interactive slide deck, or a teaching playback page."
---

# 网页版讲义 PPT 播放页

把讲义内容转成**单文件 HTML**播放页，双击即可用浏览器打开。内容与 Word 讲义同源同步：一份 `deck` 数据同时驱动页面和下载讲义。

## 必需功能（缺一不可）

| 功能 | 实现要点 |
|---|---|
| 画笔 | 覆盖在幻灯片上的 canvas，pointer 事件绘制，支持鼠标和触控笔 |
| 橡皮擦 | `globalCompositeOperation='destination-out'`，擦除笔迹不擦内容 |
| 颜色 / 粗细 | 预设 5 色 + 自定义，3 档粗细；选颜色自动从橡皮切回画笔 |
| 清屏 | 只清当前页笔迹 |
| 笔迹跟随页面 | **矢量笔画缓存**：每笔以相对画布的归一化坐标（0–1）存储于 `inkStrokes[page]`，翻页、全屏切换、窗口缩放时按当前页面尺寸 `redrawInk()` 重绘，笔迹始终贴合页面且不变形。禁止用 `toDataURL` 位图缓存（缩放会拉伸模糊、异步恢复会丢笔迹） |
| 批注记忆 | 每页笔画单独缓存，翻页返回时自动恢复本页笔迹 |
| 倒计时 | 可设分钟数，开始/暂停/重置，到点提示 |
| 全屏 | `requestFullscreen` / `exitFullscreen` 切换 |
| 下载 Word | 前端 Blob 生成 `.doc`（Word 可打开），含完整讲义正文 |
| 选定文本修改 | 双击任意文本进入 `contentEditable`，失焦保存，可整页编辑 |
| 答案/解析开关 | 底部眼睛图标切换 `body.show-answers` 类。真正的参考答案/解析用 `<div class="answer reveal-answer">` 包裹，**默认隐藏**，点图标统一显示/隐藏；课堂目标、仿写示例、改写示例只用 `.answer`，保持常显。导出的 Word 讲义中答案始终可见 |
| 翻页 | 上一页/下一页、页码、键盘 ← →、Home/End |
| 字号调节 | 正文字号**默认 28px**；底部工具栏提供 `A−` / `A+` 两个 SVG 图标按钮，范围 **24–36px**、步长 2。通过 `bodyFs` 变量改写 `#slideBody` 的 `font-size`；正文内部元素（`.en`/`.cn`/`h2`/`h3`/表格/提示框）一律用 `em` 相对单位，因此调节时整体等比缩放。到达上下限时禁用对应按钮 |
| 界面布局 | **无顶部工具栏**：所有导航按钮集中在底部一条工具栏；按钮全部为 SVG 图标，删除所有文字标签与说明文字（如"画笔""批注""双击文字可修改"等），仅保留图标与页码/倒计时/字号数值读数。功能说明用 `title` 属性做悬浮提示 |

## 生成流程

1. 读取讲义内容，按「一个板块 = 1–3 页」拆分成幻灯片。每页字段见 `references/deck-schema.md`。
2. 复制 `templates/slide-player.html` 为输出文件。
3. 把模板中的 `{{DECK_TITLE}}` 替换为讲义标题；把 `{{DECK_JSON}}` 替换为幻灯片数据 JSON（含 `slides`、`handoutHtml`、`title`）。
4. `handoutHtml` 用讲义的完整 HTML（与 Word 讲义一致），供下载 Word 使用。
5. 生成后校验：HTML 中不含 `{{` 占位符；`deck.slides` 非空；每页 `html` 非空。

## 幻灯片数据格式

```json
{
  "title": "Unit 1 Hidden Sugar｜初中英语辅导讲义",
  "slides": [
    { "title": "课前预热", "section": "一、课前预热", "html": "<p>...</p>", "notes": "导入 5min" },
    { "title": "核心词汇", "section": "二、核心词汇", "html": "<table>...</table>", "notes": "" }
  ],
  "handoutHtml": "<h1>...</h1><p>...</p>"
}
```

- `html` 支持任意 HTML 片段（标题、段落、表格、列表、强调）。
- 需要学生填空的地方用 `<span class="blank">________</span>`，方便看清。
- 重点内容用 `<strong>` 或 `<mark>`，页面已内置样式。
- `notes` 是教师备注字段（可选，当前布局不再显示，保留供扩展）。

## 拆页建议

- 课前预热 1 页；核心词汇表 1–2 页；重点短语 + 练习 1 页。
- 每个语法点 1 页；每段长难句 1 页（可 2–3 句合并）。
- 阅读技巧 1 页；拓展阅读短文 1 页；习题 1–2 页；答案解析 1 页。
- 一节课通常 10–18 页，单页文字不超过 250 词，超出就拆页。

## 注意事项

- 必须是**单个 HTML 文件**，不引用外部资源（离线可用）。
- 文本编辑采用事件委托 + contentEditable，双击编辑、失焦保存；不要把整页设为 contentEditable 导致画布事件冲突。
- 画笔绘画时画布置于文本上层且 `pointer-events:auto`；关闭画笔时 `pointer-events:none`，让文本可被选中编辑。
- 全屏切换后必须监听 `fullscreenchange` 并延迟两帧调用 `resizeCanvas(true)`，否则尺寸变化时不触发 `resize`，笔迹不会跟随新页面尺寸。
- 正文字号默认 28px；`.slide-body` 内的子元素字号必须用 `em`（相对父级）而非固定 `px`，否则字号增减按钮只对部分文字生效。移动端媒体查询里不要覆盖 `.slide-body` 的 `font-size`。
- 答案/解析的统一开关依赖 `answer reveal-answer` 双类：只写 `.answer` 的内容会常显（适合课堂目标、仿写/改写示例），只有真正要讲的答案才加 `reveal-answer`。不要把整页设为 `reveal-answer`，否则题干也被隐藏。
- 下载 Word 用 `application/msword` MIME + `.doc` 扩展名，纯前端无需后端。
- 生成后告知用户：双击打开 → 工具栏选择画笔/橡皮 → 双击文字修改 → 点全屏授课 → 点「下载讲义」导出 Word。
