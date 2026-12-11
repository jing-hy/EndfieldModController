// SPDX-License-Identifier: AGPL-3.0-only
// 依赖页的**视图模型**：这一屏该显示什么、按什么顺序调。
//
// 分工（整洁架构）：
//   · 领域层 `domain/deps` 管判断（清单整形 / 就位与缺失 / 语气 / 进度口径）；
//   · 本层管编排与状态（轮询节奏、按钮动作、弹窗与 toast 文案）；
//   · 视图层（DepsPage + components/deps/*）只吃属性、只发事件。
//
// 页面**不显示**下载进度/速度/日志（2026-10-07 用户要求整体搬到「下载」页）；
// `percent` 仍然维护，是因为"完成即 100%、异常退出不许谎报"这条口径属于本页的状态机
// （`frontend/tests/deps-progress.test.js` 钉着它），换页展示时可以直接搬。
import { computed, onMounted, onUnmounted, ref } from "vue";
import { call } from "../lib/bridge.js";
import { t } from "../lib/i18n.js";
import { loadSettings } from "../lib/settings.js";
import { refreshState, store } from "../store.js";
import { showAlert, showModalDialog, showToast } from "../lib/dialog.js";
import { needsVcRuntime, promptVcRuntimeInstall } from "../lib/vcRuntime.js";
import {
  dependencyCheckList, dependencyOutcome, dependencyProgress, depsFromReport,
  requiredNames, summarizeDeps,
  type DepComponent,
} from "../domain/deps";
import { useModDownloadWatch } from "./useModDownloadWatch";

/** 依赖进度的轮询节奏（毫秒）。1200ms 是历史实测值：更快没有新信息，更慢按钮反馈发钝。 */
const POLL_MS = 1200;

