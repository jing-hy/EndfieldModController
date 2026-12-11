// SPDX-License-Identifier: AGPL-3.0-only
// 模拟端口用的夹具：结构照后端真实 payload，内容手写（几行就够覆盖基准页的所有状态）。
//
// 覆盖到的状态：已启用 / 未启用、角色分组、未识别归属（黄标）、类型待确认、
// 重复副本、香蕉网分类徽章、辅助 Mod（不进列表）、依赖组（不进列表）。
import type { AppConfig, AppState, CharacterGallery, ConflictGroup, ModItem } from "../../domain/types";
import type { MockScenario } from "./mock";

/** 演示用封面：竖版 120x140 的渐变块（用 rgb() 写色，颜色守护只拦 #hex）。 */
const COVER_A =
  "data:image/svg+xml;utf8," +
  encodeURIComponent(
    '<svg xmlns="http://www.w3.org/2000/svg" width="120" height="140">' +
      '<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">' +
      '<stop offset="0" stop-color="rgb(92,110,140)"/><stop offset="1" stop-color="rgb(30,36,48)"/>' +
      "</linearGradient></defs>" +
      '<rect width="120" height="140" fill="url(#g)"/>' +
      '<circle cx="60" cy="58" r="26" fill="rgb(210,214,222)" opacity="0.55"/>' +
      "</svg>",
  );

const COVER_B =
  "data:image/svg+xml;utf8," +
  encodeURIComponent(
    '<svg xmlns="http://www.w3.org/2000/svg" width="120" height="140">' +
      '<defs><linearGradient id="h" x1="0" y1="1" x2="1" y2="0">' +
      '<stop offset="0" stop-color="rgb(120,84,96)"/><stop offset="1" stop-color="rgb(44,30,36)"/>' +
      "</linearGradient></defs>" +
      '<rect width="120" height="140" fill="url(#h)"/>' +
      '<rect x="24" y="30" width="72" height="80" rx="8" fill="rgb(226,214,220)" opacity="0.35"/>' +
      "</svg>",
  );

const config: AppConfig = {
  selected_mods: ["mod-001"],
  efmi_injection: true,
  allow_same_character_mods: false,
  library_character_view: false,
  theme: "dark",
  theme_accent: "blue",
  language: "zh",
  last_tab: "library",
  data_root: "C:\\EndfieldModController",
  ui_background_image: "",
  ui_background_opacity: 80,
  onboarding_done: true,
};

const MODS: ModItem[] = [
  {
    id: "mod-001",
    name: "莱万汀 as 2B Nier",
    path: "C:\\library\\莱万汀 as 2B Nier",
    group: "莱万汀",
    kind: "character",
    conflict_group: "莱万汀",
    char_confidence: "high",
    char_candidates: ["莱万汀"],
    char_guess: "",
    duplicate_of: "",
    requires: [],
    source: "gamebanana",
    source_id: "1820618",
    site_category: "Skins / Nier",
    site_category_root: "Skins",
    source_page: "",
    cover: COVER_A,
    source_root: "",
  },
  {
    id: "mod-002",
    name: "莱万汀 尘白禁区 风格包",
    path: "C:\\library\\莱万汀 尘白禁区 风格包",
    group: "莱万汀",
    kind: "character",
    conflict_group: "莱万汀",
    char_confidence: "high",
    char_candidates: ["莱万汀"],
    char_guess: "",
    duplicate_of: "莱万汀 as 2B Nier",
    requires: [],
    source: "gamebanana",
    source_id: "1700001",
    site_category: "Skins",
    site_category_root: "Skins",
    source_page: "",
    cover: COVER_B,
    source_root: "",
  },
  {
    id: "mod-003",
    name: "佩丽卡 泳装",
    path: "C:\\library\\佩丽卡 泳装",
    group: "佩丽卡",
    kind: "character",
    conflict_group: "佩丽卡",
    char_confidence: "low",
    char_candidates: ["佩丽卡", "陈千语"],
    char_guess: "佩丽卡",
    duplicate_of: "",
    requires: [],
    source: "archive",
    source_id: "",
    site_category: "",
    site_category_root: "",
    source_page: "",
    cover: "",
    source_root: "",
  },
  {
    id: "mod-004",
    name: "天空替换 4K 壁纸包",
    path: "C:\\library\\天空替换 4K 壁纸包",
    group: "未分类",
    kind: "unknown",
    conflict_group: "",
    char_confidence: "none",
    char_candidates: [],
    char_guess: "",
    duplicate_of: "",
    requires: [],
    source: "archive",
    source_id: "",
    site_category: "UI",
    site_category_root: "UI",
    source_page: "",
    cover: "",
    source_root: "",
  },
  {
    id: "mod-005",
    name: "UI 隐藏（辅助）",
    path: "C:\\library\\UI 隐藏",
    group: "UI",
    kind: "assist",
    conflict_group: "",
    char_confidence: "high",
    char_candidates: [],
    char_guess: "",
    duplicate_of: "",
    requires: [],
    source: "archive",
    source_id: "",
    site_category: "",
    site_category_root: "",
    source_page: "",
    cover: "",
    source_root: "",
  },
  {
    id: "mod-006",
    name: "XXMI 运行库",
    path: "C:\\library\\_deps\\XXMI",
    group: "_deps",
    kind: "dependency",
    conflict_group: "",
    char_confidence: "high",
    char_candidates: [],
    char_guess: "",
    duplicate_of: "",
    requires: [],
    source: "builtin",
    source_id: "",
    site_category: "",
    site_category_root: "",
    source_page: "",
    cover: "",
    source_root: "",
  },
];

