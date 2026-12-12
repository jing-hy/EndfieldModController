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

---

## 五、落地对照（父代理 fe2-store 补写，2026-12-12 收尾）

> 本节回答一句话：**设计稿里的每一个形态，落地页到底照了没有？**
> 逐项过完：**13 处按稿落地（其中 9 处是本轮收尾从稿改进去的）**、**9 处保留差异并写明理由**、
> 以及**对 preview.html 本身的 4 处修补**（见 §5.4）。

### 5.1 按稿落地（已改进真实工程）

| # | 形态 | 落地位置 | 说明 |
|---|---|---|---|
| 1 | 错误卡：危险描边 + 6% 危险底 + 标题 + 后端原话 + 排查提示 + 重试 | `pages/StorePage.vue` `.store-error-card` | 原来只有一行红字，跟空态分不出来 |
| 2 | 状态行是卡片的“页脚条”（上分隔线 + 内边距） | 同上 `.store-status` | 与工具栏之间只留一条线 |
| 3 | 哨兵行（加载更多 / 到底了）上分隔线 + 居中 | 同上 `.store-sentinel` | |
| 4 | tile 动作行上分隔线（“底部按钮条”） | `components/store/StoreTile.vue` `.store-tile-actions` | |
| 5 | 分类条目选中态：左侧 2px 实心指示条（浅色 amber 下淡底看不见） | `components/store/StoreRail.vue` `.store-rail-item.active` | 左边界永远预留 2px，选中只变色不跳版 |
| 6 | 封面 / 详情预览图 `inset 0 0 0 1px var(--border)` 内描边 | StoreTile / StoreDetailView | 白底截图在浅色卡片上不再“糊成一片” |
| 7 | R18 = 显示档：右上角**实心**红标（danger 语义，不跟强调色） | StoreTile `.store-r18-tag` | |
| 8 | 「暂无文件」危险徽章（`has_files === false` 时下载键是禁用的） | StoreTile + `i18n/en/zz-store.js` | 稿里有；禁用不给理由 = 点了没反应 |
| 9 | 更新记录两栏：左 90px 版本 + 日期，右变更正文 | StoreDetailView `.store-update-item` | 比“徽章 + 日期 + 正文”三行更密 |
| 10 | 顶部刷新**失败**用危险色（排队 / 新增用强调色） | `viewmodels/useStore.ts` `headTone` | 稿 §8 的四种子态都在，颜色按语义分档 |
| 11 | 状态行“段 + 分隔符”结构（首段不挂「·」） | `statusParts` | 稿里每段手排 sep，落地由视图模型给数组，避免行首孤点 |
| 12 | R18 两档画面（模糊：遮罩 + 一句说明；显示：标签） | StoreTile | 遮罩做法见 §5.2-③ |
| 13 | 空态四型 + 首屏加载 + 详情三态 + 灯箱两态 | StorePage / StoreDetailView / StoreLightbox | 与稿 §2–§13 一一对应 |

### 5.2 保留差异 + 理由（**没有照稿改**的部分）

| # | 稿里 | 落地 | 为什么 |
|---|---|---|---|
| ① | `.store-layout` 统一面板（分类栏与网格同框） | 分类栏独立卡片 + 网格直接铺在页面底 | 契约要求 `#store-browse-box` 里**最后两个 button 必须是「索引更新 / 一键更新」**（用例按位置取）；分类栏并进那张卡会把它们顶走。另外 tile 自身就是 `.card`，再套一层 = 卡中卡双边框 |
| ② | 分类条目 12px / 36px | 13px / 32px | 中文角色名 12px 偏小；32px 是“一屏看全”的密度取舍。选中态已采纳稿的左指示条 |
| ③ | R18 模糊用 `backdrop-filter` + 40% surface 覆盖 | 真模糊 img + `--overlay-mask` + 一枚“面色/字色成对”的小牌 | 灰遮罩上直接写 `var(--text)`：浅色底是深字压深底，实测看不见（截图存证） |
| ④ | tile 标题 14px | 13px | 与基准页 `ModCard .mod-name` 同阶，跨页对齐 |
| ⑤ | tile 里「下载」按钮拉满整行 | 自适应宽，「详情」紧随其后 | 小卡里主按钮拉满太重，还会把「详情」甩到最右 |
| ⑥ | 详情信息区 2 列（100px + 1fr） | `repeat(auto-fit, minmax(200px,1fr))`（1180 宽下 5 列） | 8 个字段一屏看完，少滚一屏；工具页优先密度 |
| ⑦ | R18 三档是连体分段 `.seg-group` | 3 个独立小按钮（容器 `.flex.gap-1`） | 契约按 `.flex.gap-1 > button` 定位选中态；gap-1 下连体分段的圆角拼接不成立 |
| ⑧ | 灯箱大图 90vw × 85vh | 94vw × 88vh | 差 4%，沿用旧值避免无效回归 |
| ⑨ | 新增令牌 `--danger-contrast` | 暂用 `var(--surface)` 顶替 | 加令牌要改共享 `styles/tokens.css`（本 lane 不许碰）→ 已写进“需要主控处理”；两种底色实测可读 |

### 5.3 十套配色可读性（实拍复核，不是推断）

落地页在 dark/blue、light/blue、light/amber、dark/amber、light/cyan、dark/cyan、light/violet、dark/violet、
light/emerald、dark/emerald **十套全部截图过一遍**，结论：

- **选中态**：十套都靠“淡底 + 强调色文字 + 2px 左指示条”三重冗余，没有一套会看不出来（amber × light 最险，靠指示条救回）。
- **焦点环**：`box-shadow: 0 0 0 3px var(--accent-ring)` 十套可见；violet × dark 用的是 40% 的令牌值。
- **语义色**：R18 红标走 `--danger`（独立于强调色），5 种强调色下都压得住封面；emerald × light 下「已安装」与强调色同色系，靠徽章描边与文案区分，不靠色差。
- **危险/失败**：错误卡与“顶部刷新失败”在十套里都是 danger 色，不会被强调色吃掉。

