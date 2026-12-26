// SPDX-License-Identifier: AGPL-3.0-only
// 辅助页的**判断**（纯函数）：哪些 Mod 属于这一页、怎么按子类分组、点一下切换什么。
//
// ⚠️ 与「服装 Mod」页的关系：**选择与互斥的规则只有一份**（`domain/modlib.ts` 的
// `toggleSelection` / `selectedIds` / `groupNameOf`），本文件只做辅助页特有的那部分
// （清单过滤 + 子类顺序 + 两种卡片形态 + 壁纸互斥的开关位），**不复制**通用规则。
import { toggleSelection } from "./modlib";
import type { ModItem } from "./types";

/** 壁纸类分组名（与后端 `core.WALLPAPER_GROUP` 对齐；壁纸之间互斥）。 */
export const WALLPAPER_GROUP = "加载页与壁纸";

/**
 * 子类展示顺序（= 页内顺序，固定）。
 *
 * 「贴图替换类」与壁纸并列（用户 2026-10-03：「那个能不能和皮肤 mod 做区分，算辅助 mod，
 * 然后给个其他 group（其他和壁纸那些并列）」）—— 它放的是"只替换贴图、不换模型"的 Mod。
 */
export const ASSIST_GROUP_ORDER: readonly string[] = [
  "加载页与壁纸",
  "贴图替换类",
  "界面功能类",
  "工具画质类",
  "其它辅助",
];

/** 认不出子类时落到这个组。 */
export const FALLBACK_GROUP = "其它辅助";

/** 卡片形态：壁纸类像"一件作品"用大封面卡；功能性 Mod 没有观赏性，用紧凑行。 */
export type AssistLayout = "wallpaper" | "compact";

export interface AssistGroup {
  name: string;
  mods: ModItem[];
  /** 该组已启用的条数（组头角标用）。 */
  enabled: number;
  layout: AssistLayout;
}

/** 这一页的清单：`state.mods` 里 `kind === "assist"` 的那些。 */
export function assistMods(mods: readonly ModItem[] | undefined): ModItem[] {
  return (mods || []).filter((mod) => String(mod.kind || "") === "assist");
}

/** 是不是壁纸类（壁纸之间互斥）。 */
export function isWallpaper(mod: ModItem | null | undefined): boolean {
  return String((mod && mod.group) || "") === WALLPAPER_GROUP;
}

/** 这一页每张卡用哪种形态。 */
export function layoutOf(groupName: string): AssistLayout {
  return groupName === WALLPAPER_GROUP ? "wallpaper" : "compact";
}

/**
 * 按子类分组。
 *
 * 顺序：`ASSIST_GROUP_ORDER` 里的子类按该顺序在前，其余子类按名字排序接在后面。
 * 空组不出现（组头只报"有东西的组"，否则一屏全是 0）。
 */
export function assistGroups(
  mods: readonly ModItem[] | undefined,
  selected: ReadonlySet<string>,
): AssistGroup[] {
  const buckets = new Map<string, ModItem[]>();
  for (const mod of assistMods(mods)) {
    const key = String(mod.group || FALLBACK_GROUP);
    const bucket = buckets.get(key);
    if (bucket) bucket.push(mod);
    else buckets.set(key, [mod]);
  }
  const known = ASSIST_GROUP_ORDER.filter((name) => buckets.has(name));
  const rest = Array.from(buckets.keys())
    .filter((name) => !ASSIST_GROUP_ORDER.includes(name))
    .sort((a, b) => a.localeCompare(b, "zh-Hans-CN"));
  return [...known, ...rest].map((name) => {
    const groupMods = buckets.get(name) || [];
    return {
      name,
      mods: groupMods,
      enabled: groupMods.filter((mod) => selected.has(String(mod.id))).length,
      layout: layoutOf(name),
    };
  });
}

/**
 * 点一下某个辅助 Mod 之后的新勾选集合。
 *
 * 规则（与改造前逐条一致）：
 *  · 已勾选 → 取消；
 *  · 未勾选 → 勾上；
 *  · **壁纸类互斥**：开一张壁纸会先关掉同组其它壁纸（用户 2026-10-03：「你壁纸互斥还是没做」）。
 *    这条**不看**设置里的「强行关闭角色 Mod 互斥」—— 它与后端的壁纸组语义一致，不是"角色互斥"；
 *  · 其它子类之间**不**互斥（两个"隐藏 UI"是可以同时开的）。
 *
 * 互斥本身复用 `domain/modlib.ts` 的 `toggleSelection`：把"允许同组共存"设成
 * `!isWallpaper(target)` 就是上面那条规则，不需要第二份实现。
 */
export function assistToggle(
  current: readonly string[],
  target: ModItem,
  mods: readonly ModItem[],
): string[] {
  return toggleSelection(current, target, mods, { allowSameCharacter: !isWallpaper(target) });
}

/** 这次切换**顺带关掉**了哪些（返回名字；用于 toast「壁纸互斥，已关掉：X」）。
 *  必须传入 `targetId` 排除用户亲手关掉的那一项，否则每次手动关闭都会误报“互斥关掉”。 */
export function autoDisabledNames(
  before: readonly string[],
  after: readonly string[],
  mods: readonly ModItem[],
  targetId?: string,
): string[] {
  const kept = new Set(after.map(String));
  const selfId = targetId !== undefined ? String(targetId) : "";
  const turnedOff = before
    .map(String)
    .filter((id) => !kept.has(id) && (!selfId || id !== selfId));
  if (!turnedOff.length) return [];
  const nameOf = new Map(mods.map((mod) => [String(mod.id), String(mod.name || mod.id)]));
  return turnedOff.map((id) => nameOf.get(id) || id);
}

