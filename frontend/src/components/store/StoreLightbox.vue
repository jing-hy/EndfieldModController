<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 灯箱：点预览图看大图。只吃属性、只发事件（点任意处关闭由页面接）。
//
// ⚠️ 根节点上的 z-50 与整块遮罩是自动化契约（用例按 .z-50 判断灯箱开没开）。
import { t } from "../../lib/i18n.js";

defineProps({
  src: { type: String, default: "" },
  /** 12 秒还拿不到图：说一句实话，别永远"加载中"。 */
  slow: { type: Boolean, default: false },
});
const emit = defineEmits(["close"]);
</script>

<template>
  <div class="store-lightbox z-50" @click="emit('close')">
    <img v-if="src" class="store-lightbox-img" :src="src" alt="" />
    <div v-else class="store-lightbox-hint">
      {{ slow ? t("这张大图取不回来（点任意处关闭）") : t("大图加载中…（点任意处关闭）") }}
    </div>
  </div>
</template>

<style scoped>
.store-lightbox {
  position: fixed;
  inset: 0;
  z-index: var(--z-overlay);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: var(--sp-6);
  background: var(--overlay-mask);
  cursor: zoom-out;
}
.store-lightbox-img {
  max-width: 94vw;
  max-height: 88vh;
  object-fit: contain;
  border-radius: var(--r-sm);
  box-shadow: var(--sh-lg);
}
.store-lightbox-hint {
  font-size: var(--fs-base);
  color: var(--text);
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  padding: var(--sp-2) var(--sp-4);
}
</style>
