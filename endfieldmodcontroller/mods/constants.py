# SPDX-License-Identifier: AGPL-3.0-only
"""Mod 库与控制器的**数据表**（接口层：零 IO、零判断）。

为什么数据表住在接口层：用例层（`usecases/library/`）要读这些表做判断，但表本身只是
"名字、词与值的对照"，不属于任何一方。这与 `net/constants.py`、`crash/constants.py`
是同一个约定 —— **用例层允许 import 本模块**（纯数据，不碰磁盘），其余接口实现一律走端口。

⚠️ 改这里的值会直接改变判定结果（产品语义），改之前先看 `tests/library/` 的用例。
"""
from __future__ import annotations

import re

# ── 热键锁定总开关 ──────────────────────────────────────────────────────────
# ---------------------------------------------------------------------------
# 「锁 Mod 热键」动作总开关 —— **2026-10-02 晚重新启用，至今有效**
# （用户原话：「还有做一下锁，那个启动页的内部 mod 菜单改成 **mod 快捷键锁定**，**默认开**，
#   解释为 **mod 间快捷键可能冲突**，上锁可以从 mod 菜单调整，避免冲突」）
#
# **它做什么**：`patch_mod_hotkeys()` 把每个 Mod（staging 副本）里 `[Key*]` 的 `key = ...`
# 统一改写成 `no_modifiers VK_F24` —— 手按原来的键不再生效，操作集中到游戏内面板。
#
# **为什么能开**：
#   * 面板走 **F13..F24 内部通道**（把切档逻辑注入到 Mod 自己的 ini 里，见
#     `inject_panel_lists`），**与 Mod 的 `[Key*]` 段无关** ⇒ 锁键不影响面板
#     （⚠️ 2026-10-06 用户确认：**现在用的就是 F13..F24**，这条前提仍然成立）；
#   * 而且锁键正好治一个真问题：**多个 Mod 抢同一个真实键**（莱万汀 6 个部件都绑 `→`、
#     佩丽卡也绑 `←`…），手按时互相干扰；锁上之后只有面板能驱动，各 Mod 不再打架。
#
# **怎么关**：把这里改成 `False`（判据、代码、备份/回滚链路都原样留着）。
# ---------------------------------------------------------------------------
HOTKEY_LOCK_ENABLED = True


# ── 图片与封面 ───────────────────────────────────────────────────────────────
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}

COVER_HINTS = ("cover", "preview", "封面", "预览", "background", "背景")

COVER_DIRS = ("res", "resources", "icon", "icons", "ui")

# 遍历时要跳过的目录（贴图/网格/预设 —— 里面没有 Mod 入口）
SKIP_WALK_DIRS = {
    "textures", "texture", "meshes", "mesh", "shaderfixes", "shaders",
    "presets", "preset", "buffers", "buffer", "misc", "resources", "res",
    "ui", "tattoo", "kattextures", "hlsl", "text", "shader",
}


# ── 角色别名（内置兜底；完整表见 characters.json）──────────────────────────
# 内置兜底表：characters.json 缺失或损坏时仍能工作。
# 完整表见同目录 characters.json（数据来自官网干员情报页，共 33 位）。
CHARACTER_ALIASES: list[tuple[str, tuple[str, ...]]] = [
    # 男女管理员**分开识别**（2026-11-28 用户：「管理员那里似乎只会识别男管理员」）：
    # 官网/游戏里是两个外观（同一角色），mod 也是两套。裸「管理员」按默认女主归女管理员；
    # 男管理员必须明确写「男管理员」。同角色互斥由 CHARACTER_CONFLICT_MERGE 归到一组。
    ("女管理员", ("女管理员", "女管理", "管理员", "endministrator", "endministrator1", "endmin", "guanliyuan")),
    ("男管理员", ("男管理员", "男管理", "endministrator2")),
    ("米米诺", ("米米诺", "mimino")),
    ("陈千语", ("陈千语", "陈", "chengqianyu", "chen")),
    ("莱万汀", ("莱万汀", "laevatain")),
    ("佩丽卡", ("佩丽卡", "佩利卡", "perlica")),
    ("提弗洛斯", ("提弗洛斯", "typhoeus", "typhoea")),
    ("庄方宜", ("庄方宜", "zhuangfangyi", "zhuang fangyi")),
    ("洛茜", ("洛茜", "rossi")),
    ("梨诺", ("梨诺", "linuo", "liino")),
    ("洁尔佩塔", ("洁尔佩塔", "gilberta")),
    ("萤石", ("萤石", "fluorite")),
    ("赛希", ("赛希", "塞希", "塞西", "xaihi")),
    ("伊冯", ("伊冯", "yvonne")),
    ("诀", ("诀", "arcane")),
    ("余烬", ("余烬", "ember")),
    ("别礼", ("别礼", "bieli")),
    ("埃特拉", ("埃特拉", "estella")),
    ("昼雪", ("昼雪", "snowshine")),
    ("艾尔黛拉", ("艾尔黛拉", "ardelia", "小羊")),
]


