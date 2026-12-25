// SPDX-License-Identifier: AGPL-3.0-only
// 游戏内覆盖层（统一面板）的视图模型：这一屏该显示什么、点了之后发什么调用。
//
// 分层：视图（OverlayApp.vue + components/*）只装配；这里管状态与调用；
// 判断全在 src/domain/overlay.ts（纯函数，带单测）。
//
// 面板的两条硬约束（来自真机事故）：
//   * 只用 src/overlay/bridge.js —— 主界面的 lib/bridge 失败会弹系统框，弹框会穿透到游戏画面；
//   * 失败一律落成面板内的一行提示（toast），不弹框、不抢焦点。
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { call, ready } from "../overlay/bridge.js";
import { t } from "../overlay/i18n.js";
import {
  RELOAD_HINT_MS,
  disabledReason,
  displayName,
  flattenMods,
  isActionDisabled,
  mergeActionState,
  modPreview,
  modScore,
  panelPhase,
  progressText,
  reloadHintActive,
  reloadHintVisible,
  sortGroups,
  stateBadge,
  switchableCount,
} from "../domain/overlay";
import type { OverlayAction, OverlayGroup, OverlayStatus } from "../domain/overlay";

/** 状态轮询间隔（毫秒）。与后端 js_api 的调用代价一起定在 1.5 秒。 */
const POLL_MS = 1500;
/** 重载提示条的观察节拍：只在提示条显示期间跑，避免常驻定时器。 */
const HINT_TICK_MS = 400;
const TOAST_MS = 2600;

/** bootstrap 的返回（后端只给这几个字段，读不到的都当空）。 */
interface BootstrapPayload {
  ok?: boolean;
  error?: string;
  groups?: OverlayGroup[];
  actions?: OverlayAction[];
  status?: OverlayStatus;
}

/** apply_action 的返回。 */
interface ApplyResult {
  ok?: boolean;
  error?: string;
  message?: string;
  index?: number;
  to?: string;
  reload?: string;
}

/** 一级卡片（视图只吃这几个字符串，不再做判断）。 */
export interface OverlayCardView {
  key: string;
  mod: { mod_name?: string; actions: OverlayAction[] };
  name: string;
  charGroup: string;
  meta: string;
  previewText: string;
}

/** 二级的动作行（一行 = 一个档位）。 */
export interface OverlayRowView {
  action: OverlayAction;
  wire_id: number;
  label: string;
  keyLabel: string;
  originalName: string;
  condition: string;
  disabled: boolean;
  reason: string;
  value: string;
  busy: boolean;
}

/** 任何异常/后端错误都变成一句人话（后端 error 字段优先）。 */
function errorText(err: unknown): string {
  if (err && typeof err === "object" && "message" in err) {
    return String((err as { message?: unknown }).message || "");
  }
  return String(err == null ? "" : err);
}

