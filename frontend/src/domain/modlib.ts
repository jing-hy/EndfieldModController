// SPDX-License-Identifier: AGPL-3.0-only
// Mod 库的**判断**（纯函数）：分组、过滤、选择与同角色互斥。
//
// 这些规则原先写在页面里（400 行 script 中间），既没有单测也不能复用。
// 抽到这里后：页面只负责"把数据交给它、把结果显示出来"。
//
// ⚠️ 与后端的分工：后端算"这个 Mod 属于哪个角色、是否重复"（`ModInfo`），
// 前端只做"这一屏显示哪些、排序如何、勾选互斥"——不新增判定。
import type { ModGroup, ModItem } from "./types";

/** 列表里**不出现**的分组（依赖由「依赖」页管）与类型。 */
const HIDDEN_GROUPS = new Set(["_deps"]);
const HIDDEN_KINDS = new Set(["dependency", "tool", "assist"]);

/** 「其他」= 认不出角色归属的那些（角色墙里单列一格）。 */
export const OTHER_GROUP_NAME = "其他";

/** 一个 Mod 的分组名（后端给的 `conflict_group` 优先，其次 `group`）。 */
export function groupNameOf(mod: ModItem): string {
  return String(mod.conflict_group || mod.group || "");
}

/** 这个 Mod 是否属于"服装 Mod"这一页（依赖 / 工具 / 辅助都不在这页）。 */
export function isLibraryMod(mod: ModItem): boolean {
  const key = groupNameOf(mod);
  if (HIDDEN_GROUPS.has(key)) return false;
  return !HIDDEN_KINDS.has(String(mod.kind || ""));
}

export interface FilterOptions {
  /** 搜索关键字（匹配名字或分组名，不区分大小写；空 = 不过滤）。 */
  keyword?: string;
  /** 角色视图里点进去的那个角色；空 = 不按角色过滤。 */
  character?: string;
  /** 「其他」那一格的成员 id（后端给的名单，不能拿分组名去比）。 */
  otherIds?: ReadonlySet<string>;
  /** 当前点开的角色卡片成员 id（后端 character_gallery 给的名单，与卡片计数同源）。 */
  characterIds?: ReadonlySet<string>;
}

/**
 * 过滤 + 分组 + 排序。
 *
 * 返回顺序：组名按中文排序（`zh-Hans-CN`），组内保持后端给的顺序。
 * `enabled` 是该组已勾选的条数（卡片角标用）。
 */
export function groupLibraryMods(
  mods: readonly ModItem[],
  selected: ReadonlySet<string>,
  options: FilterOptions = {},
): ModGroup[] {
  const keyword = String(options.keyword || "").trim().toLowerCase();
  const character = String(options.character || "");
  const otherIds = options.otherIds || new Set<string>();
  const buckets = new Map<string, ModItem[]>();

  for (const mod of mods) {
    if (!isLibraryMod(mod)) continue;
    if (keyword) {
      const name = String(mod.name || "").toLowerCase();
      const group = groupNameOf(mod).toLowerCase();
      if (!name.includes(keyword) && !group.includes(keyword)) continue;
    }
    if (character === OTHER_GROUP_NAME) {
      if (!otherIds.has(String(mod.id))) continue;
    } else if (character && options.characterIds) {
      if (!options.characterIds.has(String(mod.id))) continue;
    } else if (character && groupNameOf(mod) !== character) {
      continue;
    }
    const key = groupNameOf(mod) || "未分类";
    const bucket = buckets.get(key);
    if (bucket) bucket.push(mod);
    else buckets.set(key, [mod]);
  }

  return Array.from(buckets.keys())
    .sort((a, b) => a.localeCompare(b, "zh-Hans-CN"))
    .map((name) => {
      const groupMods = buckets.get(name) || [];
      return {
        name,
        mods: groupMods,
        enabled: groupMods.filter((mod) => selected.has(String(mod.id))).length,
      };
    });
}

export interface SelectionOptions {
  /** 是否允许同角色多个 Mod 同时生效（设置里的「强行关闭角色 Mod 互斥」）。 */
  allowSameCharacter?: boolean;
}

/**
 * 点一下某个 Mod 之后的新勾选集合。
 *
 * 规则（与旧实现逐条一致）：
 *   · 已勾选 → 取消；
 *   · 未勾选 → 勾上；除非允许同角色共存，否则**同时取消同分组的其它 Mod**
 *     （同角色两个 Mod 常常改同一批资源，一起生效会崩游戏）。
 *
 * 返回数组而不是 Set：调用方要把它原样写进 `save_config`。
 */
export function toggleSelection(
  current: readonly string[],
  target: ModItem,
  mods: readonly ModItem[],
  options: SelectionOptions = {},
): string[] {
  const ids = new Set(current.map(String));
  const id = String(target.id);
  if (ids.has(id)) {
    ids.delete(id);
    return Array.from(ids);
  }
  ids.add(id);
  if (!options.allowSameCharacter) {
    const group = groupNameOf(target);
    if (group) {
      for (const other of mods) {
        if (String(other.id) === id) continue;
        if (groupNameOf(other) === group) ids.delete(String(other.id));
      }
    }
  }
  return Array.from(ids);
}

/** 当前勾选集合（真源是配置里的 `selected_mods`）。 */
export function selectedIds(config: { selected_mods?: unknown } | undefined): Set<string> {
  const raw = config && Array.isArray(config.selected_mods) ? config.selected_mods : [];
  return new Set(raw.map(String));
}
/** 香蕉网根分类 → 显示名（只认实测到的三个根；别的原样显示，宁可不翻译也不猜错）。 */
export const SITE_ROOT_LABELS: Readonly<Record<string, string>> = {
  Skins: "皮肤",
  UI: "UI",
  "Other/Misc": "其它",
};

/** 分类根名转成界面要显示的键（未知分类原样返回）。 */
export function siteRootLabel(root: unknown): string {
  const key = String(root || "");
  return SITE_ROOT_LABELS[key] ?? key;
}
