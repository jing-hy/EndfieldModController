<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# 启动页设计规格

> 冻结：2026-12-11 · 对应 SPEC 第二基准轮（lane launch）

---

## 组件规格表

### 状态行（.launch-status）

| 属性 | 值 |
|------|---|
| padding | 12px 16px |
| border-bottom | 1px solid var(--border) |
| gap（竖向） | 4px |
| .launch-status-heading 字号 | var(--fs-base) = 13px |
| .launch-status-heading 字重 | 600 |
| .launch-status-sub 字号 | var(--fs-sm) = 12px |
| .launch-status-sub 颜色 | var(--text-muted) |

**变体颜色（heading）**：

| 状态修饰类 | heading 颜色 |
|-----------|-------------|
| `--ready` | var(--success) |
| `--running` | var(--accent) |
| `--failed` | var(--danger) |
| `--live` | var(--accent) |
| `--waiting` | var(--text-muted) |
| 默认（无修饰） | var(--text) |

---

### 主操作按钮行（.launch-action-row）

| 属性 | 值 |
|------|---|
| padding | 12px 16px |
| gap | 8px |
| border-bottom | 1px solid var(--border) |
| `--single` 时 #oneclick-launch-btn | flex:1（满宽） |
| `--dual` 时双按钮 | 各 flex:1（各占一半） |
| 按钮高度 | 36px |
| 按钮字号 | var(--fs-md) = 14px |
| 一键启动字重 | 700 |
| 热重载字重 | 600 |
| 一键启动变体 | btn-primary |
| 热重载变体 | btn-secondary |
| 禁用态透明度 | 0.4（继承 .btn:disabled） |
| 焦点环 | box-shadow 0 0 0 3px var(--accent-ring) |

---

### 启动阶段行（.launch-stage）

| 属性 | 值 |
|------|---|
| padding | 8px 16px |
| gap | 8px |
| border-bottom | 1px solid var(--border) |
| min-height | 32px |
| 字号 | var(--fs-sm) = 12px |
| 颜色 | var(--stage-text) = var(--text-muted) |
| 图标尺寸 | 14×14px |
| 图标颜色 | var(--accent) @ 75% 透明度 |
| 旋转动画 | lc-spin 0.75s linear infinite |
| 出现条件 | state === running && launch_stage.text 有值 |

---

### 总闸强调行（.switch-row--gate）

| 属性 | 值 |
|------|---|
| 左边框 | 3px solid var(--gate-off-border) = var(--warn) |
| 背景 | var(--gate-off-bg) = color-mix(warn 8~10%) |
| 圆角 | 0 var(--r-md) var(--r-md) 0（左侧切掉，贴容器边） |
| 悬停背景 | color-mix(warn 14%, transparent) |
| ⚠ 图标 | .gate-warn-icon，颜色 var(--warn)，字体大小 var(--fs-md) |
| 位置 | 注入开关卡第一行（顺序冻结） |
| 语义 | 警告色而非危险色（⚠ 不是 ✕；禁用 ≠ 崩溃） |

**与普通开关行的视觉区别**：
- 左边框 3px，突出"总闸"地位
- 淡底色而非 surface-2，始终可见（哪怕深色主题下）
- ⚠ 图标强化语义

---

### 被锁开关行（.switch-row--locked）

| 属性 | 值 |
|------|---|
| opacity | var(--lock-row-opacity) = 0.45（dark） / 0.45（light） |
| cursor | not-allowed |
| pointer-events | none（整行不响应点击） |
| toggle input | disabled（无法 Tab 聚焦） |
| 副标题内容 | 换成锁因说明（由脚本注入） |

---

### 开关处理中态（.switch-row--pending）

| 属性 | 值 |
|------|---|
| toggle-track 透明度 | 0.55 |
| cursor（toggle） | wait |
| toggle input pointer-events | none（连点无效） |
| aria-busy | true（无障碍标记） |

---

### 诊断工具行（.tools-row）

| 属性 | 值 |
|------|---|
| padding | 12px 16px |
| gap | 8px |
| flex-wrap | wrap（屏宽不足时换行） |
| 按钮变体 | btn-secondary |
| 顺序（冻结） | 乳摇管理器 / Poser / 检查修复 / 检查注入 |
| 渲染 API 标签 | 右对齐（tools-row-spacer flex:1 推到右边） |

---

### 渲染 API 警告标签（.render-api-badge）

| 属性 | 值 |
|------|---|
| 字号 | var(--fs-xs) = 11px |
| 字重 | 600 |
| padding | 2px 8px |
| border-radius | var(--r-sm) = 4px |
| 颜色 | var(--render-api-warn-text) = var(--warn) |
| 背景 | var(--render-api-warn-bg) = color-mix(warn 10~12%) |
| 边框 | 1px solid var(--render-api-warn-border) = color-mix(warn 30~35%) |
| 出现条件 | 能读到上次渲染 API 且为 Vulkan / D3D12 |
| 语义 | 警告色（服装 Mod 不生效最常由此而来；非错误） |