export const demoState: AppState = {
  config,
  mods: MODS.map((m) => ({ ...m })),
  data_root: config.data_root,
  first_run: { first_run: false, onboarding_done: true, missing_components: [] },
  announcements: [],
  warming: false,
};

export const demoGallery: CharacterGallery = {
  base: "",
  characters: [
    { name: "莱万汀", count: 2 },
    { name: "佩丽卡", count: 1 },
    { name: "陈千语", count: 0 },
  ],
  other: { count: 1, mods: [{ id: "mod-004" }] },
  pending: [],
  avatar_missing: 0,
};

export const demoConflicts: ConflictGroup[] = [
  {
    group: "莱万汀",
    reason: "都替换了头部网格",
    mods: [
      { id: "mod-001", name: "莱万汀 as 2B Nier" },
      { id: "mod-002", name: "莱万汀 尘白禁区 风格包" },
    ],
  },
];

/** 启动页场景用的日志（含成功、进行中、失败、警告四类行，验证着色）。 */
const LAUNCH_LOG = [
  "2026-12-11 22:41:03  初始化自检：12 项通过（0 失败）",
  "2026-12-11 22:41:04  重建 Mod 目录：已同步 8 个 Mod",
  "2026-12-11 22:41:05  依赖性检查：XXMI 运行库已就位",
  "2026-12-11 22:41:06  正在拉起 XXMI Launcher…",
].join("\n");

const FAILED_LOG = [
  "2026-12-11 22:10:00  初始化自检：缺少系统模块 vulkan-1.dll",
  "2026-12-11 22:10:01  警告：XXMI Launcher 未找到",
  "2026-12-11 22:10:02  启动失败：请先补回系统模块再试",
].join("\n");


/** ── 演示夹具：依赖清单 / 商城 / 下载（2026-12-12 补）────────────────────────
 *  为什么要有：ui_shots --tabs dependencies|store|downloads 原来只能截到空态，
 *  视觉回归与「改完看效果」都看不见真实行。这里给一份最小但真实的行数据。 */
const DEMO_DEPS = {
  required: ["xxmi", "efmi", "reshade"],
  manifest: {
    xxmi: { display: "XXMI Launcher", status: "已就位", version: "2.5.0", present: true },
    efmi: { display: "EFMI 注入库", status: "已就位", version: "1.5.1", present: true },
    reshade: { display: "ReShade 底座", status: "缺失", present: false, optional: false },
    dlssnr_40: { display: "DLSS 神经网络（40 系）", status: "缺失", present: false, optional: true, note: "装了 DLSS5 才需要" },
    poser: { display: "Endfield Poser", status: "已就位", version: "0.5.100", latest: "0.5.116", present: true, update_available: true },
  },
};

