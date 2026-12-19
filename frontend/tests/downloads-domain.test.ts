// SPDX-License-Identifier: AGPL-3.0-only
// 下载页**领域层**的用例（纯函数）：分区、进度口径、速度文案、停滞判定。
//
// 断言口径：只测"输入什么、判断出什么"，不测文案以外的界面 —— 这里测的每一句
// 都会被视图原样显示，所以数值与边界就是契约（0 / 未知总量 / 极慢 / 已完成）。
import { describe, expect, it } from "vitest";
import {
  avatarStats,
  clampPercent,
  evaluateStall,
  isActiveStatus,
  itemPercent,
  itemTone,
  officialItemTone,
  officialStats,
  progressText,
  queueStats,
  sampleOf,
  showsSpeed,
  speedText,
  splitItems,
  STALL_WINDOW_MS,
  taskPercent,
  totalSpeed,
  type DownloadItem,
  type DownloadTask,
} from "../src/domain/downloads";

function item(extra: Partial<DownloadItem> = {}): DownloadItem {
  return {
    id: "a", url: "", origin_url: "", name: "", title: "", author: "", version: "",
    page: "", site_category: "", status: "下载中", message: "", percent: 0, received: 0,
    size: 0, speed_bps: 0, path: "", source_path: "", target_dir: "", retired: [],
    unreachable: false, stalled: false, cover_data: "",
    ...extra,
  };
}

function task(extra: Partial<DownloadTask> = {}): DownloadTask {
  return {
    id: "mods", kind: "mods", title: "", status: "", running: false, done: true,
    percent: 0, byte_percent: 0, done_bytes: 0, total_bytes: 0, speed_bps: 0,
    message: "", log: [], items: [], counts: {}, started_at: "", dir: "",
    controls: [], paused: false, stopped: false,
    ...extra,
  };
}

describe("队列分区", () => {
  it("已入库的项单独一份，「队列」保持后端给的顺序", () => {
    const items = [
      item({ id: "1", status: "下载中" }),
      item({ id: "2", status: "已入库" }),
      item({ id: "3", status: "等待中" }),
      item({ id: "4", status: "已入库" }),
    ];
    const { pending, done } = splitItems(items);
    expect(pending.map((i) => i.id)).toEqual(["1", "3"]);
    expect(done.map((i) => i.id)).toEqual(["2", "4"]);
  });

  it("空 / null 都当成没有项（页面据此决定画不画队列卡）", () => {
    expect(splitItems(null)).toEqual({ pending: [], done: [] });
    expect(splitItems([])).toEqual({ pending: [], done: [] });
  });
});

describe("队列统计（角标数字）", () => {
  it("失败与在跑的条数分开数，imported 优先用后端计数", () => {
    const items = [
      item({ id: "1", status: "下载中" }),
      item({ id: "2", status: "失败" }),
      item({ id: "3", status: "已入库" }),
    ];
    const stats = queueStats(items, { imported: 7, failed: 0 });
    expect(stats.entries).toBe(3);
    expect(stats.pending).toBe(2);
    expect(stats.done).toBe(1);
    expect(stats.failed).toBe(1);
    expect(stats.active).toBe(1);
    expect(stats.imported).toBe(7);
    expect(stats.hasQueue).toBe(true);
  });

  it("没有后端计数时 imported 退回已入库条数", () => {
    const stats = queueStats([item({ id: "1", status: "已入库" })], null);
    expect(stats.imported).toBe(1);
  });
});

describe("速度文案（0 / 极慢 / 已完成）", () => {
  it("没有速度时给「—」，不给 0 B/s", () => {
    expect(speedText(0)).toBe("—");
    expect(speedText(-1)).toBe("—");
    expect(speedText(Number.NaN)).toBe("—");
    expect(speedText(undefined)).toBe("—");
  });

  it("不到 1 KB/s 说明在动但很慢，其余按单位走", () => {
    expect(speedText(500)).toBe("<1 KB/s");
    expect(speedText(1024)).toBe("1.0 KB/s");
    expect(speedText(3 * 1048576)).toBe("3.0 MB/s");
  });
});

describe("单项速度的显示口径", () => {
  it("只有「下载中」才显示速度 —— 其余状态的 speed_bps 是残留值", () => {
    expect(showsSpeed(item({ status: "下载中", speed_bps: 1024 }))).toBe(true);
    for (const status of ["解压中", "已入库", "已暂停", "已终止", "失败", "需手动解压", "等待中"]) {
      expect(showsSpeed(item({ status, speed_bps: 1024 })), status).toBe(false);
    }
    expect(showsSpeed(item({ status: "下载中", speed_bps: 0 }))).toBe(false);
    expect(showsSpeed(null)).toBe(false);
  });
});