# 同一个游戏角色的不同外观（男女管理员）：**识别与展示分开**（各一张卡、各自头像），
# 但「同角色互斥」必须归到同一组 —— 否则两个外观的 Mod 能同时装，游戏里是同一个模型。
CHARACTER_CONFLICT_MERGE = {"男管理员": "管理员", "女管理员": "管理员"}


# 角色名出现在名称前多少个字符内，才认为它是这个 Mod 的"主体"，
# 而不是括号说明文字里顺带提到的路人名（超过就降级为需要用户确认）。
LEADING_NAME_LIMIT = 12


# ── 依赖包名字线索 ───────────────────────────────────────────────────────────
# 库里的**依赖包**（"重要前置"那类）按名字认：`（重要前置）RabbitFX v24_3d366`、
# `RabbitFX -ENDMI-`、`_deps\RabbitFX` ……
DEPENDENCY_NAME_HINTS = (
    "dependency", "deps", "_deps", "library mod", "rabbitfx", "orfix", "slotfix",
)


# ── 辅助 Mod 判据（关键词只是候选，定案看有没有换装资源）────────────────────
# 辅助 mod 的判据（2026-10-01）：关键词只是"候选"，真正定案还要看**有没有换装资源**——
# 皮肤 mod 一定带 Meshes/Textures（或 .dds/.buf/mesh 之类），辅助 mod 不带。
ASSIST_HINTS = (
    "辅助", "隐藏", "去ui", "去界面", "水印", "工具", "菜单", "面板",
    "hide", "hud", "uid", "watermark", "overlay", "assist", "helper",
    "uifix", "nohud", "no-ui", "tool",
)

ASSIST_RESOURCE_DIRS = ("meshes", "textures", "texture", "mesh", "materials", "res")

ASSIST_RESOURCE_EXTS = {".buf", ".dds", ".mesh", ".ib", ".vb", ".fmt", ".obj", ".fbx"}

ASSIST_SKIP_RE = re.compile(r"^\s*handling\s*=\s*skip\b", re.IGNORECASE)


# ── 加载页 / 壁纸类 ─────────────────────────────────────────────────────────
# ── 「加载页 / 壁纸」类（2026-10-03 用户要求）─────────────────────────────────
# 用户原话：「现在库里那个就是加载壁纸 mod，你看看结构，**这个算辅助性 mod，而且不能同时开多个**」。
#
# 它为什么会被判成 character：`looks_like_assist()` 的判据是"**有没有换装资源**"，
# 而换装资源的扩展名里含 `.dds` —— 壁纸包**整个就是一堆 .dds 贴图**
# （`Loadingscreens/ Startscreens/ DarkMode/ OperatorCVWall/ ProfileThemes/ …`），
# 于是被判成"有资源 ⇒ 皮肤 mod ⇒ 要角色归属"。可它根本不换任何角色的衣服。
#
# 判据：**目录名里出现已知的"界面/背景"类目录名，且不含角色换装目录**（Meshes/Textures）。
# 这一类**共用一个 group**，于是「同角色互斥」天然把它们变成"同时只能开一个"。
WALLPAPER_DIR_HINTS = (
    "loadingscreen", "loading_screen", "loadingscreens",
    "startscreen", "startscreens", "darkmode", "dark_mode",
    "wallpaper", "background", "backgrounds", "title", "titlescreen",
    "operatorcvwall", "operatoroverview", "profiletheme", "profilethemes",
    "monthlypass", "monthlypassbackground", "combo", "ef02slideprojector",
    # ⚠️ 2026-10-03 用户实测补入：「新下的壁纸没自动识别上」——
    # 那个包叫 **CharacterChange 1.3.1**（GameBanana），每个角色一份 ini，
    # 段名是 `[TextureOverride-<角色>BGProfile/-UI/-Battle/-Result/-Exhibit]`，
    # 改的是**角色界面背景 / UI / 战斗结算 / 展示图** ⇒ 属于加载页与壁纸类。
    # 目录名 `characterchange_131` 原先不在词表里，于是被漏判成换装。
    "characterchange", "character_change", "charchange",
)

