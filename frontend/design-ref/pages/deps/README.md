<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# 依赖页 + 辅助页 · 设计规格

> 对应 SPEC 第二基准轮（lane deps）· 视觉方案：冷锻终末地（Scheme A）

---

## 令牌差异表

本页**新增**的令牌（全部在 `tokens.css` 中定义）；scheme-a 已有令牌不重定义，直接 `var()` 引用。

### 依赖页（`--dep-*`）

| 令牌 | light 值 | dark 值 | 用途 |
|------|----------|---------|------|
| `--dep-bar-success` | `var(--success)` | `color-mix(success 85%, transparent)` | 组件行左侧 3px 色条·已就位 |
| `--dep-bar-danger` | `var(--danger)` | `color-mix(danger 85%, transparent)` | 组件行色条·缺失 |
| `--dep-bar-muted` | `var(--border-strong)` | `var(--border-strong)` | 组件行色条·可选/muted |
| `--dep-tile-border-hover` | `var(--accent)` | `var(--accent)` | stat-tile--clickable 悬停边框 |
| `--dep-tile-danger-num` | `var(--danger)` | `var(--danger)` | 缺失格数字色 |
| `--dep-tile-active-num` | `var(--accent)` | `var(--accent)` | 下载中格数字色 |
| `--dep-scanning-color` | `var(--accent)` | `var(--accent)` | 卡头「正在检查…」文字色 |
| `--dep-row-action-gap` | `var(--sp-2)` | `var(--sp-2)` | 行内动作按钮与徽章间距 |
| `--dep-row-divider` | `var(--border)` | `var(--border)` | 组件行分隔线颜色 |
| `--dep-ref-gap` | `var(--sp-1)` | `var(--sp-1)` | 被引用名徽章行间距 |

### 辅助页（`--assist-*`）

| 令牌 | light 值 | dark 值 | 用途 |
|------|----------|---------|------|
| `--assist-cover-placeholder` | 冷蓝灰渐变（surface-2 85% + accent 15%） | 深蓝灰渐变（surface-2 70% + accent 30%） | 壁纸封面占位背景 |
| `--assist-cover-placeholder-shadow` | `inset 0 0 0 1px var(--border)` | 同 | 封面占位内边框 |
| `--assist-card-selected-ring` | `0 0 0 2px var(--accent)` | 同 | 壁纸大卡选中态额外 ring |
| `--assist-thumb-bg` | `var(--surface-2)` | 同 | 紧凑行缩略图占位背景 |
| `--assist-thumb-radius` | `var(--r-sm)` = 4px | 同 | 缩略图圆角 |
| `--assist-status-on` | `var(--accent)` | 同 | 已启用状态文字色 |
| `--assist-status-off` | `var(--text-muted)` | 同 | 未启用状态文字色 |
| `--assist-meatball-size` | `28px` | 同 | ⋯ 按钮固定尺寸 |
| `--assist-mutex-toast-color` | `var(--warn)` | 同 | 壁纸互斥 toast 颜色 |

---

## 组件视觉规格

### §A  操作条（`.dep-toolbar` / `.assist-toolbar`）

| 属性 | 值 |
|------|---|
| display | flex、align-items center、flex-wrap wrap |
| gap | var(--sp-2) = 8px |
| padding-bottom | var(--sp-3) = 12px |
| border-bottom | 1px solid var(--border) |
| margin-bottom | var(--sp-4) = 16px |
| 按钮字号 | var(--fs-base) = 13px（继承 .btn） |

**`.assist-toolbar-hint`**：font-size --fs-sm（12px）；color var(--text-muted)；margin-left auto 推右。

### §B  摘要格（`.stat-tile`）

| 属性 | 值 |
|------|---|
| 容器 `.dep-summary` | grid 3×1fr、gap 12px、margin-bottom 16px |
| 格 padding | 14px 16px |
| 格 min-height | 72px |
| 格圆角 | var(--r-lg) = 10px |
| 格边框 | 1px solid var(--border) |
| 格阴影 | var(--sh-sm) |
| 数字 `.stat-tile-num` | font-size 20px（--fs-xl）；weight 650；tabular-nums |
| 数字·缺失 `.stat-tile-num--danger` | color var(--dep-tile-danger-num) = danger |
| 数字·活跃 `.stat-tile-num--active` | color var(--dep-tile-active-num) = accent |
| 数字·空闲 `.stat-tile-num--muted` | color var(--text-muted) |
| 副标题 `.stat-tile-label` | font-size 12px（--fs-sm）；color var(--text-muted) |

**可点变体 `.stat-tile--clickable`**：
- 悬停：border-color var(--accent)；阴影升 sh-md；副标题变 accent 色
- 焦点：box-shadow 0 0 0 3px var(--accent-ring)
- 禁用：无此状态（格始终可点或始终不可点）

### §C  组件状态行（`.dep-row`）

