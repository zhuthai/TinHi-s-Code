# 画笔批注层（DrawPad）规范

课件骨架内置的板书工具：上课时在任意页面上圈画、批改、板书，不需要额外投屏软件。零依赖、纯 Canvas 2D，单文件离线可用。

## 一、结构

```html
<button id="drawBtn" class="mode-btn">✏️ 画笔</button>   <!-- 顶栏，紧挨「A+ 大字」 -->

<div id="drawPad" hidden>
  <canvas id="drawCanvas"></canvas>
  <div class="dp-bar" id="dpBar">
    <button id="dpPen" class="dp-tool on">✏️</button>
    <button id="dpEraser" class="dp-tool">🧽</button>
    <span class="dp-sep"></span>
    <button class="dp-color on" data-c="#e11d48" style="--c:#e11d48"></button>  <!-- ×6 -->
    <span class="dp-sep"></span>
    <button class="dp-size" data-s="3">…</button>   <!-- 3 / 6 / 14，×3 -->
    <span class="dp-sep"></span>
    <button id="dpPrev" class="dp-tool">‹</button>
    <button id="dpNext" class="dp-tool">›</button>
    <span class="dp-sep"></span>
    <button id="dpClear" class="dp-tool">🗑️</button>
    <button id="dpClose" class="dp-tool">✕</button>
  </div>
</div>
```

- `#drawPad` 为 `position:fixed; inset:0; z-index:900`，`#drawCanvas` 铺满视口、透明背景，页面内容全部透出。
- `.dp-bar` 固定右下角（`right:16px;bottom:16px`），`flex-wrap:wrap` + `max-width:calc(100vw - 32px)`，窄屏自动折行不会溢出。
- 大字模式（`#bigStyle`）里工具条按钮放大到 68px、色点 44px，投屏后排后排学生也看得清。

## 二、工具与行为

| 控件 | id / 类名 | 行为 |
|---|---|---|
| 画笔 | `#dpPen` | 以当前颜色、当前粗细画线；`lineCap/lineJoin:round`，单点也留圆点 |
| 橡皮擦 | `#dpEraser` | `globalCompositeOperation:'destination-out'`，线宽 ×3；只擦笔迹，不擦页面内容 |
| 颜色 | `.dp-color[data-c]` | 红 `#e11d48`、蓝 `#2563eb`、绿 `#16a34a`、橙 `#d97706`、紫 `#7c3aed`、黑 `#1e293b`；选色时自动从橡皮切回画笔 |
| 粗细 | `.dp-size[data-s]` | 3 / 6 / 14（CSS 像素），随 `devicePixelRatio` 缩放 |
| 翻页 | `#dpPrev` / `#dpNext` | 画布覆盖页面，页面上的「下一步」点不到，所以工具条自带翻页（复用全局 `pageIds` 与 `showPage`） |
| 一键清空本页 | `#dpClear` | 只清掉**当前页面**的笔迹（`DrawPad.clear()`），不影响其他页；不可撤销，不加二次确认以免打断上课。需要清空全部页面时调用 `DrawPad.clearAll()` |
| 收起 | `#dpClose` | 隐藏画布回到正常浏览，笔迹按页保留 |

约定：

- **笔迹按页存储**：PPT 式按 `window.__ppt.cur`、经典式按 `.page.active` 的 id 作为页键；每条笔画以归一化坐标（视口比例 0~1）记录颜色、粗细、工具，翻页时只重绘当前页的笔画。
- 翻页、翻回原页、窗口缩放、进入/退出全屏、切换字号时，笔迹都跟随原页保留并按新尺寸重绘；不串页、不丢笔迹。
- 橡皮擦用 `destination-out` 只擦当前页笔迹，不擦页面内容；选颜色会自动从橡皮切回画笔。
- 画笔打开时不拦截键盘，`ESC` 仍可退出全屏；关闭画板后页面按钮恢复可点。

## 三、脚本接口