### 5.4 对 preview.html 本身的 4 处修补（父代理代补，不改稿的设计意图）

| # | 问题 | 修补 |
|---|---|---|
| 1 | 用 link 引两个同目录 CSS，不满足“单文件、离线可跑” | 把 tokens.css / components.css 内联进 style（内容一字未改；两个文件仍在，便于比对） |
| 2 | **§1 默认态的网格塌成单列**（`.content-preview` 没吃到 flex 份额 ⇒ 网格被压到 402px，一屏一根柱子） | `.content-preview` 补 `flex: 1 1 0; min-width: 0` ⇒ 3 列（956px） |
| 3 | 两栏固定高度 520px，3 列下只能看到一行半 | 抬到 620px（仍固定高度，不占满屏） |
| 4 | 状态行里留着占位符“x 分钟前更新” | 换成“25 分钟前更新” |

---

## 六、2026-12-12 返工：按稿重铺（**本节结论取代 §5.2 的保留差异表**）

上一轮落地是"各人自己拼的"（覆盖率 12%：设计类没用上 95 个、自造 81 个）。
本轮把**样式整份搬**进 `src/styles/pages/store.css`（= 本目录 `components.css` 第 2–21 节原样），
模板类名照 `preview.html` 重铺，视图模型与领域层一行未动。

**验收数据**：`python scripts/check_design_parity.py --page store` → 覆盖率 **95%**（102/108）、自造类 **0**。

### 6.1 落地补充类（自造类 = 0，这里只列"允许的例外"实际用了哪几个）

| 类 | 用在哪 | 依据 |
|---|---|---|
| `space-y-4` | 页面根容器（卡片之间留白） | 布局工具类（tailwind，其它页同款） |
| `flex-col` | 详情「预览图」标题 + 横滚容器、占位重试块 | 布局工具类（tailwind） |
| `cursor-pointer` | 详情预览图"图没取回来 · 重试"入口 | SPEC 结构契约要求 `[data-thumb] a.cursor-pointer` |
| `ml-auto` / `flex-1` / `items-center` / `gap-1` / `gap-2` / `text-xs` / `text-sm` / `text-muted` / `mt-2` | 见 `preview.html` 对应节点 | 设计稿 §21 定义的通用工具类 |

无自造类；有 3 处**行内 style**（都是 `preview.html` 自己用的写法，不是新造类名）：
分类栏 `max-height: max(420px, calc(100vh - 320px))`（SPEC 要求"角色小节可滚动、max-height 随窗口"，
设计稿把高度交给外层容器）、详情"预览图"小标题的字距与大小写、详情加载中/出错两行说明的内边距与颜色。

### 6.2 没落地的 5 个设计类（设计稿有、本页无落点）

| 类 | 原因 |
|---|---|
| `#preview-bar` 里的 `pb-active` / `pb-sep` | 静态稿自己的演示开关（主题/强调色切换），真实工程不渲染这个节点 |
| `org` / `w3` | `.sort-select` 的下拉箭头是 data URI SVG，里面 `xmlns='http://www.w3.org/2000/svg'` 被类名正则误当成两个类名 |
| `btn-danger` | 本页所有"危险"信息都用 `.badge-danger`（暂无文件）与 `.error-card` 表达，没有危险**按钮**；该修饰符留给其它页 |

`btn-mini` 已落地（tile 的「详情」与详情页的「网页」两个次要动作，见 6.3-④）。

### 6.3 与 preview.html 的有意差异（4 处）

| # | 稿里 | 落地 | 为什么 |
|---|---|---|---|
| ① | 分类栏与网格在**同一张**面板里（`.store-shell` 包住 head/toolbar/status/layout） | 商城卡（`#store-browse-box`）只放 head/toolbar/status；两栏是它的**兄弟** | 硬契约：`#store-browse-box` 里**最后两个 button 必须是「索引更新 / 一键更新」**（用例按位置取）。分类栏条目也是 button，并进卡里就会把它们顶走 |
| ② | 详情「基本信息」把**许可**排在键值格里 | 许可单独一行，上面挂设计稿 §18 的 `.divider` | 许可是元信息不是基本信息；分隔线是设计系统里为"分段"准备的件 |
| ③ | 卡片标题写「基本信息 / 文件列表」 | 沿用既有 i18n 键「信息 / 文件」 | 不改文案（既有英文词典已覆盖这两个键）。键名沿用带全角冒号的既有键（`作者：`…） |
| ④ | tile「详情」与详情页「网页」是 `btn-ghost link-text` | `btn btn-ghost btn-mini link-text` | 两个都是"次要文字动作"，用设计稿的 `btn-mini` 尺寸修饰符让它比主按钮矮一档；不新造类名 |

另：为灯箱的 `.lightbox-fail .sub` 结构与「预览图」小标题，新增了 4 个**本页专属**英文词条
（`lib/i18n/en/zz-store.js`：预览图 / 这张大图取不回来 / 大图加载中… /（点任意处关闭）），中文渲染文案未变。

### 6.4 结构契约（沿用，未动）

`#store-browse-box` / `[data-thumb]` + `[data-thumb-tiny]` / `[data-thumb] > div` 占位 /
`[data-thumb] a.cursor-pointer` 重试 / `.flex.gap-1 > button` 三档 / `.text-xs.mt-2` 状态行 /
`.z-50` 灯箱 / `.card [data-thumb]`。页内详情、下载不进二级菜单、分类栏不做抽屉 —— 全部照旧。
