<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 外观：主题（底色 + 强调色分开选）/ 背景图片。
// 色块一律走令牌：预览块带 data-theme / data-theme-accent，由主题选择器给出那一套的值。
import { t } from "../../lib/i18n.js";
import Card from "../ui/Card.vue";
import Btn from "../ui/Btn.vue";
import SettingsSection from "./SettingsSection.vue";
import SettingsOptionRow from "./SettingsOptionRow.vue";

defineProps({
  values: { type: Object, default: () => ({}) },
  theme: { type: String, default: "dark" },
  accent: { type: String, default: "blue" },
  themeBases: { type: Array, default: () => [] },
  themeAccents: { type: Array, default: () => [] },
  backgroundUrl: { type: String, default: "" },
});
const emit = defineEmits(["save", "theme-base", "theme-accent", "choose-background", "clear-background"]);
</script>

<template>
  <SettingsSection id="appearance" :title="t('外观')">
    <Card :title="t('主题')">
      <SettingsOptionRow
        :label="t('界面')"
        :options="themeBases"
        :model-value="theme"
        variant="base"
        :accent="accent"
        mc-prefix="theme-base:"
        @update="(value) => emit('theme-base', value)"
      />
      <SettingsOptionRow
        :label="t('强调色')"
        :options="themeAccents"
        :model-value="accent"
        variant="accent"
        :theme="theme"
        mc-prefix="theme-accent:"
        @update="(value) => emit('theme-accent', value)"
      />
      <div class="hint">
        {{ t("背景（浅色 / 深色）与强调色分开选，切完立刻生效、刷新后保留；强调色只影响按钮、选中行与开关。") }}
      </div>
    </Card>

    <Card :title="t('背景图片')">
      <div class="bg-row">
        <span class="row-label">{{ t("自定义背景") }}</span>
        <div class="bg-body">
          <div v-if="backgroundUrl" class="bg-preview">
            <img :src="backgroundUrl" :alt="t('背景预览')" />
          </div>
          <div class="bg-actions">
            <div class="bg-buttons">
              <Btn size="sm" @click="emit('choose-background')">{{ t("选择图片…") }}</Btn>
              <Btn v-if="values.ui_background_image" size="sm" @click="emit('clear-background')">{{ t("清除") }}</Btn>
            </div>
            <span class="hint">{{ t("支持 png / jpg / webp / bmp / gif；留空 = 纯色底。") }}</span>
          </div>
        </div>
      </div>
      <div class="opacity-row">
        <span class="row-label">{{ t("背景不透明度") }}</span>
        <input
          type="range"
          min="0"
          max="100"
          class="opacity-range"
          :value="values.ui_background_opacity ?? 80"
          @change="emit('save', 'ui_background_opacity', Number($event.target.value))"
        />
        <span class="opacity-value">{{ values.ui_background_opacity ?? 80 }}%</span>
      </div>
      <div class="hint">
        {{ t("背景图铺在页面底色之上、卡片之下；卡片保持不透明，保证文字可读。") }}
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
.bg-row {
  display: flex;
  align-items: flex-start;
  gap: var(--sp-3);
  padding: var(--sp-1) 0;
}
.row-label {
  width: 176px;
  flex: none;
  font-size: var(--fs-base);
  color: var(--text);
  padding-top: 5px;
}
.bg-body {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  flex-wrap: wrap;
  min-width: 0;
}
.bg-preview {
  width: 132px;
  height: 74px;
  flex: none;
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  overflow: hidden;
  background: var(--surface-2);
}
.bg-preview img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}
.bg-actions {
  display: flex;
  flex-direction: column;
  gap: var(--sp-1);
}
.bg-buttons {
  display: flex;
  gap: var(--sp-2);
}
.opacity-row {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  padding: var(--sp-1) 0;
}
.opacity-range {
  flex: 1;
  min-width: 0;
  accent-color: var(--accent);
}
.opacity-value {
  width: 40px;
  flex: none;
  text-align: right;
  font-size: var(--fs-sm);
  color: var(--text-muted);
}
</style>
