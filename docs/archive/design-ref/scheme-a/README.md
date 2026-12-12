# Scheme A — 冷锻终末地

> **一句话定位**：像一块装备了战术数据链的合金装甲面板——冷灰金属底、微弱扫描线纹理、工业刻字风格的标签与徽章，给夜里折腾 Mod 的人一台不会让眼睛累的精密工具。

---

## 令牌值表

### 基础中性色

| 变量 | light 值 | dark 值 |
|------|----------|---------|
| `--bg` | `#f0f1f3` | `#0c0d0f` |
| `--surface` | `#f8f9fa` | `#141618` |
| `--surface-2` | `#eceef1` | `#1e2024` |
| `--border` | `#d2d5da` | `#2a2d33` |
| `--border-strong` | `#b0b4bc` | `#3c4049` |
| `--text` | `#1a1c20` | `#dde1e8` |
| `--text-muted` | `#6b7280` | `#7a8294` |

### 强调色 — 5 套完整值

#### blue（默认）

| 变量 | light | dark |
|------|-------|------|
| `--accent` | `#2d6be4` | `#4d8eff` |
| `--accent-hover` | `#1f57c8` | `#6ba3ff` |
| `--accent-soft` | `#e8effe` | `#0d1e3d` |
| `--accent-contrast` | `#ffffff` | `#040e22` |
| `--accent-ring` | `color-mix(in srgb,var(--accent) 28%,transparent)` | `color-mix(in srgb,var(--accent) 28%,transparent)` |

#### amber

| 变量 | light | dark |
|------|-------|------|
| `--accent` | `#c47f00` | `#f0a832` |
| `--accent-hover` | `#a86c00` | `#f8c060` |
| `--accent-soft` | `#fef4dc` | `#2e1f04` |
| `--accent-contrast` | `#ffffff` | `#160d00` |
| `--accent-ring` | `color-mix(in srgb,var(--accent) 28%,transparent)` | `color-mix(in srgb,var(--accent) 28%,transparent)` |

#### cyan

| 变量 | light | dark |
|------|-------|------|
| `--accent` | `#0891b2` | `#22d3ee` |
| `--accent-hover` | `#067490` | `#56e0f5` |
| `--accent-soft` | `#e0f7fb` | `#042832` |
| `--accent-contrast` | `#ffffff` | `#01131a` |
| `--accent-ring` | `color-mix(in srgb,var(--accent) 28%,transparent)` | `color-mix(in srgb,var(--accent) 28%,transparent)` |

#### violet

| 变量 | light | dark |
|------|-------|------|
| `--accent` | `#6d3dcc` | `#9d7bf0` |
| `--accent-hover` | `#5a2fb0` | `#b49af5` |
| `--accent-soft` | `#f0ebfd` | `#1c1136` |
| `--accent-contrast` | `#ffffff` | `#08041c` |
| `--accent-ring` | `color-mix(in srgb,var(--accent) 28%,transparent)` | `color-mix(in srgb,var(--accent) 28%,transparent)` |

#### emerald

| 变量 | light | dark |
|------|-------|------|
| `--accent` | `#0a8a56` | `#2ecc88` |
| `--accent-hover` | `#077244` | `#50dfa2` |
| `--accent-soft` | `#e0f7ee` | `#031f10` |
| `--accent-contrast` | `#ffffff` | `#010f07` |
| `--accent-ring` | `color-mix(in srgb,var(--accent) 28%,transparent)` | `color-mix(in srgb,var(--accent) 28%,transparent)` |

### 语义色

| 变量 | light | dark |
|------|-------|------|
| `--danger` | `#c8282a` | `#f26d6f` |
| `--success` | `#0a7a46` | `#2ec87a` |
| `--warn` | `#b86500` | `#f5a623` |
| `--overlay-mask` | `rgba(10,11,14,.54)` → 走令牌：见下 | `rgba(0,0,0,.72)` → 走令牌：见下 |

