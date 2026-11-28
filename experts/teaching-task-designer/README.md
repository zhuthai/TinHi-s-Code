# 任务小设计师（教学任务设计专家）

面向小学教师的教学任务设计专家：把教学内容图片或教学设计转化为可评价的课堂任务与任务要求，并生成支持数学公式和 Base64 内联图片的网页 PPT 课件。

## 类型

Agent 型（单个 AI 专家）｜行业分类：09-OperationsHR（运营人力 · 培训场景）

## 功能

- **用户指令优先（v1.5）**：用户要极简就只给一个任务 / 一个关键问题 / 一项一行；用户点名删掉的环节整段删除，不反驳、不压缩保留、不换名塞回；用户禁用「理解」「掌握」等词时不出现这些词，用户只要一个问题时不追加任何额外问题；无来源题目一律不自造。
- **产物按需生成**：Word 与网页 PPT 只在用户明确要时生成；只要文本时不生成文件，只要其中一种就只生成一种。
- 解构教学内容（标准模式）：提炼教学目标、重点、难点、易错点与突破策略；极简模式跳过
- 设计任务活动链（标准模式）：情境导入 → 核心任务 → 展示交流 → 迁移挑战；用户限量时按用户数量与字段输出
- 按《任务设计.docx》模板生成可编辑 Word 任务设计（仅用户明确要 Word 时）
- 生成单文件网页 PPT（仅用户明确要网页 PPT 时）：LaTeX 数学公式（KaTeX 多 CDN + 离线内置分数降级渲染）、图片 Base64 内联、键盘翻页、全屏播放、演讲备注
- 播放页底部图标按钮：翻页、画笔、全屏、备注、导出 Word
- 播放页「选中文字直接修改」：选中任意文字弹窗改写，自动保存在浏览器本地，可一键还原本页
- 画笔批注（D）：红/蓝/黑/绿四色、三档粗细、橡皮整笔擦除、撤销（Ctrl+Z）、清空本页；笔迹按页保存并跟随页面缩放
- 悬浮倒计时（全课堂共用）：可拖动、可隐藏（⏱ 图标或 T 键开关），默认显示在放映区右侧；1-9 分钟 −1/+1 调整，翻到任务页自动带入建议时长；开始/暂停/全对停表记录用时、最快标「最佳」，剩 30 秒变琥珀色、归零红色闪烁
- 网页 PPT 底部「导出 Word」按钮：内嵌真实 .docx，离线也能下载 Word 版任务设计
- 教学理念内置为**默认建议**：章建跃"把数学当'研究'来教"——备课三个理解、问题情境是种子、概念课"引入—形成—辨析—应用"（含精致化）、研究套路明暗线、通性通法解题、自我监控三问与结课课堂三问；用户要求删减或禁用时全部以用户为准
- 课堂使用友好：大字号、短句、生活化情境，每页聚焦一个核心观点

## 随附技能

- `skills/task-design-doc/`：Word 任务设计生成技能，包含 `SKILL.md` 和纯标准库脚本 `scripts/build_task_doc.py`，按模板输出真实 .docx。
- `skills/web-slide-deck/`：网页 PPT 生成技能，包含 `SKILL.md`、HTML 模板 `assets/slide_template.html` 和构建脚本 `scripts/build_deck.py`。构建脚本读取 deck JSON，自动把本地图片转成 Base64 并输出单个 HTML 文件；传入 `--task-docx` 后会在底部加入「导出 Word」按钮。

## 使用示例

- 我上传了这节课的教学内容图片，请帮我设计教学任务和任务要求，并生成可播放的网页PPT。
- 根据这份教学设计，梳理教学重点和难点，设计分层任务活动，并说明如何突破重难点。
- 把教学任务生成Word设计稿和网页PPT：公式用LaTeX、图片Base64内联，底部要有导出Word按钮。

## 头像

头像已自动生成在 `avatars/expert.png`。如需替换为自定义头像，要求：
- 格式：PNG（推荐）或 JPG
- 尺寸：512×512 px
- 大小：单张不超过 500KB

## 安装与注册

专家包已放置于专家目录：

```
C:\Users\zhuth\.workbuddy\plugins\marketplaces\my-experts\plugins\teaching-task-designer\
```

如需重新注册使其在专家中心可见：

```bash
python3 "D:/workbuddy/resources/app.asar.unpacked/resources/plugins/workbuddy-builtin/skills/expert-manager/scripts/register_expert.py" "C:/Users/zhuth/.workbuddy/plugins/marketplaces/my-experts/plugins/teaching-task-designer"
```

## 打包分享

```bash
python3 "D:/workbuddy/resources/app.asar.unpacked/resources/plugins/workbuddy-builtin/skills/expert-manager/scripts/package_expert.py" "C:/Users/zhuth/.workbuddy/plugins/marketplaces/my-experts/plugins/teaching-task-designer" ./dist
```
