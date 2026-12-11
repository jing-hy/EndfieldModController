<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 下载汇总卡（区块 2）：四格读数 + 打开下载目录 + 出错时的重试。
// 纯装配：数值、状态与角标文案都在 viewmodels/useDownloads 里算好。
import { t } from "../../lib/i18n.js";
import Card from "../ui/Card.vue";
import Btn from "../ui/Btn.vue";

defineProps({
  /** loading | error | idle | active（决定角标与统计格显示"读数"还是"—"）。 */
  state: { type: String, default: "loading" },
  badge: { type: String, default: "" },
  /** [{ key, label, value }] —— 视图只负责摆位置。 */
  cells: { type: Array, default: () => [] },
  errorMessage: { type: String, default: "" },
});
const emit = defineEmits(["open-dir", "retry"]);
</script>

<template>
  <Card :title="t('下载')" data-dl-card="summary">
    <template #badge>
      <span
        :class="['summary-state', state === 'active' ? 'is-active' : '']"
        :title="badge"
      >{{ badge }}</span>
    </template>

    <div class="stat-grid">
      <div v-for="cell in cells" :key="cell.key" class="stat">
        <div class="stat-value">{{ cell.value }}</div>
        <div class="stat-label">{{ cell.label }}</div>
      </div>
    </div>

    <div v-if="errorMessage" class="summary-error">
      <span class="summary-error-text">{{ errorMessage }}</span>
      <Btn size="sm" data-dl="retry" @click="emit('retry')">{{ t("重试") }}</Btn>
    </div>

    <div class="summary-foot">
      <Btn data-dl="open-dir" @click="emit('open-dir')">{{ t("打开下载目录") }}</Btn>
      <span class="summary-note">
        {{ t("下载在后台进行，切到别的页面也不会停；随时可以再往里加任务。") }}
      </span>
    </div>
  </Card>
</template>

<style scoped>
/* 角标：进行中时用强调色，空闲/读取中用中性色（状态只靠颜色分不出，所以文字也写清楚） */
.summary-state {
  font-size: var(--fs-xs);
  font-weight: 500;
  color: var(--text-muted);
  border: 1px solid var(--border);
  background: var(--surface-2);
  border-radius: var(--r-sm);
  padding: 2px 7px;
  line-height: 16px;
  letter-spacing: 0.03em;
  white-space: nowrap;
}
.summary-state.is-active {
  color: var(--accent);
  background: var(--accent-soft);
  border-color: color-mix(in srgb, var(--accent) 30%, transparent);
}
/* 读数格：工业刻表盘 —— 等宽数字 + 冷灰底 + 细边 */
.stat-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
  gap: var(--sp-2);
}
.stat {
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  padding: 10px var(--sp-3);
  min-width: 0;
}
.stat-value {
  font-family: var(--font-mono);
  font-size: var(--fs-xl);
  line-height: 24px;
  font-weight: 600;
  color: var(--text);
  letter-spacing: -0.01em;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.stat-label {
  margin-top: 2px;
  font-size: var(--fs-xs);
  color: var(--text-muted);
  letter-spacing: 0.03em;
}
/* 出错行：危险色细边条（不是新卡片，只占汇总卡内一行） */
.summary-error {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  flex-wrap: wrap;
  margin-top: var(--sp-3);
  padding: var(--sp-2) var(--sp-3);
  border-radius: var(--r-md);
  border: 1px solid color-mix(in srgb, var(--danger) 35%, transparent);
  background: color-mix(in srgb, var(--danger) 10%, transparent);
}
.summary-error-text {
  flex: 1;
  min-width: 200px;
  font-size: var(--fs-sm);
  color: var(--danger);
  line-height: 1.5;
}
.summary-foot {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  flex-wrap: wrap;
  margin-top: var(--sp-3);
}
.summary-note {
  font-size: var(--fs-xs);
  color: var(--text-muted);
  line-height: 1.5;
}
</style>