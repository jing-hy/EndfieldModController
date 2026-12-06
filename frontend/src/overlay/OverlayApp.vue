<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<!--
  统一面板（外部覆盖层）。

  设计取舍：
  * 面板只做"看状态 + 点一档"，不复制主界面的管理器功能 —— 游戏里寸土寸金；
  * 每个动作一行、整行可点，右侧显示当前档位；不能切换的动作灰显并写明原因；
  * 点一下先本地更新档位（立即反馈），再等后端真值覆盖回来；
  * 所有失败都落在面板内的一行提示里，不弹系统框（会穿透到游戏画面）。
-->
<template>
  <div class="ov" @mousedown="startDrag">
    <!-- 首次使用提示页（2026-11-29 用户要求：第一次在游戏里用面板时，先用同一块面板
         说明免责与用法）。游戏没在跑时不会消耗这一次说明。 -->
    <div v-if="introVisible" class="ov-intro">
      <div class="ov-intro-title">首次使用 · 统一面板</div>
      <div class="ov-intro-scroll">
        <p class="ov-intro-h">免责声明</p>
        <p class="ov-intro-p">· 这是第三方 Mod 管理工具的游戏内面板，与游戏官方、Mod 作者均无关联。</p>
        <p class="ov-intro-p">· Mod 由第三方作者提供，请自行确认来源与许可；使用 Mod 的风险由你自行承担。</p>
        <p class="ov-intro-p">· 请勿用 Mod 破坏游戏公平（例如把付费内容替换成免费、或加入作弊功能）。</p>
        <p class="ov-intro-h">怎么用</p>
        <p class="ov-intro-p">· 游戏内按 {{ status.hotkey || "Ctrl+Alt+F9" }} 呼出 / 收起面板（不需要 ReShade 注入）。</p>
        <p class="ov-intro-p">· 上面选角色，下面按 Mod 分组；一行就是一个档位，点一下切到下一档。</p>
        <p class="ov-intro-p">· 切换后面板会让游戏重载一次配置，大约 1 秒生效；连点多下会合并成一次。</p>
        <p class="ov-intro-p">· 灰掉的行表示这个选项不能从面板改（例如"按下即复位"），要在游戏里按 Mod 自己的键。</p>
        <p class="ov-intro-p">· 面板不抢游戏焦点：开着的时候你还能继续走、转视角。</p>
      </div>
      <button class="ov-intro-ok" @click="dismissIntro">我知道了，开始使用</button>
    </div>

    <!-- 拖动只绑在根节点 .ov 上：标题栏的 mousedown 会冒泡过去。
         2026-12-06 修：这里原来也绑了一次 startDrag ⇒ 点标题栏会发两次 panel_drag（后端各当一次"开始拖动"）。 -->
    <header class="ov-head">
      <div class="ov-title">
        统一面板
        <span class="ov-count" v-if="switchableCount">{{ switchableCount }} 项可切换</span>
      </div>
      <div class="ov-state" :class="stateClass">
        <span class="ov-dot"></span>{{ stateText }}
      </div>
      <button class="ov-icon" title="收起面板" @click="closePanel">收起</button>
    </header>


    <!-- 重载提示：用户 2026-11-29 要求「每次点重载都要提示松开 Alt 键」 -->
    <div v-if="reloadHint" class="ov-reload-hint">{{ reloadHint }}</div>

    <main class="ov-body">
      <div v-if="loading" class="ov-empty">正在读取动作清单…</div>
      <div v-else-if="fatal" class="ov-empty ov-fatal">{{ fatal }}</div>
      <div v-else-if="!allMods.length" class="ov-empty">
        这个角色还没有可切换的动作。<br />
        <span class="ov-muted">先在管理器里准备好 Mod，再回到游戏。</span>
      </div>

      <!-- 主界面：先选 Mod（2026-11-29 用户要求「选择 mod，然后进去才是细分控制」） -->
      <template v-else-if="view === 'list'">
        <button
          v-for="mod in allMods"
          :key="mod.key"
          class="ov-card"
          @click="openMod(mod)"
        >
          <span class="ov-card-name">{{ mod.mod_name }}</span>
          <span class="ov-card-meta">{{ mod.char_group }} · {{ mod.switchable }}/{{ mod.total }} 项可切换</span>
          <span class="ov-card-preview">{{ previewOf(mod) }}</span>
        </button>
      </template>

      <!-- 详情：这个 Mod 的细分控制 -->
      <template v-else>
        <button class="ov-back" @click="backToList">‹ 返回 Mod 列表</button>
        <div class="ov-mod-head">
          <span class="ov-mod-name">{{ activeMod }}</span>
          <span class="ov-mod-count">{{ activeActions.length }} 项</span>
        </div>
        <button
          v-for="action in activeActions"
          :key="action.wire_id"
          class="ov-row"
          :class="{ disabled: !action.switchable, busy: busyWire === action.wire_id }"
          :disabled="!action.switchable"
          @click="apply(action)"
        >
          <span class="ov-row-main">
            <span class="ov-label">{{ action.hint || action.label }}</span>
            <span class="ov-sub">
              <span v-if="action.key_label" class="ov-key">{{ action.key_label }}</span>
              <span v-if="action.hint" class="ov-sub-name">{{ action.label }}</span>
              <span v-if="action.condition" class="ov-cond">{{ action.condition }}</span>
            </span>
          </span>
          <span v-if="action.switchable" class="ov-value">{{ action.current || "未记录" }}</span>
          <span v-else class="ov-value ov-muted">{{ action.unsupported_reason }}</span>
        </button>
      </template>
    </main>

    <footer class="ov-foot">
      <button class="ov-reload" :disabled="!status.game_running || status.reload_busy" @click="reload">
        {{ status.reload_busy ? "重载中…" : "重载" }}
      </button>
      <span class="ov-hint">
        {{ status.game_running ? "游戏运行中" : "游戏未运行 · 改动下次启动生效" }}
        <template v-if="status.hotkey"> · {{ status.hotkey }}</template>
      </span>
    </footer>

    <div v-if="toast" class="ov-toast" :class="toastKind">{{ toast }}</div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { call, ready } from "./bridge.js";

