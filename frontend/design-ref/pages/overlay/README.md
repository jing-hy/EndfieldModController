<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# 覆盖层（统一面板）设计稿说明

> 对应 SPEC 版本：2026-12-12 冻结基准轮。

---

## 文件清单

| 文件 | 用途 |
|------|------|
| `preview.html` | 单文件静态设计稿，双击可在浏览器直接查看，无需构建或网络 |
| `tokens.css` | 覆盖层专用令牌；与 `scheme-a/` 同构，只新增 `--ov-*` 前缀令牌 |
| `components.css` | 覆盖层专用组件类 |

---

## 预览：怎么切换状态

打开 `preview.html`，页面顶部控制条：

- **底色**：深色（dark）/ 浅色（light）
- **强调色**：blue / amber / cyan / violet / emerald
- **状态**（点按钮）：

| 按钮 | 展示的面板状态 |
|------|--------------|
| 加载中 | bootstrap 未回，主体一句「正在读取动作清单…」 |
| 一级列表 | 就绪-有动作，5 张 Mod 卡片 |
| 二级动作 | 某 Mod 细分控制，7 行（含灰行 2 个、aria-busy 进行中 1 个） |
| 就绪-空 | 无可切换动作 |
| 出错 | 危险色原因 + 下一步提示 |
| 重载中 | 重载提示条 + 底部按钮禁用 + 状态点警告色 |
| 首次使用 | 覆盖整块面板的说明页 |
| 未连接 | 游戏未运行，重载按钮禁用 |
| Toast | 成功/失败/中性 Toast 三色调（面板内浮层 + 页面下方静态列表） |

三个并排容器模拟三档尺寸：**384×700**（默认）、**420×560**、**520×700**。

---

## 令牌差异（与 scheme-a 相比）

scheme-a 的所有令牌一律照抄，**只在此列清单之外新增**：

| 令牌 | 浅色值 | 深色值 | 用途 |
|------|--------|--------|------|
| `--ov-panel-bg` | `#f0f1f3` | `#0c0d0f` | 面板不透明底（供 html/body 使用） |
| `--ov-row-bg-hover` | `color-mix(surface-2 60%)` | `color-mix(surface-2 70%)` | 动作行悬停底（比 surface-2 更微妙） |
| `--ov-row-busy-opacity` | `0.45` | `0.40` | 进行中行透明度 |
| `--ov-row-disabled-opacity` | `0.42` | `0.38` | 灰行透明度 |
| `--ov-dot-ok` | 引用 `--success` | 同左 | 状态点·已连接 |
| `--ov-dot-idle` | 引用 `--text-muted` | 同左 | 状态点·未连接 |
| `--ov-dot-busy` | 引用 `--warn` | 同左 | 状态点·重载中 |
| `--ov-badge-slot` | 引用 `--surface-2` | 同左 | 当前档位徽章底 |
| `--ov-badge-slot-text` | 引用 `--text-muted` | 同左 | 当前档位徽章字 |
| `--ov-reload-hint-bg` | `color-mix(warn 10%)` | `color-mix(warn 12%)` | 重载提示条背景 |
| `--ov-reload-hint-border` | `color-mix(warn 40%)` | `color-mix(warn 35%)` | 重载提示条边框 |
| `--ov-toast-bg` | 引用 `--surface` | 引用 `--surface-2` | Toast 背景 |
| `--ov-intro-overlay` | 引用 `--surface` | 同左 | 首次说明遮罩底 |

> **真机说明**：整窗被 Win32 `LWA_ALPHA` 压到约 82% 透明度，后面是游戏画面。
> 页面底色由 `html/body/#app` 承载不透明面板色（`--ov-panel-bg`）；
> `.ov` 本身透明 + 圆角 20px（对齐 Windows 窗口圆角）。
> **设计稿里不需要 CSS 半透明叠加**，视觉上看到的是不透明的面板。

---

## 组件规格表

### 面板根（.ov）
| 属性 | 值 |
|------|----|
| border-radius | 20px（对齐 Win 窗口圆角，内容不能画到圆角外） |
| overflow | hidden |
| background | transparent（底色由 html/body 承载） |

### 标题栏（.ov-head）
| 属性 | 值 |
|------|----|
| height | 44px |
| padding | 0 12px |
| background | var(--surface) |
| border-bottom | 1px solid var(--border) |
| cursor | grab（整体为拖区；内部按钮不算拖区） |
| 标题字号/字重 | fs-lg / 700 |
| 状态点尺寸 | 7×7px，border-radius 50% |
| 收起按钮 | h-26px，border + surface-2 底，xs 字号 |

### 重载提示条（.ov-reload-hint）
| 属性 | 值 |
|------|----|
| padding | 6px 12px |
| font-size | fs-xs / 600 |
| color | var(--warn) |
| background | var(--ov-reload-hint-bg) |
| border-bottom | 1px solid var(--ov-reload-hint-border) |
| text-align | center |

