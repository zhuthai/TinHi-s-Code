#!/usr/bin/env node
/**
 * tex2mathml.mjs — 把 KaTeX/LaTeX 公式批量预渲染为 MathML，供生成期内嵌进讲评 HTML。
 *
 * 为什么是生成期预渲染：
 *   讲评页必须「单文件、内联、零依赖」（断网双击可开、微信可开），不能在运行时加载 KaTeX
 *   的 JS/字体。生成阶段把公式转成原生 MathML 后，浏览器（Chromium 109+ / Firefox / Safari，
 *   含微信 XWeb）直接渲染，无需任何外部资源。
 *
 * 用法：
 *   node tex2mathml.mjs <in.json> [out.json]
 *   in.json: [{ "id": "f1", "tex": "\\frac{1}{2}", "display": false }, ...]
 *   out.json: { "f1": "<math ...>...</math>", ... }   // 每条为可直接嵌入题干的 MathML
 *   不传 out.json 时打印到 stdout。
 *
 * 渲染方式：优先 require 本地/全局 katex 包；找不到时回退到 `npx -y katex -F mathml`（stdin）。
 * 退出码：全部成功 0；有失败项 1（失败条目在输出里为 null，并附 errors）。
 */
import { readFileSync, writeFileSync } from "node:fs";
import { execFileSync } from "node:child_process";

const [, , inFile, outFile] = process.argv;
if (!inFile) {
  console.error("用法: node tex2mathml.mjs <in.json> [out.json]");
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
  return m[0];
}

async function renderOne(tex, display) {
  // 路径 1：本地 katex 包（更快、无需网络）
  try {
    const katex = (await import("katex")).default;
    const html = katex.renderToString(tex, { output: "mathml", displayMode: !!display, throwOnError: true });
    return extractMath(html);
  } catch (e) {
    if (e && e.name === "ParseError") throw e; // 公式本身写错，直接抛出
    // 路径 2：npx katex CLI（stdin 输入）
    const args = ["-y", "katex", "-F", "mathml"];
    if (display) args.push("-d");
    try {
      const html = execFileSync("npx", args, { input: tex, encoding: "utf-8", shell: process.platform === "win32" });
      return extractMath(html);
    } catch (e2) {
      // 提取 KaTeX 的解析错误行，避免整段 Node 堆栈刷屏
      const msg = String(e2 && e2.stderr || e2 && e2.message || e2);
      const line = msg.split(/\r?\n/).find(l => /KaTeX parse error|ParseError/i.test(l));
      throw new Error(line ? line.trim() : "katex 渲染失败（未安装且 npx 不可用，或公式无法解析）");
    }
  }
}

const out = {}, errors = {};
for (const it of items) {
  if (!it || !it.id || typeof it.tex !== "string" || !it.tex.trim()) {
    errors[it && it.id || "?"] = "缺少 id 或 tex";
    continue;
  }
  try {
    out[it.id] = await renderOne(it.tex, it.display);
  } catch (e) {
    errors[it.id] = String(e && e.message || e);
  }
}

const result = { math: out, errors };
const text = JSON.stringify(result, null, 2);
if (outFile) writeFileSync(outFile, text, "utf-8"); else console.log(text);

const fail = Object.keys(errors).length;
console.error(`[tex2mathml] 共 ${items.length} 条，成功 ${items.length - fail}，失败 ${fail}${fail ? "：" + Object.entries(errors).map(([k, v]) => `${k}: ${v}`).join(" | ") : ""}`);
process.exit(fail ? 1 : 0);