# 出现这些说明它确实是"角色换装"，那就不能算壁纸类
WALLPAPER_NEGATIVE_HINTS = ("meshes", "textures", "texture", "materials")

WALLPAPER_GROUP = "加载页与壁纸"

# ── 「加载页」二次区分（2026-12-12 用户要求）─────────────────────────────────
# 用户原话：「有一个应该是加载页面类的因为从香蕉网下载所以被归到了界面功能类，
#           **香蕉网的界面功能类包含加载页面**，这个要**二次区分**」。
#
# 为什么需要：香蕉网的 UI 根分类**不分细类**（实测终末地 23 个 UI Mod 的 category_path
# 全是 UI），而 Skins 那边才有 Operators → <角色>。于是「Gayfield loading screen」
# 「MGE Loading screen」「Dynamic Login Screen」这类**加载页 / 登录画面**与「隐藏 HUD」
# 一起落进「界面功能类」。判据 = 名字（目录名 + sidecar 里的 title）里出现加载页特征词。
#
# ⚠️ **故意不收 background / wallpaper / darkmode**：那两个词会把
#    「AI generated)Background Image Alteration」这类"改界面里的图"的包也拉过来，
#    而它 2026-10-06 已定案归「界面功能类」（见 tests/library/ 的那条用例）。
# ⚠️ 比对时两边都会**折叠掉空格 / 下划线 / 连字符**（Gayfield loading screen ⇒
#    gayfieldloadingscreen），所以词表里只写连写形式。
LOADING_PAGE_HINTS = (
    "loadingscreen", "loadingscreens", "loadingpage", "loadingpages",
    "splashscreen", "splashscreens", "splash",
    "loginscreen", "loginscreens", "loginpage",
    "titlescreen", "titlescreens", "startscreen", "startscreens",
    "mainscreen", "mainscreens",
    "加载页", "加载画面", "载入画面", "载入页", "登录画面", "标题画面", "启动画面",
)


# ── 辅助 Mod 的子类 ─────────────────────────────────────────────────────────
# 辅助 Mod 的**子类**（用户 2026-10-03：「辅助 Mod 是标签，实际页面卡片中需要在卡片细分
# 加载页和功能类之类的」）—— 「辅助 Mod」只是标签页，页内卡片还要按子类分组显示。
ASSIST_GROUP_HIDE = "界面功能类"

ASSIST_GROUP_TOOL = "工具画质类"

ASSIST_GROUP_OTHER = "其它辅助"

# ⚠️ **只替换贴图、不换模型**的那一类（2026-10-03 用户要求）：
# 典型代表是「弭弗饮料罐」——它把饮料罐贴图换成真实品牌，有 Textures 但**没有 Meshes**。
# 这类以前会被 `looks_like_assist` 的"没有换装资源"一条挡掉（它确实有 .dds）
# ⇒ 落到 `kind=character` + 一个按目录名生成的 group，出现在「服装 Mod」页里。
ASSIST_GROUP_TEXTURE = "贴图替换类"

