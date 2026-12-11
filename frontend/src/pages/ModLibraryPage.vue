<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 服装 Mod页（旧 #tab-library）：三个分区卡片 —— 皮肤 Mod / 下载 Mod / Mod 列表。
// 分组与过滤规则照抄旧 renderMods：按 conflict_group||group 分组，
// 跳过 _deps 分组与 kind=dependency/tool/assist（那些由依赖页 / 辅助页管）。
import { ref, computed, nextTick, onMounted, onUnmounted, onActivated, watch } from "vue";
import { t } from "../lib/i18n.js";
import { call } from "../lib/bridge.js";
import { store, refreshState } from "../store.js";
import { loadSettings } from "../lib/settings.js";
import { settings, saveSetting } from "../lib/settings.js";
import { humanSize } from "../lib/util.js";
import { placeMenu } from "../lib/floatingMenu.js";
import Card from "../components/ui/Card.vue";
// ⚠️ 与 CharacterAssignDialog 同一类漏网：模板 `<template #badge><Badge …>` 用到了它，
// 但这里从来没 import（依赖页 / 设置页都有）⇒ 「皮肤 Mod 总开关」那个角标一直渲染不出来。
import Badge from "../components/ui/Badge.vue";
import { Library } from "lucide-vue-next";
import Btn from "../components/ui/Btn.vue";
import Switch from "../components/ui/Switch.vue";
// ⚠️⚠️ **2026-10-03 真因**：模板里一直写着 `<CharacterAssignDialog ref="assignRef" />`，
// 但这个组件**从来没被 import 过** —— 于是 Vue 把那个标签当成"未知自定义元素"，
// `assignRef.value` 拿到的是一个 **DOM 元素**（`<characterassigndialog>`）而不是组件实例，
// 调 `assignRef.value.openFor(...)` 直接抛
// `TypeError: l.value.openFor is not a function`，又被 menuAct 的空 catch 吞掉
// ⇒ 用户看到的就是「更改所属角色点了没反应、弹窗不出来」。
// 辅助页（AssistPage）第 10 行有 import，所以那边一直正常 —— 这就是"服装页不行、辅助页行"的原因。
import CharacterAssignDialog from "../components/CharacterAssignDialog.vue";
import { Check, ImageOff } from "lucide-vue-next";
import { showAlert, showModalDialog, showToast } from "../lib/dialog.js";
import { setStatus } from "../lib/status.js";
import {
  groupLibraryMods,
  OTHER_GROUP_NAME,
  selectedIds,
  toggleSelection,
} from "../domain/modlib";

const urls = ref("");
// 封面缓存在 store 里（跨页面存活）—— 见 store.js 的注释
const covers = computed(() => store.covers);
const busy = ref(false);
// 「⋯ 更多」：就地弹出的小菜单（用户准则：⋯ 要就地弹小菜单，不要弹窗）
const menu = ref(null);          // { id, name, x, y }
const chars = ref([]);
const assignRef = ref(null);   // 「更换归属」弹窗（带下拉，见 CharacterAssignDialog）           // 已知角色（用于"更换归属"）
const keyword = ref("");          // 搜索（评审：Mod 一多，没搜索只能靠翻）
// 冲突处理：生成控制器之后检查一次，有冲突就弹「每组一个下拉框」的窗
let timer = null, dlTimer = null;

// ── 香蕉网**网站分类**（皮肤 / UI / 其它）────────────────────────────────────
// 2026-10-04 接入：值来自后端 `mod.site_category` / `mod.site_category_root` ——
// 下载香蕉网链接时解析 ProfilePage 的 `_aCategory` / `_aSuperCategory`（见
// `moddl.gamebanana_category`），写进这个 Mod 自己的 `mod.meta.json`，扫描时带出来。
// ⚠️ **只认实测到的三个根分类**（终末地全量 695 个 Mod 100% 都带分类，根只有这三个）；
// 别的分类 id 原样显示 —— 宁可不翻译，也不能猜错。
const SITE_ROOT_LABELS = { Skins: "皮肤", UI: "UI", "Other/Misc": "其它" };
function siteRootLabel(root) {
  const label = SITE_ROOT_LABELS[root];
  return label ? t(label) : String(root || "");
}

// ⚠️ 选中状态的真源是 **`config.selected_mods`**（后端 `get_state()` 顶层**没有**
// `selected` 这个键）。这里原来读的是 `store.state.selected` ⇒ 永远是空集合，
// 于是"点开关保存成功、界面却纹丝不动"（用户 2026-10-03 反馈「mod 的开关按了没反应」）。
const selected = computed(() => selectedIds(store.state.config));
// ── 角色视图（用户 2026-10-07：「第一页展示所有角色（包括头像，可以从官网拉），
//    然后点进去是他自己的 mod」）──────────────────────────────────────────────
// 是一个**开关**（`config.library_character_view`），默认关 = 现在这样。
// 数据来自后端 `character_gallery`：**全部角色**（含一个 Mod 都没有的），
// 头像由后端从官网抓、经本地只读服务直出。
const characterView = computed(() => !!((settings || {}).library_character_view));
const gallery = ref({ characters: [], base: "", other: { count: 0 } });
//: 本地还没有的头像张数（后端只读本机，不联网）—— 顶部那条「未下载」提示用
const avatarMissing = ref(0);
const character = ref("");        // 点进去的那个角色（空 = 还在角色墙那一层）
let avatarTimer = null;

