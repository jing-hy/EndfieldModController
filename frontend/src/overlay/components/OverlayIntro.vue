<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<!-- 首次使用说明：盖住整块面板，正文可滚，底部只有一个主按钮（.ov-intro-foot）。
     2026-11-29 用户要求：第一次在游戏里用面板时，先用同一块面板说明免责与用法；
     游戏没在跑时后端不会给 intro_pending ⇒ 不会白消耗这一次说明。 -->
<template>
  <div class="ov-intro">
    <div class="ov-intro-title">{{ t("首次使用 · 统一面板") }}</div>
    <div class="ov-intro-scroll">
      <p class="ov-intro-h">{{ t("免责声明") }}</p>
      <p class="ov-intro-p">{{ t("· 这是第三方 Mod 管理工具的游戏内面板，与游戏官方、Mod 作者均无关联。") }}</p>
      <p class="ov-intro-p">{{ t("· Mod 由第三方作者提供，请自行确认来源与许可；使用 Mod 的风险由你自行承担。") }}</p>
      <p class="ov-intro-p">{{ t("· 请勿用 Mod 破坏游戏公平（例如把付费内容替换成免费、或加入作弊功能）。") }}</p>
      <p class="ov-intro-h">{{ t("怎么用") }}</p>
      <p class="ov-intro-p">{{ t("游戏内按") }} {{ hotkey || "Ctrl+Alt+F9" }} {{ t("呼出 / 收起面板（不需要 ReShade 注入）。") }}</p>
      <p class="ov-intro-p">{{ t("先按角色分组列出所有 Mod，点进去才是这个 Mod 的细分控制。") }}</p>
      <p class="ov-intro-p">{{ t("一行就是一个档位，点一下切到下一档。") }}</p>
      <p class="ov-intro-p">{{ t("切换后面板会让游戏重载一次配置，大约 1 秒生效；连点多下会合并成一次。") }}</p>
      <p class="ov-intro-p">{{ t("灰掉的行不能从面板改（例如「按下即复位」），要在游戏里按 Mod 自己的键。") }}</p>
      <p class="ov-intro-p">{{ t("面板不抢游戏焦点：开着的时候你还能继续走、转视角。") }}</p>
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
