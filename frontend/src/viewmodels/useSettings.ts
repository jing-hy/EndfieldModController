// SPDX-License-Identifier: AGPL-3.0-only
// 设置页的**视图模型**：这一屏该显示什么、动作按什么顺序走。
//
// 分工（整洁架构）：
//   · 领域层 domain/settings 管判断（分区表 / 线路整理 / 后端返回值翻成人话 / 取值归一）；
//   · 本层管编排与状态（拉数据、保存管线、长任务、探针串行、目录打开）；
//   · 视图层（SettingsPage + components/settings/*）只吃属性、只发事件，不写判断。
//
// ★ 保存顺序**只在这里写一次**：乐观写值 → save_config（单键）→ 600ms 内合并一次"同步"
//   （refreshState + loadSettings + 重拉依赖配置的面板）→ 成功/失败提示。
//   8 个分区子组件一律只 emit，不许各写一遍（这是上一版 1400 行页面的主要病灶）。
import { computed, onMounted, onUnmounted, ref } from "vue";
import { call } from "../lib/bridge.js";
import * as dialogApi from "../lib/dialog.js";
import { showAlert, showModalDialog, showToast } from "../lib/dialog.js";
import { i18n, setLang as persistLang, t } from "../lib/i18n.js";
import { loadSettings, saveSetting as persistSetting, settings } from "../lib/settings.js";
import { humanSize } from "../domain/format";
import { refreshState, setTheme, setThemeAccent, store } from "../store.js";
import type { BridgePayload, DownloadStatusView, ProbeMeta, RenderApiInfo, RunDirRow, SettingsPaths, ThemeOption } from "../domain/settings";
import {
  backgroundImageUrl,
  describeDownloadStatus,
  describeGameOriginal,
  describeRenderApi,
  describeRepairPlan,
  describeSelfCheck,
  formatResult,
  hasLegacyBaselineBackup,
  isLiteEdition,
  normalizeSettingValue,
  probeIdleText,
  probeList,
  repairPlanLine,
  runDirRows,
  settingsPathsOf,
  themeAccentOptions,
  themeBaseOptions,
  usesBuiltinRuntime,
} from "../domain/settings";
import type { ThemeAccent, ThemeBase } from "../domain/theme";

/**
 * 进行中提示（lib/dialog.d.ts 还是旧版，没声明这两个函数 —— 这里补一层本地类型，
 * 不去改共享声明：改它会牵动别的 lane，要主控统一处理）。
 *
 * ⚠️ 必须**在函数里访问**这两个导出，不能在模块顶层解构：部分用例把 lib/dialog.js
 * 半 mock 掉（只给 showModalDialog / showToast），顶层解构会在导入期就抛
 * "No showProgressToast export is defined on the mock"，把整条导航链路的用例带红。
 */
function progressStart(key: string, text: string): void {
  (dialogApi as unknown as { showProgressToast(key: string, text: string): void })
    .showProgressToast(key, text);
}

function progressStop(key: string): void {
  (dialogApi as unknown as { hideProgressToast(key: string): void }).hideProgressToast(key);
}

/**
 * settings 是 JS 里的 reactive 对象（键由后端决定），这里按宽松字典读。
 * ⚠️ 用函数而不是模块级常量：部分用例把 lib/settings.js 半 mock 掉（不给 settings 导出），
 * 顶层取一次会在导入期就抛错，把整条导航链路的用例带红。
 */
function currentSettings(): Record<string, unknown> {
  return (settings || {}) as Record<string, unknown>;
}

/** 后端返回的 {ok:true} 这种"空壳"不算有内容 —— 否则界面会显示一串 undefined。 */
function hasContent(payload: unknown): boolean {
  if (!payload || typeof payload !== "object") return false;
  return Object.keys(payload as BridgePayload).some((key) => key !== "ok");
}

function asPayload(value: unknown): BridgePayload {
  return value && typeof value === "object" ? (value as BridgePayload) : {};
}

function messageOf(value: unknown): string {
  const payload = asPayload(value);
  return String(payload.message || payload.reason || "");
}

