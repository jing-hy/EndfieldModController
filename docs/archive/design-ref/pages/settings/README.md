# 设置页设计稿 — 冷锻终末地

> 基准 Scheme A；仅新增设置页所需组件，不重定义已有令牌。
> 对应 SPEC：`frontend/design-ref/pages/settings/SPEC.md`（冻结于 2026-12-11）

---

## 文件清单

| 文件 | 说明 |
|------|------|
| `preview.html` | 单文件离线静态稿，覆盖全部状态矩阵；顶部控制栏切换底色/强调色/视图/版本/状态 |
| `tokens.css` | 新增令牌（浮窗尺寸、路径行、镜像源、探针日志、结果弹窗、线路状态、10 套配色） |
| `components.css` | 新增组件类（浮窗外壳、左栏导航、分组头、路径行、镜像列表、线路徽章、探针组、维护状态行、危险块、环境格、主题按钮组、背景预览、滑杆、复选框行、说明页） |

---

## 令牌差异（相对 scheme-a）

### 新增变量

| 变量 | 说明 |
|------|------|
| `--settings-max-w / --settings-max-h` | 浮窗最大尺寸 880×640 |
| `--settings-nav-w` | 左栏宽度 188px |
| `--settings-z` | 浮窗 z-index = 40（低于 DialogHost z-50） |
| `--settings-enter-dur` | 入场动画时长 160ms |
| `--path-value-color` | 路径行等宽字体颜色（`text-muted`）|
| `--path-readonly-bg` | 只读路径底色（`surface-2`）|
| `--path-error-color` | 路径行错误色（`danger`）|
| `--mirror-selected-bg/border` | 镜像源选中态（`accent-soft` / `accent`）|
| `--mirror-dot-size` | 选中点大小 8px |
| `--probe-log-min-h / --probe-log-max-h` | 探针日志框高度范围 180~320px |
| `--result-dlg-max-w / --result-dlg-max-h` | 结果弹窗最大尺寸 580×480 |
| `--line-blocked/ok/available/untested-bg/text` | 线路状态徽章色组（6 组）|

### 不重定义

scheme-a 已有的 `--bg`、`--surface`、`--accent`、`--danger`、`--success`、`--warn`、`--log-bg`、`--log-text`、字号/间距/圆角/阴影/层级全部保持原值，不改写。

---

## 新增组件规格

### 浮窗外壳（`.settings-overlay`）

| 属性 | 值 |
|------|---|
| position | fixed inset 0 |
| backdrop-filter | blur(4px) |
| z-index | var(--settings-z) = 40，低于 DialogHost z-50 |
| 入场动画 | fade-in + slide-up 160ms；prefers-reduced-motion 下关闭 |
| 浮窗尺寸 | min(880px, 92vw) × min(640px, 88vh) |

### 左栏导航项（`.settings-nav-item`）

| 状态 | 表现 |
|------|------|
| 默认 | color: text-muted，background: transparent |
| 悬停 | background: surface，color: text |
| 当前 | background: accent-soft，color: accent，font-weight: 600 |
| 焦点 | box-shadow 0 0 0 3px accent-ring |

高度 36px；padding 0 12px；圆角 r-md；图标 16px；gap 8px

### 路径行（`.path-row`）

grid-template-columns: 160px 1fr；行间距 8px；相邻行以 1px border 分隔

| 子元素 | 规格 |
|--------|------|
| `.path-label` | fs-sm / 500 / text-muted |
| `.path-value` | font-mono fs-sm / text-muted；overflow: ellipsis |
| `.path-readonly` | surface-2 底 + border + r-sm + padding 3px 8px |
| `.path-error-hint` | fs-xs / danger；行内错误提示 |
| `.path-warn-hint` | fs-xs / warn；目录不一致警告 |
| 禁用态（`.disabled`）| field + btn opacity 0.4，pointer-events none |

### 镜像源单选列表（`.mirror-item`）

min-height 44px；padding 10px 12px；border-radius r-md；间距 2px

