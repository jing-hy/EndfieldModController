# SPDX-License-Identifier: AGPL-3.0-only
"""分类归组：这是一个换装 Mod、辅助 Mod、依赖包、壁纸，还是自带 UI 的工具？

这些判断决定**用户在哪一页看到它**（服装 / 辅助 / 依赖 / 加载页与壁纸），
所以每条判据都带着"踩过什么坑"的注释 —— 改判据前先读注释与 `tests/library/`。

纯判断：**"看"也走端口**（`files.is_dir` / `is_file` / `glob_children`，见 ports.py 的界线），
不读文件内容、不写盘、不开进程。
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Sequence

from ...messages import msg
from ...mods.constants import (
    ASSIST_FUNC_HINTS,
    ASSIST_GROUP_HIDE,
    ASSIST_GROUP_OTHER,
    ASSIST_GROUP_TEXTURE,
    ASSIST_GROUP_TOOL,
    ASSIST_HINTS,
    ASSIST_SKIP_RE,
    DEPENDENCY_NAME_HINTS,
    GARMENT_HINTS,
    LEGACY_CHARACTER_NAMES,
    LOADING_PAGE_HINTS,
    MESH_DIR_HINTS,
    TEXTURE_DIR_HINTS,
    TOUCH_INI_NAME,
    TOUCH_MOD_HINTS,
    UI_INPUT_HINTS,
    UI_MENU_VARS,
    WALLPAPER_DIR_HINTS,
    WALLPAPER_GROUP,
    WALLPAPER_NEGATIVE_HINTS,
)
from . import characters as _characters
from .ports import Ports

def guess_mod_description(name: str, path: Path | None = None) -> str:
    """Best-effort Chinese description for a character Mod."""
    text = name or ""
    if path is not None:
        text += " " + path.name
    pairs = [
        ("去群甲", "移除角色群甲/裙甲"),
        ("逆兔", "兔女郎风格服装与配饰"),
        ("半裸", "半裸状态服装切换"),
        ("全果", "全裸模型替换"),
        ("全裸", "全裸模型替换"),
        ("内衣", "内衣/性感服装替换"),
        ("泳装", "泳装外观替换"),
        ("JK", "JK 制服外观替换"),
        ("去面具", "移除角色面具"),
        ("去紧身衣", "移除紧身衣/紧身部件"),
        ("去裙子", "移除或缩短裙子"),
        ("更丰满", "调整角色体型/丰满度"),
        ("变肥美", "调整角色体型与曲线"),
        ("清凉", "清凉风格服装替换"),
        ("原版切换", "可在原版与 Mod 外观之间切换"),
        ("定制", "定制服装与部件切换"),
        ("写作", "身体彩绘/文字类外观替换"),
        ("尾巴", "尾巴外观或隐藏切换"),
        ("换装", "服装替换与切换"),
        ("粉毛", "头发颜色/发型修改"),
        ("猫娘", "猫娘风格装饰"),
        ("稳定版", "稳定性优先的修改版本"),
        ("多服装", "多套服装切换"),
        ("服装切换", "多套服装切换"),
    ]
    for key, desc in pairs:
        if key in text:
            return desc
    return msg("library.default_description")


def is_dependency_package(ports: Ports, name: str, path: Path | None = None) -> bool:
    """「名字像某个依赖」**且**「自己不带换装资源」= 真正的依赖包。

    ⚠️ **为什么不能只看名字**（2026-10-02 反馈定案）：作者的**皮肤包**常把前置名写进
    包名 —— `laevatain_as_2b_nier_-_by_primostudios_-_premium_nsfw_version_-_rabbitfx_da62a`
    是莱万汀的 2B 皮肤，只因名字带 `rabbitfx` 就被判成依赖，而：
      * 前端 `renderMods()` 对依赖项整条 `continue` ⇒ **卡片根本不渲染**；
      * `resolve_active_set()` 也把它排除出候选 ⇒ **永远进不了 staging**；
    用户看到的现象就是"**导入没反应 / 这个模型无法导入**"（实测连导三次，日志三次都写"完成"）。
    **判据**：真正的依赖包只有 .ini/.txt/.fx（`（重要前置）RabbitFX v24_3d366` 实测如此），
    皮肤包一定有 Meshes/Textures 或 .dds/.buf 之类的换装资源 —— 用这个把两者分开。
    `path is None` 时退化成"只看名字"（保持老行为，调用方拿不到路径的场合）。
    """
    lowered = str(name or "").lower()
    if not any(k in lowered for k in DEPENDENCY_NAME_HINTS):
        return False
    if path is None:
        return True
    try:
        return not ports.files.has_mod_resources(Path(path))
    except OSError:
        return True


def site_category_character(meta: dict[str, Any]) -> str:
    """从香蕉网分类路径里抠出**角色名**（`Skins / Operators / Arcane` ⇒ `Arcane`）。

    2026-10-04 接入（用户：「把 mod 在香蕉网中的分类接入管理器的分类」）。
    为什么可信：那是**作者投稿时自己挑的**分类；实测终末地全量 695 个 Mod **100% 都带**，
    根只有 `Skins` / `UI` / `Other-Misc` 三个。

    ⚠️ 只在 `Skins / Operators / <角色>` 这一种形态下取值 —— 其余（`Skins / Weapons`、
    `UI`、`Other/Misc`、以及没见过的分类）**一律返回空**，不猜。
    """
    path = str(meta.get("site_category") or "")
    if not path:
        return ""
    parts = [part.strip() for part in path.split("/") if part.strip()]
    if len(parts) < 3:
        return ""
    if parts[0].lower() != "skins" or parts[1].lower() != "operators":
        return ""
    return parts[-1]


def is_touch_mod(ports: Ports, path: Path | None, rel_parts: Sequence[str] = ()) -> bool:
    """是不是 EndfieldJiggle（触摸形变 Mod）。

    判据（两条，任一条命中即可）：名字里有特征词；或目录里有 `EndfieldJiggle.ini`。
    ⚠️ 目录探测**只探一层**（上游包解开后可能是 `<包名>/EndfieldJiggleEFMI/…`）——
    `scan_library` 会对每个 Mod 调到这里，深递归会拖慢整个库的扫描。
    """
    lowered = "/".join(str(part) for part in rel_parts).lower()
    if any(hint in lowered for hint in TOUCH_MOD_HINTS):
        return True
    if path is None:
        return False
    root = Path(path)
    try:
        if not ports.files.is_dir(root):
            return False
        if ports.files.is_file(root / TOUCH_INI_NAME):
            return True
        return any(ports.files.is_file(candidate)
                   for candidate in ports.files.glob_children(root, f"*/{TOUCH_INI_NAME}"))
    except OSError:
        return False


def fold_name(text: Any) -> str:
    """把名字 / 目录名折叠成**只有小写字母、数字与汉字**的形式再做词表比对。

    为什么不能直接比：目录名与标题里常带空格、下划线、连字符、括号
    （Gayfield loading screen / female_images_dark_mode / MGE Loading screen!），
    而词表写的是连写形式（loadingscreen）—— 不折叠就会**明明写着 loading screen
    却匹配不上**（2026-12-12 用户实测：香蕉网 UI 分类里的加载页 Mod 落进了「界面功能类」）。
    """
    return re.sub(r"[^0-9a-z\u4e00-\u9fff]+", "", str(text or "").lower())


def is_loading_page(rel_parts: Sequence[str], meta: dict[str, Any]) -> bool:
    """是不是「加载页 / 登录画面 / 标题画面」这类**整张界面图**（判据见 LOADING_PAGE_HINTS）。

    用途：香蕉网把加载页 Mod 也归在 UI 根分类下（那里不分细类），
    所以「是不是加载页」只能在**名字**上二次区分，不能只看网站分类。
    """
    lowered = fold_name(" ".join(str(part) for part in rel_parts)
                        + " " + str(meta.get("name", "")))
    return any(fold_name(hint) in lowered for hint in LOADING_PAGE_HINTS)


def looks_like_wallpaper(path: Path | None, rel_parts: Sequence[str]) -> bool:
    """是不是「加载页 / 壁纸」类（整包只换界面背景、不换角色衣服）。

    判据 = 命中已知的界面类目录名，且**不含**角色换装目录（Meshes/Textures）。
    （比对前两边都折叠分隔符，见 fold_name —— 否则 loading screen 这类带空格的名字会漏判。）
    """
    lowered = fold_name("/".join(str(p) for p in rel_parts))
    if not any(fold_name(hint) in lowered for hint in WALLPAPER_DIR_HINTS):
        return False
    if any(fold_name(neg) in lowered for neg in WALLPAPER_NEGATIVE_HINTS):
        return False
    return True


def assist_group_of(rel_parts: Sequence[str], meta: dict[str, Any]) -> str:
    """辅助 Mod 的**子类**（用于页内分组）。

    顺序有意义：**加载页/壁纸**优先（壁纸包也常含 ui 字样，但它是背景资源而不是改界面行为）。
    加载页单独先判：香蕉网的 UI 分类里混着加载页 Mod，名字里带 loading screen / 登录画面
    的要落「加载页与壁纸」，不能和「隐藏 HUD」挤在「界面功能类」里（2026-12-12 用户要求）。
    """
    lowered = fold_name("/".join(str(x) for x in rel_parts)
                        + " " + str(meta.get("name", "")))
    if is_loading_page(rel_parts, meta):
        return WALLPAPER_GROUP
    if any(fold_name(hint) in lowered for hint in WALLPAPER_DIR_HINTS):
        return WALLPAPER_GROUP
    if any(k in lowered for k in ASSIST_FUNC_HINTS):
        return ASSIST_GROUP_HIDE
    if any(k in lowered for k in ("tool", "tools", "utility", "工具", "画质", "reshade", "postfx")):
        return ASSIST_GROUP_TOOL
    # 「只替换贴图」的（饮料罐贴图、材质替换…）—— 名字里不一定有特征词，
    # 所以这里也认一下显式标记（调用方传进来的 meta 里可能有）
    if str(meta.get("assist_group") or "") == ASSIST_GROUP_TEXTURE:
        return ASSIST_GROUP_TEXTURE
    return ASSIST_GROUP_OTHER


def looks_like_texture_only(
    ports: Ports,
    path: Path | None,
    rel_parts: Sequence[str],
    meta: dict[str, Any],
    character: str = "",          # 保留形参仅为调用方兼容；判据**不用它**（见 docstring）
) -> bool:
    r"""是不是「**只替换贴图、不换模型**」的那类 Mod（2026-10-03 用户要求）。

    用户原话（针对「弭弗饮料罐690308」）：「那个能不能**和皮肤 mod 做区分，算辅助 mod**，
    然后给个**其他 group（其他和壁纸那些并列）**」。

    判据（**只看"改了什么"，不看"属于谁"**）：
    ① **有贴图资源**（`Textures` 目录，或目录里有 .dds/.png/.tga）；
    ② **没有网格资源**（没有 `Meshes`，也没有 .buf/.ib/.vb/.mesh 文件）——
       只要在换模型就说明是换装（服装/皮肤），该留在角色库参与同角色互斥；
       **只换贴图、不换模型**的才算这一类。

    ⚠️ **不要拿"识别出角色"当否决项**（2026-10-03 实测踩到）：
    「弭弗饮料罐690308」里的「弭弗」**确实是游戏里的角色**（别名 mifu / mi fu / 弥弗），
    `match_character` 返回 high 置信 —— 但这个 Mod 只是把**饮料罐贴图**换成真实品牌，
    并没有换模型。用户要的语义是「**和皮肤 mod 做区分**」，所以判据必须是
    "改了什么"（贴图 or 模型），而不是"属于哪个角色"。
    （参数 `character` 保留在签名里是为了调用方兼容，**不再使用**。）
    """
    if path is None or not ports.files.is_dir(path):
        return False
    lowered = "/".join(str(x) for x in rel_parts).lower() + " " + str(meta.get("name", "")).lower()

    has_texture = any(hint in lowered for hint in TEXTURE_DIR_HINTS) or \
        any(ports.files.is_dir(path / name) for name in ("Textures", "textures"))
    has_mesh = any(hint in lowered for hint in MESH_DIR_HINTS) or \
        any(ports.files.is_dir(path / name) for name in ("Meshes", "meshes"))
    # ⚠️ **服装类关键词一律排除**（2026-10-03 实测：`莱万汀泳装` 只有贴图没有网格，
    #    但它就是那个角色的衣服，不该被挪出角色库）。
    if any(hint in lowered for hint in GARMENT_HINTS):
        return False
    kinds = ports.files.scan_resource_kinds(path)
    if kinds is None:             # 遍历失败 ⇒ 与"OSError ⇒ 不算贴图替换类"一致
        return False
    has_mesh, has_texture = has_mesh or kinds[0], has_texture or kinds[1]
    return has_texture and not has_mesh


def looks_like_assist(
    ports: Ports,
    path: Path,
    rel_parts: Sequence[str],
    meta: dict[str, Any],
    character: str = "",
) -> bool:
    """判断是不是「辅助 mod」（不换装、只改行为的小 Mod）。

    判据（**前两条都要满足**）：
      ① **没有换装资源**（无 Meshes/Textures 目录，也没有 .dds/.buf/mesh 等文件）；
      ② 「名字/元数据里有辅助类关键词」**或**「ini 是跳过绘制型」（`handling = skip`）。
    再加一条**否决项**：
      ③ **只要能识别出角色，就不是辅助 mod** —— 这是 2026-10-01 拿 37 个真实 Mod 回归
         才定下来的：`女管理员去面具`、`莱万汀去除背后圆环` 这类"去掉某个部件"的 Mod
         结构上与"隐藏 UI"**完全一样**（都只有一个 `handling = skip` 的 ini、都没有资源），
         但它们**属于那个角色的变体**，就该留在角色库里参与同角色互斥；而
         `Hide UI＆UID` 归不到任何角色 —— 这才是真正的"辅助"。
         想反过来（把去部件的小 Mod 也当辅助），在卡片「⋯」里手动标记即可。
    """
    if character:
        return False
    if ports.files.has_mod_resources(path):
        return False
    lowered = " ".join(rel_parts).lower() + " " + str(meta.get("name", "")).lower()
    if any(hint in lowered for hint in ASSIST_HINTS):
        return True
    # ②b 香蕉网把它归在 `UI` 根分类下（**作者投稿时自己选的**，2026-10-04 接入）——
    #     与 `ASSIST_HINTS` 里的 `ui` / `hud` / `hide` 是同一个方向，只是从"在名字里猜"
    #     升级成"按权威分类判"。
    #     ⚠️ 上面两条否决项（**有换装资源** / **能识别出角色**）照旧先生效 ⇒ 真皮肤不会被它
    #     误伤：皮肤一定带 Meshes/Textures（第一关就否掉），而能认出角色的也会在第二关否掉。
    if str(meta.get("site_category_root") or "").strip().lower() == "ui":
        return True
    # 前 4 个 ini 里只要有一行是 `handling = skip`（跳过某段绘制）就是辅助 Mod。
    # strict：任何一个读不到都按"判不出来"处理（与拆包前的 OSError ⇒ False 一致）。
    text = ports.ini.read_texts(path, limit=4, strict=True)
    if text is None:
        return False
    return any(ASSIST_SKIP_RE.match(line) for line in text.splitlines())


def looks_like_ui_mod(ports: Ports, path: Path | None, rel_parts: Sequence[str] = (),
                     meta: dict | None = None) -> bool:
    """这个 Mod 是不是**自带游戏内 UI（菜单）**。

    命中即：**不锁它的键**、**不把它的动作塞进 ReShade 面板**、卡片上提示"游戏内按 / 打开"。
    """
    if path is None:
        return False
    # 触摸形变 Mod 自己处理输入（Ctrl+Shift+F7/F8/F9、鼠标按住拖动）⇒ 与"自带 UI 的
    # Mod"同一待遇：**不锁它的键**、也**不把它的 Key* 塞进 ReShade 面板**
    # （用户 2026-10-19：迁移到 Mod 库后，它必须和以前一样能直接按自己的键）。
    if is_touch_mod(ports, path, rel_parts):
        return True
    # 读前 12 个 ini 的正文（累计 400 KB 就够判了）；单个文件读不到就跳过。
    text = ports.ini.read_texts(path, limit=12, cap=400_000)
    if not text:
        return False
    low = text.lower()
    hits = sum(1 for v in UI_MENU_VARS if v in low)
    if hits >= 2:
        return True
    # 菜单变量只命中 1 个时，看有没有鼠标/手柄绑定佐证
    aux = sum(1 for k in UI_INPUT_HINTS if k in low)
    return hits >= 1 and aux >= 1


def infer_kind_and_group(
    ports: Ports,
    rel_parts: Sequence[str],
    meta: dict[str, Any],
    path: Path | None = None,
) -> tuple[str, str]:
    """Return (kind, group) using metadata first, then folder-name aliases.

    ``kind`` 取值：``character``（换装/皮肤，要角色归属与同角色互斥）、
    ``dependency``（库依赖）、``tool``、以及 2026-10-01 新增的 **``assist``（辅助 mod）**。

    **辅助 mod**（用户 2026-10-01 要求：「能不能在 mod 管理器中增加一个辅助 mod 页，
    给这种非皮肤小 mod 留加载通道」）指的是"不换装、只改行为"的小 Mod ——
    例如「隐藏 UI＆UID」（`alt 1`）那种：没有 Meshes/Textures 资源，ini 全是
    `[TextureOverride_*] + handling = skip`（跳过某段绘制）。它们**不该**被当成角色 Mod
    （不然会被要求"确认角色归属"、还会按目录名分组），所以在这里单独判出来。
    """
    kind = str(meta.get("kind") or "").strip().lower()
    explicit_group = str(meta.get("group") or meta.get("character") or "").strip()
    explicit_group = LEGACY_CHARACTER_NAMES.get(explicit_group, explicit_group)
    if explicit_group:
        matched_explicit = _characters.match_character_detail(ports, explicit_group.lower())
        if matched_explicit.get("confidence") == "high" and matched_explicit.get("character"):
            explicit_group = str(matched_explicit["character"])
    matched = explicit_group or _characters.match_character(ports, " ".join(rel_parts).lower())
    # ── 网站分类兜底角色（2026-10-04 接入）──────────────────────────────────────
    # 名字/目录里看不出是谁时，拿香蕉网分类里的角色名再试一次
    #（`Skins / Operators / Arcane` ⇒ `Arcane` ⇒ 别名表命中「诀」）。
    # ⚠️ 只在**还没匹配到**时兜底，**绝不覆盖**已有识别结果 —— 名字/ini 是一手证据，
    #    网站分类是作者填的表单，两者冲突时以本地证据为准。
    if not matched:
        _site_char = site_category_character(meta)
        if _site_char:
            matched = _characters.match_character(ports, _site_char.lower())
    group = matched
    if not group:
        group = rel_parts[0] if rel_parts else "未分类"
    if not kind:
        lowered = " ".join(rel_parts).lower() + " " + str(meta.get("name", "")).lower()
        if is_dependency_package(ports, lowered, path):
            kind = "dependency"
        elif is_touch_mod(ports, path, rel_parts):
            # EndfieldJiggle（触摸形变 Mod，2026-10-19 从"自带组件"迁进 Mod 库）：
            # 它不换装、只改行为 ⇒ 归「辅助 Mod」，页内子类落「其它辅助」。
            # ⚠️ 必须排在下面 `looks_like_assist` 之前：那个判据是"没有换装资源 +
            #   名字里有辅助关键词 / ini 是 skip 型"，而触摸 Mod 的名字和 ini 都不带那些特征
            #   ⇒ 会一路掉到 `kind = "character"`，被要求确认角色归属、还会锁它的键。
            kind = "assist"
            group = ASSIST_GROUP_OTHER
        elif any(k in lowered for k in ("tool", "tools", "utility")):
            kind = "tool"
        # ⚠️ 「加载页 / 壁纸」要排在 looks_like_assist **之前**判断：
        # 后者看的是"有没有换装资源"，而壁纸包整个都是 .dds 贴图 ⇒ 会被误判成皮肤。
        # 这类 Mod 不属于任何角色，**共用一个 group** ⇒ 同组互斥 = 同时只能开一个
        #（用户 2026-10-03：「这个算辅助性 mod，而且不能同时开多个」）。
        # ★★ **作者填的网站分类压过"按名字猜"**（2026-10-06 两个实例定案）：
        #    名字里带 `background` 不等于"游戏加载页/壁纸" ——
        #    「AI generated)Background Image Alteration」（原始文件名 `changescreens_182.zip`，
        #    香蕉网分类 = `UI`）改的是**界面里的图**，却被 `WALLPAPER_DIR_HINTS` 的
        #    `background` 误判成"加载页与壁纸"。网站分类是**作者投稿时自己选的**一手信息，
        #    这里让它优先（`looks_like_assist` 里那条同类判据管不到带 .dds 的包：
        #    它第一关"有换装资源 ⇒ 不是辅助"就先返回了）。
        #    ⚠️⚠️ **但两个否决项必须先生效**（`tests/test_site_category_inference.py`
        #    专门钉着这两条，我第一版就是这么弄红的）：网站分类是**作者填的表单、会填错**，
        #    而误判的代价是"Mod 从服装页消失、用户以为 mod 不见了"：
        #      ① **有模型（换装资源）** ⇒ 它就是在换装，永远留在角色库；
        #      ② **能识别出角色** ⇒ 去掉某部件的小 Mod 结构上像辅助，但它属于那个角色，
        #         要留在角色库参与同角色互斥。
        #    `looks_like_texture_only()` 为真 = "只有贴图、没有网格"（正好表达 ①），
        #    认得出角色的用 `matched` 挡掉。
        elif (str(meta.get("site_category_root") or "").strip().lower() == "ui"
              and not matched
              and looks_like_texture_only(ports, path, rel_parts, meta, matched)):
            kind = "assist"
            # ⚠️ 香蕉网的 UI 根分类**不分细类**（实测 23 个 UI Mod 的 category_path 全是 UI），
            #    所以「加载页 / 登录画面」也在里面 ⇒ 必须拿名字**二次区分**，
            #    否则它们会和「隐藏 HUD」一起堆在「界面功能类」里（2026-12-12 用户实测）。
            group = WALLPAPER_GROUP if is_loading_page(rel_parts, meta) else ASSIST_GROUP_HIDE
        elif looks_like_wallpaper(path, rel_parts):
            kind = "assist"
            group = WALLPAPER_GROUP
        # ⚠️ **只替换贴图、不换模型**的那一类要排在 `looks_like_assist` **之前**
        #    （2026-10-03 用户要求「和皮肤 mod 做区分，算辅助 mod」）。原因：
        #    `looks_like_assist` 的第一条是"没有换装资源"，而这类 Mod **有 .dds**
        #    ⇒ 会被它判成"有换装资源" ⇒ 落到 `kind=character`。
        #    「弭弗饮料罐690308」就是这么被塞进「服装 Mod」页的（group=弭弗）。
        elif looks_like_texture_only(ports, path, rel_parts, meta, matched):
            kind = "assist"
            group = ASSIST_GROUP_TEXTURE
        elif path is not None and looks_like_assist(ports, path, rel_parts, meta, matched):
            kind = "assist"
            # 页内再细分组（用户要求）
            if group in ("", "未分类") or not matched:
                group = assist_group_of(rel_parts, meta)
        else:
            kind = "character"
    else:
        # ⚠️ `kind` 是用户显式指定过的（`mod.meta.json` 里有值）⇒ 上面的自动判据整块跳过。
        # 但**分组仍要算**：否则用户一旦手动移过"辅助 Mod"，它的 group 就永远停在目录名上，
        # 页面里的子类分组（加载页/壁纸、界面功能类…）全部失效。
        #（2026-10-03 实测：壁纸包被手动设过 kind 后，`looks_like_wallpaper` 明明返回 True，
        #  group 却还是 `female_images_dark_mode_a12a6` —— 就是这里漏了。）
        if kind == "assist" and (not group or group == rel_parts[0] if rel_parts else not group):
            group = assist_group_of(rel_parts, meta)
    return kind, group or "未分类"

