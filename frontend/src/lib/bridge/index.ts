// SPDX-License-Identifier: AGPL-3.0-only
// 桥接**组合根**：决定用哪个端口，并给页面层一个类型化的 call()。
//
// 端口选择规则（写死在这里，别在页面里判断）：
//   · 演示构建（VITE_UI_DEMO=1）→ 模拟端口；
//   · 正式包（PROD）→ 永远是真实端口，**绝不降级**（否则"桥没起来"会被静默掩盖）；
//   · 开发服务器里浏览器直开（没有 pywebview）→ 模拟端口，方便调界面与截图。
import type { BridgeErrorSink, BridgePort } from "./ports";
import type { ApiArgs, ApiMethod, ApiResult } from "./types.gen";
import { createPywebviewPort } from "./pywebview";
import { createTauriPort, hasTauriBridge } from "./tauri";

export type { BridgePort, BridgeErrorSink } from "./ports";
export type { ApiArgs, ApiMethod, ApiResult, ApiSignatureMap } from "./types.gen";
export { API_METHODS, API_METHODS_BY_GROUP } from "./types.gen";

/** 等桥就绪的上限（旧实现 15 秒）。 */
export const READY_TIMEOUT_MS = 15000;

let injected: BridgePort | null = null;
let cache: BridgePort | null = null;
let sink: BridgeErrorSink | null = null;

/** 注入端口（用例 / 截图脚本用）；传 null 恢复默认选择。 */
export function setBridgePort(port: BridgePort | null): void {
  injected = port;
  cache = null;
}

/** 注入"调用失败怎么告诉用户"（由界面层在启动时接上；桥接层自己不弹窗）。 */
export function setBridgeErrorSink(next: BridgeErrorSink | null): void {
  sink = next;
}

/** 只有开发/演示用得到；正式构建里 shouldUseMock 的第二个条件会被折叠掉。 */
function hasRealBridge(): boolean {
  if (typeof window === "undefined") return false;
  const host = (window as unknown as { pywebview?: { api?: unknown } }).pywebview;
  return !!host && !!host.api;
}

let pending: Promise<BridgePort> | null = null;

/**
 * 取当前端口（懒建并缓存；注入优先）。
 *
 * 模拟端口与夹具走**动态 import**：正式构建里 `VITE_UI_DEMO` 是常量、这段分支被折叠掉，
 * rollup 才摇得掉演示数据（有守护测试检查产物里不含夹具文案）。
 */
export async function ensureBridge(): Promise<BridgePort> {
  if (injected) return injected;
  if (cache) return cache;
  if (!pending) {
    // ⚠️ 条件必须能**编译期折叠**：正式构建里 __UI_DEMO__ 是 false、PROD 是 true，
    // 整个 if 变成 false ⇒ 下面两个动态 import 与 mock/fixtures 一起被摇掉。
    pending = (async () => {
      if (hasTauriBridge()) {
        cache = createTauriPort();
        return cache;
      }
      if (__UI_DEMO__ || (!import.meta.env.PROD && !hasRealBridge())) {
        const [{ createMockPort }, { scenarioFromUrl }] = await Promise.all([
          import("./mock"),
          import("./fixtures"),
        ]);
        cache = createMockPort(scenarioFromUrl());
        return cache;
      }
      cache = createPywebviewPort();
      return cache;
    })();
  }
  return pending;
}

/** 已建好的端口（没建过就是 null；给需要同步判断的调用方用）。 */
export function currentPort(): BridgePort | null {
  return injected || cache;
}

/** 桥是否就绪；给了方法名就要求那个方法已经能调。 */
export function bridgeReady(method?: ApiMethod): boolean {
  const port = currentPort();
  if (!port) return false;
  if (!method) return port.live;
  return port.ready(method);
}

/** 等到某个具体方法出现（最多 timeout 毫秒）。 */
export async function waitForBridge(
  timeout = READY_TIMEOUT_MS,
  method?: ApiMethod,
): Promise<boolean> {
  const port = await ensureBridge();
  if (!method) return true;
  return port.waitReady(method, timeout);
}

/**
 * 调一个后端方法。
 *
 * 行为与旧 `lib/bridge.js` 一致：方法没就绪就先等；失败先告诉用户（注入的 sink），再原样抛。
 *
 * 两条重载（顺序不能换）：
 *   ① **带签名的调用**：方法名写死成字面量时，实参按后端注解检查、返回值按后端注解推断；
 *   ② **兜底**：方法名是变量（按设置项 / 开关表分派）时照旧宽松，调用方自己写 `as X` 收窄。
 * 显式泛型 `call<X>(...)` 走的是②，只换返回类型、不额外收紧实参。
 */
export async function call<K extends ApiMethod>(
  method: K,
  ...args: ApiArgs<K>
): Promise<ApiResult<K>>;
export async function call<R = unknown>(method: ApiMethod, ...args: unknown[]): Promise<R>;
export async function call<R = unknown>(method: ApiMethod, ...args: unknown[]): Promise<R> {
  const port = await ensureBridge();
  if (!port.ready(method)) {
    const ok = await port.waitReady(method, READY_TIMEOUT_MS);
    if (!ok) throw new Error(`PyWebview API is not ready (missing method: ${method})`);
  }
  try {
    return await port.invoke<R>(method, args);
  } catch (err) {
    const message = err instanceof Error ? err.message : String(err);
    if (sink) {
      try {
        await sink(`${method} failed:\n${message}`);
      } catch {
        /* 提示失败不能再抛，否则把原始错误也盖掉 */
      }
    }
    throw err;
  }
}

/**
 * 静默调用：失败**不**弹窗、原样抛给调用方。
 *
 * 给轮询类调用用（界面自动化每 300ms 一次、崩溃轮询每 3 秒一次）：这类调用失败是常态
 * （桥刚起、窗口正在关），弹窗会把用户淹掉，调用方自己决定记不记日志。
 */
export async function callQuiet<K extends ApiMethod>(
  method: K,
  ...args: ApiArgs<K>
): Promise<ApiResult<K>>;
export async function callQuiet<R = unknown>(
  method: ApiMethod,
  ...args: unknown[]
): Promise<R>;
export async function callQuiet<R = unknown>(
  method: ApiMethod,
  ...args: unknown[]
): Promise<R> {
  const port = await ensureBridge();
  if (!port.ready(method)) {
    const ok = await port.waitReady(method, READY_TIMEOUT_MS);
    if (!ok) throw new Error(`PyWebview API is not ready (missing method: ${method})`);
  }
  return port.invoke<R>(method, args);
}

/** 把前端异常报给后端日志（桥不可用时静默丢弃）。 */
export function reportFrontendError(kind: string, message: unknown): void {
  const port = currentPort();
  if (!port) return; // 桥还没建：这时后端也没日志可写，静默即可
  try {
    port.reportError(kind, String(message ?? ""));
  } catch {
    /* 上报失败不能再抛，否则递归 */
  }
}