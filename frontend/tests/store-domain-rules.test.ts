// SPDX-License-Identifier: AGPL-3.0-only
// 商城页**判断**的边界用例（纯函数，不挂组件）：
// R18 三档的取舍、要看/要摘的图、认输时机、分类数字跟谁走、补页与放行条件。
//
// 断言口径：只钉"返回值/判定"，不钉实现细节（改名不该让它们变红）。
import { describe, expect, it } from "vitest";
import {
  appendItems,
  downloadActionOf,
  headAgeOf,
  indexAgeOf,
  nextPageOf,
  pickPending,
  pickSettled,
  resolveNsfw,
  rowsWithCounts,
  shouldFill,
  stallReached,
  updateCountOf,
} from "../src/domain/store";

describe("R18 三档：config 是权威，localStorage 只回填", () => {
  it("config 合法就用 config（哪怕 localStorage 记的是另一档）", () => {
    expect(resolveNsfw("hide", "show")).toBe("hide");
  });

  it("config 没值/非法时才用 localStorage 回填", () => {
    expect(resolveNsfw("", "show")).toBe("show");
    expect(resolveNsfw(undefined, "blur")).toBe("blur");
    // 后端可能把值存成大写/脏值：都算"没值"
    expect(resolveNsfw("HIDE", "show")).toBe("show");
  });

  it("两边都不合法 ⇒ 回默认「模糊」（不许变成隐藏或显示）", () => {
    expect(resolveNsfw("", "")).toBe("blur");
    expect(resolveNsfw(null, "nope")).toBe("blur");
  });
});

describe("后台取图：要看哪些、哪些该从等待清单里摘掉", () => {
  const files = { "https://img/a.jpg": "a.jpg" };

  it("pickPending = 还没到位的（已在本地的不重复要）", () => {
    expect(pickPending(["https://img/a.jpg", "https://img/b.jpg"], files)).toEqual(["https://img/b.jpg"]);
  });

  it("pickSettled = 已经到位的（这些才该从等待清单里删）", () => {
    expect(pickSettled(["https://img/a.jpg", "https://img/b.jpg"], files)).toEqual(["https://img/a.jpg"]);
  });

  it("空 URL / 重复 URL 不许污染等待清单", () => {
    expect(pickPending(["", "https://img/b.jpg", "https://img/b.jpg"], files)).toEqual(["https://img/b.jpg"]);
  });

  it("认输按**进展**判：连续 stallMs 没进展才算，刚到点不算", () => {
    const base = { lastProgressAt: 1000, stallMs: 120000 };
    expect(stallReached({ ...base, now: 1000 + 90000 })).toBe(false);
    expect(stallReached({ ...base, now: 1000 + 120000 })).toBe(false); // 正好到点仍在等
    expect(stallReached({ ...base, now: 1000 + 120001 })).toBe(true);
  });
});

describe("分页与补页", () => {
  it("还没有条目时一律从第 1 页开始（重置列表的语义）", () => {
    expect(nextPageOf(7, 0)).toBe(1);
    expect(nextPageOf(1, 24)).toBe(2);
  });

  it("第一页替换、后面的页追加（顺序不许乱）", () => {
    expect(appendItems([1, 2], [3], false)).toEqual([1, 2, 3]);
    expect(appendItems([1, 2], [9], true)).toEqual([9]);
  });

  it("补页只在「还有更多 + 空闲 + 不在详情 + 哨兵够近」时发生", () => {
    const near = { sentinelTop: 100, viewportBottom: 800 };
    expect(shouldFill({ hasMore: true, busy: false, detailOpen: false, ...near })).toBe(true);
    expect(shouldFill({ hasMore: false, busy: false, detailOpen: false, ...near })).toBe(false);
    expect(shouldFill({ hasMore: true, busy: true, detailOpen: false, ...near })).toBe(false);
    expect(shouldFill({ hasMore: true, busy: false, detailOpen: true, ...near })).toBe(false);
    // 哨兵还在很下面 ⇒ 别提前把后面的页全拉下来
    expect(shouldFill({ hasMore: true, busy: false, detailOpen: false, sentinelTop: 5000, viewportBottom: 800 })).toBe(false);
  });
});

describe("分类栏的数字跟列表同源（关键词大小写/空格不影响）", () => {
  it("标签上的数 = 索引里数出来的条数，而不是站点自报的旧数字", () => {
    const rows = [
      { id: 1, name: "Skins", count: 999 },
      { id: 2, name: "UI", count: 999 },
    ];
    const lookup = {
      roots: { skins: 7, ui: 0 },
      characters: {},
    };
    const out = rowsWithCounts(rows, "roots", lookup);
    expect(out.map((row) => row.count)).toEqual([7, 0]);
  });

  it("没有索引计数时才退回站点自报的 count", () => {
    const rows = [{ id: 1, name: "Skins", count: 3 }];
    expect(rowsWithCounts(rows, "roots", null)[0].count).toBe(3);
  });
});

describe("时龄换算：不同时龄给不同的单位/数值", () => {
  it("索引：两分钟内算刚刚，之后按分/时/天", () => {
    expect(indexAgeOf({ age: 30 })).toEqual({ unit: "now", value: 0 });
    expect(indexAgeOf({ age: 600 })).toEqual({ unit: "minute", value: 10 });
    expect(indexAgeOf({ age: 7200 })).toEqual({ unit: "hour", value: 2 });
    expect(indexAgeOf({ age: 172800 })).toEqual({ unit: "day", value: 2 });
  });

  it("顶部检查：没有 head_at 就不说；有的话最多到「小时前」", () => {
    expect(headAgeOf({ head_age: 600 })).toBeNull();
    expect(headAgeOf({ head_at: 1, head_age: 20 })).toEqual({ unit: "now", value: 0 });
    expect(headAgeOf({ head_at: 1, head_age: 86400 * 3 })).toEqual({ unit: "hour", value: 72 });
  });
});

describe("扫描结果只读它该读的字段", () => {
  it("可更新条数 = updates 的长度（缺字段时是 0，不是崩溃）", () => {
    expect(updateCountOf({ updates: [{ id: 1 }, { id: 2 }] })).toBe(2);
    expect(updateCountOf({})).toBe(0);
    expect(updateCountOf(null)).toBe(0);
  });
});

describe("商城主按钮状态（已安装 / 更新 / 已加入下载 / 下载）", () => {
  it("已安装且无更新 ⇒ 显示「已安装」并禁用", () => {
    expect(downloadActionOf({ id: 1, installed: true, update_available: false }, false))
      .toEqual({ label: "已安装", kind: "secondary", disabled: true });
  });

  it("已安装且有更新 ⇒ 显示「更新」并保持可点", () => {
    expect(downloadActionOf({ id: 2, installed: true, update_available: true, has_files: true }, false))
      .toEqual({ label: "更新", kind: "primary", disabled: false });
  });

  it("已加入下载队列 ⇒ 优先显示「已加入下载」并禁用", () => {
    expect(downloadActionOf({ id: 3, installed: true, update_available: true }, true))
      .toEqual({ label: "已加入下载", kind: "secondary", disabled: true });
  });

  it("未安装 ⇒ 显示「下载」，无文件时禁用", () => {
    expect(downloadActionOf({ id: 4, installed: false, has_files: true }, false))
      .toEqual({ label: "下载", kind: "primary", disabled: false });
    expect(downloadActionOf({ id: 5, installed: false, has_files: false }, false))
      .toEqual({ label: "下载", kind: "primary", disabled: true });
  });
});
