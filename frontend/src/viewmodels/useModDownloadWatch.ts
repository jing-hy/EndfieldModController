// SPDX-License-Identifier: AGPL-3.0-only
// 「Mod 下载」的**边沿提醒**（依赖页守着的那份历史行为）。
//
// 为什么要单独一个视图模型：
//   · 下载的**界面**（进度/速度/日志/控制按钮）2026-10-07 起整体搬到「下载」页，依赖页不再显示；
//   · 但当年用户点名要的几条**提醒**是挂在依赖页轮询上的（下载完弹一次、失败建议开加速器、
//     「需手动解压」要给出源文件与目标目录），搬走界面时把那半段留下了；
//   · 于是把它抽成一个只做提醒、不碰界面的模块：依赖页轮询时顺带调一次 `check()`，
//     行为与改造前一致（每条只提醒一次、边沿用"上一轮还在下 → 这一轮 done"判定）。
//
// ⚠️ 已知遗留（见交付报告）：这三类提醒最终应该归到「下载」页；本轮不越界改别的页面。
import { call } from "../lib/bridge.js";
import { t } from "../lib/i18n.js";
import { refreshState, store } from "../store.js";
import { showAlert, showModalDialog, showToast } from "../lib/dialog.js";

interface ModDownloadItem {
  status?: string;
  name?: string;
  url?: string;
  message?: string;
  group?: string;
  slow?: boolean;
  unreachable?: boolean;
  source_path?: string;
  path?: string;
  target_dir?: string;
  [extra: string]: unknown;
}

interface ModDownloadSnapshot {
  items?: ModDownloadItem[];
  done?: boolean;
  [extra: string]: unknown;
}