export function useSettings() {
  // ── 只读派生（页面直接吃）──────────────────────────────────────────────
  const isLite = computed(() => isLiteEdition((store.state as BridgePayload).edition));
  const builtinRuntime = computed(() => usesBuiltinRuntime(currentSettings()));
  const paths = computed<SettingsPaths>(() => settingsPathsOf(store.state as BridgePayload));
  const runDirs = computed<RunDirRow[]>(() => runDirRows(paths.value, isLite.value));
  const backgroundUrl = computed(() => backgroundImageUrl(asPayload(store.state.config), store.state.data_root));
  const renderApi = computed<RenderApiInfo>(() => describeRenderApi(store.state.render_api, t));
  const themeBases = computed<ThemeOption<ThemeBase>[]>(() => themeBaseOptions(t));
  const themeAccents = computed<ThemeOption<ThemeAccent>[]>(() => themeAccentOptions(t));
  const probes = computed<ProbeMeta[]>(() => probeList(isLite.value));
  const probeIdle = computed(() => probeIdleText(isLite.value, t));
  const language = computed(() => i18n.lang);
  const themeBase = computed(() => store.theme);
  const themeAccent = computed(() => store.themeAccent);

  // ── 本页自己拉的数据 ───────────────────────────────────────────────────
  const version = ref("");
  const download = ref<DownloadStatusView>({ lines: [], mirrors: [], selected: "", lastLine: "" });
  const mirrorsRead = ref(false);
  const debugInfo = ref<BridgePayload | null>(null);
  const uiApi = ref<BridgePayload | null>(null);
  const gameOriginal = ref<BridgePayload | null>(null);
  const probeText = ref("");
  const probeBusy = ref(false);
  const backupDirNote = ref("");

  const gameOriginalLine = computed(() => describeGameOriginal(gameOriginal.value, t));
  const legacyBackup = computed(() => hasLegacyBaselineBackup(gameOriginal.value));
  const modBackupCount = computed(() => Number(asPayload((store.state as BridgePayload).mod_backup).count) || 0);
  const modBackupBytes = computed(() => asPayload((store.state as BridgePayload).mod_backup).bytes);
  const modBackupText = computed(() => `${modBackupCount.value} ${t("个")} · ${humanSize(modBackupBytes.value)}`);
  /** 维护 → 运行状态那一格的聚合（视图只画，不再自己判断）。 */
  const status = computed(() => ({
    controllerReady: !!(store.state as BridgePayload).controller_ready,
    renderApi: renderApi.value,
    reshadeAddonReady: !!(store.state as BridgePayload).reshade_addon_ready,
    hotkeyMessage: String(asPayload((store.state as BridgePayload).hotkey_panel).message || "—"),
    modBackupText: modBackupText.value,
    warming: !!(store.state as BridgePayload).warming,
  }));
  /** 关于分区那行「版本 1.2.3 · 完整版」（调试信息优先，其次 get_app_info）。 */
  const versionLine = computed(() => {
    const info = asPayload(debugInfo.value);
    if (info.version) return `${String(info.version)} · ${String(info.edition_label || "")}`.trim();
    return version.value ? "v" + version.value : "—";
  });
  const uiApiRunning = computed(() => asPayload(uiApi.value).running === true);
  const uiApiUrl = computed(() => String(asPayload(uiApi.value).url || ""));
  const uiApiTokenFile = computed(() => String(asPayload(uiApi.value).token_file || ""));

  // ── 保存管线（唯一实现）────────────────────────────────────────────────
  let syncTimer: ReturnType<typeof setTimeout> | null = null;
  let syncToken = 0;
  const pendingSyncs = new Set<Promise<void>>();

  /** 600ms 内合并一次"同步"：连点开关只跑最后一次（与 Mod 库那套同源）。 */
  function scheduleSync(): void {
    const token = ++syncToken;
    if (syncTimer) clearTimeout(syncTimer);
    syncTimer = setTimeout(() => {
      syncTimer = null;
      if (token !== syncToken) return;
      const job = flushSync();
      pendingSyncs.add(job);
      void job.finally(() => pendingSyncs.delete(job));
    }, 600);
  }

  /** 同步动作：把后端状态与所有依赖配置的面板重新拉一遍。 */
  async function flushSync(): Promise<void> {
    try {
      await refreshState();
    } catch {
      /* 拿不到状态就保持原样，页面照常可用 */
    }
    loadSettings();
    void loadDownloadStatus();
    void loadDebugInfo();
    void loadUiApi();
    void loadGameOriginal();
  }

  /**
   * 写一个设置键。
   *
   * 顺序（只此一份）：① 写值（lib 的 saveSetting 会先乐观写、再发**单键** save_config，
   * 后端"留空 = 自动"的回填值会同步回设置）→ ② 排 600ms 合并同步 → ③ 提示。
   * 失败只出一条 danger toast（异常路径由 call() 自己弹窗，这里不重复）。
   */
  async function save(key: string, value: unknown, successText?: string): Promise<boolean> {
    // ① 取值归一（唯一实现，在领域层）
    const next = normalizeSettingValue(key, value);
    const result = await persistSetting(key, next);
    if (result == null) return false;                 // 抛异常：call() 已经弹过窗
    const payload = asPayload(result);
    if (payload.ok === false) {
      showToast(messageOf(payload) || t("保存失败"), "danger");
      return false;
    }
    // 依附动作（Web 服务开关会顺带启停监听）：它失败要单独说，且整个保存算失败
    const nested = payload.ui_api;
    if (nested && typeof nested === "object" && (nested as BridgePayload).ok === false) {
      showToast(String((nested as BridgePayload).message || t("Web 服务没能启动")), "danger");
      scheduleSync();
      return false;
    }
    scheduleSync();
    if (successText) showToast(t(successText), "success");
    return true;
  }

  // ── 外观 / 语言（走 store 与 i18n 的唯一入口）──────────────────────────
  async function changeLang(value: string): Promise<void> {
    await persistLang(value);
  }

  async function changeThemeBase(value: string): Promise<void> {
    await setTheme(value);
    loadSettings();
  }

  async function changeThemeAccent(value: string): Promise<void> {
    await setThemeAccent(value);
    loadSettings();
  }

  // ── 统一的后端调用（失败一定说话）──────────────────────────────────────
  /**
   * 调后端并返回结果；失败（抛异常 / ok:false）一律一条 danger toast。
   * 成功时的具体反馈由各动作自己给（更具体、更有用）。
   */
  async function run(method: Parameters<typeof call>[0], ...args: unknown[]): Promise<unknown> {
    try {
      const result = await call(method, ...args);
      const payload = asPayload(result);
      if (payload.ok === false) {
        showToast(String(payload.message || payload.reason || t("操作失败")), "danger");
      }
      return result;
    } catch (e) {
      showToast(String((e as Error)?.message || e || t("操作失败")), "danger");
      return null;
    }
  }

  /** 调后端并把结果**展示出来**（成功也展示 —— 否则用户点了不知道结果）。 */
  async function showResult(method: Parameters<typeof call>[0], title: string): Promise<unknown> {
    const result = await run(method);
    if (result == null) return result;
    if (asPayload(result).ok === false) return result;   // 失败不弹两次
    await showModalDialog({
      title: title || t("结果"),
      message: formatResult(String(method), result, t),
      okText: t("知道了"),
      showCancel: false,
    });
    await refreshState().catch(() => {});
    return result;
  }

  // ── 下载：镜像源 / 线路 ───────────────────────────────────────────────
  async function loadDownloadStatus(): Promise<void> {
    try {
      const raw = await call("get_download_settings");
      if (!hasContent(raw)) {
        mirrorsRead.value = true;
        return;
      }
      download.value = describeDownloadStatus(raw, t);
    } catch {
      /* 拿不到就不显示，不影响设置页其它部分 */
    } finally {
      mirrorsRead.value = true;
    }
  }

  async function pickMirror(name: string): Promise<void> {
    const target = String(name == null ? "" : name);
    if (target === download.value.selected) return;
    const result = await run("set_download_mirror", target);
    if (!result) return;
    // 后端会回落成合法值（不认识的域名一律当"自动"），所以以**后端返回值**为准
    const view = describeDownloadStatus(result, t);
    download.value = { ...download.value, mirrors: view.mirrors, selected: view.selected };
    if (target && !view.selected) showToast(t("这个镜像源不认识，已经改回「自动」"), "warn");
    else showToast(target ? t("下载已改用镜像：") + target : t("下载已改回自动选线路"), "success");
    await loadDownloadStatus();
  }

  async function clearDownloadLines(): Promise<void> {
    const result = await run("clear_download_lines");
    if (result && asPayload(result).ok === false) return;   // run() 已 toast
    showToast(t("线路记录已清空（下次下载会重新测速）"), "success");
    await loadDownloadStatus();
  }

  // ── Web 服务 ──────────────────────────────────────────────────────────
  async function loadUiApi(): Promise<void> {
    try {
      const raw = await call("ui_api_status");
      uiApi.value = hasContent(raw) ? asPayload(raw) : null;
    } catch {
      uiApi.value = null;
    }
  }

  async function toggleUiApi(): Promise<void> {
    const next = !currentSettings().ui_api_enabled;
    await save("ui_api_enabled", next);
    showToast(next ? t("本机 Web 服务已开启") : t("本机 Web 服务已关闭"), next ? "success" : "info");
    await loadUiApi();
  }

  async function setUiPort(value: string | number): Promise<void> {
    await save("ui_api_port", value);
    await loadUiApi();
  }

  // ── 路径 ──────────────────────────────────────────────────────────────
  /** 带「浏览…」的路径行：后端弹系统原生选择框；用户取消不算错误。 */
  async function browsePath(key: string, kind: string, label: string): Promise<void> {
    try {
      const result = await call("choose_path", kind === "dir", label || "选择路径");
      const payload = asPayload(result);
      if (payload.ok && payload.path) {
        await save(key, String(payload.path));
        loadSettings();
        return;
      }
      const why = String(payload.message || "");
      if (why === "cancelled") return;              // 用户自己取消
      await showAlert(
        t("选不了路径"),
        why || t("系统没有返回可用的选择框。你可以直接把路径粘贴到输入框里。"),
      );
    } catch {
      /* call() 已经弹过窗 */
    }
  }

  async function setModBackupDir(value: string): Promise<void> {
    backupDirNote.value = "";
    try {
      const result = await call("set_mod_backup_dir", String(value || ""));
      const payload = asPayload(result);
      if (payload.ok === false) {
        backupDirNote.value = String(payload.message || t("这个位置不能用"));
        showToast(backupDirNote.value, "danger");
      } else {
        showToast(String(payload.message || t("备份目录已更新")), "success");
      }
    } catch (e) {
      backupDirNote.value = String((e as Error)?.message || t("设置失败"));
    }
    await refreshState().catch(() => {});
  }

  async function chooseModBackupDir(): Promise<void> {
    backupDirNote.value = "";
    try {
      const result = await call("choose_mod_backup_dir");
      const payload = asPayload(result);
      if (payload.ok === false) {
        if (payload.cancelled) return;              // 用户自己取消，不算错误
        backupDirNote.value = String(payload.message || t("没能选这个目录"));
        showToast(backupDirNote.value, "danger");
        return;
      }
      showToast(t("备份目录已更新"), "success");
    } catch (e) {
      backupDirNote.value = String((e as Error)?.message || t("选择失败"));
    }
    await refreshState().catch(() => {});
  }

  /** 自动检测 XXMI / 3DMigoto Loader / 官方启动器 / 游戏本体 / 乳摇工具。 */
  async function autodetectPaths(): Promise<void> {
    const result = await run("autodetect_paths");
    if (!result || asPayload(result).ok === false) return;   // run() 已经 toast 过
    await refreshState().catch(() => {});
    loadSettings();
    const payload = asPayload(result);
    const filled = Object.keys(asPayload(payload.filled));
    const skipped = Object.keys(asPayload(payload.skipped));
    if (filled.length) showToast(t("已自动填入：") + filled.join(t("、")), "success");
    else if (skipped.length) showToast(t("检测到") + " " + skipped.length + " " + t("项，但都已填过（不覆盖你的设置）"), "info");
    else showToast(t("没有检测到可自动填入的路径"), "info");
  }

  // ── 目录打开 ──────────────────────────────────────────────────────────
  /**
   * 打开运行目录（Controller / ReShade / Staging）。
   * ⚠️ 不能把 kind 当路径传：后端要真实路径，log() 正好给出这五个目录。
   * 目录还没生成时让后端退到最近的已存在上级目录再打开。
   */
  async function openRunDir(kind: string): Promise<void> {
    let path = "";
    try {
      const dirs = asPayload(await call("log"));
      path = String(dirs[kind] || "");
    } catch {
      /* 下面统一报错 */
    }
    if (!path) {
      showToast(t("拿不到这个路径：") + kind, "danger");
      return;
    }
    try {
      const result = asPayload(await call("open_path_in_explorer", path, true));
      if (result.ok === false) showToast(String(result.message || t("打不开这个目录")), "danger");
      else if (result.message) showToast(String(result.message), "info");
    } catch (e) {
      showToast(String((e as Error)?.message || t("打不开这个目录")), "danger");
    }
  }

  async function openModBackupDir(): Promise<void> {
    // 后端对不在白名单里的路径会返回 ok:false 而**不抛异常** ⇒ 不看返回值就是静默失败
    const result = await run("open_mod_backup_dir");
    if (result && asPayload(result).ok === false) showToast(messageOf(result) || t("打不开备份目录"), "danger");
  }

  /** 打开日志目录 / 数据根 / 程序目录（调试卡）。 */
  async function openDebugPath(kind: string): Promise<void> {
    const info = asPayload(debugInfo.value);
    const target = kind === "logs" ? info.logs : (kind === "config" ? info.data_root : info.exe);
    if (!target) {
      showToast(kind === "exe" ? t("当前是源码运行，没有 exe 目录") : t("拿不到这个路径"), kind === "exe" ? "info" : "danger");
      return;
    }
    try {
      const result = asPayload(await call("open_path_in_explorer", String(target), true));
      if (result.ok === false) showToast(String(result.message || t("打不开这个位置")), "danger");
      else if (result.message) showToast(String(result.message), "info");
    } catch {
      /* call() 已经弹过窗 */
    }
  }

  // ── 背景图 ────────────────────────────────────────────────────────────
  async function chooseBackground(): Promise<void> {
    const result = await run("choose_background_image");
    if (!result || asPayload(result).ok === false) return;
    await refreshState().catch(() => {});
    loadSettings();
    showToast(t("背景图已设置"), "success");
  }

  /** 「清除背景图」（与"选择"分开：一个有取消语义，一个没有）。 */
  async function clearBackgroundImage(): Promise<void> {
    const result = await run("clear_background_image");
    if (!result || asPayload(result).ok === false) return;
    await refreshState().catch(() => {});
    loadSettings();
    showToast(t("背景图已清除"), "info");
  }

  // ── 日志 ──────────────────────────────────────────────────────────────
  async function loadDebugInfo(): Promise<void> {
    try {
      const raw = await call("debug_info");
      debugInfo.value = hasContent(raw) ? asPayload(raw) : null;
    } catch {
      debugInfo.value = null;
    }
  }

  async function clearLogsNow(): Promise<void> {
    const result = await run("clear_run_logs");
    if (!result || asPayload(result).ok === false) {
      showToast(messageOf(result) || t("清理失败"), "danger");
      return;
    }
    showToast(String(asPayload(result).message || t("已清理")), "success");
    await loadDebugInfo();
  }

  // ── 官方基线 ──────────────────────────────────────────────────────────
  async function loadGameOriginal(): Promise<void> {
    try {
      const raw = await call("game_original_status");
      gameOriginal.value = hasContent(raw) ? asPayload(raw) : null;
    } catch {
      gameOriginal.value = null;
    }
  }

  async function fetchOfficialBaseline(): Promise<void> {
    await showResult("game_original_fetch_official", t("获取官方基线"));
    await loadGameOriginal();
  }

  async function checkGameOriginal(): Promise<void> {
    await showResult("game_original_check", t("核对原版基线"));
    await loadGameOriginal();
  }

  async function purgeLegacyBackup(): Promise<void> {
    const ok = await showModalDialog({
      title: t("清理旧的本地备份副本"),
      message: t("会删掉 game_original\\files 目录与 manifest.json（官方基线 official.json 保留）。"),
      okText: t("清理"),
      cancelText: t("不清了"),
      focusCancel: true,
    });
    if (!ok) return;
    await showResult("game_original_purge_backup", t("清理旧本地备份"));
    await loadGameOriginal();
  }

  // ── 长任务（先确认、再进度、结束如实收尾）──────────────────────────────
  async function startFullUpdate(): Promise<void> {
    const ok = await showModalDialog({
      title: t("一键安装/更新全部组件"),
      message: [
        t("会依次检查并补齐：XXMI 本体 / XXMI Libraries / EFMI / Poser / ReShade 底座 / 内置资产。"),
        "",
        t("**缺的会下载、旧的有新版会更新**，已经是最新的会跳过。"),
        t("过程比较长（视网络几分钟到十几分钟）。点「开始」会跳到「依赖」页显示实时日志与进度。"),
      ].join("\n"),
      okText: t("开始"),
      cancelText: t("先不装"),
    });
    if (!ok) return;
    store.autoStartDeps = true;
    store.tab = "downloads";
  }

  async function updateReshade(): Promise<void> {
    const ok = await showModalDialog({
      title: t("更新 ReShade 底座"),
      message: [
        t("会下载最新的 ReShade 运行库并替换 d3d12.dll。"),
        "",
        t("**替换前会自动备份旧的那份**，出问题可以还原。"),
        t("游戏正在运行的话，建议先关掉它。"),
      ].join("\n"),
      okText: t("开始更新"),
      cancelText: t("先不更新"),
    });
    if (!ok) return;
    progressStart("reshade-update", t("正在更新 ReShade 底座…（下载中，可能几分钟）"));
    try {
      const result = asPayload(await call("download_reshade"));
      if (result.ok === false) showToast(String(result.message || t("更新失败")), "danger");
      else showToast(String(result.message || t("ReShade 底座已就绪")), "success");
    } catch (e) {
      showToast(String((e as Error)?.message || t("更新失败")), "danger");
    } finally {
      progressStop("reshade-update");
      await refreshState().catch(() => {});
    }
  }

  async function installVcRuntime(): Promise<void> {
    const ok = await showModalDialog({
      title: t("安装 / 更新 VC++ 运行库？"),
      message: [
        t("会从微软官方下载 VC_redist.x64.exe（约 24 MB）并静默安装（/install /quiet /norestart）。"),
        t("来源：https://aka.ms/vs/17/release/vc_redist.x64.exe —— 不是第三方站点、也不是 GitHub。"),
        "",
        t("ReShade 的插件需要它；装完程序会把新版本号报给你。"),
      ].join("\n"),
      okText: t("下载并安装"),
      cancelText: t("先不装"),
      focusCancel: true,
    });
    if (!ok) return;
    progressStart("vc-runtime", t("正在下载并安装 VC++ 运行库…（约 24 MB，装的时候会静默进行）"));
    try {
      const result = asPayload(await call("install_vc_runtime"));
      if (result.ok === false) await showAlert(t("没能装好"), String(result.message || t("未知原因")));
      else await showAlert(t("VC++ 运行库已就绪"), String(result.message || ""));
    } finally {
      progressStop("vc-runtime");
    }
  }

  async function resetDependencies(): Promise<void> {
    const ok = await showModalDialog({
      title: t("依赖清空并重新下载"),
      message: [
        t("会依次做三件事："),
        t("① 从备份区还原终末地本体（没做过净化就跳过）；"),
        t("② 清掉 runtime 与 assets，然后重新下载并展开；"),
        t("③ 跳到「下载」页开始一键下载。"),
        "",
        t("你的 Mod 库和程序本体不受影响。"),
        t("清完到装好之间，组件列表会先变空，属于正常现象。"),
      ].join("\n"),
      okText: t("清空并重新下载"),
      cancelText: t("取消，什么都不做"),
      focusCancel: true,
    });
    if (!ok) return;
    const result = await run("reset_dependencies_and_redownload");
    if (!result || asPayload(result).ok === false) {
      showToast(messageOf(result) || t("清空失败，详情见设置页的运行日志"), "danger");
      return;
    }
    showToast(t("已清空 runtime 与 assets，正在跳到下载页重新下载…"), "success");
    store.autoStartDeps = true;
    store.tab = "downloads";
  }

  async function globalRollback(): Promise<void> {
    const ok = await showModalDialog({
      title: t("回滚控制器产物"),
      message: [
        t("会做两件事："),
        t("① 删除 staging（EndfieldModControllerManaged，即控制器生成的那份产物）"),
        t("② 恢复可用的 d3dx_user.ini / XXMI 配置备份"),
        "",
        t("**你的 Mod 库、游戏本体、已装组件都不受影响。**"),
        t("回滚后要重新用「一键启动」或「生成控制器」再铺一次。"),
      ].join("\n"),
      okText: t("回滚"),
      cancelText: t("保持现状"),
      focusCancel: true,
    });
    if (!ok) return;
    progressStart("global-rollback", t("正在回滚控制器产物…"));
    try {
      const result = asPayload(await call("rollback"));
      if (result.ok === false) {
        showToast(String(result.message || t("回滚失败")), "danger");
      } else {
        await showModalDialog({
          title: t("已回滚"),
          message: formatResult("rollback", result, t),
          okText: t("知道了"),
          showCancel: false,
        });
      }
    } catch (e) {
      showToast(String((e as Error)?.message || t("回滚失败")), "danger");
    } finally {
      progressStop("global-rollback");
      await refreshState().catch(() => {});
    }
  }

  /**
   * 还原游戏本体 = 净化 + **官方核对**：
   * 移走原版没有的文件 → 官方比大小（HEAD，不下载内容）→ 有差异就跳下载页补回 → 全对就报成功。
   */
  async function restoreGameToVanilla(): Promise<void> {
    const ok = await showModalDialog({
      title: t("一键还原游戏本体"),
      message: [
        t("会把游戏目录里所有**第三方插件文件移走**，然后与官方比对文件大小。"),
        "",
        t("· 会**先整体备份**，随时可以用「从备份还原游戏目录」搬回来"),
        t("· 与官方不一致的文件会从官方 CDN 补回（进度在下载页可见）"),
        t("· Mod 库、配置与已装组件都不受影响"),
      ].join("\n"),
      okText: t("备份并还原"),
      cancelText: t("先不还原"),
      focusCancel: true,
    });
    if (!ok) return;
    progressStart("game-restore", t("正在备份并还原游戏本体…（文件较多，请稍候）"));
    try {
      const cleaned = asPayload(await call("game_clean_backup_and_clean", true));
      if (cleaned.ok === false) {
        showToast(String(cleaned.message || t("还原失败")), "danger");
        return;
      }
      progressStart("game-restore", t("正在与官方核对文件大小…"));
      const plan = describeRepairPlan(await call("game_original_plan_repair"));
      if (plan.state === "no_game_dir") {
        showToast(t("没有找到游戏目录"), "danger");
        return;
      }
      if (plan.state === "official_unknown") {
        await showModalDialog({
          title: t("拿不到官方基线"),
          message: plan.message || t("联网失败，稍后再试"),
          okText: t("知道了"),
          showCancel: false,
        });
        return;
      }
      if (plan.needDownload.length) {
        const detail = plan.needDownload.slice(0, 20).map(repairPlanLine);
        if (plan.needDownload.length > 20) {
          detail.push(t("…另有") + " " + (plan.needDownload.length - 20) + " " + t("项"));
        }
        const go = await showModalDialog({
          title: t("发现与官方不一致的文件"),
          message: [
            t("官方核对结果：") + plan.message,
            "",
            ...detail,
            "",
            t("点「去下载」会从官方 CDN 补回这些文件，进度在下载页可见；下载完会自动复检。"),
          ].join("\n"),
          okText: t("去下载"),
          cancelText: t("稍后再说"),
        });
        if (!go) {
          showToast(t("已跳过下载；随时可在下载页重试"), "info");
          return;
        }
        const started = asPayload(await call("game_original_apply_repair"));
        if (started.ok) {
          store.tab = "downloads";
          showToast(String(started.message || t("已开始补回官方文件")), "success");
        } else {
          showToast(String(started.message || t("启动修复失败")), "danger");
        }
        return;
      }
      const actions = Array.isArray(cleaned.actions)
        ? (cleaned.actions as unknown[])
        : (Array.isArray(cleaned.moved) ? (cleaned.moved as unknown[]) : []);
      const actionLine = (action: unknown): string => {
        if (typeof action === "string") return action;
        const row = asPayload(action);
        return String(row.label || row.name || row.path || "");
      };
      const backupDir = String(cleaned.backup_dir || cleaned.backup || "");
      await showModalDialog({
        title: plan.needRemove.length ? t("游戏目录仍有非原版文件") : t("游戏本体已还原"),
        message: [
          String(cleaned.message || t("游戏目录已恢复为原版状态。")),
          actions.length ? "\n" + t("本次移走") + " " + actions.length + " " + t("项：") : "",
          ...actions.slice(0, 20).map((action) => "· " + actionLine(action)),
          actions.length > 20 ? t("…另有") + " " + (actions.length - 20) + " " + t("项") : "",
          backupDir ? "\n" + t("备份位置：") + backupDir : "",
          "\n" + t("官方核对：") + plan.message,
          plan.needRemove.length
            ? "\n" + t("还有") + " " + plan.needRemove.length + " "
              + t("项非原版文件没被移走（可能是正在被占用），请先退出游戏再试一次。")
            : "",
        ].filter((line) => line !== "").join("\n"),
        okText: t("知道了"),
        showCancel: false,
      });
    } catch (e) {
      showToast(String((e as Error)?.message || t("还原失败")), "danger");
    } finally {
      progressStop("game-restore");
      await refreshState().catch(() => {});
    }
  }

  // ── 诊断 ──────────────────────────────────────────────────────────────
  async function runFullCheck(): Promise<void> {
    const result = await run("ensure_initialized");
    if (!result || asPayload(result).ok === false) return;
    const report = describeSelfCheck(result, t);
    await showModalDialog({
      title: report.title,
      message: report.message,
      okText: t("知道了"),
      showCancel: false,
    });
    await refreshState().catch(() => {});
  }

  /**
   * 导出诊断包：**必须告诉用户包在哪**，且点击后要立刻有"正在收集"的动态
   * （收集要读日志、算哈希、打 zip，实测 2~4 秒；没有反馈用户会连点）。
   */
  async function exportDiagnostics(): Promise<void> {
    const key = "export-diagnostics";
    progressStart(key, t("正在收集诊断包…"));
    let result: unknown;
    try {
      result = await run("export_diagnostics");
    } finally {
      progressStop(key);
    }
    const payload = asPayload(result);
    if (!result || payload.ok === false || !payload.path) return;   // 失败 toast 已由 run() 给过
    const path = String(payload.path);
    const choice = await showModalDialog({
      title: t("诊断包已导出"),
      message: t("已生成：") + "\n" + path + "\n\n"
        + t("怎么用：") + "\n"
        + t("· 去 GitHub 提 issue 时把它拖进附件（仓库 jing-hy/EndfieldModController）") + "\n"
        + t("· 或发到 QQ 群 1045239747（加群验证答案：jing_hy）") + "\n"
        + t("· UP 在上学期间不一定有时间及时修；也可以让 AI 工具（如 DSH，https://deepseek.com/harness ）") + "\n"
        + t("  对着这个开源仓库自行排查修复 —— 提示词见「说明」页的「也可以让 AI 帮你修」") + "\n\n"
        + t("包里含运行日志、配置、注入快照与游戏侧日志，不含你的 Mod 内容。"),
      okText: t("打开所在文件夹"),
      cancelText: t("知道了"),
      extraButtons: [{ text: t("去提 issue"), value: "issue" }],
    });
    if (choice === "issue") {
      try {
        await call("open_external", "https://github.com/jing-hy/EndfieldModController/issues/new");
      } catch {
        showToast(t("打不开浏览器，手动访问仓库 Issues 页即可"), "info");
      }
    } else if (choice) {
      try {
        await call("open_path_in_explorer", path);
      } catch {
        /* 打不开就算了 */
      }
    }
  }

  // ── 动作分发（分区组件只发动作名，顺序与提示都在这里）──────────────────
  /**
   * 设置页所有"点了会做事"的入口都从这里走。
   * 视图不判断"该不该弹确认、失败怎么说"，只 emit 名字。
   */
  async function act(name: string, arg?: unknown): Promise<void> {
    switch (name) {
      case "autodetect": await autodetectPaths(); return;
      case "set-backup-dir": await setModBackupDir(String(arg ?? "")); return;
      case "choose-backup-dir": await chooseModBackupDir(); return;
      case "open-dir": await openRunDir(String(arg ?? "")); return;
      case "open-backup": await openModBackupDir(); return;
      case "restore-game": await restoreGameToVanilla(); return;
      case "reset-deps": await resetDependencies(); return;
      case "rollback": await globalRollback(); return;
      case "fetch-baseline": await fetchOfficialBaseline(); return;
      case "check-baseline": await checkGameOriginal(); return;
      case "open-baseline": await showResult("game_original_open_dir", t("原版基线目录")); return;
      case "purge-legacy": await purgeLegacyBackup(); return;
      case "export-diagnostics": await exportDiagnostics(); return;
      case "full-check": await runFullCheck(); return;
      case "launch-log": await showResult("read_launch_log", t("启动日志")); return;
      case "poser-log": await showResult("poser_log_tail", t("Poser 日志")); return;
      case "official-gui": await run("launch_official_gui"); return;
      case "jiggle-upstream": await run("open_jiggle_efmi_upstream"); return;
      case "force-close": await showResult("force_close_game", t("强制结束残留游戏")); return;
      case "clear-injections": await showResult("clear_all_game_injections", t("清除所有第三方注入")); return;
      case "restore-injections": await showResult("restore_all_game_injections", t("撤销清除")); return;
      case "check-components": await showResult("check_component_updates", t("组件更新检查")); return;
      case "full-update": await startFullUpdate(); return;
      case "check-app-update": await showResult("check_app_update", t("程序更新检查")); return;
      case "update-reshade": await updateReshade(); return;
      case "game-audit": await showResult("game_clean_audit", t("游戏目录体检")); return;
      case "clean-game": await showResult("game_clean_backup_and_clean", t("备份并净化游戏目录")); return;
      case "restore-game-dir": await showResult("game_clean_restore", t("还原游戏目录")); return;
      case "vc-status": await showResult("vc_runtime_status", t("VC++ 运行库")); return;
      case "vc-install": await installVcRuntime(); return;
      case "clear-logs": await clearLogsNow(); return;
      case "open-repo": await run("open_external", "https://github.com/jing-hy/EndfieldModController"); return;
      case "open-issues": await run("open_external", "https://github.com/jing-hy/EndfieldModController/issues"); return;
      default: return;
    }
  }

  // ── 探针（一次只查一个）───────────────────────────────────────────────
  async function probe(method: string): Promise<void> {
    if (probeBusy.value) return;
    probeBusy.value = true;
    probeText.value = t("正在查询") + " " + method + " …";
    try {
      const result = await call(method as Parameters<typeof call>[0]);
      probeText.value = JSON.stringify(result, null, 2);
    } catch (e) {
      probeText.value = t("查询失败：") + ((e as Error)?.message || String(e));
    } finally {
      probeBusy.value = false;
    }
  }

  // ── 生命周期 ──────────────────────────────────────────────────────────
  // 设置正文由「打开浮窗」驱动（v-if），每次打开都会重新挂载 ⇒ 进页面拉一次侧数据。
  onMounted(() => {
    void loadDownloadStatus();
    void loadDebugInfo();
    void loadUiApi();
    void loadGameOriginal();
    void loadVersion();
  });

  onUnmounted(() => {
    if (syncTimer) {
      clearTimeout(syncTimer);
      syncTimer = null;
    }
    syncToken += 1;
  });

  async function loadVersion(): Promise<void> {
    if (version.value) return;
    try {
      const raw = asPayload(await call("get_app_info"));
      if (raw.version) version.value = String(raw.version);
    } catch {
      /* 拿不到就不显示版本 */
    }
  }

  return {
    // 派生
    isLite, builtinRuntime, paths, runDirs, backgroundUrl, renderApi,
    themeBases, themeAccents, probes, probeIdle, language, themeBase, themeAccent,
    // 数据
    version, download, mirrorsRead, debugInfo, uiApi, gameOriginal,
    probeText, probeBusy, backupDirNote,
    gameOriginalLine, legacyBackup, modBackupCount, modBackupBytes, modBackupText, status, versionLine,
    uiApiRunning, uiApiUrl, uiApiTokenFile,
    // 保存管线
    save, flushSync,
    // 外观 / 语言
    changeLang, changeThemeBase, changeThemeAccent,
    // 通用
    run, showResult, act,
    // 下载
    pickMirror, clearDownloadLines, loadDownloadStatus,
    // Web 服务
    toggleUiApi, setUiPort, loadUiApi,
    // 路径 / 目录
    browsePath, setModBackupDir, chooseModBackupDir, autodetectPaths,
    openRunDir, openModBackupDir, openDebugPath,
    // 背景图
    chooseBackground, clearBackgroundImage,
    // 日志 / 基线
    loadDebugInfo, clearLogsNow, loadGameOriginal,
    fetchOfficialBaseline, checkGameOriginal, purgeLegacyBackup,
    // 长任务
    startFullUpdate, updateReshade, installVcRuntime, resetDependencies,
    globalRollback, restoreGameToVanilla,
    // 诊断
    runFullCheck, exportDiagnostics, probe, loadVersion,
  };
}

export type SettingsViewModel = ReturnType<typeof useSettings>;