const groups = ref([]);
const status = ref({ game_running: false, reload_busy: false, hotkey: "", intro_pending: false });
// 两级界面：list = 选 Mod，detail = 这个 Mod 的细分控制（2026-11-29 用户要求）
const view = ref("list");
const activeMod = ref("");
// 每次重载的提示（用户要求：点重载提示松开 Alt 键）
const reloadHint = ref("");
const introDismissed = ref(false);
// 2026-11-29 用户要求「不要上面横着的那个选角色的，全部 mod 一起呈现」：
// 去掉角色横条，主页直接列出**所有角色下的所有 Mod**（卡片上标出角色名）。
const activeKey = ref("");
const loading = ref(true);
const fatal = ref("");
const toast = ref("");
const toastKind = ref("info");
const busyWire = ref(0);

let toastTimer = 0;
// 后端「面板呼出次数」：每次呼出 +1（并补记动作当前档位）；看到变化就重读一次，
// 这样面板不会停在上次的旧值、也不会一直显示「未记录」（2026-12-06 用户要求）。
let lastOpenSeq = null;
let statusTimer = 0;

const allMods = computed(() =>
  groups.value.flatMap((group) =>
    (group.mods || []).map((mod) => ({
      ...mod,
      char_group: group.char_group,
      key: group.char_group + "::" + mod.mod_name,
    })),
  ),
);

const switchableCount = computed(() =>
  groups.value.reduce((total, group) => total + (group.switchable || 0), 0),
);

const stateClass = computed(() => (status.value.game_running ? "ok" : "idle"));
const activeActions = computed(() => {
  const mod = allMods.value.find((m) => m.key === activeKey.value);
  return mod ? mod.actions : [];
});

function openMod(mod) {
  activeKey.value = mod.key;
  activeMod.value = mod.mod_name;
  view.value = "detail";
}

function backToList() {
  view.value = "list";
}

function previewOf(mod) {
  const names = (mod.actions || []).slice(0, 2).map((a) => a.hint || a.label);
  const more = (mod.actions || []).length > 2 ? " …" : "";
  return names.join(" · ") + more;
}
// 首次使用提示页：后端按"游戏在跑 + 没看过"给 intro_pending；本地确认后立刻收起。
const introVisible = computed(() => !introDismissed.value && !!(status.value && status.value.intro_pending));
const stateText = computed(() => (status.value.game_running ? "已连接" : "未连接"));

function showToast(message, kind) {
  toast.value = message;
  toastKind.value = kind || "info";
  window.clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => {
    toast.value = "";
  }, 2600);
}

// 跟随管理器主题：与主界面 store.applyTheme() 用同一组属性名与 localStorage 键。
function applyPanelTheme(next) {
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
  } catch (e) { /* 隐私模式忽略 */ }
}

function patchAction(wireId, patch) {
  for (const group of groups.value) {
    for (const mod of group.mods) {
      const action = mod.actions.find((item) => item.wire_id === wireId);
      if (action) Object.assign(action, patch);
    }
  }
}

