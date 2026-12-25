// SPDX-License-Identifier: AGPL-3.0-only
// 侧栏「下载」徽标的轮询（视图模型）。
//
// 只问**轻量接口** downloads_active_count（不像 downloads_snapshot 那样构造整份清单 + 封面），
// 失败静默保持上一次的数字 —— 徽标不该因为一次网络抖动弹窗打断用户。
import { call, currentPort } from "../lib/bridge/index";
import { store } from "../store.js";

/** 轮询间隔（旧实现就是 2 秒）。 */
export const POLL_INTERVAL_MS = 2000;

export function useDownloadsBadge() {
  let timer: ReturnType<typeof setInterval> | null = null;
  let polling = false;

  async function pollOnce(): Promise<void> {
    if (polling) return;
    // 没有端口（预览页 / 浏览器直开）时直接跳过，别让 call() 等满 15 秒。
    if (!currentPort()) return;
    polling = true;
    try {
      const result = (await call("downloads_active_count")) as { active?: number } | null;
      store.activeDownloads = Number((result && result.active) || 0);
    } catch {
      /* 静默：下次轮询再说 */
    } finally {
      polling = false;
    }
  }

  function start(intervalMs: number = POLL_INTERVAL_MS): void {
    stop();
    void pollOnce();
    timer = setInterval(() => {
      if (!document.hidden) void pollOnce();
    }, intervalMs);
  }

  function stop(): void {
    if (timer) {
      clearInterval(timer);
      timer = null;
    }
  }

  return { start, stop, pollOnce };
}
