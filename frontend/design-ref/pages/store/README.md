<!-- SPDX-License-Identifier: AGPL-3.0-only -->
# 商城页静态稿 README（lane store · 2026-12-11）

> 对应文件：`tokens.css` / `components.css` / `preview.html`  
> 视觉基准：`design-ref/scheme-a/`（冷锻终末地）  
> 结构契约：`SPEC.md`（本目录，冻结）

---

## 一、令牌差异（相对 scheme-a 只加了什么）

| 变量 | 类型 | 说明 |
|------|------|------|
| `--danger-contrast` | 新增语义色 | R18 实心标签 / 危险底色上的前景字色。light: `#ffffff`；dark: `#2a0507`（近黑，压住亮红底） |
| `--cover-ph-a` / `--cover-ph-b` | 新增派生色 | 封面与预览图占位渐变两端，由 `--surface-2` / `--surface` / `--border` color-mix 派生，主题切换自动联动 |
| `--catbar-w` | 新增尺寸令牌 | 分类栏固定宽 `198px`，来自 SPEC 硬约束 |
| `--grid-min` | 新增尺寸令牌 | tile 网格最小列宽 `280px`，来自 SPEC 硬约束 |
| `--thumb-w` / `--thumb-h` | 新增尺寸令牌 | 详情预览图格单元尺寸 `200×112`（16:9），来自 SPEC |

**未重定义任何 scheme-a 已有令牌。** violet × dark 的 `--accent-ring` 提高到 40% 是 scheme-a v2 中已有的写法，本稿直接复用，不再单独修改。

---

## 二、组件规格表

### 分类栏条目（`.cat-item`）

| 属性 | 值 |
|------|---|
| 高度 | 36px |
| 内边距 | 0 var(--sp-3) |
| 字号 | var(--fs-sm) = 12px |
| 默认色 | text-muted |
| 悬停 | surface-2 背景，text 前景 |
| 选中（.active） | accent-soft 背景 · accent 前景 · 600 字重 · 2px 左指示条 border-left: accent |
| 焦点环 | outline: 1px solid var(--accent)，offset -2px（内缩，不影响布局）|
| 条数徽标 | 右对齐，text-muted，min-width 20px |

### 商城 tile（`.tile`）

| 属性 | 值 |
|------|---|
| 根节点 | .card（border/radius/bg/shadow 全继承）|
| 封面 | 16:9，position relative，overflow hidden；占位渐变 cover-ph-a → cover-ph-b |
| 名称 | fs-md / 600 / 2行 -webkit-line-clamp；hover 变 accent |
| 作者·角色 | fs-xs / text-muted / nowrap ellipsis |
| 徽章行 | badge 通用规格，间距 sp-1 |
| 统计行 | fs-xs / text-muted |
| 动作行 | 1px border-top；下载 btn-primary sm；详情 link-text |
| 悬停 | border-color: border-strong；box-shadow: sh-md |

### 封面占位 / R18 徽标 / 模糊覆盖

| 状态 | 表现 |
|------|------|
| 封面未到 | 占位渐变 + 居中「加载中…」文字；高度固定 aspect-ratio 16/9，不塌陷 |
| R18=显示 | 右上角 .badge-r18（danger 底 · danger-contrast 字 · r-sm 圆角），z-index: 2 |
| R18=模糊 | .r18-blur-cover（backdrop-filter: blur(14px)；半透 surface 底）+ 文案「R18 · 点开查看」|
| 已加入下载 | 下载按钮 disabled + 文案「已加入下载」；tile 其余不变 |
| 无文件 | 下载按钮 disabled，仍可进详情 |

### 详情预览图格（`.thumb-cell`，`[data-thumb]`）

| 属性 | 值 |
|------|---|
| 单元尺寸 | 200×112px（16:9）|
| 圆角 | r-md |
| 占位 | 同 tile-cover 占位渐变；占位文字节点是 [data-thumb] 直接子 div（SPEC 契约）|
| 重试入口 | [data-thumb] a + cursor-pointer（SPEC 契约）|
| 悬停 | inset 1px accent 描边 + sh-sm |
| 横滚容器 | .thumb-row，gap: sp-2，overflow-x: auto，thin scrollbar |

### 信息键值行（`.info-grid`）

| 属性 | 值 |
|------|---|
| 布局 | grid 2列，key 100px，val 1fr |
| 字号 | fs-sm |
| key 颜色 | text-muted / 500 |
| val 颜色 | text |

### 灯箱（`.lightbox`，`.z-50`）

| 属性 | 值 |
|------|---|
| 层级 | z-index: 50 → `.z-50`（SPEC 契约）|
| 遮罩 | overlay-mask，position fixed inset 0 |
| 大图 | max 90vw × 85vh；r-lg；sh-lg |
| 取不回来 | .lightbox-fail（surface 底 · border 框 · 中文说明）|
| 关闭 | 点遮罩任意处（cursor: zoom-out；大图本身 cursor: default 阻止冒泡）|