async function bootstrap() {
  loading.value = true;
  fatal.value = "";
  try {
    const payload = await call("bootstrap");
    status.value = payload.status || status.value;
    applyPanelTheme(status.value);
    if (!payload.ok) {
      fatal.value = payload.error || "动作清单读不出来";
      groups.value = [];
      return;
    }
    groups.value = payload.groups || [];
    // 没有角色横条了：详情页若指向一个已经不存在的 Mod，退回列表。
    if (activeKey.value && !allMods.value.some((m) => m.key === activeKey.value)) {
      view.value = "list";
      activeKey.value = "";
    }
  } catch (err) {
    fatal.value = err && err.message ? err.message : String(err);
  } finally {
    loading.value = false;
  }
}

async function refreshStatus() {
  if (!ready("status")) return;
  try {
    const next = await call("status");
    const wasBusy = status.value.reload_busy;
    status.value = next || status.value;
    applyPanelTheme(next);          // 设置页换了主题，面板下一次轮询就跟上
    if (wasBusy && next && !next.reload_busy) {
      const last = next.reload_last || {};
      if (last && last.ok === false) showToast(last.message || "重载失败", "error");
    }
    const seq = Number((next && next.open_seq) || 0);
    if (lastOpenSeq !== null && seq !== lastOpenSeq) {
      bootstrap();                 // 重新呼出 ⇒ 重读档位（后端这时已经补记过一遍）
    }
    lastOpenSeq = seq;
  } catch (err) {
    /* 状态轮询失败不打扰用户，下一轮再试 */
  }
}

async function apply(action) {
  if (!action.switchable || busyWire.value) return;
  busyWire.value = action.wire_id;
  try {
    const result = await call("apply_action", action.wire_id);
    if (result && result.ok) {
      patchAction(action.wire_id, {
        index: result.index,
        current: result.to || action.current,
      });
      if (result.reload === "queued") {
        status.value = { ...status.value, reload_busy: true };
        // 2026-11-29 用户要求：每次重载都提示松开 Alt 键
        //（Alt 被按住时游戏/注入器会吃到这次重载，等于没生效）。
        reloadHint.value = "正在重载 —— 请松开 Alt 键";
        setTimeout(() => { reloadHint.value = ""; }, 2500);
        showToast("已切换：" + action.label, "ok");
      } else {
        showToast(result.message || "已保存：" + action.label, "ok");
      }
    } else {
      showToast((result && result.error) || "切换失败", "error");
    }
  } catch (err) {
    showToast(err && err.message ? err.message : String(err), "error");
  } finally {
    busyWire.value = 0;
  }
}

async function reload() {
  // 手动重载同样提示（用户要求「每次要点重载都要做个提示」）
  reloadHint.value = "正在重载 —— 请松开 Alt 键";
  setTimeout(() => { reloadHint.value = ""; }, 2500);
  try {
    const result = await call("reload");
    if (result && result.ok) {
      status.value = { ...status.value, reload_busy: true };
      showToast("已排队重载", "ok");
    } else {
      showToast((result && result.message) || "重载失败", "error");
    }
  } catch (err) {
    showToast(err && err.message ? err.message : String(err), "error");
  }
}

// 拖动（用户 2026-11-29：「统一管理器还是不能移动啊」；2026-12-04 要求「自由拖动」）。
// 窗口是无边框的，拖动由后端自己跟手（GetCursorPos + GetAsyncKeyState + SetWindowPos），
// 这里只决定"按在哪里算拖"：整块面板空白处 + 标题栏都能拖；
// 按钮/输入框照常点击，列表滚动区（.ov-body）留给自己滚动。
function startDrag(event) {
  if (event.button !== 0) return;
  const target = event.target;
  if (!target || typeof target.closest !== "function") return;
  if (target.closest("button, a, input, textarea, select, .ov-body")) return;
  call("panel_drag").catch(() => {});
}

async function dismissIntro() {
  introDismissed.value = true;          // 先收起，别让用户等后端往返
  try {
    await call("ack_intro");
    status.value = { ...status.value, intro_pending: false };
  } catch (err) {
    // 存不下来就下次再提示一次，但不拦着用户用面板
    showToast("说明没能记住，下次会再提示一次", "error");
  }
}

async function closePanel() {
  try {
    await call("close");
  } catch (err) {
    showToast(err && err.message ? err.message : String(err), "error");
  }
}

function onKeydown(event) {
  if (event.key === "Escape") closePanel();
}

onMounted(async () => {
  await bootstrap();
  lastOpenSeq = Number((status.value && status.value.open_seq) || 0);
  statusTimer = window.setInterval(refreshStatus, 1500);
  window.addEventListener("keydown", onKeydown);
});

onBeforeUnmount(() => {
  window.clearInterval(statusTimer);
  window.clearTimeout(toastTimer);
  window.removeEventListener("keydown", onKeydown);
});
</script>

<style scoped src="./overlay.css"></style>
