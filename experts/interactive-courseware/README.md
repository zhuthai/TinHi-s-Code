# 课件匠 · Interactive Courseware

把课件图片、PDF 或口述内容，做成能直接投屏上课的单文件互动 HTML 课件。

## 类型

Agent 型（单个 AI 专家）

## 功能

- **内容提取**：逐张读 PPT 截图 / 拍照件 / 扫描 PDF，还原课题、知识点、例题、练习题与答案，不编造题目和答案。
- **课堂节奏设计**：讲解页 + 互动页固定编排，按环节算清分值（每题分值 × 题数 = max）。
- **骨架复用**：基于 math90 站点已上线课件框架（翻页、计分星级、专注力唤醒、选择题/填空闯关、错题本、成绩单、大字投屏、全屏），不从零手写。
- **高级组件**：拖拽排序、情境卡、知识树、竖式排版可从 exemplar 整块复用。
- **理科公式**：扫描件/图片里的公式逐条转成 KaTeX LaTeX，用 `tex2mathml.mjs` 预渲染为原生 MathML 内嵌，正文用 `{{m:id}}` 引用；离线可用、随字号缩放，选项按钮不会被公式撑破。
- **画笔批注**：顶栏「✏️ 画笔」一键开启全屏画布，支持画笔 / 橡皮擦、6 种颜色、3 档粗细、一键清空，工具条自带 ‹ › 翻页；鼠标、触屏、触控笔通用，跨页保留笔迹，大字模式下工具条同步放大。
- **自动校验**：`validate_courseware.py --strict` 检查必需节点（含画笔层）、翻页闭环、计分闭环、占位符残留、内联 JS 语法、公式闭环（未定义 id / MathML 不成对）、外部依赖（KaTeX CDN 直接报错）。
- **离线单文件**：无任何外链依赖，上传到站点目录即可用。

## 使用示例

- 我上传课件图片或 PDF，请做成能直接投屏的网页互动课件：翻页、计分、互动答题、错题本都要有。
- 把这份说课稿改成 5 页讲解加 2 页闯关的互动课件，讲评课，用琥珀色主题。
- 课件要能上课时直接在题目上圈画批改，画笔、橡皮擦、换颜色都要有。
- 帮我验收这个课件：占位符有没有残留，翻页和计分是否闭环，错题本和成绩单数据对不对，画笔能不能正常画和擦。

## 目录结构

```
interactive-courseware/
├── .codebuddy-plugin/plugin.json     # 专家元数据
├── agents/interactive-courseware.md  # Agent 提示词
├── avatars/expert.png                # 头像
└── skills/web-courseware/            # 内置技能
    ├── SKILL.md
    ├── assets/skeleton.html          # 课件骨架模板
    ├── assets/numkeyboard.js         # 触屏数字键盘
    ├── references/style-guide.md     # 设计令牌与组件目录
    ├── references/math-formulas.md   # 理科公式规范（扫描→LaTeX→MathML）
    ├── references/draw-tools.md      # 画笔批注规范（工具条、API、验收清单）
    ├── references/exemplar-*.html    # 成品样例（蓝 / 琥珀）
    ├── scripts/tex2mathml.mjs        # LaTeX → MathML 批量预渲染
    └── scripts/validate_courseware.py
```

## 头像

头像已自动生成在 `avatars/` 目录下。如需替换为自定义头像，要求：
- 格式：PNG（推荐）或 JPG
- 尺寸：512×512 px
- 大小：单张不超过 500KB

## 安装

将专家包目录放到专家目录下：

```
C:\Users\zhuth\.workbuddy\plugins\marketplaces\my-experts\plugins\interactive-courseware/
```

然后运行注册命令使其可见：

```bash
python3 scripts/register_expert.py <expert-dir>
```

## 打包分享

```bash
python3 scripts/package_expert.py <expert-dir>
```
