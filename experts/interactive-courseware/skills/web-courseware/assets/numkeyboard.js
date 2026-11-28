/**
 * ============================================================
 * 数字模拟键盘 · 自包含组件  numkeyboard.js  (v3)
 * ============================================================
 * 【用法】在 HTML 的 </body> 前引入一行即可（相对路径按实际层级调整）：
 *
 *   <script src="../teach/numkeyboard.js"></script>
 *
 * 组件会自动完成三件事，页面不需要复制任何 CSS / HTML：
 *   1. 注入所需样式
 *   2. 创建键盘浮层：数字区（0-9、小数点）+ 函数区（分数、√、π、ln、log、e）
 *   3. 给页面中所有 class="ansinput" 的输入框（含 JS 动态生成的）
 *      包上「表达式可视化」覆盖层（分数上下结构、根号带横线等），
 *      并设为 inputmode="none" 以阻止触屏弹出的系统软键盘
 *
 * 【判分约定】答案会折算成字符串写回 input.value，
 *   判分时直接读 input.value 即可，原有比较逻辑不用改：
 *     · 纯数字 / 小数：原样（12、0.5）
 *     · 分数：折算成小数（20/2 → "10"，1/2 → "0.5"，分母为 0 或未填完 → ""）
 *     · 根号：完全平方数折算成整数（√9 → "3"），
 *       否则写成一元函数形式（√2 → "sqrt(2)"，负数或未填完 → ""）
 *     · 圆周率：π → "pi"；自然常数：e → "e"
 *     · 自然对数：ln(5) → "ln(5)"；常用对数（以 10 为底）：log(100) → "log(100)"
 *     · 负数：± 键切换当前因子的正负（−3 → "-3"，−√2 → "-sqrt(2)"）
 *     · 绝对值：| | 键给当前数加 / 去掉绝对值（|−3| → "3"，|1/2| → "0.5"）
 *     · 多个因子组合按乘法连接，输出自动规范化（数值/分数在前，
 *       π 与 e 次之，√/ln/log 在后，各组内保持输入顺序）：
 *       2√3 → "2*sqrt(3)"，2π → "2*pi"，π·√2 → "pi*sqrt(2)"，
 *       2·π·√3 → "2*pi*sqrt(3)"——与输入顺序无关，判分值唯一
 *   所以课件里的标准答案可以直接写：'6'、'0.5'、'-3'、'sqrt(2)'、'2*sqrt(3)'、
 *   'pi'、'2*pi'、'ln(5)'、'log(100)' 等。
 *
 * 【字母模式（代数式填空）】顶栏「🔤 字母」按钮切换：
 *   · 切到字母模式后，输入框恢复系统键盘直接输入（电脑直接打字、
 *     手机弹软键盘），键盘上同时出现字母行 x y a b c m n t 与符号行
 *     + - = ( ) | ² ³，可录入 x+1、2x²-3x+2、|x-1| 这类含字母的代数式；
 *   · 此时答案就是输入框里的原始文本（课件判分按文本比较即可）；
 *   · 切回「🔢 数字」模式恢复数字键盘与表达式可视化，原文本会保留。
 *   其它键：⌫ 退格、清空、✕ 收起；按 ESC、点页面别处也会收起。
 *
 * 【输入技巧】
 *   · 先输 9 再按 √ → 直接变成 √9；先按 √ 再输数也可以
 *   · 先输 12 再按 分数 → 12 变为分子，接着输分母
 *   · 分数键在「只填了分子」时再按一次 → 退回普通数字
 *   · × 键：结束当前因子、开始新的乘数（输 √3 后按 × 再输 2 → 2√3）
 *   · ± 键：切换当前因子的正负；| | 键：切换当前数的绝对值
 *   · 点覆盖层里的分子 / 分母 / 根号内 / 真数，可随时切换输入位置
 *
 * 【可选配置】必须在引入本脚本「之前」设置：
 *   <script>window.NumPadConfig = { selector: '.my-answer', zIndex: 120,
 *                                   allowDecimal: true, allowFraction: true,
 *                                   allowSqrt: true, allowPi: true,
 *                                   allowLn: true, allowLog: true, allowE: true,
 *                                   allowNeg: true, allowAbs: true, allowText: true };</script>
 *   selector      输入框选择器，默认 '.ansinput'
 *   zIndex        键盘层级，默认 100
 *   allowDecimal  是否显示小数点键，默认 true
 *   allowFraction 是否显示分数键，默认 true
 *   allowSqrt     是否显示根号键 √，默认 true
 *   allowPi       是否显示圆周率键 π，默认 true
 *   allowLn       是否显示自然对数键 ln，默认 true
 *   allowLog      是否显示常用对数键 log，默认 true
 *   allowE        是否显示自然常数键 e，默认 true
 *   allowNeg      是否显示负号键 ±，默认 true
 *   allowAbs      是否显示绝对值键 |x|，默认 true
 *   allowText     是否显示「字母模式」切换按钮，默认 true
 *
 * 【API】
 *   window.NumPad.open(input)   手动为某个输入框弹出键盘
 *   window.NumPad.close()       收起键盘（页面切换时可调用）
 *   window.NumPad.enhance(root) 手动增强某个容器内新生成的输入框
 * ============================================================
 */
