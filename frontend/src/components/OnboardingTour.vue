<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 新手引导（分步 tour）：挖孔聚光高亮目标控件 + **箭头指向它** + 气泡说明。
//
// 移植自 0.4.0 的 `web/app.js` + `web/style.css`（那版用户是满意的），差别只是换成 Vue 组件。
// ⚠️ 我一度加过"指向目标的箭头"，用户实测后说「高亮没啥问题，但箭头是错位的，
//    不过也用不上箭头，去掉就行」⇒ 已删除。**不要再加回来。**
//
// 定位逻辑沿用旧版的做法：切页 → **等两帧**（切页后布局才稳定）→ 量目标矩形 →
// 聚光对齐（外扩 8px）→ 卡片贴目标下方，放不下就挪到上方；没有目标时卡片居中。
import { ref, watch, nextTick } from "vue";
import { store, openSettings, closeSettings } from "../store.js";
import Btn from "./ui/Btn.vue";
import { t } from "../lib/i18n.js";

const props = defineProps({
  steps: { type: Array, required: true },
  modelValue: { type: Boolean, default: false },
});
const emit = defineEmits(["update:modelValue", "finish"]);

const index = ref(0);
const spot = ref({ left: "50%", top: "40%", width: "0px", height: "0px" });
const card = ref({ left: "50%", top: "46%", transform: "translate(-50%, 0)" });
const cardEl = ref(null);

const PAD = 8;          // 聚光比目标外扩多少
const CARD_W = 420;     // 与 CSS 的 max-width 一致
const GAP = 16;         // 卡片与目标的间距（箭头就画在这个缝里）

function current() { return props.steps[index.value] || null; }

async function layout() {
  const step = current();
  if (!step) return;
  // 2026-11-28：设置不再是页面 —— 带 settingsSection 的步骤先打开设置浮窗并切到该分类；
  // 从设置步骤退回页面步骤时要把浮窗关掉，否则它会一直盖着要展示的页面。
  if (step.settingsSection) {
    openSettings(step.settingsSection);
  } else {
    if (store.settingsOpen) closeSettings();
    if (step.tab && store.tab !== step.tab) store.tab = step.tab;
  }
  await nextTick();

  // ⚠️ 切页之后目标元素**不一定已经渲染出来**（页面组件要挂载一次）。
  // 旧版 `tourShow` 用的是全局 DOM + 手写 id，切页是同步的，所以量得到；
  // Vue 这边切页是异步的 —— 一开始没重试，result 就是 `getElementById` 返回 null、
  // 走了"无目标 → 卡片居中"的分支（聚光框宽高 0、看不见，但卡片照常显示）。
  // 这里最多等 ~500ms 才放弃。
  let el = null;
  for (let attempt = 0; attempt < 25 && !el; attempt += 1) {
    el = step.target ? document.getElementById(step.target) : null;
    if (el) break;
    // 用 setTimeout 而不是 requestAnimationFrame：隐藏窗口/无 GPU 的环境（以及后台标签页）
    // 里 rAF 可能长时间不推进，循环就卡死、后面的定位代码永不执行 —— 卡片会停在初始的
    // "居中"位置（我就是在 headless 截图里踩到这个的）。
    await new Promise((r) => setTimeout(r, 16));
  }

  if (el && el.scrollIntoView) el.scrollIntoView({ block: "center", behavior: "instant" });
  // 再等两帧：滚动/布局稳定后 rect 才准（旧版同样是"等两帧再量"）
  await new Promise((r) => setTimeout(r, 32));

  if (!el) {
    // 真的没有具体目标（或元素始终没出现）：聚光收成一个点，卡片居中，不画箭头
    spot.value = { left: "50%", top: "40%", width: "0px", height: "0px" };
    card.value = { left: "50%", top: "46%", transform: "translate(-50%, 0)" };
    return;
  }
  const r = el.getBoundingClientRect();
  spot.value = {
    left: `${r.left - PAD}px`, top: `${r.top - PAD}px`,
    width: `${r.width + PAD * 2}px`, height: `${r.height + PAD * 2}px`,
  };
  // 按卡片**实际高度**排：写死 220/240 在正文长的步骤（第二步）会把按钮挤出窗口。
  const vw = window.innerWidth;
  const vh = window.innerHeight;
  const cw = Math.min(CARD_W, vw - 32);
  const ch = cardEl.value ? cardEl.value.offsetHeight : 240;
  const below = r.bottom + GAP;
  let cardTop;
  if (below + ch <= vh - 16) cardTop = below;
  else if (r.top - GAP - ch >= 16) cardTop = r.top - GAP - ch;
  else cardTop = 16;
  cardTop = Math.max(16, Math.min(cardTop, Math.max(16, vh - ch - 16)));
  const cardLeft = Math.max(16, Math.min(r.left, vw - cw - 16));
  card.value = { left: `${cardLeft}px`, top: `${cardTop}px`, transform: "none" };
}

function go(delta) {
  const next = index.value + delta;
  if (next < 0) return;
  if (next >= props.steps.length) { finish(); return; }
  index.value = next;
  layout();
}

function finish() {
  emit("update:modelValue", false);
  emit("finish");
}

watch(() => props.modelValue, (visible) => {
  if (visible) { index.value = 0; layout(); }
}, { immediate: true });
</script>

<template>
  <div v-if="modelValue" class="tour-root">
    <!-- 聚光：超大 box-shadow 把四周压暗（旧版同款做法），只留目标区域透亮 -->
    <div class="tour-spot" :style="spot"></div>

    <div ref="cardEl" class="tour-card" :style="card">
      <div class="tour-progress">{{ index + 1 }} / {{ steps.length }}</div>
      <h3 class="tour-title">{{ t(current() ? current().title : "") }}</h3>
      <div class="tour-body">{{ t(current() ? current().body : "") }}</div>
      <div class="tour-actions">
        <button class="btn" @click="finish">{{ t("跳过引导") }}</button>
        <button class="btn" :style="{ visibility: index === 0 ? 'hidden' : 'visible' }"
                @click="go(-1)">{{ t("上一步") }}</button>
        <Btn variant="primary" @click="go(1)">
          {{ index === steps.length - 1 ? t("开始使用") : t("下一步") }}
        </Btn>
      </div>
    </div>
  </div>
</template>

<style scoped>
.tour-root { position: fixed; inset: 0; z-index: 800; }
.tour-spot {
  position: fixed;
  border-radius: 10px;
  /* 挖孔遮罩：一圈超大的实心阴影把除目标外的区域压暗，再给目标描一圈主色边 */
  box-shadow: 0 0 0 9999px rgba(0, 0, 0, .55), 0 0 0 2px var(--accent) inset;
  transition: left .22s ease, top .22s ease, width .22s ease, height .22s ease;
  pointer-events: none;
}
.tour-card {
  position: fixed;
  width: 420px;
  max-width: calc(100vw - 32px);
  max-height: calc(100vh - 32px);
  overflow-y: auto;
  overflow-wrap: anywhere;
  padding: 16px 18px;
  border-radius: var(--radius);
  background: var(--surface);
  border: 1px solid var(--border);
  box-shadow: 0 18px 50px rgba(0, 0, 0, .35);
  transition: left .22s ease, top .22s ease;
  z-index: 802;
}
.tour-progress { font-size: 12px; color: var(--text-muted); }
.tour-title { margin: 6px 0 8px; font-size: 15px; font-weight: 600; }
 .tour-body { font-size: 13px; line-height: 1.7; white-space: pre-wrap; overflow-wrap: anywhere; }
.tour-actions { margin-top: 14px; display: flex; justify-content: flex-end; gap: 8px; }
</style>