const DEMO_STORE_ITEMS = [
  {
    id: "store-1", name: "莱万汀 as 2B Nier", author: "Lumina3D",
    thumb: "https://store.example/a.jpg", thumb_big: "https://store.example/a.jpg",
    has_files: true, likes: 1284, views: 32047, installed: true, update_available: true,
    version: "2.4.1", root_category_zh: "皮肤", character_zh: "莱万汀",
  },
  {
    id: "store-2", name: "卡芙卡 · 战术黑甲全身替换 MOD", author: "DarkForge",
    thumb: "https://store.example/b.jpg", thumb_big: "https://store.example/b.jpg",
    has_files: false, likes: 876, views: 18340, version: "1.2.0",
    root_category_zh: "皮肤", character_zh: "卡芙卡",
  },
  {
    id: "store-3", name: "白露 · 春日浴衣替换", author: "KimonoArt",
    thumb: "https://store.example/c.jpg", thumb_big: "https://store.example/c.jpg",
    has_files: true, likes: 432, views: 9210, version: "1.0.3",
    root_category_zh: "皮肤", character_zh: "白露",
  },
];

const DEMO_STORE_LIST = {
  ok: true, total: 3, has_more: false,
  index: { items: 3, total: 3, complete: true, age: 1500, head_age: 120 },
  items: DEMO_STORE_ITEMS,
};

const DEMO_STORE_CATEGORIES = {
  ok: true,
  roots: [
    { id: "skins", name: "Skins", name_zh: "皮肤", count: 182 },
    { id: "ui", name: "UI", name_zh: "UI", count: 38 },
    { id: "other", name: "Other", name_zh: "其它", count: 27 },
  ],
  characters: [
    { id: "leventin", name: "Leventin", name_zh: "莱万汀", count: 41 },
    { id: "kafka", name: "Kafka", name_zh: "卡芙卡", count: 35 },
    { id: "bailu", name: "Bailu", name_zh: "白露", count: 28 },
  ],
};

const DEMO_STORE_DETAIL = {
  ok: true,
  item: {
    ...DEMO_STORE_ITEMS[0],
    summary: "把莱万汀的服装整体替换成 2B 的经典造型，包含头部与身体两套贴图。",
    description: "安装：解压后放进 Mods 目录，或在管理器里点「下载」自动入库。",
    images: [
      { thumb: "https://store.example/d1.jpg", preview: "https://store.example/d1.jpg" },
      { thumb: "https://store.example/d2.jpg", preview: "https://store.example/d2.jpg" },
    ],
    files: [{ id: "f1", name: "nier-outfit.zip", size: 18420000, version: "2.4.1" }],
    updates: [{ id: "u1", version: "2.4.1", added: 1765430400, text: "修正了裙摆穿模" }],
    category_path_zh: "终末地 / 角色 / 莱万汀",
    downloads: 32047,
    added: 1760000000,
    updated: 1765430400,
  },
};

const DEMO_DOWNLOADS = {
  ok: true,
  active: 1,
  speed_bps: 3600000,
  kinds: ["mods", "deps"],
  tasks: [
    {
      id: "mods", kind: "mods", title: "Mod 下载", status: "下载中", running: true, done: false,
      percent: 62, byte_percent: 62, done_bytes: 11400000, total_bytes: 18420000,
      speed_bps: 3600000, message: "", log: [], dir: "", started_at: "", controls: ["pause", "stop"],
      paused: false, stopped: false, counts: { 已入库: 1 },
      items: [
        {
          id: "dl-1", url: "https://store.example/a.zip", origin_url: "", name: "莱万汀 as 2B Nier",
          title: "莱万汀 as 2B Nier", author: "Lumina3D", version: "2.4.1", page: "",
          site_category: "Skins / Nier", status: "下载中", message: "正在写入…",
          percent: 62, received: 11400000, size: 18420000, speed_bps: 3600000,
          path: "", source_path: "", target_dir: "Mods/莱万汀", retired: [],
          unreachable: false, stalled: false, cover_data: "",
        },
        {
          id: "dl-2", url: "https://store.example/b.zip", origin_url: "", name: "卡芙卡 · 战术黑甲",
          title: "卡芙卡 · 战术黑甲", author: "DarkForge", version: "1.2.0", page: "",
          site_category: "Skins", status: "等待中", message: "",
          percent: 0, received: 0, size: 0, speed_bps: 0,
          path: "", source_path: "", target_dir: "", retired: [],
          unreachable: false, stalled: false, cover_data: "",
        },
      ],
    },
    {
      id: "deps", kind: "deps", title: "依赖 / 组件", status: "已就位", running: false, done: true,
      percent: 100, byte_percent: 100, done_bytes: 58000000, total_bytes: 58000000,
      speed_bps: 0, message: "", log: ["下载 XXMI 2.5.0 …", "已就位：EFMI 1.5.1"], dir: "", started_at: "",
      controls: [], paused: false, stopped: false, counts: {}, items: [],
    },
  ],
};
/** 组合根默认用的场景（开发 / 截图）。 */
export const demoScenario: MockScenario = {
  state: demoState,
  gallery: demoGallery,
  conflicts: demoConflicts,
};
/**
 * 按 URL 参数造场景（只有开发 / 演示构建会调用）：
 *   ?scenario=empty      空库（验证空态）
 *   ?scenario=characters 角色视图（验证角色墙）
 *   ?scenario=big        大库（几十个 Mod，验证滚动与密度）
 *   ?scenario=failure    让 get_state 失败（验证错误分支）
 */
