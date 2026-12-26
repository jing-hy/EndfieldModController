// SPDX-License-Identifier: AGPL-3.0-only
// 辅助页**领域判断**的用例：子类分组顺序、壁纸互斥、其它子类不互斥。
//
// 这两条都是用户点名要过的行为（2026-10-03）：「辅助 Mod 是标签，卡片里要按子类细分」
// 「你壁纸互斥还是没做」。互斥实现复用 `domain/modlib.toggleSelection`，这里钉语义。
import { describe, expect, it } from "vitest";
import { assistGroups, assistToggle, autoDisabledNames } from "../src/domain/assist";

const MODS = [
  { id: "w1", name: "壁纸一", kind: "assist", group: "加载页与壁纸" },
  { id: "w2", name: "壁纸二", kind: "assist", group: "加载页与壁纸" },
  { id: "u1", name: "隐藏界面", kind: "assist", group: "界面功能类" },
  { id: "u2", name: "去水印", kind: "assist", group: "界面功能类" },
  { id: "x1", name: "奇怪子类", kind: "assist", group: "ZZ 未登记" },
  { id: "s1", name: "皮肤一", kind: "character", group: "莱万汀" },
];

describe("辅助 Mod 的子类分组（domain/assist）", () => {
  it("只收 kind=assist；已知子类按固定顺序，未知子类排在最后", () => {
    const groups = assistGroups(MODS, new Set(["w1"]));
    expect(groups.map((group) => group.name)).toEqual(["加载页与壁纸", "界面功能类", "ZZ 未登记"]);
    expect(groups[0].enabled).toBe(1);
    expect(groups[0].layout).toBe("wallpaper");    // 壁纸类用大封面卡
    expect(groups[1].layout).toBe("compact");      // 功能性用紧凑行
  });
});

describe("辅助 Mod 的开关互斥（domain/assist）", () => {
  it("壁纸之间互斥（并报出被关掉的名字）；其它子类之间不互斥", () => {
    const before = ["w1"];
    const next = assistToggle(before, MODS[1], MODS);
    expect(next).toEqual(["w2"]);
    expect(autoDisabledNames(before, next, MODS)).toEqual(["壁纸一"]);

    const free = assistToggle(["u1"], MODS[3], MODS);
    expect(new Set(free)).toEqual(new Set(["u1", "u2"]));
    expect(autoDisabledNames(["u1"], free, MODS)).toEqual([]);
  });

  it("手动关闭自己时不误报被互斥关掉", () => {
    const nextW = assistToggle(["w1"], MODS[0], MODS);
    expect(nextW).toEqual([]);
    expect(autoDisabledNames(["w1"], nextW, MODS, "w1")).toEqual([]);

    const nextU = assistToggle(["u1", "u2"], MODS[2], MODS);
    expect(nextU).toEqual(["u2"]);
    expect(autoDisabledNames(["u1", "u2"], nextU, MODS, "u1")).toEqual([]);
  });
});
