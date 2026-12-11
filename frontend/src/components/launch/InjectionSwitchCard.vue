<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 注入开关卡的**表达层**：一行 = 名称 + 长说明 + 状态文字 + 开关。
// 行内没有任何判断（锁不锁、开没开、是不是总闸都由 domain/launch.ts 算好后传进来）。
import { t } from "../../lib/i18n.js";
import { AlertTriangle } from "lucide-vue-next";
import Card from "../ui/Card.vue";
import Switch from "../ui/Switch.vue";

defineProps({
  rows: { type: Array, default: () => [] },   // [{ key, label, desc, on, locked, emphasis, pending }]
});
const emit = defineEmits(["toggle"]);
</script>

<template>
  <Card :title="t('注入开关')">
    <div class="launch-switch-list">
      <div v-for="row in rows"
           :key="row.key"
           class="switch-row has-sub"
           :class="{
             'is-emphasis': row.emphasis,
             'is-locked': row.locked,
             'is-pending': row.pending,
           }"
           :data-switch-key="row.key"
           @click="emit('toggle', row)">
        <span class="switch-row-left">
          <span class="switch-row-label">
            <AlertTriangle v-if="row.emphasis" :size="14" class="launch-row-warn" />
            <span class="launch-row-name">{{ row.label }}</span>
            <span v-if="row.locked" class="launch-row-lock">{{ t("（不可用）") }}</span>
          </span>
          <span class="switch-row-sub">{{ row.desc }}</span>
        </span>
        <span class="switch-row-right">
          <span class="switch-state">{{ row.on ? t("已开启") : t("已关闭") }}</span>
          <Switch :model-value="!!row.on"
                  :disabled="row.locked"
                  :aria-busy="row.pending ? 'true' : 'false'"
                  @update:model-value="emit('toggle', row)" />
        </span>
      </div>
    </div>
  </Card>
</template>

<style scoped>
.launch-switch-list > .switch-row + .switch-row { border-top: 1px solid var(--border); }

.launch-switch-list > .switch-row.is-emphasis + .switch-row { border-top: none; }

.switch-row-label { display: flex; align-items: center; gap: 5px; }

.launch-row-name { min-width: 0; }

.launch-row-warn { color: var(--warn); flex: none; }

.launch-row-lock {
  font-size: var(--fs-xs);
  font-weight: 500;
  color: var(--text-muted);
}

/* 总闸那一行：比别的行更醒目（警告色左边框 + 淡底），但仍然是开关行不是按钮 */
.switch-row.is-emphasis {
  margin: 2px 0 6px;
  padding: 10px var(--sp-3);
  background: color-mix(in srgb, var(--warn) 8%, transparent);
  border: 1px solid color-mix(in srgb, var(--warn) 38%, transparent);
  border-left: 3px solid var(--warn);
}

.switch-row.is-emphasis:hover {
  background: color-mix(in srgb, var(--warn) 14%, transparent);
}

.switch-row.is-emphasis .switch-row-label { color: var(--text); }

/* 被锁的行：整行淡化 + 不给指针暗示可点（后端还会再拒一次） */
.switch-row.is-locked {
  opacity: 0.55;
  cursor: not-allowed;
}

.switch-row.is-locked:hover { background: transparent; }

/* 动作还没落地：只压开关，不压文字（文字压了像禁用） */
.switch-row.is-pending .switch { opacity: 0.55; }
</style>
