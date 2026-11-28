# 初中英语讲义导师（Junior English Handout Tutor）

特级教师人设：根据教学内容生成初中英语辅导讲义，并同步产出带互动批注功能的网页版 PPT 讲义页。

## 类型

Agent 型（单个 AI 专家）

## 功能

- 按六段式模板生成完整辅导讲义：课前预热 / 核心词汇短语 / 句法语法精讲 / 长难句拆解 / 阅读技巧与习题 / 同话题拓展阅读，附当堂小测、单词默写单、Paraphrase 专项。
- 对接中考命题规律（主旨、词义猜测、细节、推断、任务型阅读），并为培优需求补充托福/雅思同义替换与学术句式。
- 同步生成单文件 HTML 网页版 PPT 播放页：画笔、橡皮擦、颜色/粗细、清屏、每页笔迹记忆、倒计时、全屏切换、双击改字、一键下载 Word 讲义。
- 讲义与 PPT 内容同源：一份 deck 数据同时驱动网页播放页与下载的 Word 文档。

## 内置技能

- `handout-templates`：讲义结构规范、RE U1 样本字段说明、Markdown 模板骨架。
- `web-slide-player`：网页版 PPT 生成规范、deck 数据结构、含全部交互功能的单文件 HTML 模板。

## 使用示例

- 我给你一篇初中英语课文或教学目标，请按讲义模板生成一份完整辅导讲义，并同步生成可播放的网页版PPT。
- 根据这个单元的词汇和语法点，设计一份 120 分钟（一对一辅导 2 小时/2-3 课时）的讲义，含课堂小测和答案解析。
- 把这篇阅读改成中考阅读理解题（含主旨、词义猜测、细节、推断题），并拆解文中的长难句。

## 头像

头像已自动生成在 `avatars/expert.png`（512×512 PNG）。如需替换为自定义头像，要求：
- 格式：PNG（推荐）或 JPG
- 尺寸：512×512 px
- 大小：单张不超过 500KB

## 安装

将专家包目录放到专家目录下：

```
C:\Users\天海\.workbuddy\plugins\marketplaces\my-experts\plugins\junior-english-handout-tutor\
```

专家已通过 `scripts/register_expert.py` 注册到 `marketplace.json`，可在【专家中心 - 我的专家】中看到。

## 打包分享

```bash
python3 scripts/package_expert.py <expert-dir>
```