> **注**：`--overlay-mask` 在令牌文件里用 `color-mix` 或独立变量承载，不写裸 rgba——见 tokens.css 注释。

### 层级

| 变量 | 值 |
|------|---|
| `--z-sticky` | `100` |
| `--z-overlay` | `200` |
| `--z-menu` | `300` |
| `--z-dialog` | `400` |
| `--z-toast` | `500` |

### 字号阶梯（6 档）

| 变量 | 值 | 用途 |
|------|----|------|
| `--fs-xs` | `11px` | 徽章内缩写、时间戳 |
| `--fs-sm` | `12px` | 副标题、说明文 |
| `--fs-base` | `13px` | 正文基准 |
| `--fs-md` | `14px` | 卡片标题、开关行主标题 |
| `--fs-lg` | `15px` | 卡头标题 |
| `--fs-xl` | `20px` | 页面 h1 |

### 间距阶梯（6 档）

| 变量 | 值 | 用途 |
|------|----|------|
| `--sp-1` | `4px` | 图标与文字间距 |
| `--sp-2` | `8px` | 行内元素间距 |
| `--sp-3` | `12px` | 开关行竖向内边距 |
| `--sp-4` | `16px` | 卡片内间距（基准） |
| `--sp-5` | `20px` | 卡片间距 |
| `--sp-6` | `28px` | 顶栏/侧栏内边距 |

### 圆角（3 档）

| 变量 | 值 | 用途 |
|------|----|------|
| `--r-sm` | `4px` | 徽章、kbd、迷你按钮 |
| `--r-md` | `6px` | 普通按钮、输入框、开关行、导航项 |
| `--r-lg` | `10px` | 卡片、浮层、对话框、就地菜单 |

### 阴影（3 档）

| 变量 | light | dark |
|------|-------|------|
| `--sh-sm` | `0 1px 3px color-mix(in srgb,#000 10%,transparent)` | `0 1px 3px color-mix(in srgb,#000 55%,transparent)` |
| `--sh-md` | `0 4px 12px color-mix(in srgb,#000 10%,transparent)` | `0 4px 12px color-mix(in srgb,#000 55%,transparent)` |
| `--sh-lg` | `0 12px 32px color-mix(in srgb,#000 12%,transparent)` | `0 12px 32px color-mix(in srgb,#000 68%,transparent)` |

---

## 组件视觉规格

### 按钮

所有按钮：`font-size: var(--fs-base)`，`line-height: 20px`，`border-radius: var(--r-md)`，
`padding: 6px 12px`（默认），焦点环 `box-shadow: 0 0 0 3px var(--accent-ring)`

| 变体 | 尺寸（h） | 内边距 | 字重 | 默认背景 | 悬停 | 焦点 | 禁用 | 选中 |
|------|-----------|--------|------|----------|------|------|------|------|
| primary | 32px | 6px 14px | 600 | accent | accent-hover | +ring | opacity .4 | — |
| secondary | 32px | 6px 12px | 500 | surface / border | border-strong | +ring | opacity .4 | — |
| danger | 32px | 6px 12px | 500 | surface / danger-border | red border | +ring | opacity .4 | — |
| ghost | 28px | 4px 8px | 500 | transparent | surface-2 | +ring | opacity .4 | surface-2 + text |
| sm | 28px | 5px 10px | 500 | 继承变体色 | 同上 | +ring | opacity .4 | — |
| mini | 22px | 2px 7px | 500 | 继承变体色 | 同上 | +ring | opacity .4 | — |

### 卡片

| 变体 | 圆角 | 边框 | 阴影 | 卡头内边距 | 卡头字号/字重 | 卡体内边距 |
|------|------|------|------|-----------|--------------|-----------|
| 普通 | r-lg | border | sh-sm | 12px 18px | fs-lg / 650 | 16px 18px |
| 带角标 | r-lg | border | sh-sm | 12px 18px | fs-lg / 650 | 同上 |

