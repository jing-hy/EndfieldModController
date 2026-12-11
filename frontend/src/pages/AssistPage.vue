<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 辅助 Mod 页：只列「不绑角色」的工具类 Mod（加载页/壁纸、贴图替换、界面功能、工具画质、其它）。
//
// 分工：本文件只装配模板（吃属性、发事件）；判断在 `domain/assist` + `domain/modlib`，
// 编排在 `viewmodels/useAssist`。壁纸类用大封面卡，功能性 Mod 用紧凑行（同一张卡里按子类分组）。
import { ref } from "vue";
import { t } from "../lib/i18n.js";
import { store } from "../store.js";
import { Wrench } from "lucide-vue-next";
import Btn from "../components/ui/Btn.vue";
import Card from "../components/ui/Card.vue";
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
</script>

<template>
  <div class="assist-page">
    <!-- ① 操作条：本页唯一主操作是「重新扫描」（没有批量安装这类更重的事） -->
    <div class="assist-toolbar">
      <Btn variant="primary" :disabled="busy" @click="rescan">{{ t("重新扫描") }}</Btn>
      <Btn @click="openLib">{{ t("打开 Mod 文件夹") }}</Btn>
      <span class="assist-hint">{{ t("把 .zip / .7z / .rar 拖到页面任意处即可导入。") }}</span>
    </div>

    <!-- ② 唯一一张卡：加载 / 空 / 有内容 三态在同一张卡里切换（不新开卡） -->
    <Card :title="t('辅助 Mod')">
      <template #badge>
        <span class="card-badge">
          {{ store.ready ? `${list.length} ${t("个 Mod")}` : t("正在读取…") }}
        </span>
      </template>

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
        <Btn size="sm" :disabled="busy" @click="rescan">{{ t("重新扫描") }}</Btn>
      </div>

      <template v-else>
        <p class="assist-intro">
          {{ t("这里放的是") }}<b>{{ t("不绑角色") }}</b>{{ t("的 Mod —— 加载页/壁纸、隐藏 UI、去水印、公共前置资源") }}
          {{ t("（例如湿润效果修复、RabbitFX 这类别人依赖的东西）。它们不参与换装，所以不占「服装 Mod」里的角色分组。") }}
        </p>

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
              @toggle="toggleMod(mod)"
              @menu="openMenu(mod, $event)"
              @menu-away="scheduleMenuClose()"
            />
          </div>
          <!-- 其它子类：紧凑行（没有观赏性，扫得快更重要）-->
          <div v-else class="group-body assist-rows">
            <AssistRow
              v-for="mod in group.mods"
              :key="mod.id"
              :mod="mod"
              :cover="covers[mod.id] || ''"
              :selected="selected.has(String(mod.id))"
              @toggle="toggleMod(mod)"
              @menu="openMenu(mod, $event)"
              @menu-away="scheduleMenuClose()"
            />
          </div>
        </div>
      </template>
    </Card>

    <!-- ③ ⋯ 就地菜单（浮层，点空白处关闭；定位由视图模型算） -->
    <div v-if="menu" class="menu-backdrop" @click="closeMenu" @mouseenter="scheduleMenuClose()"></div>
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

<style scoped>
.assist-page {
  display: flex;
  flex-direction: column;
  gap: var(--sp-4);
}

.assist-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--sp-2);
}

.assist-hint {
  font-size: var(--fs-sm);
  color: var(--text-muted);
}

.assist-intro {
  font-size: var(--fs-sm);
  color: var(--text-muted);
  line-height: 1.6;
  margin-bottom: var(--sp-2);
}

.assist-intro b {
  color: var(--text);
  font-weight: 600;
}

/* 紧凑行那几组：组框与组头复用组件层，只把内部从"网格"改成"一列"（纯布局）。 */
.assist-rows {
  display: grid;
  grid-template-columns: 1fr;
  gap: 2px;
  padding: var(--sp-1) var(--sp-2) var(--sp-2);
}
</style>
