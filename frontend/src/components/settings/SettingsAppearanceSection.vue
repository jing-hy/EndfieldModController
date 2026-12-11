<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 外观：主题（底色 + 强调色分开选）/ 背景图片。
// 结构照设计稿 preview.html 的 §2：主题卡（界面 / 强调色两排单选 + 一句说明）+
// 背景卡（缩略图 .bg-thumb + 选择/清除 + 不透明度滑杆 .slider-row + 一句说明）。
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
    <!-- 主题 -->
    <Card :title="t('主题')">
      <div style="display: flex; flex-direction: column; gap: var(--sp-3)">
        <SettingsOptionRow
          :label="t('界面')"
          :options="themeBases"
          :model-value="theme"
          variant="base"
          mc-prefix="theme-base:"
          @update="(value) => emit('theme-base', value)"
        />
        <SettingsOptionRow
          :label="t('强调色')"
          :options="themeAccents"
          :model-value="accent"
          variant="accent"
          mc-prefix="theme-accent:"
          @update="(value) => emit('theme-accent', value)"
        />
        <div class="text-muted text-xs">
          {{ t("背景（浅色 / 深色）与强调色分开选，切完立刻生效、刷新后保留；强调色只影响按钮、选中行与开关。") }}
        </div>
      </div>
    </Card>

    <!-- 背景图片 -->
    <Card :title="t('背景图片')">
      <div style="display: flex; flex-direction: column; gap: var(--sp-3)">
        <div>
          <div class="text-muted text-xs" style="margin-bottom: var(--sp-2)">{{ t("自定义背景") }}</div>
          <!-- 已设置：缩略图 + 选择 / 清除；未设置：只有「选择图片…」 -->
          <div v-if="backgroundUrl" class="bg-preview-wrap">
            <div class="bg-thumb">
              <img :src="backgroundUrl" :alt="t('背景预览')" />
            </div>
            <div style="display: flex; flex-direction: column; gap: var(--sp-2)">
              <Btn size="sm" @click="emit('choose-background')">{{ t("选择图片…") }}</Btn>
              <Btn v-if="values.ui_background_image" size="sm" @click="emit('clear-background')">{{ t("清除") }}</Btn>
            </div>
          </div>
          <div v-else>
            <Btn size="sm" @click="emit('choose-background')">{{ t("选择图片…") }}</Btn>
          </div>
        </div>

        <!-- 不透明度滑杆 -->
        <div class="slider-row">
          <span class="slider-label">{{ t("背景不透明度") }}</span>
          <input
            type="range"
            min="0"
            max="100"
            class="slider-track"
            :value="values.ui_background_opacity ?? 80"
            @change="emit('save', 'ui_background_opacity', Number($event.target.value))"
          />
          <span class="slider-value">{{ values.ui_background_opacity ?? 80 }}%</span>
        </div>

        <div class="text-muted text-xs" style="line-height: 1.75">
          {{ t("支持 png / jpg / webp / bmp / gif；留空 = 纯色底。") }}
          {{ t("背景图铺在页面底色之上、卡片之下；卡片保持不透明，保证文字可读。") }}
        </div>
      </div>
    </Card>
  </SettingsSection>
</template>