export function useDeps() {
  const components = computed<DepComponent[]>(() => depsFromReport(store.state.dependency_report));
  const required = computed<string[]>(() => requiredNames(store.state.dependency_report));
  const summary = computed(() => summarizeDeps(components.value));

  const running = ref(false);   // 后端依赖任务是否在跑
  const busy = ref(false);      // 本地动作进行中（按钮禁用）
  const percent = ref(0);       // 进度口径（本页不画进度条，规则仍守在这里）
  const loadError = ref("");    // 读取组件状态失败的原因（出错态用）

  const downloadWatch = useModDownloadWatch();

  /** 卡头右上角：就绪时是「N 个组件 · 已就位 M」，未就绪/检查中如实说。 */
  const headline = computed(() => {
    // 读失败时角标不许继续报"正常"的计数 —— 那一屏已经不可信了。
    if (loadError.value) return t("读取失败");
    if (!store.ready) return t("正在读取…");
    // 本地动作（检查状态 / 补齐 / 导入）进行中也算"正在检查"：干等按钮变灰没有字解释。
    if (busy.value || running.value) return t("正在检查…");
    if (!summary.value.total) return t("没有需要检查的组件");
    return `${summary.value.total} ${t("个组件")} · ${t("已就位")} ${summary.value.ready}`;
  });

  const downloading = computed(() => Number(store.activeDownloads || 0));

  async function refresh() {
    try {
      const data = await refreshState();
      loadSettings();
      // refreshState() 拿不到就返回 null（不抛）—— 这时要如实显示"读不到"，而不是画成空清单。
      loadError.value = data ? "" : t("没有读到组件清单（后端没有回应）。点「重试」再读一次。");
    } catch (error) {
      loadError.value = error instanceof Error ? error.message : String(error);
    }
  }

  function goDownloads() {
    store.tab = "downloads";
  }

  /** 「下载并补齐组件」：本页不再自己跑，交给「下载」页显示进度与日志。 */
  function startDownloadAll() {
    store.autoStartDepsNote = t("开始安装/更新组件…");
    store.autoStartDeps = true;
    store.tab = "downloads";
  }

  /** 「检查并补齐」：就地补一次，结束要有反馈（原来模板里裸调、结果全丢，2026-10-03 修）。 */
  async function checkAndComplete() {
    busy.value = true;
    try {
      const result = (await call("ensure_initialized")) as Record<string, unknown> | null;
      await refresh();
      await pollProgress();
      if (result && result.ok === false) {
        showToast(String(result.message || t("检查失败")), "danger");
      } else {
        showToast(t("已检查并补齐缺失组件"), "success");
      }
    } catch (error) {
      showToast(error instanceof Error ? error.message : t("检查失败"), "danger");
    } finally {
      busy.value = false;
    }
  }

  /** 「检查状态（不下载）」：dry-run，只把"缺什么 / 能更新什么"说清楚。 */
  async function dryRunCheck() {
    if (busy.value) return;
    // 反馈走"按钮禁用 + 卡头角标改字"（`busy` → 「正在检查…」）：不额外弹进度 toast，
    // 也就不需要 `showProgressToast`（`lib/dialog.d.ts` 没声明它，而那是共享文件）。
    busy.value = true;
    try {
      const result = await call("check_component_updates");
      const { missing, updatable } = dependencyCheckList(result);
      await showModalDialog({
        title: t("检查完成（没有下载任何东西）"),
        message: [
          missing.length
            ? t("缺失") + " " + missing.length + t(" 个：") + "\n" + missing.map((name) => "· " + name).join("\n")
            : t("没有缺失的组件。"),
          "",
          updatable.length
            ? t("有") + " " + updatable.length + t(" 个可以更新：") + "\n" + updatable.map((name) => "· " + name).join("\n")
            : t("没有可更新的组件。"),
          "",
          t("要装/要更新的话，点上面的「下载并补齐组件」（进度在「下载」页看）。"),
        ].join("\n"),
        okText: t("知道了"), showCancel: false,
      });
    } catch (error) {
      showToast(error instanceof Error ? error.message : t("检查失败"), "danger");
    } finally {
      busy.value = false;
      await refresh();
    }
  }

  /** 「导入依赖包…」：连不上 GitHub 的机器的应急包；后端会先逐条校验再落盘。 */
  async function importDepsBundle() {
    if (busy.value) return;
    busy.value = true;
    try {
      const result = (await call("import_deps_bundle")) as Record<string, unknown> | null;
      if (result && result.cancelled) return;
      if (result && result.ok === false) {
        await showAlert(t("没能导入依赖包"), String(result.message || t("未知原因")));
        return;
      }
      showToast(String((result && result.message) || t("导入完成")), "success");
      await refresh();
    } catch {
      /* call() 已经弹过窗 */
    } finally {
      busy.value = false;
    }
  }

  /** 行内「下载并启用 / 重新安装」：按显卡架构下载更贴合的运行库变体（目前只有 40 系会看到）。 */
  async function installVariant(component: DepComponent) {
    if (busy.value) return;
    busy.value = true;
    try {
      const result = (await call("install_dlss5_component", component.key, true)) as Record<string, unknown> | null;
      if (result && result.ok === false) {
        await showAlert(t("没能安装"), String(result.message || t("未知原因")));
        return;
      }
      showToast(String((result && result.message) || t("已安装")), "success");
      await refresh();
    } catch {
      /* call() 已经弹过窗 */
    } finally {
      busy.value = false;
    }
  }

  /**
   * 行内「更新到 vX」：确认后交给「下载」页跑。
   *
   * 后端没有"只更新某一个"的接口，但 `start_full_update` 会**跳过已是最新的**，
   * 所以这里就是"确认 → 跑一遍（只会有这一个真的动）→ 结果如实报"。
   */
  async function updateComponent(component: DepComponent) {
    const ok = await showModalDialog({
      title: t("更新") + " " + (component.display || component.key),
      message: [
        t("当前：") + (component.version || t("未装")),
        component.latest ? t("最新：") + component.latest : "",
        "",
        t("会下载并替换它。**已经是最新的其它组件会自动跳过**，不会白下。"),
        "",
        t("点「开始更新」会跳到「下载」页，那里能看到进度与日志。"),
      ].filter((line) => line !== "").join("\n"),
      okText: t("开始更新"), cancelText: t("先不更新"),
    });
    if (!ok) return;
    store.autoStartDepsNote = t("正在更新") + " " + (component.display || component.key) + "…";
    store.autoStartDeps = true;
    store.tab = "downloads";
  }

  let wasRunning = false;

  /**
   * 轮询一次依赖任务状态。
   *
   * 必须留下的那一半：**任务跑完 → 刷新组件清单 + 弹完成提示**。
   * 原先"装完了还显示待补齐"就是因为这里只更新进度、从不刷新清单（2026-10-03 修）。
   */
  async function pollProgress() {
    try {
      const snapshot = (await call("get_dependency_progress")) as Record<string, unknown> | null;
      if (!snapshot) {
        await downloadWatch.check();
        return;
      }
      const view = dependencyProgress(snapshot);
      running.value = view.running;
      percent.value = view.percent;

      if (wasRunning && !view.running) {
        await refresh();
        const outcome = dependencyOutcome(snapshot);
        const results = Array.isArray(snapshot.results)
          ? (snapshot.results as Array<Record<string, unknown>>)
          : [];
        if (outcome.failed > 0) {
          showToast(t("安装结束，但有") + " " + outcome.failed + t(" 项失败 —— 详情见「下载」页的安装日志"), "danger");
        } else if (outcome.missing > 0) {
          showToast(t("安装结束，仍有") + " " + outcome.missing + t(" 项缺失 —— 详情见「下载」页的安装日志"), "warn");
        } else if (outcome.message.startsWith("失败")) {
          showToast(t("安装失败：") + outcome.message, "danger");
        } else {
          showToast(t("依赖安装/更新完成"), "success");
        }
        // 缺 VC++ 运行库（后端在结果里补的那条 `needs_install`）⇒ 问一次「安装（推荐）/ 跳过」。
        if (needsVcRuntime(results)) {
          await promptVcRuntimeInstall();
          await refresh();
        }
      }
      wasRunning = view.running;
    } catch {
      /* 轮询失败保持上一次显示，不打扰用户 */
    }
    // Mod 下载的边沿提醒（历史行为，界面已归「下载」页）：与本页轮询同一节奏。
    await downloadWatch.check();
  }

  let timer: ReturnType<typeof setInterval> | null = null;

  onMounted(() => {
    void refresh();
    timer = setInterval(() => { void pollProgress(); }, POLL_MS);
  });
  onUnmounted(() => {
    if (timer) clearInterval(timer);
    timer = null;
  });

  return {
    components, required, summary, downloading, headline,
    running, busy, percent, loadError,
    refresh, goDownloads, startDownloadAll, checkAndComplete, dryRunCheck,
    importDepsBundle, installVariant, updateComponent,
  };
}
