# 依赖页 + 辅助页 · 静态设计稿（方案 A · 冷锻终末地）

> 本目录是**设计参考**，不参与正式构建。工程侧已按同一份令牌与组件规格落地在
> `frontend/src/pages/{DepsPage,AssistPage}.vue` + `frontend/src/components/{deps,assist}/`。
> 信息架构与状态契约见 [SPEC.md](SPEC.md)（冻结稿）。

## 交付物

| 文件 | 说明 |
| --- | --- |
| `preview.html` | **单文件、离线可跑**（双击即开，零外部引用）。顶部预览控制条：切页面（依赖 / 辅助）、切状态、切底色（深 / 浅）、切强调色（blue / amber / cyan / violet / emerald） |
| `tokens.css` | 本页**零新增令牌**（只用 `frontend/src/styles/tokens.css`）；文件内容仅为占位说明 |
| `components.css` | 本页新增的 3 个组件类：`.dep-row` / `.stat-tile` / `.assist-row`（外加壁纸卡的两个补充类） |
| `README.md` | 本文（组件规格 + 差异清单 + 配色易塌点） |

> 注：落地实现（`.vue` 内 scoped 样式）与 `components.css` 的类名有个别差异——
> 工程里用的是 `.dep-name / .dep-version / .dep-note / .stat-value / .switch-state`，
> 本目录用 `.dep-row-name / .dep-row-sub / .stat-tile-num / .assist-state`。
> **尺寸、字阶、间距、状态一致**；改规格时以本文的数值为准。

---

## 一、覆盖的状态（preview.html 里都能点到）

### 依赖页
| 状态 | 判据 | 样子 |
| --- | --- | --- |
| 就绪（有组件） | 清单非空 | 组件行：左 3px 状态竖条 + 名称/版本/备注 + 右侧「行内动作 + 状态徽章」 |
| 就绪但清单为空 | 就绪且清单为 `[]` | 卡内空态：「没有需要检查的组件」+ 就地「重新扫描」 |
| 读失败 | 读取拿不到 / 抛错 | 卡内错误态（危险色图标 + 「读取组件状态失败」+ 一句原因 + 「重试」）；角标改「读取失败」，**不再报计数** |
| 进行中 | 后端依赖任务在跑 | 角标「正在检查… 46%」；「检查状态（不下载）」与行内动作全部 `disabled` |
| （加载） | 首屏状态未到 | 卡内「正在读取组件状态…」（首屏由全局加载页挡住，见 §四遗留） |

### 辅助页
| 状态 | 判据 | 样子 |
| --- | --- | --- |
| 就绪 | 有`kind=assist`的 Mod | 按子类分组的组框：**壁纸类**用 120×140 大封面卡，**其它子类**用 44×44 紧凑行 |
| 空 | 就绪但没有 | 卡内空态三行说明 + 就地「重新扫描」 |
| ⋯ 菜单 | 点/悬停「⋯」 | 就地浮层（176px、r-lg、sh-lg、项高 34px），两条危险项红字，最后一项更粗 |
| 选中态 | 在 `selected_mods` 里 | 大卡：强调色边框 + accent-soft 底；行：accent-soft 底 + 3px 强调色左条 + 状态文字变强调色 |

---

## 二、组件规格（新增类）

### `.dep-row` —— 依赖页组件状态行
| 属性 | 值 |
| --- | --- |
| display / 对齐 | `flex`，`align-items:center`，`gap: var(--sp-4)`（左右两列撑开） |
| min-height | 44px |
| padding | `8px var(--sp-3) 8px 10px` |
| 圆角 | `var(--r-md)` |
| 悬停 | `background: var(--surface-2)`（120ms） |
| 状态竖条 | 伪元素，`left:0`、`top/bottom:6px`、`width:3px`、`border-radius:2px`；色：success / danger / `var(--border-strong)`（可选组件缺失＝muted） |
| 名称 | `--fs-md` / 600 / `--text` / 行高 20px / 单行截断 + title |
| 版本、备注 | `--fs-sm` / `--text-muted` / 行高 18px / 单行截断 |
| 右侧组 | `display:flex`、`gap: var(--sp-2)`、`flex:none`；按钮用 `.btn.btn-primary.btn-sm`，徽章用 `.badge` |

### `.stat-tile` —— 摘要格（三格等宽自适应）
| 属性 | 值 |
| --- | --- |
| 网格 | `repeat(auto-fit, minmax(150px, 1fr))`，`gap: var(--sp-3)` |
| padding | `var(--sp-4)`；圆角 `var(--r-lg)`；边框 `1px solid var(--border)`；`box-shadow: var(--sh-sm)` |
| 数字 | `--fs-xl` / 650 / 行高 26px / `font-variant-numeric: tabular-nums`；>0 的缺失数用 `var(--danger)` |
| 副标题 | `--fs-sm` / `--text-muted` / 行高 18px |
| 可点态（「下载中」） | `cursor:pointer`；悬停 `border-color: var(--accent)`；焦点 `box-shadow: 0 0 0 3px var(--accent-ring)` |