# 命中这些词判成"界面/功能类"（隐藏 UI、去水印、改 HUD 这类）
ASSIST_FUNC_HINTS = (
    "隐藏", "去ui", "去界面", "水印", "hud", "uid", "hide", "watermark",
    "overlay", "nohud", "no-ui", "uifix", "界面", "菜单",
)


# ── 触摸形变 Mod（EndfieldJiggle）───────────────────────────────────────────
# ── 触摸形变 Mod（EndfieldJiggle）──────────────────────────────────────────────
# 用户 2026-10-19 要求：「触摸 mod 移出自带，加入自动识别进辅助 mod」——
# 它不再是启动页开关 / 依赖页组件，而是**库里的一个普通辅助 Mod**：
# 控制器自动装进 Mod 库、一键启动按普通 Mod 流程铺进 EFMI\Mods，开关就是页面上那个。
#
# 识别判据（两条，任一条命中即可）：
#   ① 目录/相对路径名里有 `jiggle` 或 `触摸`（上游包名 `EndfieldJiggleEFMI`）；
#   ② 目录里有 `EndfieldJiggle.ini`（用户把它改名后仍然认得出）。
# ⚠️ 只能在"名字没命中"时做一次廉价的一层探测，**不许 rglob 全目录** ——
#    `scan_library` 对每个 Mod 都会调到这里，深递归会拖慢整个库的扫描。
TOUCH_MOD_HINTS = ("jiggle", "触摸")

TOUCH_INI_NAME = "EndfieldJiggle.ini"


# ── 「只替换贴图、不换模型」与服装关键词 ────────────────────────────────────
# 网格类资源的特征（有这些就说明在换模型，不是纯贴图替换）
MESH_DIR_HINTS = ("meshes", "mesh")

MESH_EXTS = (".buf", ".ib", ".vb", ".mesh", ".obj", ".fbx")

TEXTURE_DIR_HINTS = ("textures", "texture")

TEXTURE_EXTS = (".dds", ".png", ".jpg", ".jpeg", ".tga")

# ⚠️ **服装/装扮类关键词**：名字里带这些的一律当"角色服装"处理，
# 不纳入「贴图替换类」（2026-10-03：`莱万汀泳装` 只有贴图没有网格，
# 但它是那个角色的衣服，必须留在角色库参与同角色互斥）。
GARMENT_HINTS = (
    # ⚠️ 2026-10-06 补「紧身衣 / 连体衣 / 打底」这一族：漏了它们会让
    #    「萤石去紧身衣+z键尾巴…」（只有 .dds 贴图、没有网格）被判成辅助里的
    #    「贴图替换类」——而它其实就是那个角色的衣服，该留在角色库。
    "泳装", "旗袍", "内衣", "内裤", "紧身衣", "紧身", "连体衣", "打底",
    "bodysuit", "leotard", "服装", "皮肤", "外套", "上衣", "下装",
    "裙子", "连衣裙", "制服", "礼服", "婚纱", "和服", "汉服", "战斗服",
    "装扮", "套装", "全身", "发型", "头发", "脸部", "鞋子", "袜子",
    "swimsuit", "bikini", "dress", "outfit", "costume", "skin", "cloth",
    "lingerie", "uniform", "hairstyle",
)


# ── 自带 UI 的 Mod 判据 ─────────────────────────────────────────────────────
# ── 「自带 UI 的 Mod」判据（2026-10-03 用户要求）─────────────────────────────
# 用户原话：「**看看有没有什么判据能判断一个 mod 是不是有 ui，有 ui 就不锁键，
#            那个 mod 不加入 reshade 的界面里**」。
#
# 为什么需要：有些 Mod **自带一套游戏内菜单**（ini 自绘，不是外部程序），典型代表是
# Snaccubus 的「庄方宜 模块化菜单包」（`zhuangfangyimodularmenumod`）。这类 Mod：
#   * **自己处理输入** —— 用 `/` 打开、鼠标左右中键选择、方向键/手柄导航；
#   * 因此**绝不能锁它的键**（锁了它自己的操作入口就废了）；
#   * 它的 `actions` 里绝大多数是「菜单怎么操作」（导航/点击/翻页）而不是换装本身，
#     **塞进 ReShade 面板毫无意义**（那个包被提取出 63 条，还有大量重复）。
#
# **判据 = 出现菜单状态变量**（实测对照）：
#   * 庄方宜菜单包：`$in_menu` / `$select_page` / `$clicktype` / `$clickcontroller` /
#     `$holdselect` —— **命中 5 个**；
#   * 普通换装 Mod（陈千语）：**命中 0 个**（它只有 `key = vk_right/vk_down/vk_left`）。
# 另加两条辅助特征（有则加分）：绑定鼠标键（`VK_LBUTTON`/`VBUTTON`）、绑定手柄键。
UI_MENU_VARS = (
    "$in_menu", "$in_character_menu", "$select_page", "$selectmenu",
    "$clicktype", "$clickcontroller", "$holdselect", "$holdselectcontroller",
)