角标（`.card-badge`）：`font-size: var(--fs-xs)`，`background: var(--surface-2)`，
`color: var(--text-muted)`，`border-radius: var(--r-sm)`，`padding: 2px 7px`，
`border: 1px solid var(--border)`

### 开关行（单行版）

高度：40px（min-height）；padding：10px 6px；border-radius：var(--r-md)；
悬停：background var(--surface-2)；主文字：fs-md / 500；焦点：+accent-ring outline

**双行版（含副标题）**：min-height 52px；主文字 fs-md / 600，副文字 fs-sm / color text-muted，
两行间距 2px

### 开关（Toggle）

尺寸：40×22px；knob：16×16px；border-radius：999px；
关闭：background var(--border-strong)；开启：background var(--accent)；
knob 位置：关闭 left 3px，开启 left 21px；transition 0.18s ease；
焦点：box-shadow 0 0 0 3px var(--accent-ring)

### 输入框

height 32px；padding 6px 10px；border-radius var(--r-md)；border 1px solid var(--border)；
background var(--surface)；font-size fs-base；
焦点：border-color var(--accent) + box-shadow 0 0 0 3px var(--accent-ring)；
placeholder：color var(--text-muted)

### 徽章

共用：font-size fs-xs；border-radius var(--r-sm)；padding 1px 7px；line-height 18px；font-weight 600；

| 变体 | 背景 | 字色 |
|------|------|------|
| accent（Skins） | accent-soft | accent |
| success | color-mix(success 15%) | success |
| warn | color-mix(warn 20%) | warn |
| danger | color-mix(danger 15%) | danger |
| muted（中性） | surface-2 | text-muted |

### 空态

padding 36px 20px；text-align center；gap 8px；
图标：24px，color text-muted opacity .5；
标题：fs-md / 600 / color text；描述：fs-sm / color text-muted

### 日志框

background `var(--log-bg)`（深色：#070a0e，浅色：#f0f2f5）；
color `var(--log-text)`（深色：#b8c8de，浅色：#2a3340）；
font-family var(--font-mono)；font-size 12px；line-height 1.65；
border-radius var(--r-lg)；padding 10px 14px；overflow auto

### 导航项

height 36px；padding 0 12px；border-radius var(--r-md)；font-size fs-base；
图标 16px；gap 10px；
默认：color text-muted，background transparent；
悬停：background surface-2，color text；
当前态：background accent-soft，color accent，font-weight 600；
数字徽标：min-width 18px，height 16px，border-radius 999px，
background accent，color accent-contrast，font-size 10px，font-weight 700

### 就地菜单

border-radius var(--r-lg)；background var(--surface)；
border 1px solid var(--border)；box-shadow var(--sh-lg)；
min-width 160px；padding 4px 0；
菜单项：height 34px，padding 0 14px，font-size fs-base，color text；
菜单项悬停：background surface-2；
分隔线：1px solid var(--border)，margin 4px 0；
危险项：color danger；危险项悬停：background color-mix(danger 10%)

### 对话框

border-radius var(--r-lg)；background var(--surface)；
border 1px solid var(--border-strong)；box-shadow var(--sh-lg)；
标题区：padding 20px 24px 16px，font-size fs-lg，font-weight 700；
正文区：padding 0 24px 20px，font-size fs-base，color text，line-height 1.65；
按钮行：padding 16px 24px，border-top 1px solid var(--border)，gap 8px，justify-content flex-end；
遮罩：background var(--overlay-mask)

---

## 8 套配色最容易塌的 3 处

### 1. amber × light：accent-soft 淡底在白色 surface 上对比度不足

**现象**：amber 的 `--accent-soft: #fef4dc` 在浅色底 `--surface: #f8f9fa` 上几乎看不出徽章边界，
Mod 卡片选中态淡到消失。  
**对策**：浅色 amber 徽章与选中卡额外加 `border: 1px solid color-mix(in srgb,var(--accent) 30%,transparent)`；
选中卡片用 `border-color: var(--accent)` 代替纯底色变化。