| 状态 | 表现 |
|------|------|
| 默认 | background: surface-2，border: transparent |
| 悬停 | accent-soft 60% 混合；border: border |
| 选中 | background: mirror-selected-bg (accent-soft)；border: accent；dot 变 accent |
| 焦点 | accent-ring 3px |

### 探针日志框（`.probe-log`）

继承 `.log-box`；min-height 180px；max-height 320px；fs-sm；user-select: text

| 状态 | 显示 |
|------|------|
| 空 | `.probe-hint`（斜体 text-muted）|
| 进行中 | 文字「正在查询 <method> …」；按钮全部 disabled |
| 失败 | 文字「查询失败：<message>」（日志框是唯一出口） |

### 结果弹窗（`.result-dlg`）

max-width 580px；max-height 480px；flex 布局（title + 滚动 body + footer）；body 内 `.result-mono` 等宽可选中可滚动

### 维护状态行（`.maint-status-row`）

grid + 相邻行 1px border；名列 min-width 140px；值列等宽 fs-sm

### 主题按钮组（`.theme-btn-group`）

inline-flex；相邻按钮共享 1px 分隔线；active 态 accent-soft + accent；高度 32px

### 危险/警告侧边框块

| 类 | 侧边框色 | 背景 |
|----|----------|------|
| `.block-warning` | warn | warn 8% |
| `.block-danger` | danger | danger 8% |

---

## 状态矩阵覆盖情况

preview.html 顶部控制栏提供以下切换：

| 维度 | 选项 |
|------|------|
| 底色 | 深色 / 浅色 |
| 强调色 | 蓝 / 琥珀 / 青蓝 / 紫罗兰 / 翡翠 |
| 视图 | 设置 / 说明 |
| 版本 | 完整版 / 轻量版（隐藏/显示 ReShade/DLSS5/第一人称相关行） |
| 维护操作 | 正常 / 进行中（按钮禁用 + 进度 toast）/ 失败（danger toast）|
| 下载镜像 | 已加载 / 加载中 / 失败 |

页面内静态示例覆盖：
- 路径行错误态（Mod 备份目录非法）
- 路径行警告态（程序目录不一致）
- 路径行禁用态（XXMI Launcher 内置运行时开启时）
- 官方基线三种状态（未读取 / 缺失 / 就绪）
- 镜像源三种状态（加载中 / 失败 / 有镜像）
- 线路有记录 / 无记录两种状态
- 探针空态 / 进行中 / 失败（点按钮后模拟 800ms 延迟返回）
- 背景图已设 / 未设状态
- 维护进行中卡片（单独展示 disabled 按钮 + 进度 toast）
- 结果弹窗（点「还原游戏本体」或「一键检测全部」触发）
- 说明页警告侧边框块（「注意」卡）

---

## 10 套配色最容易塌的 3 处

### 1. amber × light：镜像源选中行几乎看不出

**现象**：`--accent-soft: #fef4dc` 在浅色底 `--surface-2: #eceef1` 上对比度仅约 1.2:1，
镜像源选中行的 `mirror-selected-bg` 与未选中行背景几乎无法区分。

**避免方法**：  
- 选中行额外加 `border-color: var(--accent)`（已在 `.mirror-item.selected` 实现）  
- amber light 下 `mirror-item.selected` 追加 `box-shadow: inset 0 0 0 1px var(--accent)` 加强外廓  
- 选中实心点从 amber 底色面扣出，保持视觉锚点

---

### 2. violet × dark：左栏激活项文字对比度偏低

**现象**：`--accent: #9d7bf0` 在 `--accent-soft: #1c1136` 上可读性尚可，但当强调色同时出现在
左栏激活项文字、开关轨道、按钮上时，三处饱和度相同会造成「全紫一片」的视觉噪声，
焦点环因使用 40% 透明度已改善，但激活项字重仍需 600 才能与普通项区分。

**避免方法**：  
- 已将 violet dark 的 `--accent-ring` 调至 40% 透明度（scheme-a 是 28%）  
- 左栏激活项 `.settings-nav-item.active` 保持 `font-weight: 600`（已实现）  
- 激活态额外加 `outline: 1px solid var(--accent)`（作为备选双层焦点保底）

