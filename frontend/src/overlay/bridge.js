// SPDX-License-Identifier: AGPL-3.0-only
// 覆盖层专用的最小桥接（自动适配 Tauri 原生窗口与旧 pywebview 宿主）。
//
// 为什么不用主界面的 `lib/bridge.js`：那条链在调用失败时会**弹系统对话框**
// （showAlert），而覆盖层是透明置顶窗口，弹框会穿透到游戏画面、还可能抢焦点。
// 这里失败一律变成面板内的一条提示。

const READY_TIMEOUT_MS = 15000;

function tauriInvoke() {
  const tauri = window.__TAURI_INTERNALS__;
  return tauri && typeof tauri.invoke === "function" ? tauri.invoke.bind(tauri) : null;
}

function api() {
  return (window.pywebview && window.pywebview.api) || null;
}

export function ready(method) {
  if (tauriInvoke()) return true;
  const bridge = api();
  if (!bridge) return false;
  if (!method) return true;
  return typeof bridge[method] === "function";
}

export async function waitReady(method, timeout = READY_TIMEOUT_MS) {
  if (ready(method)) return true;
  const started = Date.now();
  while (Date.now() - started < timeout) {
    await new Promise((resolve) => setTimeout(resolve, 100));
    if (ready(method)) return true;
  }
  return false;
}

export async function call(method, ...args) {
  const invoke = tauriInvoke();
  if (invoke) {
    if (method === "panel_drag") {
      await invoke("overlay_drag");
      return { ok: true };
    }
    if (method === "close") {
      await invoke("overlay_hide");
      return { ok: true };
    }
    return await invoke("backend_invoke", {
      method: "overlay_call",
      args: [method, ...args],
    });
  }
  if (!ready(method)) {
    const ok = await waitReady(method);
    if (!ok) throw new Error("后端接口还没就绪：" + method);
  }
  return await api()[method](...args);
}
