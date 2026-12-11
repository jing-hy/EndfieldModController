<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 启动控制的**表达层**：只吃属性（这一屏是什么状态、按钮怎么摆）、只发事件（点哪个按钮）。
// 判断全在 domain/launch.ts；顺序与副作用在 viewmodels/useLaunch.ts。
import { computed } from "vue";
import { t } from "../../lib/i18n.js";
import { Rocket, RotateCw } from "lucide-vue-next";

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
</script>

<template>
  <section class="card launch-hero">
    <div class="card-head launch-hero-head">
      <span class="launch-hero-title">{{ t("启动") }}</span>
      <span class="launch-badge" :class="`is-${status.tone}`">
        <span class="launch-badge-dot"></span>{{ badge }}
      </span>
    </div>

    <div class="card-body launch-hero-body">
      <!-- 状态行：本屏结论 + 下一步做什么（改造前这段信息散在按钮文字与日志首行里） -->
      <div class="launch-status">
        <div class="launch-status-title" :class="`is-${status.tone}`">{{ title }}</div>
        <div class="launch-status-sub">{{ sub }}</div>
      </div>

      <!-- 主操作行：游戏没跑 = 一个满宽按钮；游戏在跑 = 一键启动 + 热重载 各一半 -->
      <div class="launch-actions" :class="layout === 'split' ? 'is-split' : 'is-single'">
        <button id="oneclick-launch-btn"
                class="btn btn-primary launch-go"
                :disabled="running"
                :aria-busy="running ? 'true' : 'false'"
                @click="emit('launch')">
          <Rocket :size="16" />
          <span>{{ running ? t("正在启动…") : t("一键启动") }}</span>
        </button>
        <button v-if="layout === 'split'"
                id="hot-reload-btn"
                class="btn btn-secondary launch-hot"
                :disabled="hotReloading"
                :aria-busy="hotReloading ? 'true' : 'false'"
                @click="emit('hot-reload')">
          <RotateCw :size="15" />
          <span>{{ hotReloading ? t("热重载中…") : t("热重载") }}</span>
        </button>
      </div>

      <!-- 启动阶段：后端写到哪一步（读不到就整行不占位，不留空壳） -->
      <div v-if="running && stage" class="launch-stage">
        <span class="launch-stage-dot"></span>
        <span class="launch-stage-text">{{ stage }}</span>
      </div>
    </div>
  </section>
</template>

<style scoped>
.launch-hero-head { gap: var(--sp-3); }

.launch-hero-title { font-size: var(--fs-lg); font-weight: 650; color: var(--text); }

/* 状态徽章：只表达「这一屏现在什么状态」，不抢主按钮的视觉重量 */
.launch-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 22px;
  padding: 0 9px;
  border-radius: var(--r-sm);
  font-size: var(--fs-xs);
  font-weight: 600;
  letter-spacing: 0.03em;
  border: 1px solid var(--border);
  background: var(--surface-2);
  color: var(--text-muted);
  white-space: nowrap;
}

.launch-badge-dot {
  width: 6px;
  height: 6px;
  border-radius: 999px;
  background: currentColor;
  flex: none;
}

.launch-badge.is-ready { color: var(--success); border-color: color-mix(in srgb, var(--success) 38%, transparent); }
.launch-badge.is-live { color: var(--accent); border-color: color-mix(in srgb, var(--accent) 38%, transparent); }
.launch-badge.is-busy {
  color: var(--accent);
  background: var(--accent-soft);
  border-color: color-mix(in srgb, var(--accent) 45%, transparent);
}
.launch-badge.is-error { color: var(--danger); border-color: color-mix(in srgb, var(--danger) 40%, transparent); }
.launch-badge.is-waiting { color: var(--text-muted); }

.launch-hero-body { display: flex; flex-direction: column; gap: var(--sp-3); }

.launch-status { display: flex; flex-direction: column; gap: 3px; }

.launch-status-title {
  font-size: var(--fs-md);
  font-weight: 650;
  line-height: 1.4;
  color: var(--text);
}

.launch-status-title.is-ready { color: var(--text); }
.launch-status-title.is-live { color: var(--accent); }
.launch-status-title.is-busy { color: var(--accent); }
.launch-status-title.is-error { color: var(--danger); }
.launch-status-title.is-waiting { color: var(--text-muted); }

.launch-status-sub {
  font-size: var(--fs-sm);
  line-height: 1.6;
  color: var(--text-muted);
}

.launch-actions { display: flex; gap: var(--sp-2); }
.launch-actions.is-single > .launch-go { flex: 1 1 auto; }
.launch-actions.is-split > .launch-go,
.launch-actions.is-split > .launch-hot { flex: 1 1 0; min-width: 0; }

/* 主操作：本页唯一的大按钮（比常规按钮高一档，第一眼就能找到） */
.launch-go {
  justify-content: center;
  height: 40px;
  font-size: var(--fs-md);
  font-weight: 650;
  letter-spacing: 0.01em;
}

.launch-hot {
  justify-content: center;
  height: 40px;
  font-size: var(--fs-md);
}

.launch-stage {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  padding: 7px 10px;
  border-radius: var(--r-md);
  background: var(--accent-soft);
  border: 1px solid color-mix(in srgb, var(--accent) 32%, transparent);
}

.launch-stage-dot {
  width: 7px;
  height: 7px;
  border-radius: 999px;
  background: var(--accent);
  flex: none;
}

.launch-stage-text {
  font-size: var(--fs-sm);
  color: var(--accent);
  font-weight: 600;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
