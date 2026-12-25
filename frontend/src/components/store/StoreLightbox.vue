<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 灯箱（设计稿 §13）：点预览图看大图。只吃属性、只发事件（点遮罩任意处关闭由页面接）。
//
// ⚠️ 根节点上的 .z-50 与整块遮罩是自动化契约（用例按 .z-50 判断灯箱开没开）。
import { t } from "../../lib/i18n.js";

defineProps({
  src: { type: String, default: "" },
  /** 12 秒还拿不到图：说一句实话，别永远"加载中"。 */
  slow: { type: Boolean, default: false },
});
const emit = defineEmits(["close"]);
</script>

<template>
  <div class="lightbox z-50" @click="emit('close')">
    <div class="lightbox-img-wrap" @click.stop>
      <img v-if="src" :src="src" alt="" decoding="async" />
      <!-- 取不回来：遮罩上当一块牌子说清楚，点任意处关闭 -->
      <div v-else class="lightbox-fail">
        {{ slow ? t("这张大图取不回来") : t("大图加载中…") }}
        <div class="sub">{{ t("（点任意处关闭）") }}</div>
      </div>
    </div>
  </div>
</template>
