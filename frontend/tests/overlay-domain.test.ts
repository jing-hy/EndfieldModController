// SPDX-License-Identifier: AGPL-3.0-only
// 覆盖层的**判断**（src/domain/overlay.ts）单测：档位前进、灰行、状态点、
// 重载合并窗口、分组排序、分组视图缺档位的补齐。全是纯函数，不碰 DOM 与桥接。
import { describe, expect, it } from "vitest";
import {
  disabledReason,
  displayName,
  flattenMods,
  isActionDisabled,
  mergeActionState,
  modPreview,
  modScore,
  nextIndex,
  panelPhase,
  progressText,
  RELOAD_HINT_MS,
  reloadHintActive,
  reloadHintVisible,
  sortGroups,
  stateBadge,
  switchableCount,
} from "../src/domain/overlay";
import type { OverlayAction, OverlayGroup } from "../src/domain/overlay";

const action = (patch: Partial<OverlayAction> = {}): OverlayAction => ({
  wire_id: 1,
  label: "Outfit",
  hint: "服装",
  switchable: true,
  ...patch,
});

const group = (patch: Partial<OverlayGroup> = {}): OverlayGroup => ({
  char_group: "安洁莉娜",
  mods: [{ mod_name: "服装包", actions: [action()] }],
  ...patch,
});

describe("档位循环：点一下的下一档", () => {
  it("正常前进并在末尾回到第一档", () => {
    expect(nextIndex(0, 3)).toBe(1);
    expect(nextIndex(1, 3)).toBe(2);
    expect(nextIndex(2, 3)).toBe(0);
  });

  it("没记录过档位（-1）或越界 ⇒ 落到第一档", () => {
    expect(nextIndex(-1, 3)).toBe(0);
    expect(nextIndex(9, 3)).toBe(0);
  });

  it("没有候选档 ⇒ -1（后端也切不动，界面不该假装切了）", () => {
    expect(nextIndex(0, 0)).toBe(-1);
    expect(nextIndex(0, Number.NaN)).toBe(-1);
  });
});

describe("灰行：哪些行不能从面板改", () => {
  it("switchable=false 或带 unsupported_reason 都算灰行", () => {
    expect(isActionDisabled(action())).toBe(false);
    expect(isActionDisabled(action({ switchable: false }))).toBe(true);
    expect(isActionDisabled(action({ unsupported_reason: "按下即复位，没有可保存的档位" }))).toBe(true);
    expect(isActionDisabled(null)).toBe(true);
  });

  it("灰行的原因说人话：后端原文优先，没有就给兜底", () => {
    expect(disabledReason(action({ unsupported_reason: "候选档位为空" }))).toBe("候选档位为空");
    expect(disabledReason(action({ switchable: false }))).toBe("不能从面板切换");
    expect(disabledReason(action())).toBe("");
  });

  it("档位徽章：没记录过就说「未记录」，不显示空白", () => {
    expect(progressText(action({ current: "A" }))).toBe("A");
    expect(progressText(action({ current: "" }))).toBe("未记录");
    expect(displayName(action({ hint: "", label: "Outfit" }))).toBe("Outfit");
  });
});

describe("状态点：已连接 / 重载中 / 未连接", () => {
  it("游戏在跑 ⇒ ok；没在跑 ⇒ idle", () => {
    expect(stateBadge({ game_running: true, reload_busy: false })).toEqual({
      tone: "ok", textKey: "已连接",
    });
    expect(stateBadge({ game_running: false, reload_busy: false }).tone).toBe("idle");
  });

  it("重载中优先于已连接（用户点完最想知道重载发出去没有）", () => {
    expect(stateBadge({ game_running: true, reload_busy: true })).toEqual({
      tone: "busy", textKey: "重载中",
    });
  });

  it("没有状态数据时不炸，按未连接处理", () => {
    expect(stateBadge(null).tone).toBe("idle");
  });
});

