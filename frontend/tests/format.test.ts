// SPDX-License-Identifier: AGPL-3.0-only
// 单位格式化的边界：这次重构最容易"顺手优化"出差异的地方（速度、进度都靠它）。
import { describe, expect, it } from "vitest";

import { fmtTime, humanSize } from "../src/domain/format";

describe("humanSize", () => {
  it("0 / 负数 / 非数字都回 0 B（速度字段是浮点 EMA，可能给出奇怪值）", () => {
    expect(humanSize(0)).toBe("0 B");
    expect(humanSize(-5)).toBe("0 B");
    expect(humanSize(undefined)).toBe("0 B");
    expect(humanSize("abc")).toBe("0 B");
  });

  it("1 KB 以下保留一位小数（不能出现 9.513806651037655 B 这种串）", () => {
    expect(humanSize(512)).toBe("512.0 B");
    expect(humanSize(9.513806651037655)).toBe("9.5 B");
  });

  it("1 KB ~ 10 KB 保留一位小数，10 KB 起取整", () => {
    expect(humanSize(1433)).toBe("1.4 KB");
    expect(humanSize(15360)).toBe("15 KB");
  });

  it("1 MB 起保留一位小数", () => {
    expect(humanSize(1572864)).toBe("1.5 MB");
  });
});

describe("fmtTime", () => {
  it("按 mm:ss 补零", () => {
    expect(fmtTime(0)).toBe("00:00");
    expect(fmtTime(59)).toBe("00:59");
    expect(fmtTime(60)).toBe("01:00");
    expect(fmtTime(3661)).toBe("61:01");
  });

  it("负数与非法值回落到 00:00", () => {
    expect(fmtTime(-3)).toBe("00:00");
    expect(fmtTime(NaN)).toBe("00:00");
  });
});
