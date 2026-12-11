// SPDX-License-Identifier: AGPL-3.0-only
// ⚠️ 兼容门面（2026-12-11）：桥接实现已经迁到 `./bridge/`（端口 + 组合根），
// 这里只保留旧调用点认识的四个导出与**旧行为**：
//   * 桥没就绪 → 等到具体方法出现（最多 15 秒）；
//   * 调用失败 → 弹窗告知 + 原样抛出（调用方依赖这个行为做错误分支）；
//   * 前端异常 → 上报后端日志（log_frontend_error）。
//
// 新代码请直接用 `./bridge`（类型化 call + 端口注入），不要从这里 import。
import {
  call as bridgeCall,
  callQuiet as bridgeCallQuiet,
  bridgeReady as portReady,
  waitForBridge as portWait,
  reportFrontendError as portReport,
  setBridgeErrorSink,
} from "./bridge/index";

// 失败提示由界面层注入（桥接层本身不认识弹窗组件，避免分层反向依赖）。
setBridgeErrorSink(async (message) => {
  const { showAlert } = await import("./dialog.js");
  await showAlert(message);
});

export const call = bridgeCall;

/** 静默调用：失败不弹窗、原样抛（轮询类：3 秒一次的状态轮询失败是常态，弹窗会把用户淹掉）。 */
export const callQuiet = bridgeCallQuiet;

export function bridgeReady(method) {
  return portReady(method);
}

export function waitForBridge(timeout, method) {
  return portWait(timeout, method);
}

export function reportFrontendError(kind, msg) {
  return portReport(kind, msg);
}