---

### 3. emerald / cyan × light：badge-success 与强调色语义撞色

**现象**：emerald 和 cyan 的 `--accent` 都在绿色/青色色域，而 `--success: #0a7a46` 也是绿色，
维护卡「就绪」徽章（badge-success）和左栏激活项/开关（accent）同时在屏幕上时，
用户难以区分「强调交互色」和「状态成功色」。

**避免方法**：  
- emerald/cyan light 下 `.badge-success` 叠加 `color-mix(in srgb, #80ff00 15%, …)` 偏移色相（已在令牌中实现）  
- badge-success 额外加 `outline: 1px solid` 轮廓线（已在 tokens.css 中实现）  
- 长期方案：emerald/cyan 配色下 badge-success 改用图标（✓）代替纯填色区分


---

## 落地补充类（2026-12-12 返工记录）

落地方（设置页 / 设置浮窗 / 说明层）**没有新增任何类名**：模板只使用本设计稿 components.css
定义的类 + 共享组件库类（btn/card/field/badge/switch/switch-row…）+ 已入库的布局工具类。

### 落地补充规则（不新增类名，改的是"设计稿写在行内 style 的等价物"）

| 规则 | 出处 |
| --- | --- |
| `.settings-nav-footer .settings-nav-item { width: 100% }` | preview.html 给 `.settings-nav-item` 的 `width: calc(100% - var(--sp-2))`（底部「说明」按钮在非 flex 父容器里需要它才撑满） |
| `.settings-content > section > .card { margin-bottom: var(--sp-3) }` | preview.html 每张卡的行内 `style="margin-bottom: var(--sp-3)"` |
| `button.mirror-item { width:100%; text-align:left; font-family: var(--font-sans) }` | 设计稿的 `.mirror-item` 是 `div`；落地改用 `button` 保住键盘可达（Enter / 空格），把 button 的默认值复位 |
| `.bg-thumb > img { width:100%; height:100%; object-fit:cover }` | 背景缩略图要放真图；设计稿的 `.bg-thumb` 是空槽 |
| `.settings-content hr { … }` | preview.html 的 `.divider`；落地用 `<hr>` 表达分隔线 |
| `.probe-log { background/color/font-family/border-radius/padding/overflow/white-space/word-break }` | 设计稿注释写明 `.probe-log` 「extends .log-box」，但 `.log-box` 是共享层类、不在本页设计类表里（判据也不算），所以把它那几条基础声明等价落在 `.probe-log` 上 |
| `.about-card pre / code / kbd / a / b { … }` | 说明层里的行内代码 / 快捷键 / 链接（设计稿预览里是行内 style 与共享 `.kbd` 类）；落地改用元素选择器，不新增类名 |

卡内块间距按设计稿 `stack-2 / stack-3` / `.flex-row` 的值，以行内 `var(--sp-*)` 写在模板上
（这几个工具类不在本页设计类表内）。

### 未落地的设计类（4 个，判据里仍算"未用"）

| 类 | 为什么不落地 |
| --- | --- |
| `.result-dlg` / `.result-dlg-body` | 结果弹窗的宿主是全局 DialogHost（`.card` + `.dlg-body`），不在本页作用域；本页改用它们就等于改「维护操作结果怎么弹」这条既有交互 |
| `.toast-success` / `.toast-danger` | 提示的宿主是全局 ToastHost；本页不内联 toast。（`.toast-progress` 已用：探针查询中挂在日志框上表达"进行中"） |

### 设计稿预览稿自身的一处漏写（供设计方修）

`preview.html` 的内联样式**没有** `.settings-nav-icon { width:16px; height:16px }`（components.css 里有），
所以直接打开预览稿时左栏图标是 svg 原始尺寸（巨大方块）。落地按 components.css 走 16px，
因此"预览稿截图 vs 落地截图"在左栏图标上会不一致 —— 那是预览稿的问题，不是落地偏差。