---

### 日志卡头（.log-card-head）

| 属性 | 值 |
|------|---|
| padding | 10px 16px |
| gap | 12px |
| border-bottom | 1px solid var(--border) |
| min-height | 44px |
| 标题字号/字重 | var(--fs-lg)/650 |
| 状态文字字号 | var(--fs-sm) = 12px |
| 状态文字·跟随中 | 颜色 var(--accent) |
| 状态文字·已停止 | 颜色 var(--text-muted) |
| 清空按钮 | btn-secondary btn-sm（高 28px） |

---

### 日志框（.log-box）

| 属性 | 值 |
|------|---|
| font-family | var(--font-mono) |
| font-size | 12px |
| line-height | 1.65 |
| background | var(--log-bg)（深色 #070a0e / 浅色 #f0f2f5） |
| color（默认） | var(--log-text)（深色 #b8c8de / 浅色 #2a3340） |
| border-radius | var(--r-lg) = 10px |
| padding | 10px 14px |
| height | clamp(240px, 36vh, 420px) |
| overflow-y | auto |

**日志行颜色类**：

| 类名 | 触发关键词 | 颜色令牌 |
|------|-----------|---------|
| .log-line--error | 失败 / 错误 / Error | var(--log-line-error) = var(--danger) |
| .log-line--warn | 警告 / 缺失 / warn | var(--log-line-warn) = var(--warn) |
| .log-line--success | 已 / 完成 / 就绪 | var(--log-line-success) = var(--success) |
| .log-line--active | 正在 / … | var(--log-line-active) = var(--accent) |
| （无类） | 其余常规 | var(--log-line-normal) = var(--log-text) |

> 只改 color，不改背景——避免长时间盯着看时因背景闪烁而疲劳。

---

### 日志空态（.log-empty）

| 属性 | 值 |
|------|---|
| height | clamp(240px, 36vh, 420px)（与 log-box 等高，防卡片高度跳变） |
| background | var(--log-bg)（与日志框同底，区域边界连贯） |
| border-radius | var(--r-lg) |
| padding | 20px 16px |
| gap | 8px |
| 图标尺寸 | 24px，opacity 0.5，颜色 var(--text-muted) |
| 主文字 | var(--fs-sm)/600/var(--text) |
| 副文字 | var(--fs-sm)/var(--text-muted)/line-height 1.6 |

---

## 状态矩阵覆盖情况（preview.html）

preview.html 通过顶部控制条暴露以下可切换状态，**覆盖 SPEC 三 · 状态矩阵全部 10 条**：

| 控制维度 | 可选值 | 覆盖 SPEC 状态 |
|---------|--------|---------------|
| 状态 | 等待状态 / 就绪 / 启动中 / 热重载中 / 游戏在跑 / 启动失败 | 等待状态、就绪、启动中、热重载中、游戏在跑、启动失败 |
| 版本 | 完整 / 轻量 | 轻量版（lite：仅 5 行） |
| 总闸 | 关 / 开 | 开关被锁（总闸开着 + ReShade 依赖行） |
| 处理中 | 无 / SBM 行 | 开关处理中（pending 态） |
| 日志 | 有 / 空 | 空日志、有内容日志 |
| 渲染 API | Vulkan / 隐藏 | 渲染 API 警告可见 / 不可见 |
| 文案 | 中文 / English | 英文等长不破版验证 |
| 底色 × 强调色 | dark/light × blue/amber/cyan/violet/emerald | 10 套配色验证 |

---

## 10 套配色下本页最容易塌的 3 处与避免方法

### 1. 总闸强调行在 amber × light 下淡底几乎消失

**现象**：amber 浅色下 `--warn: #b86500` 对应的 `color-mix(warn 8%, transparent)` 底色
落在 `--surface: #f8f9fa` 上时，警告淡底与卡片背景几乎同色，
总闸行的视觉区别优势大幅削减。

**避免方法**：
- `--gate-off-bg` 使用的混合比例在浅色下调至 10%（深色 12%），
  比普通 warn 徽章背景浓一档，保证可感知差异。
- 若将来 amber 浅色下问题仍显著，可在
  `[data-theme="light"][data-theme-accent="amber"] .switch-row--gate`
  中追加 `border: 1px solid color-mix(in srgb, var(--warn) 40%, transparent)`，
  用外框补偿底色不足。

---

### 2. 进行中日志行（log-line--active）在 amber / emerald 下与 warn / success 行视觉撞色