async function loadGallery() {
  try {
    const result = await call("character_gallery");
    if (!result || result.ok === false) return;
    gallery.value = {
      characters: result.characters || [],
      base: result.base || "",
      other: result.other || { count: 0 },
    };
    avatarMissing.value = Number(result.avatar_missing || 0);
    pollAvatars(result.pending || []);
  } catch (e) { /* 拿不到就退化成占位块，不是错误 */ }
}

// 头像下载是**显式任务**（下载页可见）；这里只负责"下载完成后把新图刷进来"，
// 所以按 400ms 轮询、最多 40 轮（2026-11-28 从 800s 提速，用户嫌逐张出现慢）。
function pollAvatars(pending) {
  if (avatarTimer || !(pending || []).length) return;
  let rounds = 0;
  avatarTimer = setInterval(async () => {
    rounds += 1;
    try {
      const result = await call("character_gallery");
      if (result && result.ok !== false) {
        gallery.value = {
          characters: result.characters || [],
          base: result.base || "",
          other: result.other || { count: 0 },
        };
        if (!(result.pending || []).length || rounds > 40) {
          clearInterval(avatarTimer);
          avatarTimer = null;
        }
      }
    } catch (e) { /* 忽略这次，下一轮再来 */ }
  }, 400);
}

// 角色立绘改成**显式下载**（2026-11-28 用户：「不应该每次启动都连接……如果没下载就在
// 角色 mod 那页上面提示一个角色立绘未下载并提供一个下载按钮到下载页去下载」）：
// 点一下就建一个下载中心的「角色立绘」任务，然后切到下载页看进度。
async function downloadAvatars() {
  try {
    const result = await call("download_character_avatars");
    if (result && result.ok === false) {
      showToast(String(result.message || t("下载失败")), "danger");
      return;
    }
    if (result && result.started === false) {
      showToast(String(result.message || t("角色立绘已经全了")), "info");
    }
    store.tab = "downloads";
  } catch (e) { /* call 已经弹过错误窗 */ }
}

// 页面被 KeepAlive 保活：切回来时刷新一次（可能刚在下载页把头像下完）
onActivated(() => { if (characterView.value) loadGallery(); });

// ⚠️ 头像文件名在**每一行的 `c.avatar`** 上（后端直接给本地文件名），
//    不是 `result.files` 那个映射 —— 2026-10-07 我错读成后者，表现就是"角色墙一个头像都没有"。
function avatarSrc(item) {
  return item && item.avatar && gallery.value.base ? `${gallery.value.base}/${item.avatar}` : "";
}

function openCharacter(name) {
  character.value = name;
}

// 「其他」= 认不出角色归属的那些（用户 2026-10-07：「不是说单列一个其他角色吗」）。
// 它和其他角色**平级**地摆在角色墙里，点进去就能看到它们 —— 而不是只留一句说明文字。
const OTHER_NAME = OTHER_GROUP_NAME;
const otherIds = computed(
  () => new Set(((gallery.value.other || {}).mods || []).map((m) => String(m.id))),
);

// 统一卡片的标题与角标（用户 2026-10-07：「全部合成一个卡片」）——
// 三态共用一个 Card，标题跟着状态走，不再各开一张卡。
const listTitle = computed(() => {
  if (!characterView.value) return t("Mod 列表");
  return character.value ? `${character.value} ${t("的 Mod")}` : t("角色");
});
const listBadge = computed(() => {
  if (!characterView.value) return t("按角色分组显示");
  if (character.value === OTHER_NAME) {
    return `${((gallery.value.other || {}).count) || 0} ${t("个")}`;
  }
  if (character.value) {
    const row = gallery.value.characters.find((c) => c.name === character.value) || {};
    return `${row.count || 0} ${t("个")}`;
  }
  return `${t("共")} ${gallery.value.characters.length} ${t("位 · 点进去看他的 Mod")}`;
});

function backToCharacters() {
  character.value = "";
  loadGallery();          // 回来时顺手再拉一次，把期间下好的头像补上
}

// ⚠️ **切换开关时必须自己去取数据**（2026-10-07 用户实测："刚进去都要正在读取角色表…"）：
//    原先把"加载"挂在旧的 toggleLayout 上，改用 saveSetting 直接写开关之后就没人调它了 ——
//    表现是开关打开了、角色表却一直不出现（那句"正在读取角色表…"是**卡住**，不是真在同步）。
async function setCharacterView(next) {
  await saveSetting("library_character_view", !!next);
  character.value = "";
  if (next) loadGallery();
}

// 兜底：无论是点开关、还是从别处改了配置（设置页/同步），只要它是开的就去取
watch(characterView, (on) => {
  if (on && !gallery.value.characters.length) loadGallery();
});

// 搜索是**全局**的（用户 2026-10-07：「搜索框搜索了自动切回 mod 列表」）：
// 一输入关键字就退出角色详情 —— 否则搜出来的东西会被"某个角色"的过滤条件吃掉，
// 表现得像"搜了没结果"。
watch(keyword, (text) => {
  if (String(text || "").trim()) character.value = "";
});

// 分组 / 过滤 / 排序的规则在领域层（domain/modlib.ts，可单测）；这里只把当前视图条件丢进去。
// 角色墙选中的角色只留他的 Mod；选「其他」时按后端给的 id 名单匹配（不能拿分组名去比）。
const groups = computed(() =>
  groupLibraryMods(store.state.mods || [], selected.value, {
    keyword: keyword.value,
    character: character.value,
    otherIds: otherIds.value,
  }),
);