### `.assist-row` —— 辅助页紧凑行
| 属性 | 值 |
| --- | --- |
| min-height | 44px（含 44px 缩略图 → 实际约 52px） |
| padding / 圆角 | `6px var(--sp-2)` / `var(--r-md)` |
| 缩略图 | 44×44、`--r-md`、`--surface-2` 底 + 1px `--border`、图片 `object-fit: cover` |
| 名称 | `--fs-base` / 600 / 单行截断 |
| 右侧组 | 状态文字（`--fs-sm` / muted，选中变 `--accent`）+ `.switch` + `.btn-mini`「⋯」 |
| 选中态 | `background: var(--accent-soft)` + 3px 强调色左条（伪元素，内缩 6px） |
| 悬停 / 焦点 | 悬停 `--surface-2`；焦点 `box-shadow: 0 0 0 3px var(--accent-ring)` |

### 壁纸大卡（`.mod-card` 复用 + 两个补充类）
| 属性 | 值 |
| --- | --- |
| 卡片 | 直接复用组件层 `.mod-card`（120×140 封面 + `.mod-info`），选中态沿用 `.mod-card.selected`（强调色边框 + accent-soft） |
| `.wallpaper-foot` | `flex` + `justify-content: space-between` + `padding-top: 4px`（开关在左、⋯ 在右） |
| `.wallpaper-state` | `--fs-sm` / muted；选中时 `var(--accent)` |

---

## 三、与方案 A 基准页的差异清单

**新增**：`.dep-row`、`.stat-tile`、`.assist-row`（+ `.wallpaper-foot` / `.wallpaper-state`）。
**零改动**：`.card` / `.card-head` / `.card-badge` / `.card-body` / `.btn*` / `.badge*` /
`.empty-state` / `.empty-title` / `.empty-desc` / `.switch` / `.menu-popup` / `.menu-item` /
`.menu-sep` / `.group-box` / `.group-head` / `.group-meta` / `.group-body` / `.mod-card` / `.mod-cover`。
**不新增令牌**：颜色、字阶、间距、圆角、层级、阴影全部沿用（`tokens.css` 只有注释）。

信息架构与锚点：依赖页保留 `id="dep-update-all-btn"`（在「下载并补齐组件」主按钮上）；
未新增任何 `data-mc-id`；两页的功能入口数量与层级与改造前一致。

---

## 四、10 套配色（2 底色 × 5 强调色）最容易塌的 3 处

### 1. amber / emerald × light：`.stat-tile` 与选中行的"淡底"几乎看不见
**现象**：浅色下 `--accent-soft`（amber `#fef4dc`、emerald `#e0f7ee`）与 `--surface`（`#f8f9fa`）
只差几个色阶，选中卡/选中行看起来像没选中。
**对策**：选中一律**同时**给 3px 强调色左条（`.assist-row.selected::before`）与
`border-color: var(--accent)`，不要只靠底色；`.stat-tile` 的边框始终是 `var(--border)`，
悬停才切 `var(--accent)`——不要用底色变化表达"可点"。

### 2. violet / amber × dark：3px 状态竖条与徽章"同色不同义"
**现象**：依赖页左侧竖条用语义色（success/danger），右侧徽章用同一套语义色。
emerald 强调色下 `--accent` 与 `--success` 同色系，而 violet 下 `--accent` 与 `--danger` 都偏紫红，
扫一眼容易把"选中/可点"和"成功/失败"混起来。
**对策**：竖条**只用** `success / danger / border-strong` 三档（不掺强调色）；
强调色只出现在「动作按钮、选中边框、选中左条、焦点环」上。两者职责不重叠。

### 3. cyan / violet × light：`.card-badge`「正在检查… 46%」在窄窗口挤成两行
**现象**：卡头左侧标题 + 右侧角标，中文「8 个组件 · 已就位 5」在 980px 窗口下会和标题抢位置；
英文（"8 components · Ready 5"）更长。
**对策**：`.card-head` 用 `justify-content: space-between` + 角标 `flex:none` 且
`white-space: nowrap`；标题侧 `min-width:0` + 省略号。角标文案不要超过 ~18 个字符。

---

## 五、已知遗留（与工程侧一致）

1. 首屏第一次 `get_state()` 就失败时，用户看到的是**全局加载页**（`App.vue` 既有行为），
   依赖页自己的「读取失败 + 重试」只在首屏之后读失败时出现。
2. 依赖页读失败时，摘要三格仍显示**上一次读到的数字**（未标"上次读到"）。
3. 「Mod 下载完成 / 失败 / 需手动解压」三类提醒仍挂在依赖页轮询上（历史行为保真），
   长期应归「下载」页。
