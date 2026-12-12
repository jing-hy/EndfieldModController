<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 启动控制的**表达层**：只吃属性（这一屏是什么状态、按钮怎么摆）、只发事件（点哪个按钮）。
// 判断全在 domain/launch.ts；顺序与副作用在 viewmodels/useLaunch.ts。
//
// DOM 与类名照 design-ref/pages/launch/preview.html ①「启动控制」区块；
// 样式在 src/styles/pages/launch.css（由 LaunchPage.vue 引入）。
import { computed } from "vue";
import { t } from "../../lib/i18n.js";

const props = defineProps({
  // 缺省给一个「等待状态」：组件会被单独挂载检查（no-unresolved-components 用例），不能指望父级一定传。
  status: {
    type: Object,
    default: () => ({ tone: "waiting", title: "等待状态", sub: "", badge: "等待状态" }),
  },
  layout: { type: String, default: "single" },   // single | split
  running: Boolean,
  hotReloading: Boolean,
  stage: { type: String, default: "" },
});
const emit = defineEmits(["launch", "hot-reload"]);

const title = computed(() => t(props.status.title));
const sub = computed(() => t(props.status.sub));
const badge = computed(() => t(props.status.badge));

/** 语气 → 设计稿的状态行变体类。设计稿只有 5 个变体（热重载没有单独配色，与启动中同用 accent）。 */
const cls = computed(() => {
  const tone = props.status.tone;
  return {
    ready: tone === "ready",
    running: tone === "busy",
    failed: tone === "error",
    live: tone === "live",
    waiting: tone === "waiting",
    // 主操作行布局：游戏没跑 = 单按钮满宽；游戏在跑 = 双按钮各半
    single: props.layout !== "split",
    dual: props.layout === "split",
    // 卡头徽章：设计稿 badge 的四个语义变体
    badge: tone === "ready" ? "badge-success"
      : tone === "busy" || tone === "live" ? "badge-accent"
        : tone === "error" ? "badge-danger"
          : "badge-muted",
  };
});
</script>

<template>
  <section class="card launch-ctrl">
    <div class="card-head">
      <span>{{ t("启动") }}</span>
      <span class="badge" :class="cls.badge">{{ badge }}</span>
    </div>

    <!-- 状态行：本屏结论 + 下一步做什么 -->
    <div v-if="title || sub" class="launch-status"
         :class="{
           'launch-status--ready': cls.ready,
           'launch-status--running': cls.running,
           'launch-status--failed': cls.failed,
           'launch-status--live': cls.live,
           'launch-status--waiting': cls.waiting,
         }">
      <div class="launch-status-heading">{{ title }}</div>
      <div class="launch-status-sub">{{ sub }}</div>
    </div>

    <!-- 主操作行：游戏没跑 = 一个满宽按钮；游戏在跑 = 一键启动 + 热重载 各一半 -->
    <div class="launch-action-row"
         :class="{
           'launch-action-row--single': cls.single,
           'launch-action-row--dual': cls.dual,
         }">
      <button id="oneclick-launch-btn"
              class="btn btn-primary"
              :disabled="running"
              :aria-busy="running ? 'true' : 'false'"
              @click="emit('launch')">{{ running ? t("正在启动…") : t("一键启动") }}</button>
      <button v-if="cls.dual"
              id="hot-reload-btn"
              class="btn btn-secondary"
              :disabled="hotReloading"
              :aria-busy="hotReloading ? 'true' : 'false'"
              @click="emit('hot-reload')">{{ hotReloading ? t("热重载中…") : t("热重载") }}</button>
    </div>

    <!-- 启动阶段：后端写到哪一步（读不到就整行不占位，不留空壳） -->
    <div v-if="running && stage" class="launch-stage">
      <svg class="launch-stage-icon spinning" fill="none" stroke="currentColor" stroke-width="2"
           viewBox="0 0 24 24"><path d="M21 12a9 9 0 11-6.22-8.56" /></svg>
      <span>{{ stage }}</span>
    </div>
  </section>
</template>