**现象**：
- amber 配色下，`--log-line-active = var(--accent) = #c47f00/f0a832`，
  与 `--log-line-warn = var(--warn)` 在 amber 主题下共享相近色相，
  导致「进行中」行与「警告」行难以区分。
- emerald 配色下，`--log-line-active = var(--accent) ≈ 绿色`，
  与 `--log-line-success = var(--success) ≈ 绿色` 色相相近。

**避免方法**：
- 日志行着色只改 color、不改背景，依靠明度而非色相区分：
  amber 下 warn 比 active 更亮更饱和（`#f5a623` vs `#f0a832` 区分度仍有），
  emerald 下 success 比 active 偏黄绿，仍可区分。
- 落地方若觉得区分度不够，可在日志行前面加两字符前缀：
  `[E]`/`[W]`/`[OK]`/`[…]`，让颜色成为第二信道而非唯一信道。
  这不改 SPEC 语义，属于「强化表达」而不是「新增入口」。

---

### 3. 一键启动按钮在 violet × light 下焦点环对比度不足（键盘用户）

**现象**：violet 浅色下 `--accent: #6d3dcc`，
`--accent-ring: color-mix(in srgb, #6d3dcc 28%, transparent)`
在 `--surface: #f8f9fa` 上只产生极淡的紫色光晕，
键盘 Tab 导航时焦点落点几乎不可见（WCAG 2.1 失焦点对比度）。

**避免方法**：
- scheme-a/tokens.css 对 `[data-theme="dark"][data-theme-accent="violet"]` 已将
  accent-ring 提升到 40%；浅色 violet 同样应追加：
  `[data-theme="light"][data-theme-accent="violet"] { --accent-ring: color-mix(in srgb, var(--accent) 36%, transparent); }`
  这一行写在 tokens.css（非本页补充令牌），修改位置在 `frontend/src/styles/tokens.css`。
- 应急：在主按钮 `.btn:focus-visible` 上叠加
  `outline: 1px solid var(--accent)`，双层保底（ring + outline）。

---

## 落地方注意事项

1. **按钮 id 必须保留**：`#oneclick-launch-btn` 是新手引导第三步的高亮落点，
   `#hot-reload-btn` 是游戏在跑时才渲染的按钮；id 改名会让引导失效。

2. **总闸行与被锁行的 CSS 顺序**：`.switch-row--gate` 要写在 `.switch-row:hover` 之后，
   因为 gate 行有自己的悬停色，需要覆盖通用悬停规则；
   被锁行（`.switch-row--locked`）同理要写在最后，使 `opacity` 和 `pointer-events:none` 优先级最高。

3. **日志空态高度固定与 log-box 等高**：两者都用 `clamp(240px,36vh,420px)`，
   确保切换「有日志/无日志」时卡片总高度不跳变；
   如果后续调整日志框高度，空态高度必须同步修改。

---

## 落地补充类（2026-12-12 返工落地登记）

`components.css` 里没定义、但 `preview.html` 的 DOM / 内联样式里确实用到的两条。
落地照 preview 逐字使用（样式同样逐字进 `frontend/src/styles/pages/launch.css`）：

| 类名 | 出处 | 为什么必须用它 |
| --- | --- | --- |
| `toggle-knob` | preview.html 开关行脚本里的 `<div class="toggle-knob">`；样式在共享 `styles/components.css` | 本文件只补了 `.switch-row--pending .toggle-track` 这类覆盖规则，开关本体（`.toggle` / `-track` / `-knob`）来自主组件库，落地必须沿用同一份结构 |
| `switch-divider` | preview.html 内联样式「开关行之间的分隔线」 | 行间 1px 分隔线只有 preview 里有这条规则，components.css 漏了；不落地则 8 行粘成一片 |

### 与 design-ref 的已知差异（落地时无法一致，理由在右）

| 差异 | 理由 |
| --- | --- |
| 注入开关卡头没有「8 项 / 5 项」计数徽章 | 要加就得新增一条计数文案（中文「N 项」/ 英文「N items」），而 SPEC ② 的卡头只写了「标题」。**加不加请维护者定**：一行 `card-badge` + 一条 i18n 即可。 |
| 状态行标题 / 副标题、日志状态文字的**字面**与 preview 不同 | 这些文案来自 `domain/launch.ts`（已冻结且有用例）；落地不许改文案，结构与类名一致。 |
| 渲染 API 标签在窄宽下会换到第二行 | 标签宽度随 domain 给的文案长度变（本机文案比 preview 长），`.tools-row` 是 `flex-wrap: wrap`，属设计稿既定行为。 |
| 卡片竖向间距 16px（`space-y-4`）而非 20px（`.stack`） | `stack` 不在本页 components.css 里，且它由外壳 `App.vue` 的 `.page-inner stack` 统一提供；其它页面也是 `space-y-4`，本页不单独破例。 |