async function loadCover(id) {
  if (covers.value[id]) return;
  // demo 模式：封面来自快照（file:// 下前端读不到本地图片，快照里已内联成 data URI）
  const preset = (store.demoCovers || {})[id];
  if (preset) { store.covers[id] = preset; return; }
  try {
    const r = await call("get_mod_cover", id);
    // ⚠️ 后端的字段名是 **data_uri**（其余几个是历史写法，留着兜底）——
    // 迁移时我写成了 `r.data`，导致封面一直取不到、列表里全是"无封面"占位。
    const uri = r && (r.data_uri || r.data || r.uri || r.image || r.base64);
    if (r && r.ok && uri) store.covers[id] = uri;
  } catch (e) { /* 没有封面很正常 */ }
}

async function toggleMod(mod) {
  // 勾选与同角色互斥的规则在领域层（domain/modlib.ts 的 toggleSelection）。
  const next = toggleSelection(Array.from(selected.value), mod, store.state.mods || [], {
    allowSameCharacter: !!settings.allow_same_character_mods,
  });
  const ids = new Set(next);
  try {
    // ⚠️ 这里**不要**调 `refreshState()`：那会全量重拉 `get_state()`（重新扫描整个 服装 Mod），
    //    每次点开关都要等它跑完 —— 用户 2026-10-03 反馈「mod 的按钮反应怎么这么慢，
    //    其他开关都没这个问题」（设置页/启动页的开关只发一个键，所以快）。
    //    `selected` 是从 `store.state.config.selected_mods` 派生的，把新值写回去界面就立刻响应。
    const result = await call("save_config", { selected_mods: Array.from(ids) });
    const applied = (result && result.config && result.config.selected_mods) || Array.from(ids);
    if (store.state) {
      if (!store.state.config || typeof store.state.config !== "object") store.state.config = {};
      store.state.config.selected_mods = applied;
    }
    // ★ 开关**立刻同步到 EFMI 的 Mods 目录**（2026-11-16 用户反馈：「管理器能控制开关 mod，
    //   但是不能把 mod 扔到 EF 的 mod 文件夹」「关闭 mod 我去看文件夹里他直接帮我把 mod 删了」）。
    //   以前开关只写 `selected_mods`，文件纹丝不动 —— 用户去文件夹里看到"没变 / 变没了"都
    //   与开关对不上。现在拨完开关**延迟 600ms 合并一次**再重铺（连点几下只铺最后一次），
    //   后端走与「生成控制器」完全相同的 `prepare()` 那条路（指纹快路径，没变的 Mod 不重拷）。
    scheduleApplyToStaging();
  } catch (e) { /* call 已弹窗 */ }
}

// ── 开关 → EFMI Mods 目录的同步（2026-11-16）────────────────────────────
// 后端 `apply_selection` 会走 `prepare()` 重铺 staging 并回报"这次生效了几个 Mod"。
// 合并式防抖：连拨几个开关只重铺一次；每次重铺递增 token，旧的返回晚到就不再弹提示。
let applyTimer = null;
let applyToken = 0;
function scheduleApplyToStaging() {
  const token = ++applyToken;
  if (applyTimer) clearTimeout(applyTimer);
  applyTimer = setTimeout(async () => {
    applyTimer = null;
    if (token !== applyToken) return;
    try {
      const r = await call("apply_selection");
      if (token !== applyToken) return;          // 之后又拨过开关：这条结果已过时
      if (r && r.message) showToast(String(r.message), r.ok === false ? "danger" : "success");
    } catch (e) { /* call 已弹窗 */ }
  }, 600);
}

const menuEl = ref(null);        // 菜单根节点：用来**实测**尺寸（不再靠估计高度）

async function openMenu(mod, event) {
  event.stopPropagation();
  const box = event.currentTarget.getBoundingClientRect();
  // ⚠️ 坐标必须在**脚本**里算好：Vue 模板作用域拿不到 window（写了会直接报错）。
  const viewport = { width: window.innerWidth || 1200, height: window.innerHeight || 800 };
  // 第一遍还不知道菜单多高（传 0 = 只夹横向），`nextTick` 之后按**实测高度**再摆一次；
  // 两次都在同一帧内完成，用户看不到跳动。定位规则见 `lib/floatingMenu.js`。
  const first = placeMenu(box, { width: 176, height: 0 }, viewport);
  // ⚠️ 把 `kind` 一起存下来 —— 模板里判断「移到辅助/服装」要用它（模板作用域拿不到 mod）
  menu.value = {
    id: String(mod.id), name: mod.name, kind: String(mod.kind || ""), x: first.x, y: first.y,
  };
  await nextTick();
  const el = menuEl.value;
  if (!el || !menu.value || menu.value.id !== String(mod.id)) return;
  const pos = placeMenu(
    box,
    { width: el.offsetWidth || 176, height: el.offsetHeight || 0 },
    viewport,
  );
  menu.value = { ...menu.value, x: pos.x, y: pos.y };
}
// 鼠标悬停打开 / 离开收起（2026-10-05 用户要求：「只要鼠标放到更多按钮上就弹出菜单，
// 然后鼠标不在更多按钮或菜单上就收起」）。
// 关键在于**延迟关闭**：菜单与按钮之间有 4px 间隙，鼠标横穿时必然有一瞬间两边都不在，
// 立即关掉会让人根本点不到菜单。给 180ms 宽限，这期间进入按钮或菜单就取消。
let menuCloseTimer = null;
function cancelMenuClose() {
  if (menuCloseTimer) { clearTimeout(menuCloseTimer); menuCloseTimer = null; }
}
function scheduleMenuClose() {
  cancelMenuClose();
  menuCloseTimer = setTimeout(() => { menuCloseTimer = null; closeMenu(); }, 180);
}
function closeMenu() { cancelMenuClose(); menu.value = null; }

