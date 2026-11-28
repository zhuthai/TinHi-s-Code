# 课件样式规范（源自 tool/html/teach 产物课件）

本规范描述「网页版互动课件」的固定视觉与交互框架。生成新课件时以 `assets/skeleton.html` 为骨架，参考 `references/exemplar-blue.html` / `exemplar-amber.html` 两个完整成品获取高级组件与真实内容示例。

## 一、整体形态

- **单文件 HTML**：所有 CSS/JS 内联，零构建、离线可用；仅可选外链 `numkeyboard.js`（数字键盘）。
- **多页翻页式**：每页一个 `<section class="page" id="p-xxx">`，同一时刻只显示一页（`.active`），页间淡入动画；顶栏下方 4px 进度条随页推进。
- **目标环境**：教室一体机 / 投屏（1920 宽）与学生平板；必须同时适配触屏（大按钮、可点选）与鼠标。
- **受众**：小学生（默认小学数学，其他学科可复用框架）。

## 二、页面固定顺序（生成时按内容取舍，但顺序保持）

1. `p-cover` 封面：cover-sub（教材版本·单元·课时）→ cover-title（课题）→ cover-title2（课型）→ cover-icons（3~5 emoji）→ cover-tags（环节亮点胶囊）→ 两个大按钮（课前活动 / 开始学习）。
2. `p-warmup` 课前活动·专注力唤醒：**结构固定直接复用**（Stroop 颜色字 + 身体动作 + 2 分钟计时 + 专注四查），只可改 WARM 动作文案。
3. `p-objectives` 学习目标：左列 ul.goal（3~4 条可检测目标），右列学习地图（各环节/关卡 + 星级预览）。
4. 中间教学页（N 页）：讲解页 + 互动页交替；讲解页用 tipcard/chant/sumline，互动页用数据驱动组件。
5. `p-errors` 错题本：自动汇总答错题（recordWrong 收集）+ 预设易错提醒 tipcard。
6. `p-score` 成绩单：大号分数 + 五星 + 评语 + 各环节进度条（bar-row）。
7. `p-summary` 课堂小结：3 条知识 tipcard + sumline 总结。
8. `p-homework` 分层作业：三列 hw-a/hw-b/hw-c（基础/提高/挑战）+ endline 寄语 + 回首页/重新开始按钮。

## 三、设计令牌（CSS 变量，位于 skeleton `:root`）

| 变量 | 蓝色主题（默认） | 琥珀主题 | 用途 |
|---|---|---|---|
| `--t-bg-start` | `#eaf3ff` | `#fdf6ec` | 背景渐变起始色 |
| `--t-brand` | `#1e40af` | `#92400e` | 顶栏品牌字、标题深色 |
| `--t-accent` | `#2563eb` | `#d97706` | 主按钮、题号 |
| `--t-accent-deep` | `#1d4ed8` | `#b45309` | 强调深色 |
| `--t-soft` | `#eff6ff` | `#fef3c7` | 浅色底 |
| `--t-line` | `#bfdbfe` | `#fde68a` | 浅描边 |
| `--t-progress` | `#38bdf8` | `#f59e0b` | 进度条、标题装饰条 |

绿色系/紫色系主题按同样思路取色（背景浅色渐变 → 品牌深色 → 主强调 → 浅底/浅描边）。固定辅助色不动：成功 `#22c55e`、错误 `#ef4444`/`#b91c1c`、橙色强调 `#f97316`、星级 `#fbbf24`、总结绿 `#0f766e`。

## 四、组件目录（skeleton 已内置 ✅；exemplar 中有 📦）

| 组件 | 状态 | 位置 | 说明 |
|---|---|---|---|
| 顶栏（brand + 得分 + 大字 + 画笔 + 全屏） | ✅ | skeleton | 固定结构 |
| 进度条 / 页面切换 / 淡入 | ✅ | skeleton | `showPage(id)` 自动派发 |
| 专注力唤醒 warmup | ✅ | skeleton | 结构与 JS 固定复用 |
| 选择题 `initChoice(wrapId, data, pts, levelName, resultId, scoreId)` | ✅ | skeleton | data: `{q, opts[], ans, tip}` |
| 填空关 `initLevel(wrapId, dotId, data, pts, levelName, resultId, scoreId)` | ✅ | skeleton | data: `{q, ans, unit?, tip}`，含进度圆点 |
| 计分 / 星级 / 错题本 / 成绩单 | ✅ | skeleton | `addScore(pts, levelName)`、`recordWrong(title, tip)` |
| 大字投屏模式 | ✅ | skeleton | `bigStyle` 样式表切换，localStorage 记忆 |
| 数字键盘 | ✅ | `assets/numkeyboard.js` | 放到输出同目录，`<script src="numkeyboard.js">` 自动绑定 `.ansinput` |
| 拖拽排序（ucard + slot） | 📦 | exemplar-blue `p-drag`（JS initDrag/placeCard/checkDrag） | 排序类互动 |
| 点击排序（chip + oslot） | 📦 | exemplar-blue `initOrder/putChip/checkOrder` | 轻量排序 |
| 生活情境选择卡 | 📦 | exemplar-blue `initScenes`（scene-grid） | 情境题 |
| 知识树节点（unode + 单位配色） | 📦 | exemplar-blue `p-map` | 概念图 |
| 竖式/表格/路线图等专用排版 | 📦 | exemplar-amber（.vert/.tbl/.route） | 讲评课专用 |
| 公式（`{{m:id}}` → MathML） | ✅ | skeleton | `MATH` 数据块 + 渲染器；行内 `.math-inline`、独立式 `.math-block` 自动居中 |
| 画笔批注层（DrawPad） | ✅ | skeleton `#drawBtn` / `#drawPad` / `.dp-bar` | 画笔·橡皮·6 色·3 档粗细·翻页·清空；详见 `references/draw-tools.md` |

