// SPDX-License-Identifier: AGPL-3.0-only
// 真实端口：pywebview 的 `window.pywebview.api`。
//
// ⚠️ 保留历史行为（2026-10-03 修过）：pywebview 的 api **对象先出现、方法随后逐个注入**，
// 所以"就绪"的判据是**这个具体方法已是个函数**，而不是"对象在不在"。
// 只看对象在，会撞上 `api[e] is not a function` 的窗口期（界面上弹红框那条）。
import type { BridgePort } from "./ports";
import type { ApiMethod } from "./types.gen";

type RemoteApi = Record<string, (...args: unknown[]) => unknown>;

interface PywebviewHost {
  api?: RemoteApi;
}

function host(): PywebviewHost | undefined {
  if (typeof window === "undefined") return undefined;
  return (window as unknown as { pywebview?: PywebviewHost }).pywebview;
}

function remoteApi(): RemoteApi | undefined {
  return host()?.api;
}

/** 兜底轮询间隔（配合 pywebviewready 事件，缩短等待尾延迟）。 */
const POLL_MS = 20;

export function createPywebviewPort(): BridgePort {
  return {
    live: true,

    ready(method: ApiMethod): boolean {
      const api = remoteApi();
      return !!api && typeof api[method] === "function";
    },

    async waitReady(method: ApiMethod, timeoutMs: number): Promise<boolean> {
      if (this.ready(method)) return true;
      return new Promise<boolean>((resolve) => {
        let done = false;
        let timer: ReturnType<typeof setTimeout> | null = null;
        const finish = (ok: boolean) => {
          if (done) return;
          done = true;
          if (timer !== null) clearTimeout(timer);
          if (typeof window !== "undefined") {
            window.removeEventListener("pywebviewready", onReady);
          }
          resolve(ok);
        };
        const onReady = () => {
          if (this.ready(method)) finish(true);
        };
        const started = Date.now();
        const tick = () => {
          if (done) return;
          if (this.ready(method)) {
            finish(true);
            return;
          }
          if (Date.now() - started >= timeoutMs) {
            finish(false);
            return;
          }
          timer = setTimeout(tick, POLL_MS);
        };
        if (typeof window !== "undefined") {
          window.addEventListener("pywebviewready", onReady);
        }
        timer = setTimeout(tick, POLL_MS);
      });
    },

    async invoke<R>(method: ApiMethod, args: readonly unknown[]): Promise<R> {
      const api = remoteApi();
      const fn = api && api[method];
      if (!fn) throw new Error(`PyWebview API is not ready (missing method: ${method})`);
      return (await fn.apply(api, args as unknown[])) as R;
    },

    reportError(kind: string, message: string): void {
      const api = remoteApi();
      const fn = api && api["log_frontend_error"];
      if (!fn) return;
      try {
        fn.apply(api, [`${kind}: ${message}`]);
      } catch {
        /* 上报失败不能再抛，否则递归 */
      }
    },
  };
}