function buildScenario(mode: string): MockScenario {
  if (mode === "empty") {
    return {
      state: { ...demoState, mods: [] },
      gallery: { base: "", characters: [], other: { count: 0 }, pending: [], avatar_missing: 0 },
      conflicts: [],
    };
  }
  if (mode === "characters") {
    return {
      state: { ...demoState, config: { ...config, library_character_view: true } },
      gallery: demoGallery,
      conflicts: [],
    };
  }
  if (mode === "big") {
    const names = ["莱万汀", "佩丽卡", "陈千语", "安洁莉娜", "凯尔希", "阿米娅", "史尔特尔", "浊心斯卡蒂"];
    const many: ModItem[] = [];
    for (let i = 0; i < 48; i += 1) {
      const group = names[i % names.length] as string;
      many.push({
        ...MODS[0],
        id: `bulk-${i}`,
        name: `${group} 皮肤 ${i + 1}`,
        group,
        conflict_group: group,
        char_confidence: i % 7 === 0 ? "low" : "high",
      });
    }
    return {
      state: { ...demoState, mods: many },
      gallery: demoGallery,
      conflicts: [],
    };
  }
  if (mode === "failure") {
    return { ...demoScenario, failing: { get_state: "读取 Mod 库失败（模拟故障，用来验证错误分支）" } };
  }
  // 启动页的两个重点状态（默认夹具下它们截不出来：没有日志、没有阶段、也没有锁行）
  if (mode === "launch-running") {
    return {
      ...demoScenario,
      state: {
        ...demoState,
        launch_stage: { text: "正在拉起 XXMI Launcher（第 2/4 步）" },
        render_api: "vulkan",
      },
      replies: {
        game_running: { running: true },
        read_launch_log: { ok: true, text: LAUNCH_LOG },
      },
    };
  }
  if (mode === "rich") {
    return {
      ...demoScenario,
      state: { ...demoState, dependency_report: DEMO_DEPS },
      replies: {
        mod_store_list: DEMO_STORE_LIST,
        mod_store_categories: DEMO_STORE_CATEGORIES,
        mod_store_detail: DEMO_STORE_DETAIL,
        mod_store_prepare_images: { ok: false },
        mod_store_thumbnail: { ok: true, data_uri: COVER_A },
        mod_store_task_status: { ok: true, running: false },
        mod_store_head_refresh: DEMO_STORE_LIST,
        downloads_snapshot: DEMO_DOWNLOADS,
        dependency_report: DEMO_DEPS,
      },
    };
  }
  if (mode === "launch-master") {
    return {
      ...demoScenario,
      state: { ...demoState, config: { ...config, efmi_injection: true }, render_api: "d3d11" },
      replies: {
        game_running: { running: false },
        read_launch_log: { ok: true, text: FAILED_LOG },
      },
    };
  }
  return demoScenario;
}
/**
 * 场景 + URL 里的主题覆盖（截图脚本用：?theme=light&accent=amber）。
 *
 * 为什么要从 URL 走：refreshState() 回来后以 config 为准回填主题，
 * 截图脚本若只改 localStorage 会被配置改回去 —— 必须让模拟的配置本身也是那个配色。
 */
export function scenarioFromUrl(): MockScenario {
  const query =
    typeof location === "undefined" ? new URLSearchParams() : new URLSearchParams(location.search);
  const mode = query.get("scenario") || "default";
  const scenario = buildScenario(mode);
  const theme = query.get("theme");
  const accent = query.get("accent");
  if (!theme && !accent) return scenario;
  return {
    ...scenario,
    state: {
      ...scenario.state,
      config: {
        ...scenario.state.config,
        theme: theme || scenario.state.config.theme,
        theme_accent: accent || scenario.state.config.theme_accent,
      },
    },
  };
}