需要高级组件时，从 exemplar 中整块复制对应 HTML 区段 + CSS + JS 函数，替换数据即可。

## 五、计分与星级规则

- 每个计分环节在 `LEVELS` 配置 `{name, max}`；`max = 每题分值 × 题数`，全课满分 = Σmax。
- 星级按百分比：≥95 五星、≥85 四星、≥70 三星、≥50 两星、其余一星。
- 顶栏实时分 + 星；成绩单页展示总分/星级/用时/各环节进度条。
- 答对 → `addScore`；答错 → `recordWrong`（自动进错题本）。课前 warmup 不计分。

## 六、内容与教学规范

- 语言：亲切口语化、面向小学生；多用「我们一起来/想一想」句式；feedback 用 ✅/❌ 前缀。
- 题目数据须来自用户上传的真实材料（图片/PDF 提取），不得编造；答案与解析（tip）必须给足。
- emoji 是图标体系：每个知识点/情境配贴题 emoji（如 📏🪙🚗）；标题条 `ptitle` 前 8px 渐变装饰条由 CSS 自动生成。
- 每页底部 `.nav` 双按钮：左 `btn-ghost` 返回上一步、右主按钮进入下一步；最后一页为「回到首页 / 重新开始」。
- 顶部 `brand` 格式：`[学科 emoji] 课题 —— 课型`。
- 大字模式由 `bigStyle` 自动放大，新增自定义类需在 bigStyle 中补对应 ×2 规则。

## 六之三、画笔批注

- 顶栏按钮顺序：`得分` → `A+ 大字` → `✏️ 画笔` → `全屏`；画笔层与计分、大字、全屏互不干扰，任何页面都能开。
- 画布是 body 级的全屏透明层，不属于任何 `.page`；不要把画板塞进页面容器，否则翻页会丢画布。
- 上课流程约定：讲评/讲课时开画笔圈画 → 用工具条 ‹ › 翻页 → 笔迹按题目页保留（翻回原题页圈画仍在、不串页）；🗑️ 一键清空本页；下课直接刷新清空全部。
- 详细结构、API、验收清单与常见坑见 `draw-tools.md`。

## 六之二、公式排版

- 公式一律写成 `{{m:id}}` 占位，`MATH` 里放预渲染好的 MathML，详见 `math-formulas.md`；不手写 `<math>`、不贴图片公式。
- 行内式用于句中（读的时候不停顿），独立式用于单独成行的推导与公式展示；独立式会被 `.math-block` 居中，塞在句子中间会把一句话拆成三行。
- 选项按钮已设 `flex:0 0 auto`，含公式的选项不会被压窄；但整行超过屏宽时仍会换行，选项文字保持短。
- 行内分式默认小号（数学排版惯例）；投屏嫌小时在该条 LaTeX 前加 `\displaystyle`，或改成独立式。
- 公式随字号缩放（MathML 特性），大字模式无需额外规则；若自定义组件内公式不放大，检查是否给容器写了固定 `font-size` 像素值。

## 七、输出约定

- 输出位置：默认 `tool/html/teach/`（可按教材单元建子目录，如 `teach/3-1/`）。
- 命名：优先用课时号（如 `313-5.html` = 三年级上册第13课时第5节）；无课时信息时用 `YYYYMMDDHHMMSS-4位随机码.html`（与站点自动命名规则一致）。
- 若使用数字键盘，把 `numkeyboard.js` 复制到输出同目录（或上级目录并相应调整 src）。
- 生成后必须运行 `scripts/validate_courseware.py <输出的html>`，并通过浏览器预览确认翻页与作答。