export function useOverlay() {
  const groups = ref<OverlayGroup[]>([]);
  const status = ref<OverlayStatus>({
    game_running: false, reload_busy: false, hotkey: "", intro_pending: false,
  });
  // 两级界面：list = 选 Mod，detail = 这个 Mod 的细分控制（2026-11-29 用户定的结构）
  const view = ref<"list" | "detail">("list");
  const activeKey = ref("");
  const loading = ref(true);
  const fatal = ref("");
  const toast = ref("");
  const toastKind = ref<"success" | "danger" | "neutral">("neutral");
  const busyWire = ref(0);
  const introDismissed = ref(false);
  // 重载提示：**后端说了算**（`reload_waiting_alt` = 按着 Alt 在排队）。
  // 起点只用来保证"等得太短"时不闪一下（domain 的 reloadHintActive）。
  const hintStartedAt = ref<number | null>(null);
  const clock = ref(Date.now());

  let statusTimer = 0;
  let toastTimer = 0;
  let hintTimer = 0;
  // 后端「面板呼出次数」：每次呼出 +1（并补记动作当前档位）；看到变化就重读一次，
  // 这样面板不会停在上次的旧值、也不会一直显示「未记录」（2026-12-06 用户要求）。
  let lastOpenSeq: number | null = null;
  // 动作清单的签名：热重载 / 生成控制器会重写 actions.json —— 看到变化就重新读，
  // 否则面板会一直停在上一次生成的 Mod 列表上（后端此时已经重读了，前端也得问一次）。
  let lastRevision: string | null = null;

  const cards = computed<OverlayCardView[]>(() =>
    flattenMods(groups.value).map((mod) => {
      const score = modScore(mod);
      const preview = modPreview(mod);
      const total = (mod.actions || []).length;
      const charGroup = String(mod.char_group || "");
      return {
        key: mod.key,
        mod,
        name: String(mod.mod_name || ""),
        charGroup,
        // 卡片第二行的整句在这里拼好：视图不做判断，也不做本地化拼装。
        meta: charGroup + " · " + score.switchable + "/" + score.total + " " + t("项可切换"),
        previewText: preview.join(" · ") + (total > preview.length ? " …" : ""),
      };
    }),
  );

  const totalSwitchable = computed(() => switchableCount(groups.value));
  const badge = computed(() => stateBadge(status.value));
  const introVisible = computed(() => !introDismissed.value && !!status.value.intro_pending);
  const phase = computed(() =>
    panelPhase({
      introPending: introVisible.value,
      loading: loading.value,
      fatal: fatal.value,
      modCount: cards.value.length,
    }),
  );
  const reloadHint = computed(() => {
    // 2026-12-13：不再"点一次就弹 2.5 秒请松开 Alt"。只有后端**真的因为按着 Alt 在排队**
    // 才显示；没按就一直不显示，重载也是立刻发的。
    if (!reloadHintVisible(status.value) && !reloadHintActive(clock.value, hintStartedAt.value)) {
      return "";
    }
    return t("正在重载 —— 松开 Alt 键后自动生效");
  });
  const activeMod = computed<OverlayCardView | null>(
    () => cards.value.find((card) => card.key === activeKey.value) || null,
  );

  /** 详情页的行：一行一个档位。灰行的原因直接写在右侧，用户不会以为 Mod 没了。 */
  const activeRows = computed<OverlayRowView[]>(() => {
    const mod = activeMod.value ? activeMod.value.mod : null;
    return ((mod && mod.actions) || []).map((action) => {
      const disabled = isActionDisabled(action);
      return {
        // 原始动作留在行里：点行时直接拿它去发调用，视图不用回查。
        action,
        wire_id: action.wire_id,
        label: displayName(action),
        keyLabel: String(action.key_label || ""),
        // hint 存在时 label 是 ini 里的原名，放在副行里留个对照
        originalName: action.hint ? String(action.label || "") : "",
        condition: String(action.condition || ""),
        disabled,
        reason: disabled ? t(disabledReason(action)) : "",
        value: disabled ? "" : t(progressText(action)),
        busy: busyWire.value === action.wire_id,
      };
    });
  });

  function showToast(message: string, kind: "success" | "danger" | "neutral" = "neutral") {
    toast.value = message;
    toastKind.value = kind;
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => {
      toast.value = "";
    }, TOAST_MS);
  }

  /** 进入"按着 Alt 在等待"时记一个起点（只保证最短显示时长，不决定显不显示）。

  2026-12-13：提示的**开与关都由后端状态**给（`reload_waiting_alt`），所以这里不再在
  点击时调用 —— 否则每次切换都会闪一条"请松开 Alt"。 */
  function noteReloadHintStart() {
    hintStartedAt.value = Date.now();
    clock.value = Date.now();
    window.clearInterval(hintTimer);
    hintTimer = window.setInterval(() => {
      clock.value = Date.now();
      if (!reloadHintActive(clock.value, hintStartedAt.value)) {
        hintStartedAt.value = null;
        window.clearInterval(hintTimer);
        hintTimer = 0;
      }
    }, HINT_TICK_MS);
  }

  // 跟随管理器主题：与主界面 store.applyTheme() 用同一组属性名与 localStorage 键。
  // 属性**只设在 <html>**：钉到 body 上会就近压过浅色变量（2026-11-29 那次文字发白）。
  function applyPanelTheme(next: OverlayStatus | null | undefined) {
    if (!next) return;
    const base = next.theme === "dark" ? "dark" : "light";
    const accent = next.theme_accent || "blue";
    const root = document.documentElement;
    if (root.getAttribute("data-theme") !== base) root.setAttribute("data-theme", base);
    if (root.getAttribute("data-theme-accent") !== accent) {
      root.setAttribute("data-theme-accent", accent);
    }
    try {
      localStorage.setItem("mc-theme", base);
      localStorage.setItem("mc-theme-accent", accent);
    } catch {
      /* 隐私模式：写不进 localStorage 也不影响本次主题 */
    }
  }

  /** 切完一档后把新档位写回本地（立即反馈），真值随后由轮询/重读覆盖。 */
  function patchAction(wireId: number, patch: Partial<OverlayAction>) {
    for (const group of groups.value) {
      for (const mod of group.mods || []) {
        const action = (mod.actions || []).find((item) => item.wire_id === wireId);
        if (action) Object.assign(action, patch);
      }
    }
  }

  async function bootstrap() {
    loading.value = true;
    fatal.value = "";
    try {
      const payload = (await call("bootstrap")) as BootstrapPayload;
      if (payload && payload.status) status.value = payload.status;
      applyPanelTheme(status.value);
      if (!payload || !payload.ok) {
        fatal.value = (payload && payload.error) || t("动作清单读不出来");
        groups.value = [];
        return;
      }
      // 分组视图不带档位（后端 groups 里没有 index/current），从扁平 actions 补齐。
      groups.value = sortGroups(mergeActionState(payload.groups || [], payload.actions || []));
      // 详情页指向的 Mod 已经不在了 ⇒ 退回列表，不留死页面。
      if (activeKey.value && !cards.value.some((card) => card.key === activeKey.value)) {
        view.value = "list";
      }
    } catch (err) {
      fatal.value = errorText(err);
    } finally {
      loading.value = false;
    }
  }

  let statusPolling = false;

  async function refreshStatus() {
    if (statusPolling || !ready("status")) return;
    statusPolling = true;
    try {
      const next = (await call("status")) as OverlayStatus | null;
      const wasBusy = !!status.value.reload_busy;
      const wasWaitingAlt = reloadHintVisible(status.value);
      // 从"没在等"进入"按着 Alt 在等" ⇒ 记起点（保证提示至少露一下，别一闪而过）。
      if (!wasWaitingAlt && reloadHintVisible(next)) noteReloadHintStart();
      if (next) status.value = next;
      applyPanelTheme(next);          // 设置页换了主题，面板下一次轮询就跟上
      if (wasBusy && next && !next.reload_busy) {
        const last = next.reload_last || {};
        if (last && last.ok === false) showToast(last.message || t("重载失败"), "danger");
      }
      const seq = Number((next && next.open_seq) || 0);
      if (lastOpenSeq !== null && seq !== lastOpenSeq) {
        bootstrap();                 // 重新呼出 ⇒ 重读档位（后端这时已经补记过一遍）
      }
      lastOpenSeq = seq;
      const revision = String((next && next.actions_revision) || "");
      if (lastRevision !== null && revision && revision !== lastRevision) {
        bootstrap();                 // 清单被重新生成 ⇒ 立刻换成新的 Mod 列表
      }
      lastRevision = revision;
    } catch {
      /* 状态轮询失败不打扰用户，下一轮再试 */
    } finally {
      statusPolling = false;
    }
  }

  /** 点一行 = 切一档。灰行与「已有请求在飞」时直接丢弃，不发任何调用。 */
  async function apply(action: OverlayAction) {
    if (isActionDisabled(action) || busyWire.value) return;
    busyWire.value = action.wire_id;
    try {
      const result = (await call("apply_action", action.wire_id)) as ApplyResult;
      if (result && result.ok) {
        patchAction(action.wire_id, {
          index: result.index,
          current: result.to || action.current,
        });
        if (result.reload === "queued") {
          status.value = { ...status.value, reload_busy: true };
          // 提示不在这里弹：后端若因"按着 Alt"在排队，下一次状态轮询会如实显示。
          showToast(t("已切换：") + displayName(action), "success");
        } else {
          showToast(result.message || t("已保存：") + displayName(action), "success");
        }
      } else {
        showToast((result && result.error) || t("切换失败"), "danger");
      }
    } catch (err) {
      showToast(errorText(err), "danger");
    } finally {
      busyWire.value = 0;
    }
  }

  async function reload() {
    if (!status.value.game_running || status.value.reload_busy) return;
    try {
      const result = (await call("reload")) as ApplyResult;
      if (result && result.ok) {
        status.value = { ...status.value, reload_busy: true };
        showToast(t("已排队重载"), "success");
      } else {
        showToast((result && result.message) || t("重载失败"), "danger");
      }
    } catch (err) {
      showToast(errorText(err), "danger");
    }
  }

  async function dismissIntro() {
    introDismissed.value = true;          // 先收起，别让用户等后端往返
    try {
      const result = (await call("ack_intro")) as { ok?: boolean } | null;
      if (result && result.ok === false) throw new Error("ack_intro failed");
      status.value = { ...status.value, intro_pending: false };
    } catch {
      // 存不下来就下次再提示一次，但不拦着用户用面板
      showToast(t("说明没能记住，下次会再提示一次"), "danger");
    }
  }

  async function closePanel() {
    try {
      await call("close");
    } catch (err) {
      showToast(errorText(err), "danger");
    }
  }

  /** 详情行被点：把行还原成动作再走 apply（视图只发事件，不带业务）。 */
  function activateRow(row: OverlayRowView) {
    return apply(row.action);
  }

  function openMod(card: OverlayCardView) {
    activeKey.value = card.key;
    view.value = "detail";
  }

  function backToList() {
    view.value = "list";
  }

  // 拖动（用户 2026-11-29：「统一管理器还是不能移动啊」；12-04 要求「自由拖动」）。
  // 窗口无边框，跟手由后端做（GetCursorPos + SetWindowPos），前端只决定「按在哪里算拖」：
  // 整块面板空白处 + 标题栏都能拖；按钮/输入框照常点击，列表滚动区留给自己滚动。
  // 注意：只在根节点绑一次 —— 标题栏再绑一次会让一次按下发两次 panel_drag（12-06 修过）。
  function startDrag(event: MouseEvent) {
    if (event.button !== 0) return;
    const target = event.target as (EventTarget & { closest?: (s: string) => Element | null }) | null;
    if (!target || typeof target.closest !== "function") return;
    if (target.closest("button, a, input, textarea, select, .ov-body")) return;
    call("panel_drag").catch(() => {});
  }

  function onKeydown(event: KeyboardEvent) {
    if (event.key === "Escape") closePanel();
  }

  onMounted(async () => {
    await bootstrap();
    lastOpenSeq = Number((status.value && status.value.open_seq) || 0);
    lastRevision = String((status.value && status.value.actions_revision) || "");
    statusTimer = window.setInterval(() => {
      if (!document.hidden) void refreshStatus();
    }, POLL_MS);
    window.addEventListener("keydown", onKeydown);
  });

  onBeforeUnmount(() => {
    window.clearInterval(statusTimer);
    window.clearInterval(hintTimer);
    window.clearTimeout(toastTimer);
    window.removeEventListener("keydown", onKeydown);
  });

  return {
    // 数据
    status, groups, view, activeKey, loading, fatal, toast, toastKind, busyWire,
    cards, totalSwitchable, badge, phase, reloadHint, activeMod, activeRows, introVisible,
    // 动作
    apply, activateRow, reload, dismissIntro, closePanel, openMod, backToList, startDrag,
  };
}

export { RELOAD_HINT_MS };
