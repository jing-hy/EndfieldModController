// SPDX-License-Identifier: AGPL-3.0-only
// 真实端口（Tauri v2）：通过 `window.__TAURI_INTERNALS__.invoke` 调 Rust 路由层。
// 端口与 Token 完全保留在 Rust 侧，前端零感知；未来迁入 Rust 的方法只需改 Rust 路由表。
import type { BridgePort } from "./ports";
import type { ApiMethod } from "./types.gen";

interface TauriInternals {
  invoke?: (cmd: string, args?: Record<string, unknown>) => Promise<unknown>;
}

interface BackendStatus {
  state?: string;
  message?: string;
  detail?: string | null;
}

function tauriInvoke(): TauriInternals["invoke"] | undefined {
  if (typeof window === "undefined") return undefined;
  return (window as unknown as { __TAURI_INTERNALS__?: TauriInternals }).__TAURI_INTERNALS__?.invoke;
}

export function hasTauriBridge(): boolean {
  return typeof tauriInvoke() === "function";
}

const POLL_MS = 50;

export function createTauriPort(): BridgePort {
  let backendReady = false;
  let lastError: string | null = null;

  async function refreshStatus(): Promise<"ready" | "failed" | "pending"> {
    const inv = tauriInvoke();
    if (!inv) return "pending";
    try {
      const status = (await inv("backend_status")) as BackendStatus | null;
      if (status?.state === "ready") {
        backendReady = true;
        lastError = null;
        return "ready";
      }
      if (status?.state === "failed") {
        lastError = status.detail || status.message || "后台服务启动失败";
        return "failed";
      }
      return "pending";
    } catch {
      return "pending";
    }
  }

  return {
    live: true,

    ready(_method: ApiMethod): boolean {
      return hasTauriBridge() && backendReady;
    },

    async waitReady(_method: ApiMethod, timeoutMs: number): Promise<boolean> {
      if (backendReady && hasTauriBridge()) return true;
      const started = Date.now();
      while (Date.now() - started < timeoutMs) {
        const st = await refreshStatus();
        if (st === "ready") return true;
        if (st === "failed") {
          console.error("[tauri-bridge] backend failed:", lastError);
          if (typeof window !== "undefined") {
            window.dispatchEvent(new CustomEvent("emc-boot-error", { detail: lastError }));
          }
          return false;
        }
        await new Promise((resolve) => setTimeout(resolve, POLL_MS));
      }
      return false;
    },

    async invoke<R>(method: ApiMethod, args: readonly unknown[]): Promise<R> {
      const inv = tauriInvoke();
      if (!inv) throw new Error(`Tauri bridge is not ready (missing method: ${method})`);
      return (await inv("backend_invoke", { method, args: Array.from(args) })) as R;
    },

    reportError(kind: string, message: string): void {
      const inv = tauriInvoke();
      if (!inv) return;
      try {
        void inv("backend_invoke", {
          method: "log_frontend_error",
          args: [`${kind}: ${message}`],
        }).catch(() => {
          /* 上报失败不能再抛，否则递归 */
        });
      } catch {
        /* 同上 */
      }
    },
  };
}
