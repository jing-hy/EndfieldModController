// SPDX-License-Identifier: AGPL-3.0-only
// 公告的数据适配（纯函数）：后端 state.announcements 的字段名以 alerts 模块为准，
// 这里做容错（title/name、body/message/text、level/kind 都可能叫法不同）——
// 一处改名就整条不显示，是踩过的坑。

/** 归一后的一条公告（界面直接可用）。 */
export interface NormalizedAnnouncement {
  key: string;
  title: string;
  body: string;
  level: string;
  link: string;
}

/**
 * 把后端给的任意列表归一成公告数组：
 * id 缺失时用下标兜底（去重键仍稳定）；标题与正文都空的条目直接丢掉。
 */
export function normalizeAnnouncements(raw: unknown): NormalizedAnnouncement[] {
  const list = Array.isArray(raw) ? raw : [];
  return list
    .map((item, index) => {
      const entry = (item || {}) as Record<string, unknown>;
      return {
        key: String(entry.id ?? entry.key ?? index),
        title: String(entry.title ?? entry.name ?? ""),
        body: String(entry.body ?? entry.message ?? entry.text ?? ""),
        level: String(entry.level ?? entry.kind ?? "info"),
        link: String(entry.link ?? entry.url ?? ""),
      };
    })
    .filter((entry) => entry.title || entry.body);
}