### Mod 卡片（.ov-card）
| 属性 | 值 |
|------|----|
| border-radius | var(--r-lg)（10px） |
| border | 1px solid var(--border) |
| shadow | var(--sh-sm) |
| padding | 8px 12px |
| Mod 名字号/字重 | fs-md / 600 |
| 元信息字号 | fs-xs / text-muted |
| 动作预览字号 | fs-xs / text-muted |
| 悬停 | border-color accent + background accent-soft + sh-md |
| 焦点 | box-shadow 0 0 0 3px accent-ring + border-color accent |

### 动作行（.ov-row）
| 属性 | 值 |
|------|----|
| min-height | 40px |
| padding | 7px 8px |
| border-radius | var(--r-md)（6px） |
| 主标签字号/字重 | fs-base / 500 |
| 副行字号 | fs-xs |
| 键位徽章 | kbd 语汇（border + surface-2 底 + mono 字体） |
| 条件小字颜色 | var(--warn) |
| 悬停 | background surface-2 + border border |
| 焦点 | box-shadow 0 0 0 3px accent-ring |
| 灰行（.disabled） | opacity var(--ov-row-disabled-opacity)，cursor not-allowed |
| 进行中（aria-busy） | opacity var(--ov-row-busy-opacity)，pointer-events none |

### 档位徽章（.ov-value）
| 属性 | 值 |
|------|----|
| border-radius | var(--r-sm)（4px） |
| padding | 1px 7px |
| font-size | fs-xs / 600 |
| line-height | 18px |
| max-width | 110px（防右侧被截断） |
| background | var(--ov-badge-slot) |
| color | var(--ov-badge-slot-text) |
| border | 1px solid var(--border) |

### 灰行原因（.ov-value.ov-muted）
| 属性 | 值 |
|------|----|
| background | transparent |
| border-color | transparent |
| color | var(--text-muted) |
| font-weight | 400（弱化，不用 600） |

### 底部状态栏（.ov-foot）
| 属性 | 值 |
|------|----|
| min-height | 40px |
| padding | 8px 12px |
| border-top | 1px solid var(--border) |
| background | var(--surface) |
| 重载按钮高度 | 28px |
| 重载按钮字号/字重 | fs-sm / 500 |
| 状态文字字号 | fs-xs / text-muted |

### 就地 Toast（.ov-toast）
| 属性 | 值 |
|------|----|
| position | absolute，bottom 46px（底部状态栏 40px + 6px 间距） |
| border-radius | var(--r-lg)（10px） |
| padding | 8px 14px |
| font-size | fs-sm |
| z-index | var(--z-toast) |
| 成功色 | border-color / color var(--success)，bg color-mix(success 10%) |
| 失败色 | border-color / color var(--danger)，bg color-mix(danger 10%) |
| 中性色 | 默认样式 |

### 首次说明（.ov-intro）
| 属性 | 值 |
|------|----|
| position | absolute inset 0，z-index dialog |
| 标题字号/字重 | fs-lg / 700 |
| 文案字号 | fs-base，line-height 1.6 |
| 段标题字号 | fs-sm / 700，uppercase，text-muted |
| 主按钮 | 同 btn-primary，width 100%，height 36px |
| 按钮固定 | flex-direction column，按钮在 ov-intro-foot（border-top 分隔） |

---

## 10 套配色下最容易塌的 3 处

### 1. amber × light：accent-soft 淡底在白底上对比度不足

**现象**：amber 浅色的 `--accent-soft: #fef4dc` 在 `--surface: #f8f9fa` 上视觉差异极小，
Mod 卡片悬停态 / 角标几乎看不出。  
**处理**：浅色 amber 下对 `.ov-card:hover` 追加 `box-shadow: 0 0 0 1.5px var(--accent)`
双层加强，同时保留 `border-color: var(--accent)`；角标 `.ov-count` 已有 `color-mix` 边框加持。

### 2. violet × dark：焦点环在深紫底色上对比度偏低

**现象**：`--accent: #9d7bf0` 的 28% 透明度焦点环在 `--surface: #141618` 上
只剩微弱光晕，键盘导航动作行/卡片时失去视觉反馈。  
**处理**：深色 violet 的 `--accent-ring` 已提升到 `color-mix(in srgb, var(--accent) 40%, transparent)`；
面板内所有焦点元素（`.ov-card`、`.ov-row`、`.ov-reload`、`.ov-icon`）一律用
`box-shadow: 0 0 0 3px var(--accent-ring)`，不另加 outline 以防双层叠加干扰。

### 3. emerald / cyan × light：档位徽章与已连接状态点颜色语义模糊

**现象**：emerald/cyan 强调色与 `--success`（绿色）同色调；当面板同时出现
「已连接」绿点和 emerald 强调的 `.ov-count` 角标时，两个绿色语义不同却视觉撞色。  
**处理**：状态点 (`.ov-dot.ok`) 固定使用 `--ov-dot-ok: var(--success)`，
角标使用 `--accent-soft / --accent`；两者颜色相近时，状态点借 7px 圆点形状（点 vs 色块）
与角标的矩形轮廓做形状区分，不依赖颜色独立传达语义。
落地时注意：**不要把状态点放大或改形状**，保持 7px 圆点即可。

---

## 落地方最容易做错的 3 点

