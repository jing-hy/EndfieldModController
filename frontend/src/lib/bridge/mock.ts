// SPDX-License-Identifier: AGPL-3.0-only
// 模拟端口：不接后端，用夹具回答。开发调试、离线截图、前端用例都走它。
//
// 只在两种场合被组合根选中：① 开发服务器里浏览器直开（没有 pywebview）；
// ② 显式演示构建（VITE_UI_DEMO=1）。**正式包永远走真实端口**（见 index.ts）。
import type { BridgePort } from "./ports";
import type { ApiMethod } from "./types.gen";
import type { AppState, CharacterGallery, ConflictGroup } from "../../domain/types";

/** 模拟端口的数据来源（夹具见 fixtures.ts；测试可以整份替换）。 */
export interface MockScenario {
  state: AppState;
  gallery: CharacterGallery;
  conflicts: ConflictGroup[];
  /** 每次调用的假延迟（毫秒），默认 40；设 0 让用例跑快。 */
  latencyMs?: number;
  /** 让指定方法抛错，用来验证失败分支。 */
  failing?: Record<string, string>;
  /** 按方法固定应答（截图场景用：让它回一段有内容的日志/运行中状态，而不是空对象）。 */
  replies?: Record<string, unknown>;
}

function clone<T>(value: T): T {
  return JSON.parse(JSON.stringify(value)) as T;
}

export function createMockPort(scenario: MockScenario): BridgePort {
  const latency = scenario.latencyMs ?? 40;
  const config = { ...scenario.state.config };
  let selected = new Set((config.selected_mods || []).map(String));
  // 夹具里给了封面的（data URI）直接进缓存：前端封面走 get_mod_cover，不看 mod.cover 字段。
  const covers = new Map<string, string>();
  for (const item of scenario.state.mods) {
    if (item.cover) covers.set(String(item.id), String(item.cover));
  }

  const delay = () =>
    latency > 0
      ? new Promise((resolve) => setTimeout(resolve, latency))
      : Promise.resolve();

  async function answer(method: ApiMethod, args: readonly unknown[]): Promise<unknown> {
    const failure = scenario.failing?.[method];
    if (failure) throw new Error(failure);
    const fixed = scenario.replies?.[method];
    if (fixed !== undefined) return fixed;
    switch (method) {
      case "get_state":
        return {
          ...scenario.state,
          config: { ...config, selected_mods: Array.from(selected) },
        };
      case "character_gallery":
        return { ok: true, ...scenario.gallery };
      case "known_characters":
        return scenario.gallery.characters.map((c) => c.name);
      case "save_config": {
        const patch = (args[0] || {}) as Record<string, unknown>;
        if (Array.isArray(patch.selected_mods)) selected = new Set(patch.selected_mods.map(String));
        Object.assign(config, patch);
        return { ok: true, config: { ...config, selected_mods: Array.from(selected) } };
      }
      case "get_mod_cover": {
        const id = String(args[0] ?? "");
        return covers.has(id)
          ? { ok: true, data_uri: covers.get(id) }
          : { ok: false, message: "模拟数据里没有这张封面" };
      }
      case "set_mod_cover": {
        const id = String(args[0] ?? "");
        covers.set(id, FAKE_COVER);
        return { ok: true };
      }
      case "conflict_groups":
        return { ok: true, groups: scenario.conflicts };
      case "resolve_mod_conflicts":
        return { ok: true, message: "已处理冲突" };
      case "delete_mod":
        return { ok: true, moved_to: "runtime\\backups\\mod-trash\\demo" };
      case "rename_mod":
        return { ok: true, name: String(args[1] ?? "") };
      case "purge_mod":
        return { ok: true };
      case "set_mod_kind":
        return { ok: true };
      case "set_mod_character":
        return { ok: true };
      case "apply_selection":
        return { ok: true, message: "已同步到游戏目录（模拟）" };
      case "scan":
        return { ok: true };
      case "prepare":
        return { ok: true };
      case "downloads_active_count":
        return { active: 0 };
      case "crash_bundle_status":
        return { watch: false, fresh: false, latest: "" };
      case "ui_ready":
        return { ok: true };
      // 界面自动化通道：演示版没有后端队列，永远空表（否则每 300ms 报一次错）。
      case "ui_automation_poll":
        return { commands: [] };
      case "ui_automation_result":
      case "ui_automation_status":
        return { ok: true };
      case "open_path_in_explorer":
        return { ok: true };
      case "download_character_avatars":
        return { ok: true, started: true };
      default:
        return { ok: true };
    }
  }

  return {
    live: false,
    ready: () => true,
    waitReady: async () => true,
    async invoke<R>(method: ApiMethod, args: readonly unknown[]): Promise<R> {
      await delay();
      return clone(await answer(method, args)) as R;
    },
    reportError(): void {
      /* 模拟端口不需要上报 */
    },
  };
}

/** 一张 1x1 的透明 PNG，只用来验证"换封面"链路（不占体积）。 */
const FAKE_COVER =
  "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==";
