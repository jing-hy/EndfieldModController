<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# 下载页设计稿 · README

> 视觉语言：冷锻终末地（scheme-a）；本目录 tokens.css / components.css 为补充层，
> 不重定义 scheme-a 已有令牌。

---

## 令牌差异

下载页在 scheme-a 令牌基础上新增 9 个语义令牌，详见 `tokens.css`：

| 令牌 | 新增理由 |
|------|---------|
| `--progress-height: 6px` | 进度条高度，本页独有，与 scheme-a 无重叠 |
| `--stat-cell-min-w: 132px` | 统计格最小宽度，控制四格等宽折行临界点 |
| `--dl-cover-w / --dl-cover-h: 96px / 56px` | 队列项封面固定尺寸（不同于 Mod 库的 120×140） |
| `--log-max-h: 420px` | 依赖日志框最大高度 |
| `--progress-track / --progress-fill` | 进度条轨道/填充语义别名（派生自 surface-2 / accent） |
| `--stall-bg / --stall-border` | 停滞/不可达提示条底色与边框（派生自 warn） |
| `--cover-ph-1 / --cover-ph-2` | 封面 CSS 占位渐变两端（深浅各自有值，无图时用） |
| `--dl-row-hover` | 队列行/已下载行悬停底色（指向 surface-2，单独命名方便覆盖） |

---

## 组件视觉规格

### 1. 下载队列项行（`.dl-queue-item`）

布局：flex row，gap 12px，padding 12px 8px，border-bottom 1px solid `--border`，
       border-radius `--r-md`，悬停 background `--dl-row-hover`

**封面（`.dl-cover`）**

| 属性 | 值 |
|------|---|
| 尺寸 | 96 × 56 px |
| border-radius | `--r-sm` (4px) |
| 无图占位 | CSS 渐变（`--cover-ph-1` → `--cover-ph-2`，135deg） |
| 内边框 | `inset 0 0 0 1px var(--border)` |

**标题行（`.dl-title-row`）**

- 标题 `.dl-title`：fs-base / 600 / 单行截断（max-width 340px）
- 状态徽章：用标准 `.badge` 变体（下载中 badge-accent，失败 badge-danger，停滞/需手动解压 badge-warn，等待/终止 badge-muted）
- 作者 `.dl-author`：fs-xs / text-muted

**进度行（`.dl-progress-bar`）**

| 属性 | 值 |
|------|---|
| 轨道高度 | 6px（`--progress-height`） |
| 轨道 border-radius | 999px |
| 轨道背景 | `--progress-track`（= surface-2） |
| 填充背景 | `--progress-fill`（= accent）；失败项用 danger；官方修复未完用 warn |
| transition | width 0.4s ease |
| 文字标注 | fs-xs / text-muted；左侧已收/总量，右侧百分比（tabular-nums） |
| 进度口径 | **字节优先**（percent = byte_percent），拿不到 total_bytes 才退回项数口径 |

**元信息行（`.dl-meta-row`）**

- fs-xs / text-muted；gap 8px；flex-wrap
- 速度 `.dl-speed`：accent / 600 / tabular-nums；0 B/s 时不显示（隐藏元素）
- message 失败时 `.dl-message.danger`

**停滞/不可达提示条（`.dl-stall-hint`）**

| 属性 | 值 |
|------|---|
| padding | 3px 8px |
| border-radius | `--r-sm` (4px) |
| background | `--stall-bg`（warn 10%/12% 透明度，深浅两套） |
| border | 1px solid `--stall-border`（warn 30%/28%） |
| 字号 | fs-xs (11px) / 500 |
| 文字色 | `--warn` |

**条件行独立出现原则**：停滞 / 不可达 / 需手动解压 / 旧版移出 各自用 `.dl-cond-row` 包裹，互不合并。

**默认 / 悬停 / 焦点**

