// SPDX-License-Identifier: AGPL-3.0-only
// 外壳的崩溃/注入提醒编排（视图模型）：轮询、异常退出取证、注入失败提醒、强力修复。
//
// 为什么单独一个模块：这段逻辑两百多行、分支多（崩溃归因 / 连续三次失败 / 注入缺失 /
// 重下依赖），和启动遮罩、公告混在一个 setup 里既难测也难读。搬迁时行为一字不改。
import { call, currentPort } from "../lib/bridge/index";
import { t } from "../lib/i18n.js";
import { showModalDialog, showToast } from "../lib/dialog.js";
import { store } from "../store.js";

/** 崩溃轮询间隔（旧实现就是 3 秒）。 */
export const CRASH_POLL_MS = 3000;

export function useCrashWatch() {
  /** 启动后额外补两次（覆盖后端后台线程稍后才写完崩溃包的情况）。 */
  let crashKickTimers: Array<ReturnType<typeof setTimeout>> = [];
let crashTimer: ReturnType<typeof setInterval> | null = null;
let crashPolling = false;

// ── 「这局游戏没带上 ReShade / Mod」提醒（2026-11-30）────────────────────────
// 现场：一键启动按默认路子只打开 XXMI 窗口，用户改从官方启动器进游戏 ⇒ 注入库里的
// d3d12.dll / d3d11.dll 一个都没进进程，ReShade、第一人称、DLSS5 与服装 Mod 全没有。
// 后端一直判得出来（注入时间线里就写着「缺 d3d12.dll、d3d11.dll」），但以前只写日志，
// 用户能看到的只有"ReShade 没反应"。这里摊开说清楚，并给出下一步动作。
const shownInjectionNotices = new Set();
async function maybeShowInjectionNotice(notice: any) {
  if (!notice || !notice.key) return;
  const key = String(notice.key);
  if (shownInjectionNotices.has(key)) return;
  shownInjectionNotices.add(key);   // 先记：弹窗期间轮询再回来也不会重复弹
  const missing = (Array.isArray(notice.missing) ? notice.missing : []).join(" / ");
  const official = String(notice.kind || "") === "official_launcher";
  // ★ 2026-12-05：注入**成功**但游戏没走 D3D11 —— 以前这种情况静默（不弹），
  //   用户只会问"为什么不生效"。用户原话：「现在不是已经有检查 xxmi 是否注入成功的吗，
  //   如果没成功可以弹个弹窗说明」。
  const notD3d11 = String(notice.kind || "") === "not_d3d11";
  const lines = official
    ? [
        t("游戏进程里没有 ReShade 的 d3d12.dll，也没有 EFMI 的 d3d11.dll。"),
        t("这一局是从官方启动器启动的，没经过 XXMI 注入 —— 所以 ReShade（DLSS5 / 第一人称）、"),
        t("统一面板和服装 Mod 都不会生效，和开关开没开无关。"),
        "",
        t("想带上它们：先完全退出游戏，回到已经打开的 XXMI Launcher 窗口点 Start；"),
        t("不要用官方启动器或桌面快捷方式进游戏。"),
      ]
    : notD3d11
    ? [
        t("这一局游戏不是 DX11 启动（命令行里没有 -force-d3d11）。"),
        t("EFMI 的服装 Mod 只在 D3D11 下生效，所以这局的皮肤不会加载 —— 和开关开没开无关。"),
        "",
        t("常见原因：官方启动器（Games.exe）抢在 XXMI 前面把游戏拉起来了。"),
        t("完全退出游戏和官方启动器，再点一次「一键启动」。"),
      ]
    : [
        t("XXMI 的注入库里写着 ") + missing + t("，但游戏进程里找不到它们。"),
        t("这说明注入没成功，不是某个开关没开。"),
        "",
        t("先完全退出游戏，重新从 XXMI Launcher 点 Start 进一次；"),
        t("还是这样就生成一个诊断包发出来。"),
      ];
  try {
    await showModalDialog({
      title: official ? t("这局游戏不是从 XXMI 进的")
        : notD3d11 ? t("这局没走 DX11，服装 Mod 不会生效")
        : t("ReShade / Mod 没进到这局游戏"),
      message: lines.join("\n"),
      okText: t("知道了"),
      showCancel: false,
    });
  } catch { /* 弹窗失败不该影响轮询 */ }
  try { await call("dismiss_injection_notice", key); } catch { /* 清不掉下次再弹一次而已 */ }
}
async function pollCrash() {
  if (crashPolling) return;
  // ⚠️ 没有 pywebview 桥时直接跳过（2026-10-04 修）：`#preview` / `?demo=1` / 直接
  // 用浏览器打开这个页面时没有桥，而 `call()` 内部会 `waitForBridge` **等满 15 秒**
  // 才抛错 —— 每 3 秒一次、每次挂 15 秒，预览页/截图环境控制台会持续刷错误。
  if (!currentPort()) return;
  crashPolling = true;
  try {
    const r: any = await call("crash_bundle_status");
    const fresh = r && r.fresh;
    // ── 连续启动失败 → 「强力修复」（用户 2026-10-05 要求）───────────────────
    // 用户原话：「**如果连续启动三次失败，加个弹窗，做个强力修复功能，一键还原终末地，
    //            然后清空依赖并重新下载**，注意：**还原终末地需要把其他第三方的也还原掉**」。
    // 判据在后端（`crashwatch.strong_repair_status`）：**崩了**或**静默闪退**都计数，
    // 连续 3 次、且这一档还没提示过时 `ready=true`。
    // ⚠️ 顺序是先 `mark_strong_repair_prompted` 再弹 —— 万一弹窗期间轮询又跑一轮，也不会重复弹。
    const sr = r && r.strong_repair;
    if (sr && sr.ready) {
      try { await call("mark_strong_repair_prompted"); } catch { /* 忽略 */ }
      const repairChoice = await strongRepairModal(sr, !!fresh);
      if (repairChoice === "bundle") {
        // 用户想先看诊断包 → 继续往下走原来的崩溃包逻辑（不 return）
      } else {
        if (repairChoice) await forceRepair();
        return;
      }
    }
    if (fresh) {
      const path = String(fresh.path || fresh.bundle || "");
      const reason = String(fresh.reason || "process_disappeared");
      const mods = Array.isArray(fresh.mods) ? fresh.mods : [];
      // ⚠️⚠️ **C12：崩溃弹窗要把"接下来能做什么"给出来**（2026-10-03 补回归）。
      // 0.9.5 的 `showCrashModal`（`app.js:3429-3505`）会按 `cause.kind` 分支，
      // 展示**归因**与"收进包里的终末地日志清单"，并给「**去 Mod 库清理冲突**」+
      // 「**一键关闭其中一个（自行选择）**」两个按钮 → 直接接到 `ConflictDialog`。
      // 换代后这里只弹标题/路径/启用的 Mod，**"崩溃之后怎么处理"这条闭环断了** ——
      // 用户看到"崩了、包在这"，然后呢？还是得自己去库里猜是哪两个冲突。
      const cause = (fresh.cause && typeof fresh.cause === "object") ? fresh.cause : {};
      const kind = String(cause.kind || fresh.cause_kind || "");
      // ⚠️ **判据只认 `kind === "mod_conflict"`**（2026-10-04 修）。原先还看
      // `!!cause.conflict_group || !!cause.conflicts`，而后端 `gpu_compiler` 那条归因
      // **也带 conflicts 列表**（crashwatch 特意把"显卡编译器崩"与"Mod 冲突"分开，
      // 就是为了避免让用户白折腾去清 Mod）—— 多加这两个条件等于把它又合并回去了。
      const isConflict = kind === "mod_conflict";
      // 崩溃后的**建议动作**（用户 2026-10-05：「崩溃不要卸掉功能，应该弹窗建议清空依赖
      // 并重新下载重试」）。后端只在"崩在图形/注入链那层"时才给 advice（实测判据：
      // WER 故障模块 / DLSS5 插件自己的崩溃记录落在 dxgi / d3d11 / d3d12 / nvngx…），
      // 所以这里不自己判断"该不该重装"，只负责把它摆出来 + 给一个能点的按钮。
      const advice = (fresh.advice && typeof fresh.advice === "object") ? fresh.advice : {};
      const canRedownload = String(advice.action || "") === "reset_dependencies_and_redownload";
      const lines = [
        t("游戏进程在启动后异常结束了（") + reason + t("）。"),
        "",
      ];
      if (isConflict) {
        lines.push(
          t("**看起来是 Mod 资源冲突**：同时启用的 Mod 改了同一批资源。"),
          "",
          t("可以点「去清理冲突」—— 会列出来让你选保留哪一个，不用自己猜。"),
          "",
        );
      } else if (cause.detail || cause.reason) {
        lines.push(t("归因：") + (cause.detail || cause.reason), "");
      }
      if (advice.message) {
        lines.push(String(advice.message), "");
      }
      lines.push(
        t(`管理器已经把现场收集成一个诊断包：`),
        path || t("（路径读取失败）"),
        "",
      );
      if (mods.length) lines.push(t("当时启用的 Mod："), `· ${mods.join("\n· ")}`, "");
      lines.push(
        t("把这个 zip 发到 Issues 或 QQ 群，就能定位原因。"),
        "",
        // 「让 AI 帮你修」（2026-10-07 用户要求）：UP 在上学，有时间差；
        // 仓库里有一份给 AI 看的 `AGENTS.md`，这类工具会自动读到。
        t("UP 在上学期间不一定有时间及时修；也可以让 AI 工具（如 DSH，https://deepseek.com/harness ）"),
        t("对着这个开源仓库自己排查修复 —— 详细说明见设置最下面的「说明」。"),
      );
      const extraButtons = [];
      if (isConflict) extraButtons.push({ text: t("去清理冲突"), value: "conflict" });
      if (canRedownload) extraButtons.push({ text: t("清空依赖并重新下载"), value: "redownload" });
      const choice = await showModalDialog({
        title: isConflict ? t("终末地异常退出（疑似 Mod 冲突）") : t("终末地异常退出"),
        message: lines.join("\n"),
        okText: t("打开诊断包"), cancelText: t("知道了"),
        // 冲突时多给一个"去清理"的按钮（0.9.5 的主路径）；
        // 崩在注入链时多给一个"清空依赖重下"的按钮（2026-10-05 加，见 `redownloadDependencies`）。
        extraButtons,
      });
      if (choice === "redownload") {
        await redownloadDependencies();
      } else if (choice === "conflict") {
        // 跳到 Mod 库并让那边自己把冲突窗弹出来（它读 `conflict_groups`）
        store.tab = "library";
        try {
          const info: any = await call("conflict_groups");
          const groups = (info && info.groups) || [];
          if (groups.length) showToast(t("发现") + " " + groups.length + " " + t("组冲突，在「Mod 库」页里处理"), "warn");
          else showToast(t("当前没有检测到冲突组（可能是历史记录）"), "info");
        } catch { /* 忽略 */ }
      } else if (choice && path) {
        try { await call("open_path_in_explorer", path); } catch { /* 忽略 */ }
      }
    }
    // 放在崩溃包之后：崩了更要紧，注入提醒晚 3 秒再弹也不迟（没标记就下轮再弹）。
    if (r && r.injection_notice) await maybeShowInjectionNotice(r.injection_notice);
  } catch { /* 忽略轮询错误 */ } finally {
    crashPolling = false;
  }
}

// 「清空依赖并重新下载」——崩溃弹窗里的建议动作（用户 2026-10-05：
// 「**崩溃不要卸掉功能，应该弹窗建议清空依赖并重新下载重试**」）。
// 与设置页那个红按钮走**同一条后端路径**（`reset_dependencies_and_redownload`），
// 也照它一样：先确认（破坏性动作）→ 清空 → 跳依赖页自动开跑。
// ⚠️ 这里**不动任何插件开关**：用户的功能照旧开着，只是把整套组件重装一遍再试。
async function redownloadDependencies() {
  const ok = await showModalDialog({
    title: t("清空依赖并重新下载"),
    message: [
      t("会依次做三件事："),
      t("① 从备份区还原终末地本体（没做过净化就跳过）；"),
      t("② 清掉 runtime 与 assets，然后重新下载并展开；"),
      t("③ 跳到「下载」页开始一键下载。"),
      t(""),
      t("你的 Mod 库、Mod 备份与路径设置都不受影响。"),
      t("清完到装好之间，组件列表会先变空，属于正常现象。"),
    ].join("\n"),
    okText: t("清空并重新下载"),
    cancelText: t("取消，什么都不做"),
    focusCancel: true,
  });
  if (!ok) return;
  let result: any = null;
  try {
    result = await call("reset_dependencies_and_redownload");
  } catch { /* call 已经弹过错误窗了 */ }
  if (!result || result.ok === false) {
    showToast((result && result.message) || t("清空失败，详情见运行日志"), "danger");
    return;
  }
  showToast(t("已清空 runtime 与 assets，正在跳到下载页重新下载…"), "success");
  store.autoStartDeps = true;
  store.tab = "downloads";   // 2026-10-07：下载统一去「下载」页
}

// 「连续启动失败」的说明窗（用户 2026-10-05 要求）。
// 返回值：主按钮 → truthy（去修）；`"bundle"` → 用户想先看诊断包；取消 → falsy。
async function strongRepairModal(sr: any, hasBundle: boolean) {
  const lines = [
    t("终末地已经**连续") + " " + sr.streak + " " + t("次**启动失败了（每次启动后很快就退出）。"),
    "",
    t("这种时候多半不是某个开关没开对，而是组件本身坏了、或者被第三方文件搅了。"),
    t("「强力修复」会依次做两件事："),
    "",
    t("① **还原终末地**：把游戏目录里的第三方注入**全部**搬走（**不管是谁装的** —— 别的工具、" +
      "整合包残留都算），并把系统原版文件补回去，游戏目录回到纯原版；"),
    t("② **清空依赖并重新下载**：runtime 与 assets 整个重装一遍。"),
    "",
    t("你的 Mod 库、Mod 备份与路径设置都不受影响；被搬走的第三方文件会留备份，" +
      "设置页的「撤销清除」可以原样放回。"),
    t("重下要花点时间（国内建议先把加速器打开）。"),
  ];
  const extraButtons = [];
  if (hasBundle) extraButtons.push({ text: t("先看诊断包"), value: "bundle" });
  return await showModalDialog({
    title: t("连续启动失败 —— 建议强力修复"),
    message: lines.join("\n"),
    okText: t("强力修复"),
    cancelText: t("暂时不要"),
    focusCancel: true,
    extraButtons,
  });
}

// 「强力修复」本体：与后端 `force_repair` 一一对应（还原终末地含第三方 → 清空依赖重下）。
// 破坏性动作 ⇒ **二次确认 + 默认聚焦取消**（用户定的规矩）。
async function forceRepair() {
  const ok = await showModalDialog({
    title: t("强力修复"),
    message: [
      t("会依次做两件事："),
      t("① 还原终末地：把游戏目录里的第三方注入全部搬走（不管是谁装的），" +
        "并把系统原版文件补回去；"),
      t("② 清空 runtime 与 assets，然后重新下载并展开（接着会自动跳到「下载」页开跑）。"),
      "",
      t("被搬走的第三方文件会留备份，设置页「撤销清除」可以原样放回。"),
      t("游戏正在运行时请先完全退出游戏 —— 否则这一步会被拒绝。"),
    ].join("\n"),
    okText: t("开始强力修复"),
    cancelText: t("取消，什么都不做"),
    focusCancel: true,
  });
  if (!ok) return;
  let result: any = null;
  try {
    result = await call("force_repair");
  } catch { /* call 已经弹过错误窗了 */ }
  if (!result || result.ok === false) {
    showToast((result && result.message) || t("强力修复失败，详情见运行日志"), "danger");
    return;
  }
  showToast(result.message || t("强力修复完成，正在跳到下载页重新下载…"), "success");
  store.autoStartDeps = true;
  store.tab = "downloads";   // 2026-10-07：下载统一去「下载」页
}

  function start() {
    stop();
    crashTimer = setInterval(pollCrash, CRASH_POLL_MS);
    [4000, 10000].forEach((delay) => crashKickTimers.push(setTimeout(pollCrash, delay)));
  }

  function stop() {
    if (crashTimer) {
      clearInterval(crashTimer);
      crashTimer = null;
    }
    crashKickTimers.forEach((handle) => clearTimeout(handle));
    crashKickTimers = [];
  }

  return { start, stop, pollCrash };
}