| 属性 | 值 |
|------|---|
| min-height | 44px |
| padding | 10px 14px 10px 20px（左 20px 给色条） |
| gap | var(--sp-3) = 12px |
| border-top | 1px solid var(--dep-row-divider)（首行 none） |
| 悬停 | background var(--surface-2) |
| 焦点 | box-shadow 0 0 0 3px var(--accent-ring) |

**左侧 3px 色条（::before）**：

| 修饰类 | ::before 颜色 | 语义 |
|--------|-------------|------|
| `.dep-row--success` | var(--dep-bar-success) | 已就位 |
| `.dep-row--danger` | var(--dep-bar-danger) | 危险（通用） |
| `.dep-row--missing` | var(--dep-bar-danger) | 缺失（业务精确态） |
| `.dep-row--optional` | var(--dep-bar-muted) | 可选未装 |
| `.dep-row--muted` | var(--dep-bar-muted) | 中性/muted |

**行内子元素**：

| 类名 | 字号/字重 | 颜色 | 说明 |
|------|---------|------|------|
| `.dep-row-name` | fs-md(14px) / 600 | text | 组件名，单行截断 |
| `.dep-row-version` | fs-sm(12px) / 400 | text-muted | 版本，无版本省略 |
| `.dep-row-note` | fs-sm(12px) / 400 | text-muted | 备注，单行截断+title |
| `.dep-row-right` | — | — | flex、gap dep-row-action-gap，shrink-0 |

### §D  被引用依赖名行（`.dep-ref-row`）

| 属性 | 值 |
|------|---|
| display | flex flex-wrap |
| gap | var(--dep-ref-gap) var(--sp-2) = 4px 8px |
| 徽章类 | .badge .badge-muted |

### §E  辅助页定位说明（`.assist-hint`）

| 属性 | 值 |
|------|---|
| font-size | var(--fs-sm) = 12px |
| color | var(--text-muted) |
| line-height | 1.65 |
| padding-bottom | var(--sp-3) = 12px |
| border-bottom | 1px solid var(--border) |
| margin-bottom | var(--sp-3) = 12px |
| strong | font-weight 600；color var(--text) |

### §F  壁纸类大封面卡（`.assist-wallpaper-card`）

| 属性 | 值 |
|------|---|
| 布局 | flex column；cursor pointer |
| 圆角 | var(--r-lg) = 10px |
| 边框 | 1px solid var(--border) |
| 阴影 | var(--sh-sm) |
| 封面高度 | 140px（`.assist-wallpaper-cover`） |
| 信息区内边距 | 10px 12px（`.assist-wallpaper-info`） |
| 底部内边距 | 8px 12px（`.assist-wallpaper-footer`） |

**状态规格**：

| 状态 | 表现 |
|------|------|
| 默认 | border var(--border)；background var(--surface) |
| 悬停 | border-color var(--border-strong)；阴影升 sh-md |
| 选中 `.selected` | border-color var(--accent)；background var(--accent-soft)；box-shadow var(--assist-card-selected-ring) |
| 焦点 | box-shadow 0 0 0 3px var(--accent-ring) |
| 禁用 | 无（辅助 Mod 不禁用卡片） |

**状态文字**：

| 类名 | 颜色 | 字重 |
|------|------|------|
| `.assist-wallpaper-status`（未启用） | var(--assist-status-off) = text-muted | 400 |
| `.assist-wallpaper-status--on`（已启用） | var(--assist-status-on) = accent | 500 |

### §G  紧凑列表行（`.assist-row`）

| 属性 | 值 |
|------|---|
| min-height | 44px |
| padding | 6px 12px |
| gap | var(--sp-2) = 8px |
| border-top | 1px solid var(--border)（首行 none） |
| 悬停 | background var(--surface-2) |
| 焦点 | box-shadow 0 0 0 3px var(--accent-ring) |

| 子类名 | 尺寸/规格 |
|--------|---------|
| `.assist-row-thumb` | 44×44px；r-sm；surface-2 底 |
| `.assist-row-name` | fs-base(13px) / 500；单行截断 |
| `.assist-row-status` | fs-sm(12px)；text-muted |
| `.assist-row-status--on` | color var(--accent) |
| `.assist-row-right` | flex、gap sp-2、flex-none |

### §H  ⋯ 按钮（`.assist-meatball`）

| 状态 | 表现 |
|------|------|
| 默认 | 28×28px；transparent 底；muted 字 |
| 悬停 | surface-2 底；border 边；text 字 |
| 焦点 | box-shadow 0 0 0 3px var(--accent-ring) |
| 打开 `.assist-meatball--open` | accent-soft 底；accent 边；accent 字 |

---

## 10 套配色最容易塌的 3 处

### 1. amber × light：accent-soft 淡底在浅色 surface 上徽章消失

**现象**：amber light 下 `--accent-soft: #fef4dc` 与 `--surface: #f8f9fa` 色差极小，
`.badge-accent` 和壁纸大卡选中态边界几乎不可见。