### 2. violet × dark：accent-ring 焦点环在深紫底色上对比度偏低

**现象**：`--accent: #9d7bf0` 的 28% 透明度焦点环在 `--surface: #141618` 上只剩微弱光晕，
键盘导航失去视觉反馈。  
**对策**：深色 violet 的 `--accent-ring` 提高到 40% 不透明度；
焦点环额外加 `outline: 1px solid var(--accent)`，双层保底。

### 3. emerald / cyan × light：success/active 徽章颜色语义模糊

**现象**：emerald 强调色与 `--success` 语义色几乎同色调（都是绿色），
`badge-accent`（皮肤分类）和 `badge-success`（已启用状态）在同一行里视觉撞色。  
**对策**：emerald 配色方案下，`badge-success` 改用饱和度更高、偏黄绿的 hue-offset 色
（通过 CSS `color-mix(in hsl, var(--success), #80ff00 15%)` 拉开差异）；
或用加粗边框代替纯填色来区分状态。

---

## 信息架构未改确认

保留全部锚点：
- **6 个页签（顺序不变）**：服装 Mod / 辅助 Mod / Mod 商城 / 下载 / 依赖 / 启动，
  各含 `data-mc-id="tab:<id>"` 与 `data-mc-current-tab`
- **三块卡片**：皮肤 Mod 总开关卡 / Mod 库视图卡 / Mod 列表大卡（工具栏 + 内容区）
- **工具栏**：生成控制器（主按钮）/ 重新扫描（次按钮）/ 状态行 / 搜索框
- **Mod 卡片信息位**：封面 120×140 / 名字两行 / 状态+分类徽章 / 条件徽章 / 重复标记 / 开关 / ⋯ 按钮
- **`data-mc-id` 可加不可改**，所有已有 id 属性一律保留

---

## 本轮修订（v2）

### 浅色背景处理
浅色底 `--scanline-color: transparent`——完全关掉扫描线纹理，保持干净平整的浅色面；
深色底维持 3% 白色 `color-mix` 扫描线，保留金属质感。
封面占位渐变在浅色底下换成对应色调的低饱和冷色调（各 hue 保留但明度提高），
并加 `box-shadow: inset 0 0 0 1px var(--border)` 内边框防止与卡片背景融合。

### 返回条（`.back-bar`）— 新增组件

| 属性 | 值 |
|------|---|
| padding | 8px 0 10px |
| border-bottom | 1px solid var(--border) |
| margin-bottom | var(--sp-3) |
| 位置 | 工具栏下方，Mod 列表上方；仅角色内视图出现 |

**返回按钮（`.back-bar-btn`）**：height 28px · padding 0 10px · border-radius var(--r-md) ·
border 1px solid var(--border) · background var(--surface-2) · font-size fs-sm ·
悬停：background var(--surface) + border-color var(--border-strong) · 焦点：accent-ring

**说明文字（`.back-bar-hint`）**：font-size fs-sm · color var(--text) · opacity 0.65

### badge-accent 防消失
`.badge-accent` 加 `border: 1px solid color-mix(in srgb, var(--accent) 25%, transparent)`，
防止 amber/violet 等配色下选中卡片背景与 badge 背景撞色导致徽章消失。

---

## 本轮修订（v3）

### 移除「生成控制器」按钮
工具栏只保留「重新扫描」+状态文字+搜索框三件套。
生成/注入是启动流程的内部步骤（`bootstrap.launch()` 自动走 `stage_and_prepare`），
用户手动触发没有意义，从设计稿中删除。

### 移除角色视图「图示滑块」（`.view-toggle`）
原「已关闭/已开启」文字 + 图示滑块 + 开关三件组缩减为「状态文字 + 开关」两件。
图示滑块被用户判定为"看起来像第二个开关"，只保留一个能用的真开关即可。
说明文字中"左边小图是列表的样子，右边是角色视图的样子"的引用同步删除。
