<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<!--
  统一面板（外部覆盖层）—— 只装配，别在这层加逻辑。
  * 面板只做"看状态 + 点一档"，不复制管理器功能 —— 游戏里寸土寸金；
  * 判断在 src/domain/overlay.ts，状态与调用在 src/viewmodels/useOverlay.ts；
  * 失败一律落成面板内的一行提示，不弹系统框（弹框会穿透到游戏画面）。
-->
<template>
  <div class="ov" @mousedown="startDrag">
    <OverlayIntro v-if="phase === 'intro'" :hotkey="status.hotkey || ''" @confirm="dismissIntro" />

    <OverlayHeader
      :count="totalSwitchable"
      :tone="badge.tone"
      :state-text="t(badge.textKey)"
      @close="closePanel"
    />

    <OverlayBanner v-if="reloadHint" :text="reloadHint" />

    <main class="ov-body">
      <OverlayNotice v-if="phase === 'loading'" :title="t('正在读取动作清单…')" />
      <OverlayNotice
        v-else-if="phase === 'error'"
        tone="danger"
        :title="fatal"
        :next="t('点右上「收起」再呼出一次；还不行就回管理器重新生成一次控制器。')"
      />
      <OverlayNotice
        v-else-if="phase === 'empty'"
        :title="t('这个角色还没有可切换的动作。')"
        :next="t('先在管理器里准备好 Mod，再回到游戏。')"
      />
      <!-- 说明页盖着的时候主体一律不渲染：两层同时可点会误触（也省一次绘制） -->
      <OverlayModList v-else-if="phase === 'ready' && view === 'list'" :cards="cards" @open="openMod" />
      <OverlayModDetail
        v-else-if="phase === 'ready'"
        :title="activeMod ? activeMod.name : ''"
        :subtitle="activeMod ? activeMod.charGroup : ''"
        :rows="activeRows"
        @back="backToList"
        @activate="activateRow"
      />
    </main>

    <OverlayFooter
      :reload-busy="!!status.reload_busy"
      :game-running="!!status.game_running"
      :hotkey="status.hotkey || ''"
      @reload="reload"
    />

    <OverlayToast v-if="toast" :text="toast" :tone="toastKind" />
  </div>
</template>

<script setup>
import { t } from "./i18n.js";
import { useOverlay } from "../viewmodels/useOverlay";
import OverlayIntro from "./components/OverlayIntro.vue";
import OverlayHeader from "./components/OverlayHeader.vue";
import OverlayBanner from "./components/OverlayBanner.vue";
import OverlayNotice from "./components/OverlayNotice.vue";
import OverlayModList from "./components/OverlayModList.vue";
import OverlayModDetail from "./components/OverlayModDetail.vue";
import OverlayFooter from "./components/OverlayFooter.vue";
import OverlayToast from "./components/OverlayToast.vue";

const {
  status, view, fatal, toast, toastKind, cards, totalSwitchable, badge, phase, reloadHint,
  activeMod, activeRows,
  activateRow, reload, dismissIntro, closePanel, openMod, backToList, startDrag,
} = useOverlay();
</script>

<!-- 面板样式是**非 scoped** 的一份：所有子组件都在同一块浮窗里，逐个加 data-v
     只会让覆盖规则变难；面板是独立窗口，不存在样式泄漏到主界面的风险。 -->
<style src="./overlay.css"></style>
