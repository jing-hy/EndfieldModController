// SPDX-License-Identifier: AGPL-3.0-only
// 领域类型：界面认识的**数据形状**只在这里定义一次。
//
// 真源在后端（`ModInfo.to_dict` / `config.to_dict` / `get_state`），这里只做镜像；
// 字段名必须与后端一致，改后端字段时同步改这里（注释里标了后端出处）。

/** 主题两个维度由领域层定义（白名单只有一份，见 `domain/theme.ts`）。 */
import type { ThemeAccent, ThemeBase } from "./theme";
export type { ThemeAccent, ThemeBase };

/** Mod 类型（后端 `ModInfo.kind`）。 */
export type ModKind = "character" | "assist" | "dependency" | "tool" | "unknown";

/** 角色归属置信度（后端 `ModInfo.char_confidence`）。 */
export type CharConfidence = "high" | "low" | "none";

/**
 * 一个 Mod 条目 —— 后端 `ModInfo.to_dict(include_actions=False)` 的镜像。
 * ⚠️ 置信度字段的真名是 `char_confidence`（2026-12-11 核对后端 `models.py`）。
 */
export interface ModItem {
  id: string;
  name: string;
  path: string;
  group: string;
  kind: ModKind | string;
  conflict_group: string;
  char_confidence: CharConfidence | string;
  char_candidates: string[];
  char_guess: string;
  duplicate_of: string;
  requires: string[];
  source: string;
  source_id: string;
  site_category: string;
  site_category_root: string;
  source_page: string;
  cover: string;
  source_root: string;
  /** 触摸形变 Mod 专用（后端据此提示"自己到上游下载"，本程序不再代它下载/更新）。 */
  is_touch?: boolean;
  /** 该 Mod 使用 EFF 格式（format=3 / ReplaceS），需要开启 EFF 框架才能生效。 */
  requires_eff?: boolean;
  [extra: string]: unknown;
}

/** 首启状态（后端 `get_state().first_run`）。 */
export interface FirstRunState {
  first_run: boolean;
  onboarding_done: boolean;
  missing_components: string[];
}

/** 配置（只收界面真正读的键；其余按键名透传）。 */
export interface AppConfig {
  selected_mods: string[];
  efmi_injection: boolean;
  allow_same_character_mods: boolean;
  library_character_view: boolean;
  theme: ThemeBase | string;
  theme_accent: ThemeAccent | string;
  language: string;
  last_tab: string;
  data_root: string;
  ui_background_image: string;
  ui_background_opacity: number;
  onboarding_done: boolean;
  [extra: string]: unknown;
}

/** 一条公告（后端 `get_state().announcements`）。 */
export interface Announcement {
  id: string;
  level: string;
  title: string;
  body: string;
  [extra: string]: unknown;
}

/** 角色表一行（后端 `character_gallery().characters[]`）。 */
export interface GalleryCharacter {
  name: string;
  codename?: string;
  count: number;
  avatar?: string;
  [extra: string]: unknown;
}

/** 角色墙数据（后端 `character_gallery()`）。 */
export interface CharacterGallery {
  characters: GalleryCharacter[];
  base: string;
  other: { count: number; mods?: Array<{ id: string }> };
  pending?: string[];
  avatar_missing?: number;
}

/** 冲突分组（后端 `conflict_groups()`）。 */
export interface ConflictGroup {
  group: string;
  reason: string;
  mods: Array<{ id: string; name: string }>;
}

/** 界面全局状态（后端 `get_state()` 的镜像，只收用得到的键）。 */
export interface AppState {
  config: AppConfig;
  mods: ModItem[];
  data_root: string;
  first_run: FirstRunState;
  announcements: Announcement[];
  warming?: boolean;
  [extra: string]: unknown;
}

/** 一个 Mod 在界面上的分组（列表渲染单位）。 */
export interface ModGroup {
  name: string;
  mods: ModItem[];
  enabled: number;
}

/** 库视图三态。 */
export type LibraryView = "all" | "characters" | "character-detail";

/** 页签 id（与 `App.vue` 的 tabs 顺序一致，顺序即信息架构）。 */
export type TabId = "library" | "assist" | "store" | "downloads" | "dependencies" | "launch";

/** 设置浮窗的分类。 */
export type SettingsSection = "general" | "paths" | "downloads" | "maintenance";
