<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 辅助 Mod 页：只列「不绑角色」的工具类 Mod（加载页/壁纸、贴图替换、界面功能、工具画质、其它）。
//
// 分工：本文件只装配模板（吃属性、发事件）；判断在 `domain/assist` + `domain/modlib`，
// 编排在 `viewmodels/useAssist`。壁纸类用大封面卡，功能性 Mod 用紧凑行（同一张卡里按子类分组）。
//
// 模板照设计稿 `design-ref/pages/deps/preview.html`：操作条 → 辅助 Mod 卡（定位说明 + 组框）→ ⋯ 就地菜单。
// 页面级样式在 `styles/pages/deps.css`（设计稿 components.css 整份搬入），这里不再叠 scoped 视觉。
import { ref } from "vue";
import { t } from "../lib/i18n.js";
import { store } from "../store.js";
import { Wrench } from "lucide-vue-next";
import AssistTile from "../components/assist/AssistTile.vue";
import AssistRow from "../components/assist/AssistRow.vue";
import AssistMenu from "../components/assist/AssistMenu.vue";
import CharacterAssignDialog from "../components/CharacterAssignDialog.vue";
import { showAlert } from "../lib/dialog.js";
import { useAssist } from "../viewmodels/useAssist";

// 唯一交给视图模型的外部能力是"打开选分类弹窗"（组件实例，不是数据）。
const assignRef = ref(null);
const vm = useAssist({
  openAssign: async (mod) => {
    if (assignRef.value) {
      assignRef.value.openFor(mod);
      return;
    }
    // 界面刚重载过、弹窗还没挂上 —— 说清"这次什么都没改"，别让用户以为点了没反应。
    await showAlert(
      t("选分类的窗口没准备好"),
      t("界面刚重载过、弹窗还没挂上。稍等一下再点一次就好（这次没有改动任何东西）。"),
    );
  },
});

const {
  covers, busy, menu, list, selected, groups,
  toggleMod, openMenu, cancelMenuClose, scheduleMenuClose, closeMenu, menuAct,
  setMenuElement, rescan, openLib,
} = vm;

// 「⋯」菜单开在哪一张卡上（设计稿的 .assist-meatball--open 打开态）。
const isMenuOpen = (mod) => !!menu.value && String(menu.value.id) === String(mod.id);
</script>

<template>
  <div data-page="assist">
    <!-- ① 操作条：本页唯一主操作是「重新扫描」（没有批量安装这类更重的事） -->
    <div class="assist-toolbar" role="toolbar" aria-label="辅助页操作">
      <button type="button" class="btn btn-primary" :disabled="busy" @click="rescan">
        {{ t("重新扫描") }}
      </button>
      <button type="button" class="btn btn-secondary" @click="openLib">{{ t("打开 Mod 文件夹") }}</button>
      <span class="assist-toolbar-hint">{{ t("把 .zip / .7z / .rar 拖到页面任意处即可导入。") }}</span>
    </div>

    <!-- ② 唯一一张卡：加载 / 空 / 有内容 三态在同一张卡里切换（不新开卡） -->
    <div class="card">
      <div class="card-head">
        {{ t("辅助 Mod") }}
        <span class="card-badge">
          {{ store.ready ? `${list.length} ${t("个 Mod")}` : t("正在读取…") }}
        </span>
      </div>
      <div class="card-body" style="display: flex; flex-direction: column; gap: var(--sp-3)">
        <!-- ★ "还没读到" ≠ "没有"：首屏状态未到之前给加载态，别显示成"这里还没有辅助 Mod" -->
        <div v-if="!store.ready" class="empty-state">
          <Wrench :size="30" class="empty-icon" />
          <div class="empty-title">{{ t("正在读取 Mod 库…") }}</div>
          <div class="empty-desc">{{ t("状态读完后列表会自动出现（首次启动要扫一遍库）。") }}</div>
        </div>

        <div v-else-if="!list.length" class="empty-state">
          <Wrench :size="30" class="empty-icon" />
          <div class="empty-title">{{ t("这里还没有辅助 Mod") }}</div>
          <div class="empty-desc">{{ t('辅助 Mod 是"不绑角色"的工具类 Mod（例如公共前置资源）。') }}</div>
          <div class="empty-desc">{{ t("把 .zip / .7z / .rar 拖到窗口任意处即可导入，导入后会自动归类到这里。") }}</div>
          <button type="button" class="btn btn-secondary btn-sm" :disabled="busy" @click="rescan">
            {{ t("重新扫描") }}
          </button>
        </div>

        <template v-else>
          <!-- 一句定位说明 -->
          <div class="assist-hint">
            {{ t("这里放的是") }}<strong>{{ t("不绑角色") }}</strong>{{ t("的 Mod —— 加载页/壁纸、隐藏 UI、去水印、公共前置资源") }}
            {{ t("（例如湿润效果修复、RabbitFX 这类别人依赖的东西）。它们不参与换装，所以不占「服装 Mod」里的角色分组。") }}
          </div>

          <div v-for="group in groups" :key="group.name" class="group-box">
            <div class="group-head">
              <span>{{ t(group.name) }}</span>
              <span class="group-meta">
                {{ group.mods.length }} {{ t("个 Mod") }} · {{ t("已启用") }} {{ group.enabled }}
              </span>
            </div>
            <!-- 壁纸类：大封面卡（看得出是哪张图）-->
            <div v-if="group.layout === 'wallpaper'" class="group-body">
              <AssistTile
                v-for="mod in group.mods"
                :key="mod.id"
                :mod="mod"
                :cover="covers[mod.id] || ''"
                :selected="selected.has(String(mod.id))"
                :open="isMenuOpen(mod)"
                @toggle="toggleMod(mod)"
                @menu="openMenu(mod, $event)"
                @menu-away="scheduleMenuClose()"
              />
            </div>
            <!-- 其它子类：紧凑行（没有观赏性，扫得快更重要）-->
            <div v-else class="group-body group-body--list">
              <AssistRow
                v-for="mod in group.mods"
                :key="mod.id"
                :mod="mod"
                :cover="covers[mod.id] || ''"
                :selected="selected.has(String(mod.id))"
                :open="isMenuOpen(mod)"
                @toggle="toggleMod(mod)"
                @menu="openMenu(mod, $event)"
                @menu-away="scheduleMenuClose()"
              />
            </div>
          </div>
        </template>
      </div>
    </div>

    <!-- ③ ⋯ 就地菜单（浮层，点空白处关闭；定位由视图模型算） -->
    <div
      v-if="menu"
      style="position: fixed; inset: 0; z-index: calc(var(--z-menu) - 1); background: transparent"
      @click="closeMenu"
      @mouseenter="scheduleMenuClose()"
    ></div>
    <AssistMenu
      v-if="menu"
      :ref="(element) => setMenuElement(element)"
      :menu="menu"
      @act="(name) => menuAct(name)"
      @close="closeMenu()"
      @hover-in="cancelMenuClose()"
      @hover-out="scheduleMenuClose()"
    />

    <CharacterAssignDialog ref="assignRef" />
  </div>
</template>

<style src="../styles/pages/deps.css"></style>