(function () {
  'use strict';

  /* 防止同一页面重复引入 */
  if (window.__NumPadLoaded) return;

  var CFG = Object.assign({
    selector: '.ansinput',
    zIndex: 100,
    allowDecimal: true,
    allowFraction: true,
    allowSqrt: true,
    allowPi: true,
    allowLn: true,
    allowLog: true,
    allowE: true,
    allowNeg: true,
    allowAbs: true,
    allowText: true
  }, window.NumPadConfig || {});

  /* ---------------- 1. 样式 ---------------- */
  var CSS = `
.nk-box{position:relative;display:inline-flex;align-items:center;flex:0 0 auto;}
.nk-box .nk-input{position:relative;z-index:1;}
.nk-box.expr-on .nk-input{color:transparent;caret-color:transparent;height:72px;}
.nk-expr{position:absolute;inset:0;z-index:2;display:none;flex-wrap:wrap;
  align-items:center;justify-content:center;align-content:center;gap:2px;overflow:hidden;
  border:2px solid #bfdbfe;border-radius:10px;background:#fff;padding:4px 6px;
  font-size:16px;font-weight:800;color:#1e3a8a;line-height:1.1;cursor:pointer;user-select:none;}
.nk-box.expr-on .nk-expr{display:flex;}
.nk-box.expr-on .nk-input:disabled + .nk-expr{background:#f8fafc;}
.nk-slot{display:inline-flex;align-items:center;justify-content:center;
  min-width:16px;min-height:22px;padding:0 3px;border-radius:6px;cursor:pointer;line-height:1;}
.nk-slot.ph{color:#94a3b8;font-size:12px;font-weight:600;}
.nk-slot.active{background:#eff6ff;color:#1d4ed8;}
.nk-const{color:#c2410c;}
.nk-sqrt{display:inline-flex;align-items:center;}
.nk-sqrt .nk-sym{font-weight:800;}
.nk-rad{border-top:2px solid #1e40af;padding:0 3px;margin-left:1px;min-height:20px;}
.nk-fnbox{display:inline-flex;align-items:center;}
.nk-fnbox .nk-sym{font-weight:800;}
.nk-fracbox{display:inline-flex;flex-direction:column;align-items:center;margin:0 2px;line-height:1.1;}
.nk-fracbox .nk-fpart{display:flex;align-items:center;justify-content:center;
  min-width:20px;min-height:18px;padding:0 4px;border-radius:6px;cursor:pointer;}
.nk-fracbox .nk-fline{width:100%;min-width:34px;height:2px;background:#1e40af;border-radius:2px;}
.nk-mulsep{color:#94a3b8;font-size:13px;font-weight:800;margin:0 1px;}
.nk-neg{color:#1e3a8a;font-weight:800;margin-right:1px;}
.nk-absbar{color:#b45309;font-weight:800;font-size:18px;margin:0 1px;}
.nk-grid button.nk-abs-key{font-size:15px;}

/* 字母模式：字母行 / 代数符号行 */
.nk-abcrow{display:none;grid-template-columns:repeat(8,1fr);gap:6px;margin-bottom:8px;}
#nkPad.abc-mode .nk-abcrow{display:grid;}
.nk-abcrow button{height:42px;border:1px solid #a7f3d0;border-radius:10px;background:#fff;
  color:#0f766e;font-size:17px;font-weight:800;font-family:inherit;cursor:pointer;transition:.12s;
  display:flex;align-items:center;justify-content:center;user-select:none;}
.nk-abcrow button:hover{background:#ecfdf5;border-color:#6ee7b7;}
.nk-abcrow button:active{transform:scale(.95);background:#d1fae5;}
.nk-abcrow button.nk-opkey{color:#b45309;border-color:#fed7aa;}
.nk-abcrow button.nk-opkey:hover{background:#fff7ed;border-color:#fdba74;}
#nkModeBtn{background:#ecfdf5;border-color:#a7f3d0;color:#0f766e;}
#nkModeBtn:hover{background:#d1fae5;}

#nkPad{position:fixed;left:50%;bottom:16px;transform:translate(-50%, 18px);
  width:min(380px, calc(100vw - 24px));z-index:${CFG.zIndex};
  background:rgba(255,255,255,.97);backdrop-filter:blur(10px);
  border:1px solid #bfdbfe;border-radius:20px;box-shadow:0 18px 50px rgba(30,64,175,.24);
  padding:12px 14px 14px;opacity:0;pointer-events:none;transition:.22s ease;}
#nkPad.show{opacity:1;pointer-events:auto;transform:translate(-50%, 0);}
.nk-head{display:flex;align-items:center;gap:8px;margin-bottom:8px;}
.nk-title{font-weight:800;color:#1e40af;font-size:14px;white-space:nowrap;}
.nk-tip{flex:1;font-size:12px;color:#64748b;text-align:right;line-height:1.3;}
.nk-tool{border:1px solid #dbeafe;background:#f8fafc;color:#1e40af;border-radius:9px;
  height:30px;min-width:34px;padding:0 8px;font-size:13px;font-weight:700;
  cursor:pointer;font-family:inherit;transition:.15s;}
.nk-tool:hover{background:#dbeafe;}
.nk-fnrow{display:grid;grid-template-columns:repeat(6,1fr);gap:8px;margin-bottom:8px;}
.nk-fnrow button{height:48px;border:1px solid #dbeafe;border-radius:12px;background:#f8fafc;color:#1e3a8a;
  font-size:17px;font-weight:800;font-family:inherit;cursor:pointer;transition:.12s;
  display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;user-select:none;padding:0;}
.nk-fnrow button:hover{background:#eff6ff;border-color:#93c5fd;}
.nk-fnrow button:active{transform:scale(.95);background:#dbeafe;}
.nk-fnrow button.nk-fn-off{opacity:.35;pointer-events:none;}
.nk-fnrow button.on{background:#dbeafe;border-color:#60a5fa;box-shadow:0 0 0 2px rgba(59,130,246,.18);}
.nk-fnrow button.nk-frac-key{background:#fff7ed;border-color:#fed7aa;color:#c2410c;}
.nk-fnrow button.nk-frac-key.on{background:#ffedd5;border-color:#fb923c;}
.nk-glyph{display:flex;flex-direction:column;align-items:center;line-height:1;font-size:12px;font-weight:800;}
.nk-glyph i{display:block;width:16px;height:2px;background:currentColor;margin:2px 0;border-radius:2px;}
.nk-label{font-size:11px;font-weight:800;line-height:1;}
.nk-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;}
.nk-grid button{height:50px;border:1px solid #dbeafe;border-radius:12px;background:#fff;color:#1e3a8a;
  font-size:21px;font-weight:800;font-family:inherit;cursor:pointer;transition:.12s;
  display:flex;align-items:center;justify-content:center;user-select:none;}
.nk-grid button:hover{background:#eff6ff;border-color:#93c5fd;}
.nk-grid button:active{transform:scale(.95);background:#dbeafe;}
.nk-grid button.nk-fn{background:#eff6ff;color:#1d4ed8;}
body.nk-open{padding-bottom:430px;}
`;

  var pad, tip, gridEl, headEl, fnRowEl, modeBtn;
  var fnKeys = {};                   /* data-k → 按钮元素 */
  var active = null;                 /* 当前绑定的输入框 */
  var models = new WeakMap();        /* 每个输入框独立的输入模型 */
  var started = false;

  /* ---------------- 2. 创建键盘浮层 ---------------- */
  /* 函数键定义：k = 模型因子类型；sym = 面板符号；label = 小字说明 */
  var FN_DEFS = [
    { k: 'frac', sym: null,  label: '分数' },
    { k: 'sqrt', sym: '√',   label: '根号' },
    { k: 'pi',   sym: 'π',   label: '圆周率' },
    { k: 'ln',   sym: 'ln',  label: '自然对数' },
    { k: 'log',  sym: 'log', label: '常用对数' },
    { k: 'e',    sym: 'e',   label: '自然常数' }
  ];
  var FN_ALLOWED = { frac: 'allowFraction', sqrt: 'allowSqrt', pi: 'allowPi',
                     ln: 'allowLn', log: 'allowLog', e: 'allowE' };

  function buildPad() {
    pad = document.createElement('div');
    pad.id = 'nkPad';
    pad.setAttribute('role', 'dialog');
    pad.setAttribute('aria-label', '数字模拟键盘');
    pad.setAttribute('aria-hidden', 'true');

    /* 函数区：按配置过滤，但少于 4 个时也保持均分铺满 */
    var fns = FN_DEFS.filter(function (d) { return CFG[FN_ALLOWED[d.k]] !== false; });
    var fnHtml = fns.map(function (d) {
      var inner = d.sym === null
        ? '<span class="nk-glyph"><span>1</span><i></i><span>2</span></span>'
        : '<span class="nk-glyph"><span style="font-size:17px">' + d.sym + '</span></span>';
      return '<button type="button" data-k="' + d.k + '" title="' + d.label + '">' +
             inner + '<span class="nk-label">' + d.label + '</span></button>';
    }).join('');

    /* 数字区：1-9、0、小数点、负号、×、绝对值 */
    var keys = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '0'];
    if (CFG.allowDecimal) keys.push('.');
    if (CFG.allowNeg) keys.push('neg');
    keys.push('mul');
    if (CFG.allowAbs) keys.push('abs');

    var gridHtml = keys.map(function (k) {
      if (k === '.') return '<button type="button" data-k="." class="nk-fn" title="小数点">.</button>';
      if (k === 'mul') return '<button type="button" data-k="mul" class="nk-fn" title="结束当前因子，开始新的乘数（如输完 √3 后按 × 再输 2）">×</button>';
      if (k === 'neg') return '<button type="button" data-k="neg" class="nk-fn" title="切换当前数的正负（负号）">±</button>';
      if (k === 'abs') return '<button type="button" data-k="abs" class="nk-fn nk-abs-key" title="给当前数加 / 去掉绝对值">|x|</button>';
      return '<button type="button" data-k="' + k + '">' + k + '</button>';
    }).join('');

    /* 字母模式的字母行与代数符号行（默认隐藏，切到字母模式显示） */
    var abcLetters = ['x', 'y', 'a', 'b', 'c', 'm', 'n', 't'].map(function (ch) {
      return '<button type="button" data-ch="' + ch + '">' + ch + '</button>';
    }).join('');
    var abcOps = ['+', '-', '=', '(', ')', '|', '²', '³'].map(function (ch) {
      return '<button type="button" data-ch="' + ch + '" class="nk-opkey">' + ch + '</button>';
    }).join('');

    pad.innerHTML =
      '<div class="nk-head">' +
        '<span class="nk-title">🔢 数字键盘</span>' +
        '<span class="nk-tip">点击数字输入答案</span>' +
        (CFG.allowText ? '<button type="button" class="nk-tool" data-act="mode" id="nkModeBtn" title="切换到字母模式">🔤 字母</button>' : '') +
        '<button type="button" class="nk-tool" data-act="back" title="退格，删除最后一位">⌫</button>' +
        '<button type="button" class="nk-tool" data-act="clear" title="清空">清空</button>' +
        '<button type="button" class="nk-tool" data-act="close" title="收起键盘">✕</button>' +
      '</div>' +
      '<div class="nk-fnrow">' + fnHtml + '</div>' +
      '<div class="nk-abcrow">' + abcLetters + '</div>' +
      '<div class="nk-abcrow">' + abcOps + '</div>' +
      '<div class="nk-grid">' + gridHtml + '</div>';

    document.body.appendChild(pad);
    tip = pad.querySelector('.nk-tip');
    gridEl = pad.querySelector('.nk-grid');
    headEl = pad.querySelector('.nk-head');
    fnRowEl = pad.querySelector('.nk-fnrow');
    modeBtn = pad.querySelector('#nkModeBtn');
    Array.prototype.forEach.call(fnRowEl.querySelectorAll('button[data-k]'), function (b) {
      fnKeys[b.getAttribute('data-k')] = b;
    });
  }

  function injectStyle() {
    if (document.querySelector('style[data-numkeyboard]')) return;
    var st = document.createElement('style');
    st.setAttribute('data-numkeyboard', '1');
    st.textContent = CSS;
    (document.head || document.documentElement).appendChild(st);
  }

  /* ---------------- 3. 自动增强输入框 ---------------- */
  /* 给输入框包一层 .nk-box，并追加表达式可视化覆盖层；动态生成的也会被接管 */
  function enhance(inp) {
    if (!inp || inp.nodeType !== 1 || !inp.matches || !inp.matches(CFG.selector)) return;
    if (inp.dataset.nkDone) return;

    var box = inp.closest('.nk-box');
    if (!box) {
      box = document.createElement('div');
      box.className = 'nk-box';
      if (inp.parentNode) inp.parentNode.insertBefore(box, inp);
      box.appendChild(inp);
    }
    if (!box.querySelector('.nk-expr')) {
      var view = document.createElement('div');
      view.className = 'nk-expr';
      box.appendChild(view);
    }
    inp.classList.add('nk-input');
    inp.setAttribute('inputmode', 'none');
    inp.setAttribute('autocomplete', 'off');
    inp.dataset.nkDone = '1';
  }

  function enhanceAll(root) {
    (root || document).querySelectorAll(CFG.selector).forEach(enhance);
  }

  function observe() {
    if (typeof MutationObserver === 'undefined') return;
    var mo = new MutationObserver(function (muts) {
      muts.forEach(function (m) {
        Array.prototype.forEach.call(m.addedNodes || [], function (node) {
          if (node.nodeType !== 1) return;
          if (node.matches && node.matches(CFG.selector)) enhance(node);
          if (node.querySelectorAll) enhanceAll(node);
        });
      });
    });
    mo.observe(document.body, { childList: true, subtree: true });
  }

  /* ---------------- 4. 输入模型（因子表达式） ----------------
   * factors: 因子数组
   *   {t:'num',  v:'12.5'}          普通数
   *   {t:'frac', num:'1', den:'2'}  分数
   *   {t:'sqrt', v:'2'}             √(v)
   *   {t:'ln',   v:'5'}             ln(v)
   *   {t:'log',  v:'100'}           log(v)（以 10 为底）
   *   {t:'pi'}                      圆周率 π
   *   {t:'e'}                       自然常数 e
   * sel: {i: 因子下标, s: 槽位}；槽位：'v' / 'num' / 'den' / ''（常数无槽位）
   */
  /* 按输入框当前文本重建数字模型（物理键盘 / 外部脚本改值后调用） */
  function rebuild(inp, v0) {
    var m = { factors: [], sel: { i: -1, s: '' } };
    if (v0) {
      m.factors.push({ t: 'num', v: v0 });
      m.sel = { i: 0, s: 'v' };          /* 从文本重建 → 光标落在该数末尾，继续输入顺接 */
    }
    m.__last = exprValue(m);             /* 与当前 value 对齐，避免重复重建 */
    models.set(inp, m);
    return m;
  }

  function modelFor(inp) {
    var v0 = (inp.value || '').trim();
    var m = models.get(inp);
    if (m && inp.dataset.nkMode !== 'text' && v0 !== (m.__last || '')) {
      /* 输入框的值被外部改动（物理键盘打字 / 课件脚本写入）且与脚本上次回写值不一致：
         按当前值重建模型。否则收起键盘时 sync 会用旧模型回写，覆盖清空真实输入。 */
      m = rebuild(inp, v0);
    }
    if (!m) {
      m = rebuild(inp, v0);
    }
    return m;
  }

  function fmt(n) {
    if (!isFinite(n)) return '';
    return String(Math.round(n * 1e6) / 1e6);
  }
  function trimNum(s) {
    s = String(s);
    while (s.length > 1 && s.charAt(s.length - 1) === '.') s = s.slice(0, -1);
    return s;
  }

  /* 因子的原始值（不含负号 / 绝对值修饰） */
  function rawFactorValue(f) {
    if (f.t === 'num') return trimNum(f.v);
    if (f.t === 'pi') return 'pi';
    if (f.t === 'e') return 'e';
    if (f.t === 'frac') {
      var n = parseFloat(f.num), d = parseFloat(f.den);
      if (f.num === '' || f.den === '' || !isFinite(n) || !isFinite(d) || d === 0) return '';
      return fmt(n / d);
    }
    /* sqrt / ln / log */
    var v = parseFloat(f.v);
    if (f.v === '' || !isFinite(v)) return '';
    if (f.t === 'sqrt') {
      if (v < 0) return '';
      if (v === Math.round(v)) {
        var r = Math.sqrt(v);
        if (r === Math.round(r)) return fmt(r);   /* 完全平方数折算成整数 */
      }
      return 'sqrt(' + trimNum(f.v) + ')';
    }
    if (f.t === 'ln') return 'ln(' + trimNum(f.v) + ')';
    return 'log(' + trimNum(f.v) + ')';
  }

  /* 因子最终值：先折算绝对值（数值可折算时），再叠加负号。
   * noSign=true 时只算大小（负号由 exprValue 统一折算），用于多因子乘积。 */
  function factorValue(f, noSign) {
    var base = rawFactorValue(f);
    if (base === '') return '';
    if (f.abs) {
      var num = parseFloat(base);
      if (isFinite(num)) return fmt(Math.abs(num));   /* |−3| → 3，|1/2| → 0.5 */
    }
    return (!noSign && f.neg) ? '-' + base : base;
  }

  /* 输出规范化组序：数值/分数(0) → π/e(1) → √/ln/log(2)，组内保持输入顺序。
   * 乘法满足交换律，规范化后同一答案无论按什么顺序输入，判分值唯一。
   * 负号折算：绝对值修饰会吃掉符号（|−3|=3）；剩余负因子偶数个 → 乘积为正，
   * 奇数个 → 整体取一个负号，保证 -√3·-2 输出 "2*sqrt(3)" 而非 "-2*sqrt(3)"。 */
  function factorRank(f) {
    if (f.t === 'num' || f.t === 'frac') return 0;
    if (f.t === 'pi' || f.t === 'e') return 1;
    return 2;
  }
  function exprValue(m) {
    if (!m.factors.length) return '';
    var idx = m.factors.map(function (f, i) { return i; });
    idx.sort(function (a, b) { return factorRank(m.factors[a]) - factorRank(m.factors[b]); });
    var parts = idx.map(function (i) { return factorValue(m.factors[i], true); });
    if (parts.indexOf('') !== -1) return '';   /* 有未填完的因子 → 视为未作答 */
    var negCount = m.factors.filter(function (f) { return f.neg && !f.abs; }).length;
    var s = parts.length === 1 ? parts[0] : parts.join('*');
    return (negCount % 2 === 1) ? '-' + s : s;
  }

  /* 槽位取值 / 判空 */
  function slotOf(f, s) {
    if (f.t === 'frac') return (s === 'num' || s === 'den') ? s : '';
    if (f.t === 'pi' || f.t === 'e') return '';
    return s === 'v' ? 'v' : '';
  }
  function slotText(f, s) {
    if (f.t === 'frac') return f[s];
    return f.v;
  }

  /* 覆盖层渲染 */
  function renderExpr(m, disabled) {
    /* 负号与绝对值修饰 */
    function deco(f, s) {
      if (f.neg) s = '<span class="nk-neg">−</span>' + s;
      if (f.abs) s = '<span class="nk-absbar">|</span>' + s + '<span class="nk-absbar">|</span>';
      return s;
    }
    var html = m.factors.map(function (f, i) {
      var act = (!disabled && m.sel.i === i);
      function slot(s, val, ph, extra) {
        var cls = 'nk-slot' + (extra ? ' ' + extra : '') +
          (act && m.sel.s === s && val === '' ? ' active' : '') + (val === '' ? ' ph' : '');
        return '<span class="' + cls + '" data-i="' + i + '" data-s="' + s + '">' +
               (val === '' ? ph : val) + '</span>';
      }
      if (f.t === 'num') return deco(f, slot('v', trimNum(f.v), '数'));
      if (f.t === 'pi') return deco(f, slot('', 'π', '', 'nk-const'));
      if (f.t === 'e') return deco(f, slot('', 'e', '', 'nk-const'));
      if (f.t === 'sqrt') {
        var rad = slot('v', trimNum(f.v), '…', 'nk-rad');
        return deco(f, '<span class="nk-sqrt"><span class="nk-sym">√</span>' + rad + '</span>');
      }
      if (f.t === 'ln' || f.t === 'log') {
        var v = trimNum(f.v);
        var inner = '<span class="nk-fnbox"><span class="nk-sym">' + f.t + '(</span>' +
          slot('v', v, '…') + '<span class="nk-sym">)</span></span>';
        return deco(f, inner);
      }
      /* frac */
      var num = slot('num', f.num, '分子');
      var den = slot('den', f.den, '分母');
      return deco(f, '<span class="nk-fracbox">' + num +
        '<span class="nk-fline"></span>' + den + '</span>');
    }).join('<span class="nk-mulsep">×</span>');
    return html || '<span class="nk-slot ph">点击键盘输入</span>';
  }

  /* 把模型渲染回真实 input.value 与表达式覆盖层 */
  function sync(inp) {
    var box = inp.closest('.nk-box');

    /* 字母模式：输入框交还给系统键盘，不做模型折算 */
    if (inp.dataset.nkMode === 'text') {
      inp.setAttribute('inputmode', 'text');
      if (box) box.classList.remove('expr-on');
      updateModeBtn();
      if (tip) tip.textContent = '';
      return;
    }
    inp.setAttribute('inputmode', 'none');

    var m = modelFor(inp);
    var hasSpecial = m.factors.some(function (f) { return f.t !== 'num'; });
    inp.value = exprValue(m);
    m.__last = inp.value;                /* 记录脚本回写值，供 modelFor 识别外部改动 */

    if (box) {
      box.classList.toggle('expr-on', hasSpecial);
      var view = box.querySelector('.nk-expr');
      if (view) view.innerHTML = renderExpr(m, !!inp.disabled);
    }

    /* 函数键高亮：当前选中因子类型对应的键点亮 */
    var cur = m.factors[m.sel.i];
    var curT = cur ? cur.t : '';
    Object.keys(fnKeys).forEach(function (k) {
      var on = !!cur && curT === k &&
        (k === 'frac' ? !!slotOf(cur, m.sel.s) || cur.num === '' || cur.den === '' : true);
      fnKeys[k].classList.toggle('on', !!on);
    });

    if (tip) {
      if (cur && curT === 'frac') {
        var d = parseFloat(cur.den);
        tip.textContent = (cur.den !== '' && d === 0) ? '分母不能为 0'
          : (m.sel.s === 'den' ? '正在输分母（点分子切换）'
                               : '正在输分子（点分母切换）');
      } else if (cur && curT === 'sqrt') {
        tip.textContent = '正在输根号内（√9 自动得 3）';
      } else if (cur && curT === 'ln') {
        tip.textContent = '正在输真数（ln 以 e 为底）';
      } else if (cur && curT === 'log') {
        tip.textContent = '正在输真数（log 以 10 为底）';
      } else {
        tip.textContent = '';
      }
    }
    updateModeBtn();
  }

  /* ---------------- 模式切换 / 光标插入 ---------------- */
  function updateModeBtn() {
    if (!modeBtn || !pad) return;
    var isText = !!(active && active.dataset.nkMode === 'text');
    pad.classList.toggle('abc-mode', isText);
    modeBtn.textContent = isText ? '🔢 数字' : '🔤 字母';
    modeBtn.title = isText ? '切回数字模式'
                           : '切换到字母模式';
  }

  /* 数字模式 ⇄ 字母模式（按输入框独立记忆） */
  function setMode(inp) {
    if (!inp) return;
    var toText = inp.dataset.nkMode !== 'text';
    if (toText) {
      /* 数字模型 → 原始文本，保留已输入内容 */
      var m = models.get(inp);
      if (m) {
        var v = exprValue(m);
        if (v) inp.value = v;
        models.delete(inp);
      }
      inp.dataset.nkMode = 'text';
    } else {
      delete inp.dataset.nkMode;
      models.delete(inp);   /* 切回数字模式：按当前文本重建模型 */
    }
    sync(inp);
    if (toText) inp.focus();
  }

  function setCaret(inp, pos) {
    try { inp.setSelectionRange(pos, pos); } catch (e) { /* type=number 等不支持时忽略 */ }
  }

  /* 在光标处插入文本（保留原光标前后内容） */
  function insertText(inp, str) {
    var st = (inp.selectionStart == null) ? inp.value.length : inp.selectionStart;
    var en = (inp.selectionEnd == null || inp.selectionEnd < st) ? st : inp.selectionEnd;
    inp.value = inp.value.slice(0, st) + str + inp.value.slice(en);
    setCaret(inp, st + str.length);
  }

  function open(inp) {
    if (!inp || inp.disabled) return;
    enhance(inp);
    var isNew = (active !== inp);
    if (active && active !== inp) sync(active);
    active = inp;
    modelFor(inp);
    sync(inp);
    pad.classList.add('show');
    pad.setAttribute('aria-hidden', 'false');
    document.body.classList.add('nk-open');
    updateModeBtn();
    /* 只在切换到新输入框时滚动，避免点覆盖层时页面反复跳动 */
    if (isNew) {
      setTimeout(function () {
        if (active === inp && !inp.disabled && inp.scrollIntoView) {
          inp.scrollIntoView({ block: 'center', behavior: 'smooth' });
        }
      }, 80);
    }
  }

  function close() {
    if (active) sync(active);
    active = null;
    pad.classList.remove('show');
    pad.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('nk-open');
  }

  /* ---------------- 5. 编辑操作 ---------------- */
  function appendChar(ch) {
    if (!active) return;
    if (ch === '.' && !CFG.allowDecimal) return;
    if (ch === 'neg' && !CFG.allowNeg) return;
    if (ch === 'abs' && !CFG.allowAbs) return;

    /* 字母模式：数字 / 小数点 / × 直接按文本插入光标处 */
    if (active.dataset.nkMode === 'text') {
      insertText(active, ch === 'mul' ? '*' : ch);
      sync(active);
      return;
    }

    var m = modelFor(active);
    if (ch === 'mul') {
      /* × 键：结束当前因子，在末尾开始一个新的数因子 */
      var nf = { t: 'num', v: '' };
      m.factors.push(nf);
      m.sel = { i: m.factors.length - 1, s: 'v' };
      sync(active);
      return;
    }
    if (ch === 'neg') { toggleNeg(m); sync(active); return; }
    if (ch === 'abs') { toggleAbs(m); sync(active); return; }
    var f = m.factors[m.sel.i];
    var s = m.sel.s;
    /* 当前没有可编辑槽位（常数因子 / 越界）→ 新起一个数因子（隐式乘法） */
    if (!f || !s || f.t === 'pi' || f.t === 'e' || slotOf(f, s) === '') {
      f = { t: 'num', v: '' };
      m.factors.push(f);
      m.sel = { i: m.factors.length - 1, s: 'v' };
    }
    var cur = (f.t === 'frac') ? f[s] : f.v;
    if (typeof cur !== 'string') cur = '';
    if (ch === '.') {
      if (cur.indexOf('.') !== -1) return;
      cur = (cur === '' ? '0' : cur) + '.';
    } else {
      if (cur.length >= 10) return;
      cur = (cur === '0') ? ch : (cur + ch);
    }
    if (f.t === 'frac') f[s] = cur; else f.v = cur;
    sync(active);
  }

  /* ± 负号：切换当前因子正负；无因子时新起一个负数因子 */
  function toggleNeg(m) {
    var f = m.factors[m.sel.i];
    if (!f) {
      f = { t: 'num', v: '', neg: true };
      m.factors.push(f);
      m.sel = { i: m.factors.length - 1, s: 'v' };
      return;
    }
    f.neg = !f.neg;
  }

  /* | | 绝对值：切换当前因子绝对值修饰；无因子时新起一个数因子 */
  function toggleAbs(m) {
    var f = m.factors[m.sel.i];
    if (!f) {
      f = { t: 'num', v: '', abs: true };
      m.factors.push(f);
      m.sel = { i: m.factors.length - 1, s: 'v' };
      return;
    }
    f.abs = !f.abs;
  }

  function backspace() {
    if (!active) return;
    /* 字母模式：按光标删字符 */
    if (active.dataset.nkMode === 'text') {
      var s0 = (active.selectionStart == null) ? active.value.length : active.selectionStart;
      var e0 = (active.selectionEnd == null) ? s0 : active.selectionEnd;
      if (s0 === e0 && s0 > 0) {
        active.value = active.value.slice(0, s0 - 1) + active.value.slice(e0);
        setCaret(active, s0 - 1);
      } else if (s0 !== e0) {
        active.value = active.value.slice(0, s0) + active.value.slice(e0);
        setCaret(active, s0);
      }
      sync(active);
      return;
    }
    var m = modelFor(active);
    var f = m.factors[m.sel.i];
    if (f) {
      var s = m.sel.s;
      var cur = (f.t === 'frac') ? (s ? f[s] : '') : (s === 'v' ? f.v : '');
      if (cur && cur.length) {
        cur = cur.slice(0, -1);
        if (f.t === 'frac') f[s] = cur; else f.v = cur;
      } else {
        /* 槽位已空 → 删除该因子，光标移到前一个因子 */
        m.factors.splice(m.sel.i, 1);
        if (m.factors.length) {
          var pi = Math.min(m.sel.i - 1, m.factors.length - 1);
          if (pi < 0) pi = 0;
          var pf = m.factors[pi];
          m.sel = {
            i: pi,
            s: pf.t === 'frac' ? (pf.den === '' ? 'num' : 'den')
             : (pf.t === 'pi' || pf.t === 'e') ? '' : 'v'
          };
        } else {
          m.sel = { i: -1, s: '' };
        }
      }
    }
    sync(active);
  }

  function clearAll() {
    if (!active) return;
    if (active.dataset.nkMode === 'text') {
      active.value = '';
      setCaret(active, 0);
      sync(active);
      return;
    }
    var m = modelFor(active);
    m.factors = [];
    m.sel = { i: -1, s: '' };
    sync(active);
  }

  /* 函数键：frac / sqrt / ln / log / pi / e */
  function specialKey(k) {
    if (!active || CFG[FN_ALLOWED[k]] === false) return;
    /* 字母模式：函数键按文本插入对应符号 */
    if (active.dataset.nkMode === 'text') {
      var token = { frac: '/', sqrt: '√', pi: 'π', ln: 'ln', log: 'log', e: 'e' }[k];
      if (token) insertText(active, token);
      sync(active);
      return;
    }
    var m = modelFor(active);
    var f = m.factors[m.sel.i];

    if (k === 'frac') {
      if (f && f.t === 'frac') {
        if (f.den === '') {
          /* 只填了分子 → 退回普通数字（对应旧版“切换回整数”） */
          if (f.num === '') {
            m.factors.splice(m.sel.i, 1);
            m.sel = { i: m.factors.length ? Math.max(m.sel.i - 1, 0) : -1, s: 'v' };
            if (!m.factors.length) m.sel = { i: -1, s: '' };
          } else {
            m.factors[m.sel.i] = { t: 'num', v: f.num };
            m.sel = { i: m.sel.i, s: 'v' };
          }
        } else {
          /* 已填完整 → 折算回普通数（对应旧版“折算回普通数值”） */
          m.factors[m.sel.i] = { t: 'num', v: factorValue({ t: 'frac', num: f.num, den: f.den }) };
          m.sel = { i: m.sel.i, s: 'v' };
        }
      } else if (f && f.t === 'num' && f.v !== '') {
        /* 已输入的数作为分子 */
        m.factors[m.sel.i] = { t: 'frac', num: f.v, den: '' };
        m.sel = { i: m.sel.i, s: 'den' };
      } else {
        m.factors.push({ t: 'frac', num: '', den: '' });
        m.sel = { i: m.factors.length - 1, s: 'num' };
      }
    } else if (k === 'sqrt' || k === 'ln' || k === 'log') {
      if (f && f.t === 'num' && f.v !== '') {
        /* 已输入的数直接被包进 √ / ln / log */
        m.factors[m.sel.i] = { t: k, v: f.v };
        m.sel = { i: m.sel.i, s: 'v' };
      } else {
        m.factors.push({ t: k, v: '' });
        m.sel = { i: m.factors.length - 1, s: 'v' };
      }
    } else { /* pi / e：常数因子，无槽位 */
      m.factors.push({ t: k });
      m.sel = { i: m.factors.length - 1, s: '' };
    }
    sync(active);
  }

  /* 点击覆盖层槽位：切换输入位置 */
  function setSlot(inp, i, s) {
    if (!inp || inp.disabled) return;
    open(inp);
    var m = modelFor(inp);
    var f = m.factors[i];
    if (!f) return;
    if (slotOf(f, s) === '' ) s = '';
    m.sel = { i: i, s: s };
    sync(inp);
  }

  /* ---------------- 6. 事件 ---------------- */
  function bindEvents() {
    /* 点击填空框自动弹出 */
    document.addEventListener('focusin', function (e) {
      var t = e.target;
      if (!t || t.nodeType !== 1) return;
      if (t.matches && t.matches(CFG.selector)) {
        if (!t.disabled) open(t);
      } else if (/^(INPUT|TEXTAREA)$/.test(t.tagName) || t.isContentEditable) {
        close();
      }
    });
    /* 点覆盖层里的分子 / 分母 / 根号内 / 真数，切换输入位置 */
    document.addEventListener('click', function (e) {
      var el = e.target.closest && e.target.closest('.nk-expr .nk-slot');
      if (!el) return;
      var box = el.closest('.nk-box');
      if (box) {
        var inp = box.querySelector('.nk-input') || box.querySelector(CFG.selector);
        if (inp) setSlot(inp, parseInt(el.getAttribute('data-i'), 10), el.getAttribute('data-s') || '');
      }
    });
    /* 点击键盘与填空框以外的区域时收起 */
    document.addEventListener('pointerdown', function (e) {
      if (!pad.classList.contains('show')) return;
      var t = e.target;
      if (t.closest && (t.closest('#nkPad') || t.closest('.nk-box'))) return;
      close();
    }, true);
    /* ESC 收起 */
    document.addEventListener('keydown', function (e) {
      if ((e.key === 'Escape' || e.key === 'Esc') && pad.classList.contains('show')) close();
    });
    /* 函数键：分数 / √ / π / ln / log / e */
    fnRowEl.addEventListener('click', function (e) {
      var b = e.target.closest && e.target.closest('button[data-k]');
      if (!b || !active) return;
      specialKey(b.getAttribute('data-k'));
    });
    /* 数字键：0-9、小数点 */
    gridEl.addEventListener('click', function (e) {
      var b = e.target.closest && e.target.closest('button[data-k]');
      if (!b || !active) return;
      appendChar(b.getAttribute('data-k'));
    });
    /* 字母 / 代数符号键：在光标处插入 */
    pad.addEventListener('click', function (e) {
      var b = e.target.closest && e.target.closest('.nk-abcrow button[data-ch]');
      if (!b || !active) return;
      insertText(active, b.getAttribute('data-ch'));
      sync(active);
    });
    /* 工具条：模式切换 / 退格 / 清空 / 收起 */
    headEl.addEventListener('click', function (e) {
      var b = e.target.closest && e.target.closest('button[data-act]');
      if (!b) return;
      var a = b.getAttribute('data-act');
      if (a === 'mode') { setMode(active); return; }
      if (!active) return;
      if (a === 'back') backspace();
      else if (a === 'clear') clearAll();
      else if (a === 'close') close();
    });
  }

  /* ---------------- 7. 启动 ---------------- */
  function start() {
    if (started || window.__NumPadLoaded || !document.body) return;
    started = true;
    window.__NumPadLoaded = true;
    injectStyle();
    buildPad();
    bindEvents();
    enhanceAll();
    observe();
    window.NumPad = { open: open, close: close, enhance: enhanceAll };
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
})();