# 自带 UI 的 Mod 往往会绑鼠标/手柄 —— 普通换装 Mod 不会
UI_INPUT_HINTS = ("vk_lbutton", "vk_rbutton", "vk_mbutton", "xbutton1", "xbutton2",
                  "xinput", "xbox", "gamepad", "controller")


# ── 锁键要绑的那个键 ────────────────────────────────────────────────────────
# ⚠️⚠️ **"锁键"要绑的那个键，必须是面板协议里永远不发的键**（2026-10-03 定案）
#
# 设计意图（用户原话）：「按之前的设计应该是想让这些快捷键都不被触发，
# **你只要绑同一个没人按的就行**」—— 把所有 Mod 的 `[Key*]` 统一改写到同一个
# "没人按的键"，从而**锁住 Mod 自带热键**（否则游戏里会误触发），
# 真正的操作改由控制器面板走内部通道发送。
#
# **原来的 bug**：那个键选成了 `VK_F24` —— 而 F24 恰好是**面板协议的提交键**
#（见 `reshade_addon/src/endfieldmodcontroller_addon.cpp`）：
#     数字位：`VK_F13 + n`  ⇒ **F13..F22**
#     提交键：`VK_F24`
# 于是面板一提交，**所有 Mod 都读到 F24、全部一起切档**。
# 用户实测现象：「按陈千语的时候壁纸也会跟着动」。
#
# **修法**：改绑 `VK_F23` —— 它是 F13..F24 里**唯一既不在数字位范围、也不是提交键**的键。
# ⚠️ 改动面板协议（增删数字位或换提交键）时**必须同步复核这里**。
LOCKED_MOD_HOTKEY = "VK_F23"


# ── 香蕉网分类里的性别后缀 ──────────────────────────────────────────────────
# 香蕉网的分类写法带性别后缀：`Skins / Operators / Endministrator (F)`。
_GENDER_SUFFIX_RE = re.compile(r"\(\s*([FfMm])\s*\)")


# ── 控制器命名空间与面板协议（与 reshade_addon/src/*.cpp 是双端契约）─────────
CONTROLLER_NAMESPACE = "mc_controller"

CONTROLLER_ACTION_VAR = "controller_action"

CONTROLLER_VALUE_VAR = "controller_value"

# 面板遥控：往 **Mod 自己的（staging 副本）ini** 里注入的命令列表段名前缀。
# 为什么注入到 Mod 那边而不是在 controller.ini 里改 Mod 变量 —— 见 `inject_panel_lists`。
PANEL_LIST_PREFIX = "MC_Panel"

_PANEL_BEGIN = "; ===== EndfieldModController 面板遥控（自动生成，重新生成控制器时会重写）====="

_PANEL_END = "; ===== 面板遥控结束 ====="


# ── 依赖检查表 ───────────────────────────────────────────────────────────────
# ---------------------------------------------------------------------------
# Dependency stub
# ---------------------------------------------------------------------------
DEFAULT_DEPENDENCIES = {
    "rabbitfx": {"display": "RabbitFX", "kind": "dependency"},
    "orfix": {"display": "Orfix", "kind": "dependency"},
    "slotfix": {"display": "Slotfix", "kind": "dependency"},
}


