// SPDX-License-Identifier: AGPL-3.0-only
// 游戏内覆盖层（统一面板）的**判断**：纯函数，不认识 Vue、不认识桥接。
//
// 面板很小，但它的规则不少：档位怎么前进、哪一行该灰、状态点是什么色、
// 重载提示要显示多久、分组怎么排、分组视图缺的档位从哪里补。
// 这些以前散在 OverlayApp.vue 的 356 行 script 里（既没有单测也不能复用）。
//
// ⚠️ 文案约定：这里返回**中文键**（"已连接" / "重载中" / "未记录"），
// 由视图交给 `t()` 翻成当前语言 —— 领域层不认识 i18n。
/** 面板上的一个动作（一行 = 一个动作 = 一个档位循环）。字段名照后端 `panel_model.ActionView.to_dict()`。 */
export interface OverlayAction {
  wire_id: number;
  /** 后端动作 id（同一 Mod 内唯一）。 */
  id?: string;
  label: string;
  kind?: string;
  char_group?: string;
  mod_name?: string;
  /** 给玩家看的名字（空则用 `label`）。 */
  hint?: string;
  /** 键位徽章（例如 "F1"）。 */
  key_label?: string;
  /** 生效条件的一句人话。 */
  condition?: string;
  /** 全部候选档位。 */
  values?: string[];
  /** 能不能从面板切（后端算好）。 */
  switchable?: boolean;
  /** 不能切的原因（人话，直接显示）。 */
  unsupported_reason?: string;
  /** 当前档位下标（`bootstrap.actions` 才有，分组视图要从那里合并）。 */
  index?: number;
  /** 当前档位文字（同上）。 */
  current?: string;
}

/** 一个 Mod（组内单元）。 */
export interface OverlayMod {
  mod_name: string;
  actions: OverlayAction[];
  switchable?: number;
  total?: number;
}

/** 一个角色分组（`bootstrap.groups` 的元素）。 */
export interface OverlayGroup {
  char_group: string;
  mods: OverlayMod[];
  switchable?: number;
  total?: number;
}

/** `overlay_api.status()` 的返回（只声明面板真正读的字段）。 */
export interface OverlayStatus {
  game_running?: boolean;
  reload_busy?: boolean;
  /** 后端**按着 Alt 在排队**（只有这时才该提示"重载中"）。 */
  reload_waiting_alt?: boolean;
  hotkey?: string;
  intro_pending?: boolean;
  theme?: string;
  theme_accent?: string;
  open_seq?: number;
  reload_last?: { ok?: boolean; message?: string } | null;
  actions_ready?: boolean;
  controller_dir?: string;
  /** 动作清单的 (mtime,size) 签名：变了说明重新生成过（热重载 / 生成控制器）。 */
  actions_revision?: string;
}

/** 面板主状态：首次说明盖住一切，其次才是加载 / 出错 / 空 / 就绪。 */
export type PanelPhase = "intro" | "loading" | "error" | "empty" | "ready";

export interface PhaseInput {
  /** 首次说明是否显示（后端 intro_pending && 用户本次还没点确认）。 */
  introPending: boolean;
  /** 首屏 bootstrap 是否还没回来。 */
  loading: boolean;
  /** 出错时的一句人话（空 = 没出错）。 */
  fatal: string;
  /** 当前可见的 Mod 数量（0 = 空态）。 */
  modCount: number;
}

/** 这一屏该显示哪一块（顺序：说明 > 加载 > 出错 > 空 > 就绪）。 */
export function panelPhase(input: PhaseInput): PanelPhase {
  if (input.introPending) return "intro";
  if (input.loading) return "loading";
  if (input.fatal) return "error";
  if (input.modCount <= 0) return "empty";
  return "ready";
}

/**
 * 点一下之后的**下一档**（与后端 `panel_model.apply_action` 的 `(index + 1) % count` 一致）。
 *
 * - 没记录过档位（`index < 0`）或越界 ⇒ 落到第一档（后端 `current_index` 返回 -1 的语义）；
 * - 只有一个候选档 ⇒ 转回自己（后端也是这样，界面要如实显示"切了但没变"）。
 */
export function nextIndex(index: number, count: number): number {
  if (!Number.isFinite(count) || count <= 0) return -1;
  const size = Math.floor(count);
  const at = Math.floor(Number(index));
  if (!Number.isFinite(at) || at < 0 || at >= size) return 0;
  return (at + 1) % size;
}

/** 这一行能不能从面板改（后端给了 `unsupported_reason` 就不行）。 */
export function isActionDisabled(action: OverlayAction | null | undefined): boolean {
  if (!action) return true;
  return action.switchable === false || !!String(action.unsupported_reason || "").trim();
}

/** 灰行的原因：后端的人话优先；只有 `switchable=false` 没有原因时给一句兜底。 */
export function disabledReason(action: OverlayAction | null | undefined): string {
  if (!action) return "这个动作不在清单里了";
  const reason = String(action.unsupported_reason || "").trim();
  if (reason) return reason;
  return action.switchable === false ? "不能从面板切换" : "";
}

/** 动作名（面板优先显示 `hint`：它是给玩家看的名字）。 */
export function displayName(action: OverlayAction): string {
  return String(action.hint || action.label || "").trim();
}

/** 右侧档位徽章的文案（没记录过就说明白，别显示空白）。 */
export function progressText(action: OverlayAction): string {
  const current = String(action.current || "").trim();
  return current || "未记录";
}

/** 状态点的色调（配色由 CSS 用令牌决定，这里只判断用哪一档）。 */
export type StateTone = "ok" | "busy" | "idle";