**避免方法**：
- `.badge-accent` 在 amber light 下 border-color 加厚到 45%：已在 §Z 写入。
- 壁纸大卡 `.assist-wallpaper-card.selected` 改用 `box-shadow: 0 0 0 2px var(--accent)` 加强 ring：已写入。
- 落地方检查：amber light 配色下，大卡选中态必须有可见的强调色边框，不许只靠背景色差。

### 2. violet × dark：焦点环对比度不足（键盘导航失去反馈）

**现象**：`--accent: #9d7bf0` 在 28% 透明度下焦点 ring 在 `--surface: #141618` 上几乎看不到，
无障碍/键盘用户失去焦点提示。

**避免方法**：
- scheme-a 已把 violet dark 的 `--accent-ring` 提高到 40%。
- 本页在 §Z 额外加 `outline: 1px solid var(--accent)` 双层保底（覆盖 dep-row、assist-row、btn、switch、stat-tile、meatball）。
- 落地方不要覆盖 outline: none，否则会丢失第二层保底。

### 3. emerald/cyan × light：badge-success 与 badge-accent 颜色语义混淆

**现象**：emerald/cyan 强调色与 `--success` 色调高度接近，同一行里 `.badge-accent`（分类徽章）
和 `.badge-success`（已就位状态）视觉撞色，用户无法区分"分类"和"状态"。

**避免方法**：
- tokens.css §4 / components.css §0-D 中：这两种强调色下 `badge-success` 通过
  `color-mix(in hsl, success, #80ff00 15%)` 拉偏黄绿向，并加 border 增加层次感。
- 落地方若要加 badge-accent，检查颜色差异是否足够——必要时对 emerald/cyan 配色单独用加粗边框替代纯填色区分。

---

## 设计方对落地方的期望

### 必须原样使用的类（不许改名、不许合并）

| 类名 | 原因 |
|------|------|
| `dep-update-all-btn`（id） | 新手引导第 1 步高亮锚点，改名则引导失效 |
| `dep-row--success` / `dep-row--missing` / `dep-row--optional` | SPEC 状态矩阵 1:1 对应，落地方 viewmodel 直接输出这些修饰类 |
| `assist-wallpaper-card.selected` | 壁纸选中态由 JS 写 `selected` 类，CSS 负责视觉 |
| `assist-meatball--open` | 菜单打开态由 JS 写此类，CSS 负责高亮 |
| `stat-tile--clickable` | 仅下载中格有此类，区别于静态格 |
| `group-body--list` | 覆盖 group-body 的 grid 为块级，紧凑行专用 |
| `badge-success` / `badge-danger` / `badge-muted` | 语义色徽章，落地方直接按状态挑类 |

### 允许落地扩展（可在此基础上增加修饰类）

| 类名 | 允许的扩展方向 |
|------|-------------|
| `.dep-row` | 可加 `dep-row--pending`（下载中行禁用态） |
| `.assist-row` | 可加 `assist-row--disabled`（批量操作禁用） |
| `.assist-wallpaper-card` | 可加 `assist-wallpaper-card--loading`（封面加载中占位动画） |
| `.stat-tile` | 可加 `stat-tile--warn`（如未来需要警告色格） |

### 不要做的事

1. **不要把 group-body 的 grid 覆盖掉**——壁纸大卡子类依赖 minmax(320px,1fr) 自动换列。
2. **不要给 dep-row 加 overflow hidden**——否则左侧 3px 色条（::before 绝对定位）会被截断。
3. **不要把 assist-meatball 换成 btn-ghost**——meatball 有固定尺寸锁，ghost 没有。
4. **不要去掉 switch-track / switch-knob 的 transition**——开关动画是用户感知切换反馈的唯一信号。

---

## 类名清单（按区块）

### 共用（scheme-a 层，本文件亦给出选择器）

```
btn btn-primary btn-secondary btn-sm btn-ghost
card card-head card-body card-badge card-badge--accent
switch switch-track switch-knob
badge badge-accent badge-success badge-danger badge-muted badge-warn
empty-state empty-icon empty-title empty-desc
group-box group-head group-meta group-body group-body--list
menu-popup menu-item menu-item--danger menu-sep
dlg-overlay dlg dlg-title dlg-content dlg-footer
toast-container toast toast--warn
```

### 依赖页专属（dep-*）

```
dep-toolbar
dep-summary
stat-tile stat-tile--clickable
stat-tile-num stat-tile-num--danger stat-tile-num--active stat-tile-num--muted
stat-tile-label
dep-row dep-row--success dep-row--danger dep-row--missing dep-row--optional dep-row--muted
dep-row-info dep-row-name dep-row-version dep-row-note dep-row-right
dep-ref-row
```

### 辅助页专属（assist-*）

```
assist-toolbar assist-toolbar-hint
assist-hint
assist-wallpaper-card  [.selected]  [aria-pressed]
assist-wallpaper-cover assist-wallpaper-info
assist-wallpaper-name
assist-wallpaper-status assist-wallpaper-status--on
assist-wallpaper-footer
assist-row  assist-row-thumb  assist-row-info
assist-row-name  assist-row-status  assist-row-status--on
assist-row-right
assist-meatball assist-meatball--open
```