describe("进度口径", () => {
  it("总量未知时只给已收，不编一个假分母", () => {
    expect(progressText({ received: 1048576, size: 0 })).toBe("1.0 MB");
    expect(progressText({ received: 0, size: 0 })).toBe("0 B");
  });

  it("有总量时给「已收 / 总量」", () => {
    expect(progressText({ received: 1048576, size: 2097152 })).toBe("1.0 MB / 2.0 MB");
  });

  it("百分数一律夹在 0..100（NaN / 负数 / 超界都夹住）", () => {
    expect(clampPercent(Number.NaN)).toBe(0);
    expect(clampPercent(-5)).toBe(0);
    expect(clampPercent(140)).toBe(100);
    expect(clampPercent("42")).toBe(42);
  });

  it("任务已完成且有总量时直接给 100（后端可能停在 99.x）", () => {
    expect(taskPercent(task({ done: true, total_bytes: 100, byte_percent: 99.4 }))).toBe(100);
    expect(taskPercent(task({ done: false, total_bytes: 100, byte_percent: 99.4 }))).toBe(99.4);
    expect(taskPercent(null)).toBe(0);
  });

  it("取消 / 终止 / 暂停 / 有失败项时，绝不强制显示 100%", () => {
    expect(taskPercent(task({ done: true, total_bytes: 100, byte_percent: 42, cancelled: true }))).toBe(42);
    expect(taskPercent(task({ done: true, total_bytes: 100, byte_percent: 42, stopped: true }))).toBe(42);
    expect(taskPercent(task({ done: true, total_bytes: 100, byte_percent: 42, paused: true }))).toBe(42);
    expect(taskPercent(task({ done: true, total_bytes: 100, byte_percent: 60, counts: { failed: 1 } }))).toBe(60);
  });

  it("项的 percent 还是 0 但字节在动时按字节补一个（别看着像卡住）", () => {
    expect(itemPercent(item({ percent: 0, received: 512, size: 2048 }))).toBe(25);
    // 没有分母时不做补偿
    expect(itemPercent(item({ percent: 0, received: 512, size: 0 }))).toBe(0);
    // 后端已经给了正数就照用
    expect(itemPercent(item({ percent: 40, received: 512, size: 2048 }))).toBe(40);
  });
});

describe("停滞判定", () => {
  const now = 100_000;

  it("不在跑的一律 idle（已入库 / 失败 / 暂停都不该报停滞）", () => {
    for (const status of ["已入库", "失败", "已暂停", "已终止"]) {
      expect(evaluateStall(sampleOf({ received: 0 }, now - 60_000), item({ status }), now)).toBe("idle");
      expect(isActiveStatus(status)).toBe(false);
    }
  });

  it("后端标记优先：unreachable / stalled 直接照它说", () => {
    expect(evaluateStall(null, item({ unreachable: true }), now)).toBe("unreachable");
    expect(evaluateStall(null, item({ stalled: true }), now)).toBe("stalled");
  });

  it("等待中 / 读取香蕉网信息 = 还没开始传，不算停滞", () => {
    expect(evaluateStall(null, item({ status: "等待中" }), now)).toBe("warming");
    expect(evaluateStall(null, item({ status: "读取香蕉网信息" }), now)).toBe("warming");
  });

  it("连续 8 秒字节不动且速度为 0 ⇒ 停滞", () => {
    const prev = { received: 1024, at: now - STALL_WINDOW_MS };
    expect(evaluateStall(prev, item({ received: 1024, speed_bps: 0 }), now)).toBe("stalled");
    // 只过了 5 秒还不算（别一抖就报停滞）
    expect(evaluateStall({ received: 1024, at: now - 5000 }, item({ received: 1024, speed_bps: 0 }), now)).toBe("moving");
  });

  it("还在涨字节 ⇒ 一直在动；字节变小（换线路重下）也不算停滞", () => {
    expect(evaluateStall({ received: 1024, at: now - 60_000 }, item({ received: 4096, speed_bps: 0 }), now)).toBe("moving");
    expect(evaluateStall({ received: 4096, at: now - 60_000 }, item({ received: 512, speed_bps: 0 }), now)).toBe("moving");
  });

  it("速度为正但低于 64 KB/s ⇒ 很慢（不是停滞）", () => {
    expect(evaluateStall({ received: 1024, at: now - 60_000 }, item({ received: 1024, speed_bps: 20 * 1024 }), now)).toBe("slow");
    expect(evaluateStall(null, item({ received: 0, speed_bps: 20 * 1024 }), now)).toBe("slow");
    expect(evaluateStall(null, item({ received: 0, speed_bps: 2 * 1048576 }), now)).toBe("moving");
  });
});

describe("状态色调与另外两类任务", () => {
  it("未知状态按中性处理，不猜", () => {
    expect(itemTone("天外飞仙")).toBe("muted");
    expect(itemTone("已入库")).toBe("success");
    expect(itemTone("失败")).toBe("danger");
    expect(officialItemTone("已完成")).toBe("success");
    expect(officialItemTone("失败")).toBe("danger");
    expect(officialItemTone("下载中")).toBe("accent");
    expect(officialItemTone("重试中 (2/3)")).toBe("accent");
    expect(officialItemTone("已取消")).toBe("muted");
    expect(officialItemTone("等待中")).toBe("muted");
  });

  it("官方修复：总数缺省用 items 长度，remaining 原样带出来", () => {
    const stats = officialStats(task({
      kind: "official",
      counts: {},
      items: [item({ status: "已完成" }), item({ status: "失败" })],
      verify: { remaining: ["a.dll"] },
    }));
    expect(stats).toEqual({ done: 1, failed: 1, total: 2, remaining: ["a.dll"] });
  });

  it("角色立绘：按张数给进度与文案", () => {
    expect(avatarStats(task({ kind: "avatars", total: 40, finished: 12, percent: 30 })))
      .toEqual({ finished: 12, total: 40, percent: 30, text: "12 / 40" });
  });

  it("总速度只加正数（NaN / 负数不许污染汇总）", () => {
    expect(totalSpeed([
      task({ speed_bps: 1024 }),
      task({ speed_bps: -5 }),
      task({ speed_bps: Number.NaN }),
      task({ speed_bps: 2048 }),
    ])).toBe(3072);
  });
});