```js
window.DrawPad.open();                       // 打开画笔层（等价点顶栏按钮）
window.DrawPad.close();                      // 收起
window.DrawPad.clear();                      // 一键清空当前页笔迹
window.DrawPad.clearAll();                   // 清空全部页面笔迹
window.DrawPad.stroke(x0, y0, x1, y1);       // 在当前页画一段线（CSS 像素坐标），可用于自动化验收
window.DrawPad.pageKey();                    // 当前页键
window.DrawPad.state();                      // {open, tool, color, width, page}
```

自动化验收示例（headless 截图前注入）：

```html
<script>
window.addEventListener('load', function(){ setTimeout(function(){
  showPage('p-quiz');
  DrawPad.open();
  for(var i = 0; i < 30; i++) DrawPad.stroke(300 + i*5, 200, 305 + i*5, 200);
  document.getElementById('dpEraser').click();
  DrawPad.stroke(360, 196, 400, 204);        // 观察缺口确认橡皮生效
}, 300); });
</script>
```

## 四、验收清单

- [ ] 顶栏有「✏️ 画笔」，点击后画布出现、再点或 ✕ 收起；
- [ ] 画笔画得出、颜色与粗细切换立即生效、橡皮能擦出缺口；
- [ ] 在题目页画几笔 → 用工具条 ‹ › 翻到别页**看不到**上一页笔迹 → 翻回原题页**圈画仍在**（按页保留、不串页）；
- [ ] 🗑️ 只清空本页笔迹，其他页不受影响；`DrawPad.clearAll()` 才清空全部；
- [ ] 开启大字模式/全屏/窗口缩放，工具条同步放大不裁切，笔迹按新尺寸重绘不丢；
- [ ] 触屏（或 DevTools 触摸模拟）拖动不触发页面滚动、快速划出画布不断线；
- [ ] 刷新页面后画布为空（不做持久化，避免下节课残留）；
- [ ] 画布不遮挡顶栏计分与「大字 / 全屏」按钮。

## 五、定制与删除

- **改配色**：只改 `.dp-color` 的 `data-c` 与 `--c`，脚本按 `data-c` 匹配选中态，无需改 JS。
- **改粗细档位**：改 `.dp-size[data-s]` 三处 `data-s` 与内部圆点尺寸即可。
- **不要画笔**（用户明确要求时）：删掉顶栏 `#drawBtn`、整个 `#drawPad` 节点、末尾画笔 `<script>`，并把 `validate_courseware.py` 里 `REQUIRED_IDS` 的 `drawBtn/drawPad/drawCanvas/dpBar/dpPen/dpEraser/dpClear` 与 `REQUIRED_CLASSES` 的 `dp-bar` 一并删除，否则校验报"缺少必需节点"。

## 六、常见坑

1. **用 `mousedown/mousemove` 实现** → 触屏和触控笔失效。必须用 Pointer Events（`pointerdown/move/up` + `setPointerCapture`）。
2. **忘记 `touch-action:none`** → 在平板上画一笔页面就跟着滚。
3. **画布不乘 `devicePixelRatio`** → 高分屏笔迹发虚、边缘锯齿。
4. **橡皮用白色画笔模拟** → 会盖住页面内容；必须 `destination-out`。
5. **把画布写进 `.page` 里** → 翻页时画布被隐藏或尺寸错乱；必须 fixed 挂在 body 层。
6. **`showPage` 后画布尺寸塌陷** → 打开画板时先调用一次 `resize()`（骨架里 `openPad()` 已处理）。
7. **翻页后笔迹串页/丢失** → 骨架把笔画按页键（PPT `__ppt.cur` / 经典 `.page.active` id）存入 `stores`，坐标为归一化视口比例，翻页只重绘当前页；自写版本若用画布像素坐标或直接 `clearRect` 不存笔迹，翻页必然串页或丢失。
8. **窗口缩放后笔迹错位** → 骨架按归一化坐标重绘；自写版本若用 `dataURL` 重载，注意异步加载会导致首帧空白。
