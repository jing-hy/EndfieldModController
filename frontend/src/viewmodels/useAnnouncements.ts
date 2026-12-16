// SPDX-License-Identifier: AGPL-3.0-only
// 外壳的公告消费与"程序在桌面运行"提醒（视图模型）。
//
// ⚠️ 幂等是硬要求：后端公告由后台线程稍后才填进去，所以消费要挂在"每次状态刷新之后"，
// 再留启动后的定时兜底。只读一次必然读到空 —— 这是踩过的坑（用户连着两轮说"公告没弹"）。
import { call } from "../lib/bridge.js";
import { t } from "../lib/i18n.js";
import { showModalDialog } from "../lib/dialog.js";
import { refreshState, store } from "../store.js";
import { normalizeAnnouncements, type NormalizedAnnouncement } from "../domain/announce";

export function useAnnouncements(options: { hold?: () => boolean } = {}) {
  const shownNoticeKeys = new Set<string>();
  let desktopRootAsked = false;

  /** 逐条弹公告（一个弹窗只做一件事），弹完记已读。 */
  async function maybeShowAnnouncements(): Promise<void> {
    // 新手引导进行中先压住公告：公告弹窗不能盖在教程上，等教程结束再补弹。
    if (options.hold && options.hold()) return;
    const list = normalizeAnnouncements(store.state && store.state.announcements);
    const fresh = list.filter((n) => !shownNoticeKeys.has(n.key));
    if (!fresh.length) return;
    fresh.forEach((n) => shownNoticeKeys.add(n.key));
    for (const item of fresh as NormalizedAnnouncement[]) {
      try {
        await showModalDialog({
          title: item.title || t("公告"),
          message: item.body || "",
          okText: t("知道了"),
          showCancel: false,
          link: item.link ? { url: item.link, text: item.link } : null,
        } as never);
      } catch {
        /* 弹窗失败不该影响启动 */
      }
    }
    try {
      // 记已读：下次启动不再弹（后端会把这些 id 从公告列表里摘掉）
      await call("announcements_seen", fresh.map((n) => n.key));
    } catch {
      /* 记不上也不影响本次显示 */
    }
  }

  /** 程序没搬离桌面时说一句（正常情况下根本不该出现）。 */
  async function maybePromptDesktopRoot(): Promise<void> {
    if (desktopRootAsked) return;
    const info = (store.state as Record<string, unknown> | undefined)?.desktop_root as
      | { relocate_failed?: boolean; relocate_reason?: string }
      | undefined;
    if (!info || !info.relocate_failed) return;
    desktopRootAsked = true;
    try {
      await showModalDialog({
        title: t("没搬成：程序还在桌面"),
        message: [
          t("在桌面运行会把配置和数据全铺在桌面。"),
          "",
          t("没能自动搬走：") + (info.relocate_reason || t("原因未知")),
          "",
          t("手动把整个文件夹挪到 D:\\EndfieldModController（没 D 盘就 C 盘），"),
          t("再运行里面的 exe。"),
        ].join("\n"),
        okText: t("知道了"),
        showCancel: false,
      });
    } catch {
      /* 弹窗失败不该影响启动 */
    }
  }

  /**
   * 先刷新状态再消费（**不要 await**：刷新失败或悬挂时，消费必须照常跑一次当前快照）。
   * 反过来也一样 —— 消费（可能弹窗）绝不阻塞刷新。
   */
  function refreshThenShowAnnouncements(): void {
    refreshState()
      .catch(() => {})
      .finally(() => {
        maybeShowAnnouncements();
        maybePromptDesktopRoot();
      });
    maybeShowAnnouncements();
    maybePromptDesktopRoot();
  }

  return { maybeShowAnnouncements, maybePromptDesktopRoot, refreshThenShowAnnouncements };
}