describe("重载提示", () => {
  it("显不显示由后端状态决定（按着 Alt 才显示）", () => {
    expect(reloadHintVisible({ reload_waiting_alt: true })).toBe(true);
    expect(reloadHintVisible({ reload_busy: true })).toBe(false);
    expect(reloadHintVisible(null)).toBe(false);
  });

  it("最短显示时长内有效，过了就自己过期（防一闪而过）", () => {
    expect(reloadHintActive(1000, 1000)).toBe(true);
    expect(reloadHintActive(1000 + RELOAD_HINT_MS - 1, 1000)).toBe(true);
    expect(reloadHintActive(1000 + RELOAD_HINT_MS, 1000)).toBe(false);
  });

  it("没点过重载（null）或时间戳倒流都不显示", () => {
    expect(reloadHintActive(5000, null)).toBe(false);
    expect(reloadHintActive(4000, 5000)).toBe(false);
  });
});

describe("分组排序与卡片信息", () => {
  it("角色按中文排、组内 Mod 按中文排（刷新后也不会乱）", () => {
    const groups = sortGroups([
      { char_group: "Zeta", mods: [{ mod_name: "b", actions: [] }, { mod_name: "a", actions: [] }] },
      { char_group: "Alpha", mods: [{ mod_name: "c", actions: [] }] },
    ]);
    expect(groups.map((g) => g.char_group)).toEqual(["Alpha", "Zeta"]);
    expect(groups[1].mods.map((m) => m.mod_name)).toEqual(["a", "b"]);
  });

  it("摊平后每张卡带角色名与唯一 key（面板不分角色横条）", () => {
    const mods = flattenMods([group()]);
    expect(mods).toHaveLength(1);
    expect(mods[0].char_group).toBe("安洁莉娜");
    expect(mods[0].key).toBe("安洁莉娜::服装包");
  });

  it("卡片分数与预览：可切换数 / 总数 / 前两个动作名", () => {
    const mod = {
      mod_name: "服装包",
      actions: [action({ wire_id: 1 }), action({ wire_id: 2, switchable: false }), action({ wire_id: 3, label: "三" })],
    };
    expect(modScore(mod)).toEqual({ switchable: 2, total: 3 });
    expect(modPreview(mod)).toEqual(["服装", "服装"]);
    expect(switchableCount([{ char_group: "x", mods: [mod] }])).toBe(2);
  });
});

describe("分组视图缺档位：从扁平 actions 补齐", () => {
  it("按 wire_id 合并 index/current（后端 groups 不带档位）", () => {
    const groups = [group({ mods: [{ mod_name: "服装包", actions: [action({ wire_id: 7 })] }] })];
    const merged = mergeActionState(groups, [action({ wire_id: 7, index: 1, current: "B" })]);
    expect(merged[0].mods[0].actions[0].current).toBe("B");
    expect(merged[0].mods[0].actions[0].index).toBe(1);
    // 原地那份不动（纯函数）
    expect(groups[0].mods[0].actions[0].current).toBeUndefined();
  });

  it("扁平清单里没有的动作保持原样（不会凭空造档位）", () => {
    const groups = [group({ mods: [{ mod_name: "服装包", actions: [action({ wire_id: 8 })] }] })];
    const merged = mergeActionState(groups, [action({ wire_id: 7, current: "B" })]);
    expect(merged[0].mods[0].actions[0].current).toBeUndefined();
  });
});

describe("主状态判据（谁压过谁）", () => {
  it("首次说明 > 加载 > 出错 > 空 > 就绪", () => {
    expect(panelPhase({ introPending: true, loading: true, fatal: "x", modCount: 3 })).toBe("intro");
    expect(panelPhase({ introPending: false, loading: true, fatal: "x", modCount: 3 })).toBe("loading");
    expect(panelPhase({ introPending: false, loading: false, fatal: "x", modCount: 3 })).toBe("error");
    expect(panelPhase({ introPending: false, loading: false, fatal: "", modCount: 0 })).toBe("empty");
    expect(panelPhase({ introPending: false, loading: false, fatal: "", modCount: 2 })).toBe("ready");
  });
});
