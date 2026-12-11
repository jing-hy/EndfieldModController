<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 下载：代理 / 加速 / 线路 / GitHub 镜像源 / 线路状况。
import { t } from "../../lib/i18n.js";
import Card from "../ui/Card.vue";
import Btn from "../ui/Btn.vue";
import Badge from "../ui/Badge.vue";
import SettingsSection from "./SettingsSection.vue";
import SettingsRowInput from "./SettingsRowInput.vue";
import SettingsRowSelect from "./SettingsRowSelect.vue";

defineProps({
  values: { type: Object, default: () => ({}) },
  download: { type: Object, default: () => ({ lines: [], mirrors: [], selected: "", lastLine: "" }) },
  mirrorsRead: { type: Boolean, default: false },
  boostOptions: { type: Array, default: () => [] },
  lineOptions: { type: Array, default: () => [] },
});
const emit = defineEmits(["save", "pick-mirror", "clear-lines"]);

function set(key, value) {
  emit("save", key, value);
}
</script>

<template>
  <SettingsSection id="downloads" :title="t('下载')">
    <Card :title="t('下载与网络')">
      <SettingsRowInput :label="t('下载代理')" :placeholder="t('留空即自动（环境变量 → 系统代理 → 直连）')" :model-value="String(values.download_proxy ?? '')" @update="(v) => set('download_proxy', v)" />
      <SettingsRowSelect :label="t('下载加速')" :options="boostOptions" :auto-option="false" :model-value="String(values.download_boost ?? '')" @update="(v) => set('download_boost', v)" />
      <SettingsRowSelect :label="t('下载线路')" :options="lineOptions" :auto-option="false" :model-value="String(values.download_line ?? '')" @update="(v) => set('download_line', v)" />

      <div class="block" role="radiogroup" :aria-label="t('GitHub 镜像源')">
        <div class="block-head">{{ t("GitHub 镜像源（下载走哪一条；速度是上次实测，选「自动」就会自己挑快的）") }}</div>
        <button
          v-for="mirror in download.mirrors"
          :key="mirror.name || 'auto'"
          type="button"
          role="radio"
          :aria-checked="String(download.selected === mirror.name)"
          class="mirror"
          :class="{ on: download.selected === mirror.name }"
          @click="emit('pick-mirror', mirror.name)"
        >
          <span class="mirror-dot" aria-hidden="true"></span>
          <span class="mirror-label">{{ mirror.label }}</span>
          <span v-if="mirror.url" class="mirror-url">{{ mirror.url }}</span>
          <span class="mirror-hint">{{ mirror.hint }}</span>
        </button>
        <!-- 读不到镜像表 = 失败态，必须显眼（灰字容易被当成"这里本来就没东西"）：
             失败给警告色侧边框块，加载中才是安静的一行灰字。 -->
        <div v-if="!download.mirrors.length" class="mirror-state" :class="{ warn: mirrorsRead }">
          <template v-if="mirrorsRead">
            {{ t("（读不到镜像表 —— 稍后重试；不影响下载，下载器会按「自动」自己挑线路）") }}
          </template>
          <template v-else>{{ t("正在读取镜像表…") }}</template>
        </div>
      </div>

      <div class="lines">
        <div class="lines-head">
          <span class="hint">
            {{ t("线路状况") }}{{ download.lastLine ? "　" + t("上次下载：") + download.lastLine : t("（暂无记录，下次下载后会显示实测速度）") }}
          </span>
          <Btn v-if="download.lines.length" size="sm" @click="emit('clear-lines')">{{ t("清除线路记录") }}</Btn>
        </div>
        <div v-if="download.lines.length" class="line-badges">
          <Badge v-for="line in download.lines" :key="line.name" :tone="line.tone">
            {{ line.name }} {{ line.status }}<template v-if="line.fails">（{{ t("失败") }} {{ line.fails }} {{ t("次") }}）</template>
          </Badge>
        </div>
      </div>
    </Card>
  </SettingsSection>
</template>

<style scoped>
.hint {
  font-size: var(--fs-sm);
  color: var(--text-muted);
  line-height: 1.55;
}
.block {
  padding-top: var(--sp-2);
}
.block-head {
  font-size: var(--fs-sm);
  color: var(--text-muted);
  padding-bottom: var(--sp-1);
  line-height: 1.55;
}
.mirror {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  width: 100%;
  padding: 6px var(--sp-2);
  border: none;
  border-radius: var(--r-md);
  background: transparent;
  color: var(--text-muted);
  font-size: var(--fs-base);
  text-align: left;
  cursor: pointer;
  transition: background 0.12s, color 0.12s;
}
.mirror:hover {
  background: var(--surface-2);
}
.mirror.on {
  background: var(--accent-soft);
  color: var(--accent);
}
.mirror-dot {
  width: 8px;
  height: 8px;
  flex: none;
  border-radius: 999px;
  border: 1.5px solid currentColor;
}
.mirror.on .mirror-dot {
  background: var(--accent);
}
.mirror-label {
  flex: none;
  font-weight: 500;
}
.mirror-url {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: var(--fs-xs);
  opacity: 0.7;
}
.mirror-hint {
  margin-left: auto;
  flex: none;
  font-size: var(--fs-xs);
  opacity: 0.75;
}
.mirror-state {
  font-size: var(--fs-sm);
  color: var(--text-muted);
  line-height: 1.55;
  padding: 6px var(--sp-2);
  border-radius: var(--r-md);
}
.mirror-state.warn {
  color: var(--warn);
  background: color-mix(in srgb, var(--warn) 10%, transparent);
  border-left: 3px solid var(--warn);
  padding: 8px 10px;
}
.lines {
  padding-top: var(--sp-2);
  border-top: 1px solid var(--border);
  margin-top: var(--sp-2);
}
.lines-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--sp-2);
}
.line-badges {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  padding-top: var(--sp-1);
}
</style>