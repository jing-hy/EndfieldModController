// SPDX-License-Identifier: AGPL-3.0-only
// 桥接**端口**（前端领域自己声明的接口）：视图模型只认这一层，不认 pywebview。
//
// 真实实现在 `pywebview.ts`（正式包），模拟实现在 `mock.ts`（开发 / 截图 / 用例），
// 由组合根 `index.ts` 注入 —— 与后端的「端口由领域声明、适配器实现」同一条规矩。
import type { ApiMethod } from "./types.gen";

/** 调用失败时给用户看的东西（由组合根注入，桥接层自己不弹窗）。 */
export interface BridgeErrorSink {
  (message: string): void | Promise<void>;
}

export interface BridgePort {
  /** 这个方法现在能不能调（桥可能刚起来、方法还没挂上）。 */
  ready(method: ApiMethod): boolean;
  /** 等到这个具体方法出现；超时返 false。 */
  waitReady(method: ApiMethod, timeoutMs: number): Promise<boolean>;
  /** 真正调用。实现层负责把平台差异吞掉，失败原样抛。 */
  invoke<R>(method: ApiMethod, args: readonly unknown[]): Promise<R>;
  /** 把前端异常报给后端日志（桥没就绪时静默丢弃）。 */
  reportError(kind: string, message: string): void;
  /** 这个端口背后有没有真的后端（模拟端口为 false，用于"浏览器直开"判断）。 */
  readonly live: boolean;
}