// ⚠️ 2026-10-03 三修（用户：「Mod 的更多中点击更改角色归属无反应」）—— 三个真 bug 叠在一起：
//   ① 卡片上那个黄色标签直接调 `menuAct('assign', mod)`，而函数**只看 `menu.value`**；
//      那时浮层根本没打开 ⇒ `if (!m) return` 当场返回 ⇒ 点了完全没反应。
//      现在第二个参数优先（从 ⋯ 菜单里调用仍然走 `menu.value`）。
//   ② `'assign'` 这个动作名**一个分支都没有**（下面只写了 `'character'`）⇒ 就算 m 拿得到，
//      也会掉到函数末尾什么都不做。现在两个名字走同一条路。
//   ③ 这里的 catch 原来是空的（注释说"call() 已经弹过窗"），但**本地异常**（典型：弹窗组件
//      的 ref 还没挂上时的 `TypeError`）会被静默吞掉 —— 用户看到的同样是"点了没反应"。
//      现在控制台留痕，并在界面上说一句。
async function menuAct(act, mod = null) {
  const m = mod || menu.value;
  if (!m) return;
  closeMenu();
  try {
    if (act === "delete") {
      // 破坏性动作：默认聚焦安全项、按钮文字自解释（用户准则）
      const ok = await showModalDialog({
        // 标题直接说动作（评审：原标题"确认"、以及把 runtime\backups\mod-trash 这种内部路径
        // 摆给用户，都会让人以为要删到系统目录里去）
        title: t("移出 服装 Mod？"),
        message: `${m.name}\n\n${t("它会从 服装 Mod列表里移出并留一份备份，之后不再加载。")}`
          + `\n${t("不会删除你的其它 Mod，也不会动游戏本体。")}`,
        okText: t("移出并备份"), cancelText: t("保留在库"), focusCancel: true,
      });
      if (!ok) return;
      const r = await call("delete_mod", m.id);
      if (r && r.ok === false) await showAlert(t("移出失败"), r.message || t("未知原因"));
      else showToast(r && r.moved_to
        ? `${t("已移出库：")}${r.moved_to}`
        : t("已移出 服装 Mod"), "success");
    } else if (act === "rename") {
      // 输入型弹窗：确认时 resolve 的是**用户输入的那串文本**（不是 true）
      const name = await showModalDialog({
        title: `${t("重命名「")}${m.name}${t("」")}`,
        message: `${t("新名字会同时改到库里那个文件夹上（你在资源管理器里看到的也是它）。")}`
          + `\n${t("已经勾选的状态、预览图和 Mod 内容都不受影响。")}`,
        okText: t("改名"), cancelText: t("不改了"),
        input: { label: t("新名字"), value: m.name, maxlength: 80 },
      });
      if (!name) return;
      const r = await call("rename_mod", m.id, name);
      if (r && r.ok === false) await showAlert(t("改名失败"), r.message || t("未知原因"));
      else if (r && r.unchanged) showToast(t("名字没变"), "info");
      else showToast(`${t("已改名为「")}${(r && r.name) || name}${t("」")}`, "success");
    } else if (act === "cover") {
      const r = await call("set_mod_cover", m.id);
      if (r && r.ok === false && r.cancelled) return;      // 用户自己关掉了选图框，不算失败
      if (r && r.ok === false) await showAlert(t("换预览图失败"), r.message || t("未知原因"));
      else {
        // 封面有缓存（`store.covers`）—— 不清掉的话界面上还是旧图，看着像"没换成功"
        if (store.covers) delete store.covers[m.id];
        await loadCover(m.id);
        showToast(`${t("「")}${m.name}${t("」的预览图已更新")}`, "success");
      }
    } else if (act === "purge") {
      // 真删、恢复不了 —— 破坏性最强的一档：红字入口 + **手输 ok** 才放行。
      // 后端也会再判一次 `confirm`（界面只是第一道闸，绕不过去第二道）。
      const typed = await showModalDialog({
        title: `${t("彻底删除「")}${m.name}${t("」？")}`,
        message: `${m.name}\n\n${t("这会把这个 Mod 的文件夹从库里**直接删掉**：不进回收站、")}`
          + `${t("**删了就找不回来**。")}\n${t("已经勾选的话会同时从勾选里去掉；游戏本体和别的 Mod 不受影响。")}`
          + `\n\n${t("确定要删，请在下面输入 ok。")}`,
        okText: t("彻底删除"), cancelText: t("不删了"), focusCancel: true,
        requireText: "ok",
        input: { label: t("输入 ok 确认"), placeholder: "ok", maxlength: 8 },
      });
      if (!typed) return;
      const r = await call("purge_mod", m.id, String(typed));
      if (r && r.ok === false) await showAlert(t("删除失败"), r.message || t("未知原因"));
      else showToast(`${t("已彻底删除「")}${m.name}${t("」")}`, "success");
    } else if (act === "character" || act === "assign") {
      if (!chars.value.length) {
        const r = await call("known_characters");
        // ⚠️ 后端 `known_characters()` 返回的是**纯数组 list[str]**（不是 {characters:[...]}），
        // 原先按对象读 ⇒ 永远拿到空数组 ⇒「更改所属角色」的下拉里一个角色都没有（2026-10-03 修）。
        chars.value = Array.isArray(r) ? r : ((r && (r.characters || r.items)) || []);
      }
      // ⚠️ 以前这里用 showModalDialog —— 它**只返回 true/false、没有输入控件**，
      // 于是文案写着"输入角色名（留空 = 保持未分类）"却没法输入，
      // `pick === true ? "" : String(pick)` **永远把归属设成空**。
      // 改成真正的下拉选择器（CharacterAssignDialog）。
      if (!assignRef.value) {
        await showAlert(t("选角色的窗口没准备好"),
          t("界面刚重载过、弹窗还没挂上。稍等一下再点一次就好（这次没有改动任何东西）。"));
        return;
      }
      assignRef.value.openFor(m);
      return;
    } else if (act === "toAssist" || act === "toSkin") {
      // 判据从 `menu.kind` 来（模板只传 act）
      // 用户 2026-10-03：「一些被误识别的 mod 可以在辅助和皮肤之间移动」——
      // 自动判据只能猜，猜错了要让用户一句话改过来（写进该 Mod 的 mod.meta.json）。
      const want = act === "toAssist" ? "assist" : "character";
      const r = await call("set_mod_kind", m.id, want);
      if (r && r.ok === false) await showAlert(t("移动失败"), r.message || t("未知原因"));
      else showToast(want === "assist"
        ? `${t("「")}${m.name}${t("」已移到辅助 Mod")}`
        : `${t("「")}${m.name}${t("」已移到皮肤 Mod")}`, "success");
    } else if (act === "open") {
      const mod = (store.state.mods || []).find((x) => String(x.id) === m.id);
      if (mod && mod.path) await call("open_path_in_explorer", mod.path);
    }
    await refreshState();
    loadSettings();
  } catch (e) {
    // 不许静默吞（2026-10-03）：本地异常（TypeError 之类）不是 call() 弹的那种窗，
    // 空 catch 会让用户看到"点了没反应"、我们这边也查不到任何线索。
    console.error("[ModLibrary] menuAct 失败", act, e);
    await showAlert(t("这个操作没能完成"), (e && e.message) ? String(e.message) : String(e));
  }
}

