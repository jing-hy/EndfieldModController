// SPDX-License-Identifier: AGPL-3.0-only
// Mod 库判断的边界：分组/过滤/互斥 —— 这三条错一条，用户会看到"Mod 不见了"或"两个同角色一起生效崩游戏"。
import { describe, expect, it } from "vitest";

import {
  groupLibraryMods,
  isLibraryMod,
  OTHER_GROUP_NAME,
  selectedIds,
  toggleSelection,
} from "../src/domain/modlib";
import type { ModItem } from "../src/domain/types";

const mod = (id: string, group: string, extra: Partial<ModItem> = {}): ModItem => ({
  id,
  name: `${group} ${id}`,
  path: `C:/library/${id}`,
  group,
  kind: "character",
  conflict_group: group,
  char_confidence: "high",
  char_candidates: [],
  char_guess: "",
  duplicate_of: "",
  requires: [],
  source: "",
  source_id: "",
  site_category: "",
  site_category_root: "",
  source_page: "",
  cover: "",
  source_root: "",
  ...extra,
});

const MODS: ModItem[] = [
  mod("a1", "莱万汀"),
  mod("a2", "莱万汀"),
  mod("b1", "佩丽卡"),
  mod("c1", "未分类", { kind: "unknown", conflict_group: "" }),
  mod("d1", "_deps", { kind: "dependency" }),
  mod("e1", "UI", { kind: "assist" }),
];

describe("isLibraryMod", () => {
  it("依赖组、依赖/工具/辅助类型都不进服装 Mod 页", () => {
    expect(MODS.filter(isLibraryMod).map((m) => m.id)).toEqual(["a1", "a2", "b1", "c1"]);
  });
});

describe("groupLibraryMods", () => {
  it("按分组归并，组名按中文排序，enabled 是组内已勾选数", () => {
    const groups = groupLibraryMods(MODS, new Set(["a1"]));
    // 中文排序（zh-Hans-CN）：莱 lan < 佩 pei < 未 wei
    expect(groups.map((g) => g.name)).toEqual(["莱万汀", "佩丽卡", "未分类"]);
    const lai = groups.find((g) => g.name === "莱万汀");
    expect(lai?.mods).toHaveLength(2);
    expect(lai?.enabled).toBe(1);
  });

  it("搜索同时匹配名字与分组名（不区分大小写）", () => {
    expect(groupLibraryMods(MODS, new Set(), { keyword: "莱万" })).toHaveLength(1);
    const byName = groupLibraryMods(MODS, new Set(), { keyword: "A1" });
    expect(byName.flatMap((g) => g.mods.map((m) => m.id))).toEqual(["a1"]);
  });

  it("角色视图只看该角色；「其他」按后端给的 id 名单匹配（不能拿分组名比）", () => {
    expect(groupLibraryMods(MODS, new Set(), { character: "佩丽卡" })[0].mods.map((m) => m.id)).toEqual(["b1"]);
    const other = groupLibraryMods(MODS, new Set(), {
      character: OTHER_GROUP_NAME,
      otherIds: new Set(["c1"]),
    });
    expect(other.flatMap((g) => g.mods.map((m) => m.id))).toEqual(["c1"]);
  });
});

describe("toggleSelection", () => {
  it("点已勾选的取消、点未勾选的加上", () => {
    expect(toggleSelection(["a1"], MODS[0], MODS)).toEqual([]);
    expect(toggleSelection([], MODS[0], MODS)).toEqual(["a1"]);
  });

  it("默认互斥：勾上同角色的另一个会把前一个取消", () => {
    expect(toggleSelection(["a1"], MODS[1], MODS)).toEqual(["a2"]);
  });

  it("允许同角色共存时两个都留着", () => {
    expect(toggleSelection(["a1"], MODS[1], MODS, { allowSameCharacter: true }).sort()).toEqual([
      "a1",
      "a2",
    ]);
  });

  it("分组名回落（conflict_group 为空时用 group）仍算同组 —— 与旧行为一致，改动前要用户拍板", () => {
    // ⚠️ 现状：两个都叫「未分类」的 Mod 也会互相取消。这是既有语义（旧实现同样回落 group），
    //    本轮只做搬运、不改产品语义；是否要让「未分类」不互斥，需要维护者决定。
    const loose = mod("x1", "未分类", { conflict_group: "" });
    const otherLoose = mod("x2", "未分类", { conflict_group: "" });
    expect(toggleSelection([String(otherLoose.id)], loose, [loose, otherLoose])).toEqual(["x1"]);
  });
});

describe("selectedIds", () => {
  it("从配置里取勾选集合；脏数据当空集", () => {
    expect(Array.from(selectedIds({ selected_mods: ["a", 1] }))).toEqual(["a", "1"]);
    expect(selectedIds({}).size).toBe(0);
    expect(selectedIds(undefined).size).toBe(0);
  });
});

describe("characterIds", () => {
  it("角色卡片计数与点开列表同源：conflict_group 与角色名不同时仍按 characterIds 展示", () => {
    const adminMod = mod("m1", "管理员", { name: "女管理员外观", conflict_group: "管理员" });
    const otherMod = mod("m2", "小刻", { name: "小刻外观" });
    const groups = groupLibraryMods([adminMod, otherMod], new Set(), {
      character: "女管理员",
      characterIds: new Set(["m1"]),
    });
    expect(groups).toHaveLength(1);
    expect(groups[0].mods.map((m) => m.id)).toEqual(["m1"]);
  });
});