export function useModDownloadWatch(options: { onNeedConfirm?: () => void | Promise<void> } = {}) {
  /** 已经提示过「失败 / 太慢」的任务（每个只弹一次，否则每秒轮询都会弹）。 */
  const warned = new Set<string>();
  let manualShown = false;
  /** 上一轮是否有任务在跑 —— 用来捕捉"刚下完"那一刻，只弹一次。 */
  let wasActive = false;

  const nameOf = (item: ModDownloadItem) => item.name || item.url || t("（未命名）");

  function isActive(snapshot: ModDownloadSnapshot, items: ModDownloadItem[]): boolean {
    // 有任务就算活跃：任务刚起来时后端还在"读取香蕉网信息"（十几到几十秒），
    // 那段时间 `done` 还没置位，必须当成正在跑，否则界面一直显示"未开始"。
    return items.length > 0 && !snapshot.done;
  }

  /** 「需手动解压」：包原样留在磁盘上，必须同时告诉用户**它在哪**与**该解到哪**。 */
  async function promptManualUnzip(items: ModDownloadItem[]) {
    const manual = items.filter((item) => item.status === "需手动解压");
    if (!manual.length || manualShown) return;
    manualShown = true;
    const first = manual[0] || {};
    const choice = await showModalDialog({
      title: manual.length + " " + t("个包需手动解压"),
      message: [
        t("这些包无法自动解压，已原样留在磁盘上："),
        "",
        ...manual.slice(0, 8).map((item) => "· " + (item.source_path || item.path || item.name || "?")),
        manual.length > 8 ? t("…另有") + " " + (manual.length - 8) + t(" 个") : "",
        "",
        t("**应该解压到**（把 Mod 文件夹放这里）："),
        "  " + String(first.target_dir || store.state.library || t("（Mod 库目录）")),
        "",
        t("解压后把里面的 Mod 文件夹放进上面的目录，再点「重新扫描」。"),
        "",
        t("提示损坏多为下载出错，重下一次即可。"),
      ].filter((line) => line !== "").join("\n"),
      okText: t("打开下载目录"), cancelText: t("知道了"),
      extraButtons: [{ text: t("打开 Mod 库目录"), value: "library" }],
    });
    if (choice === "library") {
      try {
        const dirs = (await call("log")) as Record<string, unknown> | null;
        const lib = String((dirs && dirs.library) || first.target_dir || "");
        if (lib) await call("open_path_in_explorer", lib, true);
      } catch { /* call 已弹窗 */ }
      return;
    }
    if (!choice) return;
    const result = (await call("open_download_dir")) as Record<string, unknown> | null;
    if (result && result.ok === false) {
      showToast(String(result.message || t("打不开下载目录")), "danger");
    }
  }

  /** 下载失败：说清"是网络问题、建议开加速器"，而不是只报一句失败。 */
  async function promptFailures(items: ModDownloadItem[]) {
    for (const item of items) {
      const key = String(item.url || item.name || "");
      if (!/失败/.test(String(item.status || ""))) continue;
      if (warned.has(key)) continue;
      warned.add(key);
      const message = String(item.message || "");
      const sluggish = item.slow === true || item.unreachable === true
        || /太慢|慢到|超时|timed out|timeout|无法访问|连不上|卡死/i.test(message);
      await showModalDialog({
        title: sluggish ? t("下载源不可用") : t("Mod 下载失败"),
        message: sluggish
          ? [
              "「" + (item.name || key) + "」" + t("没能下下来："),
              "",
              message || "",
              "",
              t("**香蕉网直连常只有 10 KB/s，多半不是你或程序的问题。"),
              "",
              t("建议："),
              t("· 开加速器或 VPN 后重试"),
              t("· 去「下载」页点「继续」接着下"),
              t("· 确认设置里「下载加速」没关"),
            ].filter((line) => line !== "").join("\n")
          : ["「" + (item.name || key) + "」" + t("下载失败："), "", message || t("（详见「下载」页日志）")].join("\n"),
        okText: t("知道了"), showCancel: false,
      });
    }
  }

  /**
   * 刚下完那一刻弹一次结果（形态照拖入 zip 那套：报角色、没识别出来就提示去「⋯ → 更换归属」）。
   *
   * ⚠️ 状态口径必须按后端定义的字符串来（2026-10-04 修）：`已暂停`/`已终止`/`需手动解压`
   * 都不算"已完成"，只有 `已入库` 才代表真的进库了 —— 否则用户点了暂停却看到"已下载并入库"。
   */
  async function promptDone(items: ModDownloadItem[]) {
    const imported = items.filter((item) => String(item.status || "") === "已入库");
    const badItems = items.filter((item) => /失败/.test(String(item.status || "")));
    const stopped = items.filter((item) => /^(已暂停|已终止)$/.test(String(item.status || "")));
    const manualItems = items.filter((item) => String(item.status || "") === "需手动解压");
    const unknown = imported.filter((item) => !item.group);
    if (stopped.length) {
      const onlyPaused = stopped.every((item) => String(item.status) === "已暂停");
      if (onlyPaused && !imported.length && !badItems.length && !manualItems.length) {
        return; // 手动暂停不弹窗打扰
      }
      const isPaused = stopped.some((item) => String(item.status) === "已暂停");
      if (!isPaused || imported.length || badItems.length) {
        await showAlert(
          isPaused ? t("Mod 下载已暂停") : t("Mod 下载已终止"),
          (isPaused ? t("已停下（断点保留）。") : t("已终止（半成品已清理）。")) + "\n\n"
            + (imported.length
              ? t("本次已经完成入库") + " " + imported.length + t(" 个：") + "\n"
                + imported.map((item) => "· " + nameOf(item)).join("\n") + "\n\n"
              : "")
            + (isPaused
              ? t("还有") + " " + stopped.filter((item) => String(item.status) === "已暂停").length + " "
                + t("个没下完") + t(" —— ") + t("去「下载」页点「继续」接着下，已下的不用重来。")
              : t("没下完的可在「下载」页重新开始。")),
        );
      }
    } else if (imported.length) {
      const lines = imported.map((item) =>
        "· " + nameOf(item) + (item.group ? t(" —— ") + t("识别为") + "「" + item.group + "」" : ""));
      if (unknown.length && options.onNeedConfirm) {
        await options.onNeedConfirm();
      }
      await showAlert(
        t("Mod 下载完成"),
        t("已下载并入库") + " " + imported.length + t(" 个（列表已刷新）：") + "\n" + lines.join("\n") + "\n\n"
          + (badItems.length ? t("另有") + " " + badItems.length + t(" 个失败，可在「下载」页重试。") + "\n\n" : "")
          + (unknown.length
            ? t("有") + " " + unknown.length + t(" 个没识别出角色（") + unknown.map(nameOf).join(t("、"))
              + t("），已在角色确认窗打开（或去 Mod 库页设置归属）。")
            : ""),
      );
    } else if (manualItems.length) {
      await showAlert(t("需要手动解压"),
        manualItems.map((item) => "· " + nameOf(item) + "\n    " + (item.message || "")).join("\n"));
    } else if (badItems.length) {
      await showAlert(t("Mod 下载失败"),
        badItems.map((item) => "· " + nameOf(item) + t("：") + (item.message || item.status)).join("\n"));
    }
  }

  /** 轮询一次（依赖页的定时器调用它）。任何失败都静默 —— 没有 Mod 下载任务很正常。 */
  async function check() {
    try {
      const snapshot = (await call("mod_download_progress")) as ModDownloadSnapshot | null;
      if (!snapshot) return;
      const items = Array.isArray(snapshot.items) ? snapshot.items : [];
      const active = isActive(snapshot, items);
      if (active) await promptManualUnzip(items);
      await promptFailures(items);
      if (wasActive && snapshot.done) {
        // 下完要重新扫描并刷新界面 —— 否则服装/辅助页看不到新下的 Mod。
        try {
          await call("scan");
          await refreshState();
        } catch {
          /* 刷不动不影响弹窗 */
        }
        await promptDone(items);
      }
      wasActive = active;
    } catch {
      /* 没有 Mod 下载任务很正常 */
    }
  }

  return { check };
}