1. **误把 .ov 本身设为不透明底色**  
   真机整窗被 `LWA_ALPHA` 压 82%，不透明底应放在 `html/body/#app`，
   `.ov` 必须保持 `background: transparent`；否则整窗透明度压下去后
   面板会变成"不透明面板 + 灰雾四边"的双层效果。

2. **忘记给档位徽章设 max-width**  
   动作行右侧 `.ov-value` 若不限宽（`max-width: 110px`），在 384px 窗口里
   长档位名会把左侧标签挤出可见区域；与此同时，动作行需要
   `overflow: hidden + text-overflow: ellipsis` 在标签和徽章两侧都兜底。

3. **重载提示条与 Toast 同时出现时 z-index 叠压**  
   `.ov-reload-hint` 是 flex 子元素（占用高度），`.ov-toast` 是绝对定位的
   `bottom: 46px`；两者同时出现时 toast 的 `bottom` 偏移是对 `.ov` 高度算的，
   而非对 `.ov-foot` 算的。落地时不要改 toast 的定位基点，
   保持 `position: absolute` 在 `.ov`（`position: relative`）内即可。

---

## 落地补充类（2026-12-12 · 落地方追加）

落地文件：`frontend/src/overlay/overlay.css`
= 本目录 `tokens.css` 的 `--ov-*` 段（浅色/深色两套原样搬运）+ `components.css` 的全部 `.ov-*` 规则（逐条原样，未改写数值）+ 下面几条「设计稿没有、真机必须有」的东西。

### 一、补充的 CSS 类：**无**

落地类表与本目录 `components.css` 完全一致，模板里出现的类名逐个来自设计稿：

`.ov` `.ov-intro` `.ov-intro-title` `.ov-intro-scroll` `.ov-intro-h` `.ov-intro-p` `.ov-intro-foot` `.ov-intro-ok`
`.ov-head` `.ov-title` `.ov-count` `.ov-state` `.ov-dot` `.ov-icon` `.ov-reload-hint`
`.ov-body` `.ov-empty` `.ov-fatal` `.ov-muted`
`.ov-card` `.ov-card-name` `.ov-card-meta` `.ov-card-preview`
`.ov-back-bar` `.ov-back` `.ov-back-count` `.ov-mod-head` `.ov-mod-name` `.ov-mod-char`
`.ov-row` `.ov-row-main` `.ov-label` `.ov-sub` `.ov-key` `.ov-sub-name` `.ov-cond` `.ov-value`
`.ov-foot` `.ov-reload` `.ov-hint` `.ov-toast`

**列表与动作行没有额外容器类**：卡片、返回条、Mod 头、动作行全部直接挂在 `.ov-body` 里
（组件用无根节点片段，所以不需要 `.ov-cards` / `.ov-rows` 这类设计稿没有的包裹层）。

### 二、补充的 CSS 规则：1 条（不新增类）

| 规则 | 为什么必须有 |
| --- | --- |
| `.ov-value > span { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }` | `.ov-value` 是 `inline-flex`，`text-overflow` 对匿名 flex 文本节点不生效 —— 长档位名 / 灰行原因会被**硬切**而不是省略号（2026-12-12 截图回归实测：384×700 下灰行原因直接顶到面板右边缘）。模板因此在 `.ov-value` 里包了一层 `<span>`，让设计稿写的 ellipsis 真正生效。 |

### 三、真机必需项（保留在 `.ov` 上，设计稿写法之外）

| 项 | 落地值 | 原因 |
| --- | --- | --- |
| `position / inset` | `fixed; inset: 0` | 面板铺满整个覆盖层窗口；同时给 `.ov-intro` / `.ov-toast`（都是 `position: absolute`）当定位基 |
| `border-radius` | `20px` | 与 Windows 窗口圆角对齐（基线用例 `overlay-panel.test.js` 断言） |
| `background` | `transparent` | 整窗透明度由 Win32 `LWA_ALPHA` 统一压；页面底色在 `overlay/base.css` |
| `.ov, .ov *` | 禁拖选 / 禁拖拽 | 窗口无边框、拖动由后端跟手：拖到文字上不该开始"拖选" |
| `body::after` 关闭 | `display: none` | 扫描线由设计稿的 `.ov::after` 负责；共享 `styles/base.css` 的 `body::after` 也铺同一纹理，两层叠起来会变暗 |

### 四、页面底色（`overlay/base.css`，不属本目录）

深色 `#0c0e12`、浅色 `#eceef1`。**没有**直接用 `--ov-panel-bg`（深 `#0c0d0f` / 浅 `#f0f1f3`），原因两条：

1. 产物用例 `tests/launch/test_overlay_window_move.py` 断言构建后的 `overlay.html` 里含 `#0c0e12`；
2. 浅色 `#f0f1f3` 与 `--bg` 同值，而基线用例 `overlay-entry.test.js` 要求"面板底色 ≠ 页面底色"，
   且卡片 `--surface #f8f9fa` 在它上面会糊成一片（截图回归实测）。

要改回 `--ov-panel-bg`，必须先改上面这两条用例（不在本 lane 的文件所有权内）。