| 状态 | 表现 |
|------|------|
| 默认 | 白底分隔线 |
| 悬停 | background `--dl-row-hover`（surface-2）|
| 焦点（键盘） | `box-shadow: 0 0 0 3px var(--accent-ring)` |

---

### 2. 统计格行（`.stat-row` / `.stat-cell`）

| 属性 | 值 |
|------|---|
| 布局 | flex row，flex-wrap，gap 12px |
| 单格 | flex:1，min-width `--stat-cell-min-w`（132px） |
| 单格内边距 | 10px 14px |
| 单格背景 | `--surface-2` |
| 单格边框 | 1px solid `--border`，border-radius `--r-md` |
| 标签 `.stat-label` | fs-xs / 500 / text-muted / uppercase |
| 值 `.stat-value` | fs-md / 700 / text / tabular-nums |
| 加载时值 `.stat-value.placeholder` | fs-md / 400 / text-muted，显示「—」 |

四格：进行中的任务 / 总速度 / Mod 队列 / 本次已入库；窄屏自动折两行。

---

### 3. 进度行（通用，`.dl-progress-bar`）

见队列项行进度行一节，此处补：

- 官方修复进度条：fill 用 `.dl-progress-fill.warn`（warn 色）
- 在卡片体顶部单独展示时，需配合 `.dl-message-line` 一行说明文字（warn 色警告）

---

### 4. 停滞/不可达提示条（`.dl-stall-hint`）

规格同上队列项行停滞提示条一节。需手动解压与停滞使用同一个类，通过文字内容区分。

旧版移出提示使用 `.dl-removed-hint`（fs-xs / text-muted），不用警告色。

---

### 5. 官方修复文件行（`.dl-file-row`）

| 属性 | 值 |
|------|---|
| 布局 | flex row，gap 8px，align-items center |
| padding | 5px 10px（在 `.dl-file-list` 容器内） |
| border-bottom | 1px solid `--border` |
| 偶数行 | background color-mix(surface-2 50%, transparent) |
| 徽章 | 标准 `.badge` 变体（已补回 success / 修复中 accent / 仍不一致 warn） |
| 路径 `.dl-file-path` | font-mono / fs-xs / text / 单行截断 |
| 大小 `.dl-file-size` | fs-xs / text-muted / tabular-nums |
| 消息 `.dl-file-msg` | fs-xs / text-muted / max-width 200px 截断 |

仍不一致警告行（`.dl-warn-line`）：padding 8px 12px，border-radius r-md，
background color-mix(warn 12%, transparent)，border warn 30%，fs-sm，warn 色文字。

---

### 6. 依赖日志框容器（`.dl-log-wrap` + `.log-box`）

| 属性 | 值 |
|------|---|
| 最大高度 | 420px（`--log-max-h`） |
| 滚动 | overflow: auto（`.log-box` 自带；容器 overflow hidden 防漏） |
| 背景 | `--log-bg`（深色 #070a0e / 浅色 #f0f2f5） |
| 文字 | `--log-text` / font-mono / 12px / line-height 1.65 |
| border-radius | `--r-lg` (10px) |
| padding | 10px 14px |
| 行着色 | `!!` 开头 → `.log-line-err`（danger）；`✓` 开头 → `.log-line-ok`（success）；其余 inherit |
| 自动滚底规则 | 有新内容且用户在底部时滚底，用户往上翻后完全不打扰 |

---

## 10 套配色下本页最容易塌的 3 处

> 10 套 = 2 底色（dark / light） × 5 强调色（blue / amber / cyan / violet / emerald）

### 第 1 处：进度条填充色与轨道在 amber × light 下对比度不足

**现象**：amber light 下 `--accent: #c47f00` 饱和度偏低，`--progress-fill`（= accent）在
`--progress-track: #eceef1`（surface-2）上对比度 ≈ 2.0:1，明显偏弱；
用户难以判断进度条是否在推进，尤其是 0%~15% 阶段几乎看不见色条。

