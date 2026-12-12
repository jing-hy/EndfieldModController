<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<!-- 首次使用说明：盖住整块面板，正文可滚，底部只有一个主按钮（.ov-intro-foot）。
     2026-11-29 用户要求：第一次在游戏里用面板时，先用同一块面板说明免责与用法；
     游戏没在跑时后端不会给 intro_pending ⇒ 不会白消耗这一次说明。 -->
<template>
  <div class="ov-intro">
    <div class="ov-intro-title">{{ t("首次使用 · 统一面板") }}</div>
    <div class="ov-intro-scroll">
      <p class="ov-intro-h">{{ t("免责声明") }}</p>
      <p class="ov-intro-p">{{ t("· 第三方工具的游戏内面板，与官方和 Mod 作者无关。") }}</p>
      <p class="ov-intro-p">{{ t("· Mod 由第三方作者提供，来源与许可请自行确认。") }}</p>
      <p class="ov-intro-p">{{ t("· 请勿用 Mod 破坏游戏公平。") }}</p>
      <p class="ov-intro-h">{{ t("怎么用") }}</p>
      <p class="ov-intro-p">{{ t("游戏内按") }} {{ hotkey || "Ctrl+Alt+F9" }} {{ t("呼出 / 收起面板（不需要 ReShade）。") }}</p>
      <p class="ov-intro-p">{{ t("先按角色列出 Mod，点进去看细分控制。") }}</p>
      <p class="ov-intro-p">{{ t("一行就是一个档位，点一下切到下一档。") }}</p>
      <p class="ov-intro-p">{{ t("切换后约 1 秒生效，连点会合并。") }}</p>
      <p class="ov-intro-p">{{ t("灰掉的行要在游戏里按 Mod 自己的键。") }}</p>
      <p class="ov-intro-p">{{ t("面板不抢焦点，开着也能走、转视角。") }}</p>
    </div>
    <div class="ov-intro-foot">
      <button class="ov-intro-ok" type="button" @click="$emit('confirm')">
        {{ t("我知道了，开始使用") }}
      </button>
    </div>
  </div>
</template>

<script setup>
import { t } from "../i18n.js";

defineProps({
  /** 后端给的热键（空则回落到默认值）。 */
  hotkey: { type: String, default: "" },
});
defineEmits(["confirm"]);
</script>
