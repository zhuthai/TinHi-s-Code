#!/usr/bin/env node
/**
 * tex2mathml.mjs — 把 LaTeX 公式批量预渲染为原生 MathML，供生成期内嵌进课件 HTML。
 *
 * 为什么生成期预渲染：
 *   课件必须「单文件、离线可用」，不能在运行时加载 KaTeX 的 JS/字体（也禁 CDN）。
 *   生成阶段转成 MathML 后，Chromium 109+ / Firefox / Safari（含微信 XWeb、教室一体机）
 *   直接排版，零外部依赖。
 *
 * 用法：
 *   node tex2mathml.mjs <in.json> [out.json] [--js]
 *   in.json : [{ "id": "f1", "tex": "\\frac{1}{2}", "display": false }, ...]
 *             display:true → 独立成行（display math）；false/省略 → 行内式
 *   out.json: { "math": { "f1": "<math …>…</math>" }, "errors": { … } }
 *   --js    : 直接输出可粘进骨架 MATH 的 `const MATH = { … };` 代码块
 *             （不给 out.json 时打印到 stdout；给了则写进该文件）
 *
 * 渲染方式：优先用本地 katex 包（npm i katex 或全局安装）；没有则回退 `npx -y katex -F mathml`。
 * 退出码：全部成功 0；有失败项 1（失败条目不出现在 math 中，错误写在 errors）。
 */
import { readFileSync, writeFileSync } from "node:fs";
import { execFileSync } from "node:child_process";

const argv = process.argv.slice(2);
const asJs = argv.includes("--js");
const pos = argv.filter(a => !a.startsWith("--"));
const [inFile, outFile] = pos;

if (!inFile) {
  console.error("用法: node tex2mathml.mjs <in.json> [out.json] [--js]");
  process.exit(2);
}
const items = JSON.parse(readFileSync(inFile, "utf-8"));
if (!Array.isArray(items) || !items.length) {
  console.error("输入应为非空数组 [{id, tex, display}]");
  process.exit(2);
}

const MATH_RE = /<math[\s\S]*?<\/math>/;

function extractMath(html) {
  const m = MATH_RE.exec(html);
  if (!m) throw new Error("输出中未找到 <math> 片段");
  return m[0].replace(/\s*\n\s*/g, "");   // 压掉换行，便于整段粘进 MATH
}

async function renderOne(tex, display) {
  // 路径 1：本地 katex 包（更快、无需联网）
  try {
    const katex = (await import("katex")).default;
    const html = katex.renderToString(tex, { output: "mathml", displayMode: !!display, throwOnError: true });
    return extractMath(html);
  } catch (e) {
    if (e && e.name === "ParseError") throw e;   // 公式本身写错，直接抛出
    // 路径 2：npx katex CLI（stdin 输入）
    const args = ["-y", "katex", "-F", "mathml"];
    if (display) args.push("-d");
    try {
      const html = execFileSync("npx", args, { input: tex, encoding: "utf-8", shell: process.platform === "win32" });
      return extractMath(html);
    } catch (e2) {
      const msg = String(e2 && e2.stderr || e2 && e2.message || e2);
      const line = msg.split(/\r?\n/).find(l => /KaTeX parse error|ParseError/i.test(l));
      throw new Error(line ? line.trim() : "katex 渲染失败（未安装且 npx 不可用，或公式无法解析）");
    }
  }
}

const math = {}, errors = {};
for (const it of items) {
  if (!it || !it.id || typeof it.tex !== "string" || !it.tex.trim()) {
    errors[it && it.id || "?"] = "缺少 id 或 tex";
    continue;
  }
  try {
    math[it.id] = await renderOne(it.tex, it.display);
  } catch (e) {
    errors[it.id] = String(e && e.message || e);
  }
}

let text;
if (asJs) {
  const body = Object.entries(math)
    .map(([id, html]) => `  ${JSON.stringify(id)}: ${JSON.stringify(html)}`)
    .join(",\n");
  text = `const MATH = {\n${body}\n};\n`;
} else {
  text = JSON.stringify({ math, errors }, null, 2);
}

if (outFile) writeFileSync(outFile, text, "utf-8"); else console.log(text);

const failed = Object.keys(errors).length;
if (failed) {
  console.error(`\n❌ ${failed} 条公式渲染失败：`);
  for (const [id, msg] of Object.entries(errors)) console.error(`   ${id}: ${msg}`);
  process.exit(1);
}
console.error(`✅ ${Object.keys(math).length} 条公式已预渲染为 MathML`);