async function scan() { busy.value = true; try { await call("scan"); await refreshState();
    loadSettings(); } catch (e) {} finally { busy.value = false; } }
// 2026-12-11 用户：不要在前端出现生成控制器（属于启动流程）。
// 生成走 bootstrap.launch 的 stage_and_prepare；切开关 600ms 后自动 apply_selection。
// 冲突由启动前提示与自检报告，前端不再算。

// ⚠️ 2026-10-04 删掉 `speedText()`：它读的是一个**本文件从未定义**的 `dl.value`，
// 完全是历史上那次 `modDownloadFinished is not defined` 的同型残留 —— 现在模板没引用它
// 所以还没炸，但只要有人把它接回模板（Mod 下载速度显示本来就需要它），页面立刻 ReferenceError。
// 真要做下载速度显示，数据源应当是 `call("mod_download_progress")` 的返回值。

// 封面**串行**加载：后端每张都要 PIL 打开+缩放+JPEG 编码（CPU 密集），
// 一次性并发十几张会把界面拖卡、用户感觉"图片加载很慢"（2026-10-03 反馈）。
// 这里一张一张来，并且让出一帧，界面先出来、封面随后补上。
let coverQueue = [];
let coverRunning = false;

async function pumpCovers() {
  if (coverRunning) return;
  coverRunning = true;
  try {
    while (coverQueue.length) {
      const id = coverQueue.shift();
      if (!store.covers[id]) await loadCover(id);
      await new Promise((r) => setTimeout(r, 0));   // 让出主线程，界面不被卡住
    }
  } finally {
    coverRunning = false;
  }
}

function queueCovers(mods) {
  const ids = (mods || []).map((m) => m.id).filter((id) => id && !store.covers[id]);
  if (!ids.length) return;
  coverQueue = ids;
  pumpCovers();
}

// ⚠️ **C2：Esc 关闭 ⋯ 菜单**（0.9.5 的 `app.js:805` 有，换代时丢了）。
// ⚠️ 回调必须**具名**才能解绑（2026-10-04 修）：原来传的是匿名箭头函数，`onUnmounted`
// 里既没解绑、也没法解绑 ⇒ `<component :is>` 每次切页都会重建本组件，监听器一次次累积
// （闭包还一直持有已卸载组件的 `menu` ref），页签来回切 N 次就挂上 N 个 Esc 处理器。
function onEscapeKey(e) {
  if (e.key === "Escape" && menu.value) closeMenu();
}
onMounted(() => {
  window.addEventListener("keydown", onEscapeKey);
});

onMounted(async () => {
  await refreshState().catch(() => {});
  queueCovers(store.state.mods);
  // 上次退出时开着角色视图 ⇒ 进来就把角色墙数据拉上（头像随包，本地就有）
  if (characterView.value) loadGallery();
});
onUnmounted(() => {
  window.removeEventListener("keydown", onEscapeKey);
  if (timer) clearInterval(timer);
  if (avatarTimer) { clearInterval(avatarTimer); avatarTimer = null; }
  coverQueue = [];
});