### 空态变体

| 场景 | 标题文案 | 动作 |
|------|---------|------|
| 搜索无结果 | 没有匹配的 Mod | 「清空搜索」btn-secondary |
| 筛选无结果 | 这个分类下还没有 Mod | 「回到全部」btn-secondary |
| 真空 | 商城还没读到内容 | 「刷新索引」btn-primary |

### 分隔线与状态行

- `.divider`：1px solid border，margin sp-3 0  
- `.status-row`：flex + wrap；fs-xs（text-xs 契约）；mt-2 契约；padding sp-2 sp-4；border-top 1px border

---

## 三、10 套配色下本页最容易塌的 3 处

### ① amber × light：分类选中态淡底看不清

**现象**：amber 浅色 `--accent-soft: #fef4dc` 在 `--surface: #f8f9fa` 底上对比度极低，
`.cat-item.active` 的背景几乎不可见；tile 名称 hover 颜色与普通文字难以区分。

**对策（已在 CSS 里实现）**：
- `.cat-item.active` 有 `border-left: 2px solid var(--accent)`，选中用左侧实心指示条而不靠底色变化。
- `.badge-accent` 加了 `border: 1px solid color-mix(in srgb, var(--accent) 25%, transparent)`，徽章不靠底色差异，靠描边。
- **落地提示**：如仍不满意，可在 amber × light 下把 `.cat-item.active` 的 `background` 换成 `color-mix(in srgb, var(--accent) 12%, var(--surface-2))`。

### ② violet × dark：焦点环可见度不足

**现象**：`--accent: #9d7bf0` 在 `--surface: #141618` 上 28% 透明焦点环几乎消失，键盘导航无视觉反馈。

**对策（scheme-a v2 已有，本稿延用）**：
- `[data-theme="dark"][data-theme-accent="violet"]` 中 `--accent-ring: color-mix(in srgb, var(--accent) 40%, transparent)`（从 28% 提到 40%）。
- `.back-btn / .cat-item` 的 `:focus-visible` 额外加 `outline: 1px solid var(--accent)`，双层保底。
- **落地提示**：确保所有 `:focus-visible` 同时有 `box-shadow: 0 0 0 3px var(--accent-ring)` 和 `outline: 1px solid var(--accent)` 两行。

### ③ 封面白底截图在浅色卡片上边界消失

**现象**：Mod 封面图本身是白底截图，在浅色主题的 `--surface: #f8f9fa` 卡片里看不到封面的边界，整体糊成一片白。

**对策（已在 CSS 里实现）**：
- `.tile-cover / .thumb-cell` 有 `box-shadow: inset 0 0 0 1px var(--border)` 内描边。
- 占位渐变 `--cover-ph-a` 是 `surface-2` 与 `border` 的混合色，始终比 `surface` 深一档。
- **落地提示**：这条对策在浅色所有强调色下都生效（inset 描边不依赖 accent）；如封面图本身就是白色且不加载，占位渐变确保能看到块的存在。

> **附加提醒（R18 标签在各强调色下）**：`.badge-r18` 用 `--danger` 底色而非 `--accent`，5 种强调色下 danger 语义独立不撞色；但 emerald × light 下 success 绿和 danger 红的饱和度都较高，统计行里同时出现大量绿色已安装标 + 红色 R18 标时注意视觉噪声。对策：R18 标签在统计行中优先展示，不与 success badge 并排。

---

## 四、与 SPEC 的偏差（零偏差声明）

本设计稿与 SPEC.md 对照确认如下——所有区块顺序、锚点、结构契约均照 SPEC 执行：

| 检查项 | 状态 |
|--------|------|
| 区块顺序 A/B/C/D-J 固定不新增 | ✓ |
| 分类栏 198px 固定宽 | ✓ |
| tile 网格最小列宽 280px | ✓ |
| 锚点 `id="store-browse-box"` | ✓（preview.html 里有）|
| `data-thumb` / `data-thumb-tiny` 属性 | ✓（preview.html 里所有封面节点都带）|
| 占位块是 `[data-thumb]` 的直接子 div | ✓ |
| 重试入口 `[data-thumb] a` + `cursor-pointer` | ✓ |
| R18 三档恰好 3 个 button；选中带 `btn-primary` | ✓ |
| 工具栏按钮顺序（搜索→R18×3→索引更新→一键更新）| ✓ |
| 状态行 `.text-xs.mt-2` | ✓ |
| 灯箱根节点 `.z-50` | ✓ |
| 详情里第一个 button 是「返回商城」，文案含「返回」 | ✓ |
| `.card [data-thumb]` 能选中 tile 封面 | ✓（tile 根节点有 .card）|
| 一键更新带 `btn-primary`，索引更新不低于次要可见 | ✓ |
| 下载不降级进二级菜单 | ✓ |
| 详情是页内视图，不是弹窗 | ✓ |
| 分类栏不做成抽屉 | ✓ |

**无偏差。**
