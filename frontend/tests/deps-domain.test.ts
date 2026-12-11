// SPDX-License-Identifier: AGPL-3.0-only
// 依赖页**领域判断**的用例：进度口径、缺失与可选、dry-run 清单整形。
//
// 进度那几条断言来自真实投诉（2026-10-03）：字节口径优先 / 完成即 100% / 异常退出不许谎报 /
// 界面上不许出现 23.76781745624384% 这种数。依赖页本身不再画进度条，但状态机仍要守住
// （换到「下载」页展示时直接复用）。
import { describe, expect, it } from "vitest";
import {
  componentTone, dependencyCheckList, dependencyProgress, depsFromReport, summarizeDeps,
} from "../src/domain/deps";

describe("依赖进度口径（domain/deps）", () => {
  it("字节口径优先且取整；跑完有结果即 100%；跑完没结果不许谎报", () => {
    // 跑着：字节口径压过项数口径，并且是整数
    expect(dependencyProgress({ running: true, percent: 20, byte_percent: 23.76, expected_bytes: 1000 }).percent)
      .toBe(24);
    // 没有字节口径才退回项数口径
    expect(dependencyProgress({ running: true, percent: 37 }).percent).toBe(37);
    // 跑完且有结果 → 100（不许"完成 + 一半"）
    expect(dependencyProgress({
      running: false, byte_percent: 50, expected_bytes: 1000, results: [{ status: "updated" }],
    }).percent).toBe(100);
    // 跑完但没有任何结果（异常退出）→ 停在原处
    expect(dependencyProgress({
      running: false, byte_percent: 40, expected_bytes: 1000, results: [],
    }).percent).toBe(40);
  });
});

describe("组件清单整形与计数（domain/deps）", () => {
  const report = {
    manifest: {
      dlssnr_40: { display: "DLSS-NR（40 系）", status: "缺失", present: false, optional: true },
      xxmi: { display: "XXMI 启动器", status: "已安装", present: true, version: "3.0" },
      efmi: { display: "EFMI", status: "缺失", present: false, latest: "1.2", update_available: true },
    },
    required: ["d3d11.dll"],
  };

  it("可选组件没装不算缺失（走 muted），真缺的才算缺失", () => {
    const items = depsFromReport(report);
    const summary = summarizeDeps(items);
    expect(summary.total).toBe(3);
    expect(summary.ready).toBe(1);
    expect(summary.missing).toBe(1);             // 只有 efmi（可选那个不算）
    expect(summary.optionalMissing).toBe(1);
    expect(componentTone(items[0])).toBe("muted");
    expect(componentTone(items[2])).toBe("danger");
  });

  it("dry-run 结果的分流：缺的进「缺失」，有更新的进「可更新」", () => {
    const list = dependencyCheckList({
      components: [
        { display: "A", installed: true, update_available: true },
        { display: "B", installed: false },
      ],
    });
    expect(list.missing).toEqual(["B"]);
    expect(list.updatable).toEqual(["A"]);
  });
});
