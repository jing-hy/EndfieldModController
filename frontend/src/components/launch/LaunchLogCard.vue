<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 运行日志卡：按启动流程分组逐项展示；成功默认折叠，只有失败或警告才默认展开。
import { computed, reactive, ref } from "vue";
import { t } from "../../lib/i18n.js";
import { useLogAutoScroll } from "../../lib/autoscroll.js";
import { groupLaunchLogs, logLineTone } from "../../domain/launch";

const props = defineProps({
  text: { type: String, default: "" },
  badge: { type: Object, default: () => ({ key: "未开始", tone: "muted" }) },
  running: { type: Boolean, default: false },
});
const emit = defineEmits(["clear"]);

const box = ref(null);
const manualOpen = reactive({});

const groups = computed(() =>
  groupLaunchLogs(props.text).map((group) => {
    const key = group.id;
    const tone = !props.running && group.tone === "busy" ? "normal" : group.tone;
    const open = key in manualOpen ? manualOpen[key] : (tone === "error" || tone === "warn");
    return {
      ...group,
      tone,
      key,
      open,
      statusIcon:
        tone === "error" ? "×"
          : tone === "warn" ? "!"
            : tone === "busy" ? "…"
              : "✓",
      statusText:
        tone === "error" ? t("失败")
          : tone === "warn" ? t("警告")
            : tone === "busy" ? t("进行中")
              : t("正常"),
      rows: group.lines.map((line) => ({ line, tone: logLineTone(line) })),
    };
  })
);

function toggleGroup(group) {
  manualOpen[group.key] = !group.open;
}

function handleClear() {
  for (const k of Object.keys(manualOpen)) delete manualOpen[k];
  emit("clear");
}

const statusCls = computed(() => ({
  running: props.badge.tone === "accent",
  stopped: props.badge.tone !== "accent",
}));
useLogAutoScroll(box, () => props.text);
</script>

<template>
  <section class="card">
    <div class="log-card-head">
      <span class="log-card-title">{{ t("运行日志") }}</span>
      <span class="log-card-status"
            :class="{
              'log-card-status--running': statusCls.running,
              'log-card-status--stopped': statusCls.stopped,
            }">{{ t(badge.key) }}</span>
      <button class="btn btn-secondary btn-sm" @click="handleClear">{{ t("清空") }}</button>
    </div>
    <div class="log-box-wrap">
      <div v-if="!groups.length" class="log-empty">
        <svg width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.4" viewBox="0 0 24 24"
             style="opacity: .5; color: var(--text-muted)"><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z" /><polyline points="14 2 14 8 20 8" /></svg>
        <div class="log-empty-title">{{ t("还没有启动日志") }}</div>
        <div class="log-empty-desc">{{ t("点「一键启动」后，启动过程会按流程显示在这里。") }}</div>
      </div>
      <div v-else ref="box" class="log-box log-box--grouped">
        <div v-for="group in groups"
             :key="group.key"
             class="log-group"
             :class="`log-group--${group.tone}`">
          <button type="button"
                  class="log-group-head"
                  :aria-expanded="group.open"
                  @click="toggleGroup(group)">
            <span class="log-group-icon" aria-hidden="true">{{ group.statusIcon }}</span>
            <span class="log-group-title">{{ t(group.title) }}</span>
            <span class="log-group-meta">{{ group.statusText }} · {{ group.lines.length }}</span>
            <span class="log-group-caret" :class="{ 'is-open': group.open }" aria-hidden="true">▸</span>
          </button>
          <div v-show="group.open" class="log-group-body">
            <div v-for="(row, rIdx) in group.rows"
                 :key="rIdx"
                 class="log-line"
                 :class="{
                   'log-line--error': row.tone === 'error',
                   'log-line--warn': row.tone === 'warn',
                   'log-line--success': row.tone === 'ok',
                   'log-line--active': row.tone === 'busy',
                 }">{{ row.line }}</div>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>
