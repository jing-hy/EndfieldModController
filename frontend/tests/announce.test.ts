// SPDX-License-Identifier: AGPL-3.0-only
// 公告适配的边界：字段叫法不同、id 缺失、标题正文都空 —— 都按"不炸且不显示空公告"处理。
import { describe, expect, it } from "vitest";

import { normalizeAnnouncements } from "../src/domain/announce";

describe("normalizeAnnouncements", () => {
  it("非数组输入返回空列表（后端字段缺失时界面不该抛错）", () => {
    expect(normalizeAnnouncements(undefined)).toEqual([]);
    expect(normalizeAnnouncements(null)).toEqual([]);
    expect(normalizeAnnouncements({})).toEqual([]);
  });

  it("title/name、body/message/text、level/kind 三种叫法都能认", () => {
    const [item] = normalizeAnnouncements([
      { name: "维护通知", text: "今晚更新", kind: "warn", url: "https://example.com" },
    ]);
    expect(item.title).toBe("维护通知");
    expect(item.body).toBe("今晚更新");
    expect(item.level).toBe("warn");
    expect(item.link).toBe("https://example.com");
  });

  it("id 缺失时用下标兜底（去重键仍然稳定）", () => {
    const items = normalizeAnnouncements([{ title: "A" }, { title: "B" }]);
    expect(items.map((i) => i.key)).toEqual(["0", "1"]);
  });

  it("标题与正文都为空的条目被丢掉（不留空公告）", () => {
    const items = normalizeAnnouncements([{ id: 1 }, { id: 2, body: "有正文" }]);
    expect(items).toHaveLength(1);
    expect(items[0].key).toBe("2");
  });
});