# **已知会导致游戏崩溃的依赖 —— 库里可以留着，但绝不加载它**。
# ⚠️ **当前是空的**：唯一那条（`rabbitfx`）已由用户实测结案（2026-10-02）。
#
# **RabbitFX 的完整经过**（留作判据的历史，别再重复栽这个跟头）：
#   2026-10-02 上午认定"RabbitFX 一进 staging，游戏启动几十秒后必崩在 `nvgpucomp64`"
#   （用户原话「**包含 RabbitFX 要程序能自动不加载它**」），于是列进这张表、默认屏蔽，
#   判据仍会照常发现"某个 Mod 引用了 RabbitFX"，只是不把它放进 staging。
#   **当天下午查清：那个现场是我们自己的 bug 造的** —— `core.sanitize_ini_control_flow()`
#   把 `[ShaderRegex*.Pattern.Replace]` 里**要塞进游戏 shader 的汇编 `endif`** 当成 ini 控制流
#   删掉了（拿 git 里修复前的旧实现真跑 `RabbitFX.ini`：`endif` 67 → **5**，**删了 62 行**），
#   汇编不闭合 ⇒ 驱动着色器编译器当场崩。0.9.2（`3af26e6`）修掉该 bug 后，回测显示 staging
#   产物与库里的原件**逐字节一致**；用户实测「**是带着 RabbitFX 的，进去渲染啥的都没啥问题**」
#   ⇒ **罪名洗清、条目移除**（用户 2026-10-02：「RabbitFX 可以移出 todo 了」）。
#
# **留给将来**：真发现某个依赖有害时，往这里加 key（依赖名小写）+ 原因字符串，
# `plan_dependencies(skip_known_bad=True)` / `resolve_active_set(skip_known_bad_dependencies=True)`
KNOWN_BAD_DEPENDENCIES: dict[str, str] = {}


# ── ini 正文判据 ─────────────────────────────────────────────────────────────
_COMMANDLIST_REF = re.compile(r"commandlist\\[^\s\"']*", re.IGNORECASE)

# ini 的行注释（3DMigoto 用 `;` 起）。
# ⚠️ **必须剔掉**（2026-10-02 用户现场定案）：庄方宜旗袍的 ini 里有一句注释 ——
# 「Draw-local isolation from **optional RabbitFX** bindings」—— 它其实是在声明
# "**本 Mod 不依赖 RabbitFX**（并防止它串进来）"，但早期判据扫的是 ini **全文**，
# 于是把注释里的名字当成了引用 ⇒ 误把 RabbitFX 激活进 staging ⇒ 游戏启动几十秒后
_COMMENT = re.compile(r";.*$", re.M)


# ── shader 汇编段（绝不能按 ini 控制流处理）─────────────────────────────────
# 这些段里装的是**要塞进 shader 的汇编文本**（`Pattern` / `Pattern.Replace` /
# `InsertDeclarations`），不是 ini 的控制流。段内的 `if_nz` / `endif` 都是**汇编指令**，
# 绝不能按 ini 的 if/endif 去配对 —— 2026-10-02 现场：`CutoutMask.ini` 的
# `Pattern.Replace` 里每行是 `...\n` 形式的汇编（`if_nz` 开头、`endif\n` 结尾），
# 被 `sanitize_ini_control_flow()` 当成"不配对的 endif"整段删掉 ⇒ 插进游戏 shader 的
# 汇编 `if_nz` 不闭合 ⇒ NVIDIA 编译器（`nvgpucomp64`）当场崩。**这是本项目改坏了用户
# 的 Mod 内容**（库里 59 行 → staging 55 行，而同一份包在 XXMI2 里能正常跑）。
_ASM_TEXT_SECTION_SUFFIXES = (".pattern", ".pattern.replace", ".insertdeclarations")

# 汇编文本行的尾巴：要塞进 shader 的每一行都以**字面** `\n` 结尾（两个字符：反斜杠 + n）。
# 这是"这行是汇编、不是 ini 控制流"的第二道判据（第一道是所在段的段名后缀）。
_ASM_TEXT_LINE_SUFFIX = "\\n"

