<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 「下载 Mod」卡片 —— 只在「下载」页（用户 2026-10-07：「服装mod、辅助mod下面的
// **mod下载卡片挪到下载页**」）。
//
// 视图层只装配：输入框的值、提交、打开目录都由外面（viewmodels/useDownloads）给。
// 设计要点照旧：**卡片里只有输入框与按钮**，卡片本身不显示下载条/进度 ——
// 进度与日志在同页下方的队列里看（用户原话：「mod下载卡片不要有其他变化，如下载条这些」）。
// 卡片 id 仍是 mod-download-box：它是「粘贴网址下载」这条路的标识，删了不好回挂文档/引导。
import { t } from "../lib/i18n.js";
import Card from "./ui/Card.vue";
import Btn from "./ui/Btn.vue";

defineProps({
  value: { type: String, default: "" },
  busy: { type: Boolean, default: false },
});
const emit = defineEmits(["update:value", "submit", "open-dir"]);

// 占位示例：两行。textarea 的 placeholder 只认真实换行（写 HTML 实体不会被解码）。
const placeholder = "https://gamebanana.com/mods/721442\nhttps://example.com/another-mod.7z";
</script>

<template>
  <Card :title="t('下载 Mod')" id="mod-download-box">
    <template #badge>
      <span class="card-badge">{{ t("粘网址，一行一个") }}</span>
    </template>
    <p class="url-hint">
      {{ t("支持直链，也支持") }}<b>{{ t("香蕉网（GameBanana）页面地址") }}</b>{{ t(" —— 会自动换成真实文件直链，并带出封面。") }}
      {{ t("zip / 7z / rar 下完自动解压进库并识别角色；") }}<b>{{ t("正在下载时还能继续往里加") }}</b>{{ t("（不必等上一批跑完）。") }}
      {{ t("进度、速度与日志就在下面这一页。") }}
    </p>
    <textarea
      class="field url-input"
      rows="3"
      spellcheck="false"
      :value="value"
      :placeholder="placeholder"
      @input="emit('update:value', $event.target.value)"
    ></textarea>
    <div class="url-actions">
      <Btn variant="primary" data-dl="submit" :disabled="busy" @click="emit('submit')">{{ t("开始下载") }}</Btn>
      <Btn data-dl="open-dir" @click="emit('open-dir')">{{ t("打开下载目录") }}</Btn>
      <span class="url-note">{{ t("下载全程在后台跑，切页不会中断。") }}</span>
    </div>
  </Card>
</template>

<style scoped>
.url-hint {
  margin: 0 0 var(--sp-2);
  font-size: var(--fs-sm);
  line-height: 1.6;
  color: var(--text-muted);
}
.url-hint b {
  color: var(--text);
  font-weight: 600;
}
/* 网址框：等宽字体 + 可纵向拉高（多行网址要看得全） */
.url-input {
  height: auto;
  min-height: 62px;
  padding: var(--sp-2) 10px;
  font-family: var(--font-mono);
  font-size: var(--fs-sm);
  line-height: 1.6;
  resize: vertical;
}
.url-actions {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  margin-top: var(--sp-2);
  flex-wrap: wrap;
}
.url-note {
  font-size: var(--fs-xs);
  color: var(--text-muted);
}
</style>