// ⚠️ Vue 里**子组件的 onMounted 先于父组件执行**，而 demo 模式的封面是父组件（App.vue）
// 在自己的 onMounted 里才灌进 store 的 —— 那时封面还没到，一开始全是占位图。
// 这里监听它，数据到位后把封面补齐。
watch(() => store.demoCovers, (val) => {
  if (!val) return;
  queueCovers(store.state.mods);
}, { immediate: true });
</script>

<template>
  <div class="space-y-4">
    <!-- 两个开关放这里（紧邻 Mod 列表之上）：
         上一版把它们挪到了页面最底部（理由是"设一次就不动"），结果用户找不到、
         以为开关没了 —— 可见"总开关"这类东西必须待在它管的那块内容旁边。 -->
    <Card :title="t('皮肤 Mod')">
      <template #badge><Badge tone="muted">{{ t("总开关") }}</Badge></template>
      <div class="space-y-0.5">
        <div class="switch-row has-sub" @click="saveSetting('efmi_injection', !settings.efmi_injection)">
          <span class="switch-row-left">
            <span class="switch-row-label">{{ t("开启皮肤 Mod") }}</span>
            <span class="switch-row-sub">
              {{ t("关掉后一个皮肤都不加载（Mods 目录会被清空，随时可开回来）。") }}
              {{ t("⚠️ 这不是停掉 EFMI 注入 —— 实测那样终末地会直接拉不起来。") }}
            </span>
          </span>
          <span class="switch-row-right">
            <span class="switch-state">{{ settings.efmi_injection ? t("已开启") : t("已关闭") }}</span>
            <Switch :model-value="!!settings.efmi_injection" @update:model-value="(v) => saveSetting('efmi_injection', v)" />
          </span>
        </div>
        <div class="switch-row has-sub" @click="saveSetting('allow_same_character_mods', !settings.allow_same_character_mods)">
          <span class="switch-row-left">
            <span class="switch-row-label">{{ t("强行关闭角色 Mod 互斥") }}</span>
            <span class="switch-row-sub">
              {{ t("开启后勾选一个 Mod 不会再把同角色的其它 Mod 自动取消。") }}<b>{{ t("默认关闭") }}</b>{{ t(" —— 同角色两个 Mod 同时生效常常会让游戏崩，只在确认它们改的不是同一批资源时再打开。") }}
            </span>
          </span>
          <span class="switch-row-right">
            <span class="switch-state">{{ settings.allow_same_character_mods ? t("已开启") : t("已关闭") }}</span>
            <Switch :model-value="!!settings.allow_same_character_mods" @update:model-value="(v) => saveSetting('allow_same_character_mods', v)" />
          </span>
        </div>
      </div>
    </Card>

    <!-- 「角色视图」开关**单独一张卡片**（用户 2026-10-07：「开关单独卡片，其他部分共用一张」）。
         刚才是塞在「皮肤 Mod」卡里的，而那张卡管的是 EFMI / 互斥那些注入开关，
         Mod 库的显示方式跟它们不是一回事，混在一起反而找不到。 -->
    <Card :title="t('Mod 库视图')">
      <div class="switch-row has-sub" @click="setCharacterView(!characterView)">
        <span class="switch-row-left">
          <span class="switch-row-label">{{ t("角色视图") }}</span>
          <span class="switch-row-sub">
            {{ t("开启后：Mod 库先按") }}<b>{{ t("角色") }}</b>{{ t("排（头像 + 各自的 Mod 数），") }}<b>{{ t("点进去才是该角色的 Mod") }}</b>{{ t("。左边小图是列表的样子，右边是角色视图的样子。") }}<b>{{ t("默认关闭") }}</b>{{ t(" —— 关着就是现在这样。") }}
          </span>
        </span>
        <span class="switch-row-right">
          <span class="switch-state">{{ characterView ? t("已开启") : t("已关闭") }}</span>
          <!-- 2026-12-11 用户：角色视图有两个开关冗余 —— 只留一个能用的开关。 -->
        </span>
      </div>
    </Card>

    <!-- ══════════ Mod 列表（**只有一个卡片**）══════════
         用户 2026-10-07：「你不要返回角色列表单开一个卡片，**全部合成一个卡片**，
         还有**生成控制器那些不要放在角色里面，放在角色列表那里**」——
         于是工具栏落在卡片顶部（属于整个 Mod 区域、不属于某个角色，两层都看得到），
         内容按"角色墙 / 某个角色的 Mod / 全量列表"三态切换，不再各占一张卡。 -->
    <Card :title="listTitle">
      <template #badge>
        <span class="text-xs" style="color: var(--text-muted)">{{ listBadge }}</span>
      </template>

      <!-- 工具栏：控制器由启动流程生成（切开关也会自动同步），这里只留「重新扫描」 -->
      <div class="toolbar">
        <Btn @click="scan" :disabled="busy">{{ t("重新扫描") }}</Btn>
        <span class="toolbar-status">
          <template v-if="store.ready">{{ t("已发现") }} {{ store.state.mods ? store.state.mods.length : 0 }} {{ t("个 Mod，按角色分组显示") }}</template>
          <template v-else>{{ t("正在读取 Mod 库…") }}</template>
        </span>
        <span class="toolbar-search">
          <input v-model="keyword" class="field" :placeholder="t('搜索 Mod / 角色…')" />
        </span>
      </div>

      <!-- ① 角色墙（角色视图 + 还没点进去） -->
      <div v-if="characterView && !character" class="mt-3">
        <div v-if="avatarMissing > 0 && gallery.characters.length" class="badge badge-warn" style="margin-bottom: var(--sp-2)">
          {{ t("角色立绘还没下载") }}（{{ avatarMissing }} {{ t("张") }}）
          <Btn size="sm" @click="downloadAvatars">{{ t("去下载") }}</Btn>
        </div>
        <div v-if="!gallery.characters.length" class="switch-row-sub">
          {{ t("正在读取角色表…") }}
        </div>
        <div v-else style="display: grid; grid-template-columns: repeat(auto-fill, minmax(110px, 1fr)); gap: var(--sp-2);">
          <button v-for="c in gallery.characters" :key="c.name" class="char-cell"
                  :title="`${c.name}${c.codename ? ' · ' + c.codename : ''} · ${c.count} ${t('个 Mod')}`"
                  @click="openCharacter(c.name)">
            <img v-if="avatarSrc(c)" :src="avatarSrc(c)" class="char-avatar" alt="" style="object-fit: cover" />
            <span v-else class="char-avatar" style="color: var(--accent); font-size: var(--fs-lg)">
              {{ (c.name || "?").slice(0, 1) }}
            </span>
            <span class="char-name">{{ t(c.name) }}</span>
            <span class="char-count">{{ c.count }} {{ t("个 Mod") }}</span>
          </button>
          <!-- 「其他」单列：认不出归属的都挂这儿，不硬塞给任何角色（硬塞会让互斥误判） -->
          <button v-if="gallery.other && gallery.other.count" class="char-cell"
                  :title="`${t('没认出角色归属的')} ${gallery.other.count} ${t('个 Mod —— 点进去看')}`"
                  @click="openCharacter(OTHER_NAME)">
            <span class="char-avatar" style="color: var(--text-muted); font-size: var(--fs-lg)">?</span>
            <span class="char-name">{{ t("其他") }}</span>
            <span class="char-count">{{ gallery.other.count }} {{ t("个 Mod") }}</span>
          </button>
        </div>
      </div>
      <!-- ② 点进去之后：一条明确的回头路 + 这个角色的 Mod（同一张卡片里） -->
      <div v-if="characterView && character" class="back-bar">
        <button class="back-bar-btn" @click="backToCharacters">← {{ t("返回角色列表") }}</button>
        <span class="back-bar-hint">
          {{ t("下面是") }} {{ t(character) }} {{ t("的 Mod，操作（开关、⋯ 菜单、冲突提示）与列表视图完全一样") }}
        </span>
      </div>
      <!-- ③ 全量列表 / 某个角色的 Mod（内容按过滤条件走，渲染完全复用）-->
      <div v-if="!characterView || character">
      <!-- ★ **"还没读到" ≠ "库里没有"**（用户 2026-10-07：「我要一进去就能出，要是要等待，
           就显示加载页面」）。首屏那一下 `get_state()` 可能还没回来（首次要扫库 +
           逐个 Mod 补修复状态），以前这里直接显示"还没有发现 Mod" ⇒ 看着像库是空的、
           过一会儿又自己冒出来。现在先给加载态。 -->
      <div v-if="!store.ready" class="empty-state">
        <Library :size="30" class="empty-icon" />
        <div class="empty-title">{{ t("正在读取 Mod 库…") }}</div>
        <div>{{ t("状态读完后列表会自动出现（首次启动要扫一遍库）。") }}</div>
      </div>
      <div v-else-if="!groups.length" class="empty-state">
        <Library :size="30" class="empty-icon" />
        <!-- 两种情况必须说清楚：库里真的没有 vs 搜索没匹配上（文案混用会让人以为 Mod 丢了） -->
        <div class="empty-title">{{ keyword ? t("没有匹配的 Mod") : t("还没有发现 Mod") }}</div>
        <template v-if="keyword">
          <div>{{ t("当前搜索「") }}{{ keyword }}{{ t("」没有结果。换个关键字，或者清空搜索框看全部。") }}</div>
        </template>
        <template v-else>
          <div>{{ t("把 .zip / .7z / .rar 拖到窗口任意处即可导入；也可以在上面粘贴网址下载。") }}</div>
          <div>{{ t("如果你已经把 Mod 放进 服装 Mod目录了，点「重新扫描」。") }}</div>
        </template>
      </div>
      <div v-else class="mt-3" style="display: flex; flex-direction: column; gap: var(--sp-4);">
        <div v-for="g in groups" :key="g.name" class="group-box">
          <div class="group-head">
            <span>{{ t(g.name) }}</span>
            <span class="group-meta">{{ g.mods.length }} {{ t("个 Mod") }} · {{ t("已启用") }} {{ g.enabled }}</span>
          </div>
          <div class="group-body">
            <div v-for="m in g.mods" :key="m.id"
                 :class="['mod-card', { selected: selected.has(String(m.id)) }]"
                 :aria-pressed="selected.has(String(m.id)) ? 'true' : 'false'"
                 @click="toggleMod(m)">
              <div class="mod-cover">
                <img v-if="covers[m.id]" :src="covers[m.id]" alt=""
                     style="width: 100%; height: 100%; object-fit: cover" />
                <span v-else style="display: flex; flex-direction: column; align-items: center; gap: 4px; color: var(--text-muted)">
                  <ImageOff :size="20" />
                  <span style="font-size: var(--fs-xs)">{{ t("无封面") }}</span>
                </span>
              </div>
              <div class="mod-info">
                <div class="mod-name" :title="m.name">{{ m.name }}</div>
                <div class="mod-status-row">
                  <span style="font-size: var(--fs-sm)"
                        :style="{ color: selected.has(String(m.id)) ? 'var(--accent)' : 'var(--text-muted)' }">
                    {{ selected.has(String(m.id)) ? t("已启用") : t("未启用") }}
                  </span>
                  <!-- 香蕉网分类徽章：只有 Skins 用强调色（它才是这页主角），其余中性；无值不占位 -->
                  <span v-if="m.site_category_root"
                        :class="['badge', m.site_category_root === 'Skins' ? 'badge-accent' : 'badge-muted']"
                        :title="`${t('香蕉网分类：')}${m.site_category}`"
                        style="max-width: 96px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap">
                    {{ siteRootLabel(m.site_category_root) }}
                  </span>
                </div>
                <!-- 归属不确定 / 类型待确认：黄标可点（.stop 防触发整卡切换）。
                     ⚠️ 2026-12-11 校对后端：置信度字段真名是 char_confidence（旧代码读 confidence，判据永不生效）。 -->
                <span v-if="!m.group || m.char_confidence === 'none' || m.char_confidence === 'low'"
                      class="badge badge-cond" @click.stop="menuAct('assign', m)"
                      :title="t('角色归属没认出来 —— 点这里选一个（识别错了会让同角色互斥失效，容易崩）')">
                  {{ t("未识别 · 点此选角色") }}
                </span>
                <span v-else-if="m.kind === 'unknown'" class="badge badge-cond" @click.stop="menuAct('assign', m)"
                      :title="t('看不出这是哪一类 Mod，点此指定角色归属（或设为未分类）')">
                  {{ t("类型待确认") }}
                </span>
                <span v-if="m.duplicate_of" class="mod-dup"
                      :title="`${t('与「')}${m.duplicate_of}${t('」内容相同（重复副本），留着会占空间')}`">⚠ {{ t("重复") }}</span>
                <div class="mod-footer">
                  <Switch :model-value="selected.has(String(m.id))"
                          @update:model-value="() => toggleMod(m)" />
                  <!-- ⋯ 悬停即出（用户 2026-10-03 要求），点击也出（触屏/键盘） -->
                  <button class="btn btn-ghost btn-mini"
                          :title="t('更多：更改所属角色 / 重命名 / 换预览图 / 移出库 / 彻底删除')"
                          @mouseenter="openMenu(m, $event)" @click="openMenu(m, $event)"
                          @mouseleave="scheduleMenuClose()">⋯</button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
      </div>
    </Card>

    <CharacterAssignDialog ref="assignRef" />
    <!-- 2026-10-07：「mod 下载」卡片搬到「下载」页了（用户原话：「服装mod、辅助mod下面的
         **mod下载卡片挪到下载页**」）—— 发起下载与看进度现在都在同一页。 -->

    <!-- ⋯ 就地小菜单（浮层，点空白处关闭） -->
    <div v-if="menu" class="fixed inset-0 z-40" @click="closeMenu" @mouseenter="scheduleMenuClose()"></div>
    <div v-if="menu" ref="menuEl" class="menu-popup"
         :style="{ left: menu.x + 'px', top: menu.y + 'px' }" @mouseenter="cancelMenuClose()" @mouseleave="scheduleMenuClose()">
      <button class="menu-item" @click="menuAct('character')">{{ t("更改所属角色…") }}</button>
      <!-- ⚠️ **不要再引用 `m`**（2026-10-03 修「点了更多页面就变纯白」）：
           `m` 只存在于 `menuAct()` 函数体内，**模板作用域里没有它** ——
           渲染这个浮层时会抛 `ReferenceError`，整页直接白掉。
           （服装页白、辅助页正常，因为辅助页是我照着新写的那份、没带这个错。）
           要用就用 `menu` —— 它带着 `id / name / kind`。 -->
      <button v-if="menu.kind !== 'assist'" class="menu-item"
              @click="menuAct('toAssist')">{{ t("移到「辅助 Mod」") }}</button>
      <button v-else class="menu-item"
              @click="menuAct('toSkin')">{{ t("移到「服装 Mod」") }}</button>
      <button class="menu-item" @click="menuAct('open')">{{ t("打开所在目录") }}</button>
      <div class="menu-sep"></div>
      <button class="menu-item" @click="menuAct('rename')">{{ t("重命名…") }}</button>
      <button class="menu-item" @click="menuAct('cover')">{{ t("更换预览图…") }}</button>
      <div class="menu-sep"></div>
      <button class="menu-item" style="color: var(--danger)"
              @click="menuAct('delete')">{{ t("移出 服装 Mod") }}</button>
      <!-- ⚠️ 彻底删除（真删、恢复不了）：红字 + 更重一点的字体，且排在最后一个
           —— 危险动作不能放在顺手能点到的主位（用户定的 UI 准则）。 -->
      <button class="menu-item"
              style="color: var(--danger); font-weight: 600"
              @click="menuAct('purge')">{{ t("彻底删除…") }}</button>
    </div>
  </div>
</template>