export interface StateBadge {
  /** 色调：ok=已连接 / busy=重载中 / idle=未连接。 */
  tone: StateTone;
  /** 文案的中文键（交给 t()）。 */
  textKey: string;
}

/**
 * 标题栏右侧那颗状态点。
 *
 * 重载中优先于"已连接"：用户点完最想知道的是"这次到底有没有发出去"。
 */
export function stateBadge(status: OverlayStatus | null | undefined): StateBadge {
  if (status && status.reload_busy) return { tone: "busy", textKey: "重载中" };
  if (status && status.game_running) return { tone: "ok", textKey: "已连接" };
  return { tone: "idle", textKey: "未连接" };
}

/**
 * 重载提示条：**由后端状态决定**，不再"点一次就弹 2.5 秒"。
 *
 * 2026-12-13 用户要求：「别写『请松开 Alt』，去检测 —— 没按就不显示并立刻重载，
 * 按着才保持显示、等松开再重载」。后端按这个判据排队（`reload_waiting_alt`），
 * 界面只负责如实显示：没在等就不显示（否则每次切换都闪一条"请松开 Alt"）。
 */
export function reloadHintVisible(status: OverlayStatus | null | undefined): boolean {
  return !!(status && status.reload_waiting_alt);
}

/** 重载提示条的最短显示时长（毫秒）：防"等得太短"时一闪而过。 */
export const RELOAD_HINT_MS = 1200;

/**
 * 提示条要不要**继续显示**的最短时长判据。
 *
 * 起止由后端状态给（`reloadHintVisible`），这里只防"按住 0.1 秒就松开"时一闪而过：
 * 每次进入等待记一个起点，至少显示 `RELOAD_HINT_MS`。
 */
export function reloadHintActive(
  now: number,
  startedAt: number | null | undefined,
  durationMs: number = RELOAD_HINT_MS,
): boolean {
  if (startedAt == null) return false;
  const started = Number(startedAt);
  if (!Number.isFinite(started) || started <= 0) return false;
  const elapsed = Number(now) - started;
  if (!Number.isFinite(elapsed) || elapsed < 0) return false;
  return elapsed < Math.max(0, Number(durationMs) || 0);
}

/** 分组排序：角色名按中文排，组内 Mod 名按中文排（后端已排过，这里保证刷新后也不乱）。 */
export function sortGroups(groups: readonly OverlayGroup[]): OverlayGroup[] {
  return groups
    .map((group) => ({
      ...group,
      mods: [...(group.mods || [])].sort((a, b) =>
        String(a.mod_name || "").localeCompare(String(b.mod_name || ""), "zh-Hans-CN"),
      ),
    }))
    .sort((a, b) => String(a.char_group || "").localeCompare(String(b.char_group || ""), "zh-Hans-CN"));
}

/**
 * 把扁平动作清单里的**当前档位**补进分组视图。
 *
 * 为什么需要：后端 `bootstrap` 同时给 `groups`（两级结构）与 `actions`（扁平的
 * index/current），但 `groups` 里的动作**不带 index/current**。以前面板直接读
 * `action.current` ⇒ 每一行永远显示「未记录」。这里按 `wire_id` 合并。
 */
export function mergeActionState(
  groups: readonly OverlayGroup[],
  actions: readonly OverlayAction[],
): OverlayGroup[] {
  const byId = new Map<number, OverlayAction>();
  for (const action of actions || []) {
    const id = Number(action && action.wire_id);
    if (Number.isFinite(id)) byId.set(id, action);
  }
  if (!byId.size) return groups.map((group) => ({ ...group, mods: [...(group.mods || [])] }));
  return groups.map((group) => ({
    ...group,
    mods: (group.mods || []).map((mod) => ({
      ...mod,
      actions: (mod.actions || []).map((action) => {
        const state = byId.get(Number(action.wire_id));
        if (!state) return action;
        return {
          ...action,
          index: typeof state.index === "number" ? state.index : action.index,
          current: state.current != null ? state.current : action.current,
        };
      }),
    })),
  }));
}

/** 全部 Mod 摊平（面板主列表就是这样渲染的：不分角色横条，卡片上标角色名）。 */
export function flattenMods(groups: readonly OverlayGroup[]): Array<OverlayMod & { key: string; char_group: string }> {
  const out: Array<OverlayMod & { key: string; char_group: string }> = [];
  for (const group of groups || []) {
    const charGroup = String(group.char_group || "");
    for (const mod of group.mods || []) {
      out.push({ ...mod, char_group: charGroup, key: charGroup + "::" + String(mod.mod_name || "") });
    }
  }
  return out;
}

/** 全面板可切换的动作条数（标题角标）。 */
export function switchableCount(groups: readonly OverlayGroup[]): number {
  let total = 0;
  for (const group of groups || []) {
    for (const mod of group.mods || []) {
      for (const action of mod.actions || []) {
        if (!isActionDisabled(action)) total += 1;
      }
    }
  }
  return total;
}

/** 一个 Mod 卡片上「可切换/总数」的分数。 */
export function modScore(mod: OverlayMod | null | undefined): { switchable: number; total: number } {
  const actions = (mod && mod.actions) || [];
  return {
    switchable: actions.filter((action) => !isActionDisabled(action)).length,
    total: actions.length,
  };
}

/** Mod 卡片第三行：前两个动作名预览（多于两个补省略号）。 */
export function modPreview(mod: OverlayMod | null | undefined, limit = 2): string[] {
  const actions = ((mod && mod.actions) || []).slice(0, Math.max(0, limit));
  return actions.map((action) => displayName(action)).filter((name) => !!name);
}