**避免方法**：amber × light 下给进度条轨道额外加一条 `border: 1px solid var(--border)`，
让轨道边界更清晰；或将 `--progress-fill` 在该配色下单独提到
`color-mix(in srgb, var(--accent) 85%, #000)` 加深一档。

---

### 第 2 处：停滞/不可达提示条（.dl-stall-hint）在 violet × dark 下焦点环覆盖

**现象**：violet dark 下 `--accent: #9d7bf0`（偏浅紫），`--stall-bg` 派生自 `--warn: #f5a623`；
两者都是暖色，提示条整体偏橙，在 `--surface: #141618` 上可见性尚可——
**但焦点环（box-shadow accent-ring）是浅紫色**，当键盘聚焦提示条附近的按钮时，
浅紫焦点环叠在橙色提示条边缘，视觉冲突且边界难辨。

**避免方法**：提示条改为 `outline` 而非 `box-shadow` 来承接焦点，不与旁边控件的 accent-ring 叠加；
或提示条本身加 `position: relative; z-index: 1`，让焦点环始终渲染于提示条之上。

---

### 第 3 处：emerald / cyan × light 下 badge-success 与 badge-accent 颜色语义混淆

**现象**：emerald light 下 `--accent: #0a8a56`（深绿）与 `--success: #0a7a46`（更深绿）
色调相差 ≈ 10°、亮度相差极小，在同一队列项行里
「已入库」（badge-success）和「香蕉网分类：皮肤」（badge-accent）两枚徽章
用的都是绿色系，仅 hue 差异极小，导致状态/分类语义模糊。
cyan × light 同理（cyan accent 与 success 的绿色调差也不足 20°）。

**避免方法**：
1. emerald/cyan 配色方案下，badge-success 在原 `background: color-mix(success 15%)` 基础上
   额外加 `border: 1px solid color-mix(in srgb, var(--success) 40%, transparent)`，
   用边框线型强调状态意义，与填色型的 badge-accent 形成"有边框 vs 无边框"的形式区分。
2. 或由工程层将「已入库」改用 `badge-muted`（中性色），仅保留视觉对比，
   在分类徽章上保留 badge-accent，避免两者同色。

---

## 落地补充类（2026-12-12 返工，落地方登记）

落地样式 = 本目录 `components.css` 整份复制到 `frontend/src/styles/pages/downloads.css`
（本目录没有单独的 `tokens.css`，9 个新增令牌从 `preview.html` 的「本页新增令牌」一节抄进该文件顶部）。
**除下面登记的三条，页面里没有任何自造类名。**

| 名称 | 类别 | 为什么需要 | 归属 |
|------|------|-----------|------|
| `empty-title` | 通用类（已在共享 `styles/components.css` 定义） | 区块 8 空态的标准标题行；本目录 `preview.html` 直接引用它 | 已补进 `scripts/check_design_parity.py` 的 ALLOW 白名单 |
| `empty-desc` | 同上 | 区块 8 空态的两段说明文字 | 同上 |

两处**实现层与预览稿写法不同、渲染结果一致**的地方（不算新类）：

1. `.dl-cond-row` 补了 `align-items: flex-start`：本目录 `components.css` 漏写、`preview.html`
   有；缺它 `.dl-stall-hint` 会被 flex 列容器拉成整行，与 README「提示条」的规格不符。
2. 依赖日志的每一行落地用 `div`（预览稿用 `span` + `.log-box` 的 `white-space: pre-wrap`
   靠源码换行断行）；类名与层级不变，SFC 模板里没有源码换行可依赖，用块级行等价呈现。

预览稿里的 `cov-blue / cov-warm / cov-green / cov-violet`（假封面配色）没有落地：
它们只存在于 `preview.html`、不在 `components.css` 的类集里，且是静态样例数据；
落地封面走 `item.cover_data` 的 `<img>`，无图时用 `.dl-cover` 自带的占位渐变。
