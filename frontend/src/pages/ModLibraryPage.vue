<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 服装 Mod页（旧 #tab-library）：三个分区卡片 —— 皮肤 Mod / 下载 Mod / Mod 列表。
// 分组与过滤规则照抄旧 renderMods：按 conflict_group||group 分组，
// 跳过 _deps 分组与 kind=dependency/tool/assist（那些由依赖页 / 辅助页管）。
import { computed, ref } from "vue";
import { t } from "../lib/i18n.js";
import { isLibraryMod } from "../domain/modlib";
import { saveSetting, settings } from "../lib/settings.js";
// 工具栏的「已发现 N 个 Mod」读的是全局状态（只读展示，不在这里改）。
import { store } from "../store.js";
import Card from "../components/ui/Card.vue";
import ModCard from "../components/modlib/ModCard.vue";
import ItemMenu from "../components/modlib/ItemMenu.vue";
import Badge from "../components/ui/Badge.vue";
import Btn from "../components/ui/Btn.vue";
import Switch from "../components/ui/Switch.vue";
import CharacterAssignDialog from "../components/CharacterAssignDialog.vue";
import { ImageOff, Library } from "lucide-vue-next";
import { useModLibrary } from "../viewmodels/useModLibrary";

// 页面只装配：状态与动作都在 viewModels/useModLibrary（判断在 domain/modlib）。
// 唯一交给视图模型的外部能力是"打开选角色弹窗"（组件实例，不是数据）。
const assignRef = ref(null);

const vm = useModLibrary({
  openAssign: (mod) => {
    if (assignRef.value) assignRef.value.openFor(mod);
  },
});

const {
  covers, busy, menu, keyword, gallery, avatarMissing, character, characterView,
  selected, otherIds, groups, listTitle, listBadge, OTHER_NAME,
  downloadAvatars, avatarSrc, openCharacter, backToCharacters, setCharacterView,
  toggleMod, openMenu, cancelMenuClose, scheduleMenuClose, closeMenu, menuAct, scan, setMenuElement,
} = vm;
const libraryModCount = computed(() =>
  Array.isArray(store.state.mods) ? store.state.mods.filter((m) => isLibraryMod(m)).length : 0,
);
</script>

<template>
  <div class="space-y-4">
    <!-- 两个开关放这里（紧邻 Mod 列表之上）：
         上一版把它们挪到了页面最底部（理由是"设一次就不动"），结果用户找不到、
         以为开关没了 —— 可见"总开关"这类东西必须待在它管的那块内容旁边。 -->
    <Card :title="t('皮肤 Mod')">
      <template #badge><Badge tone="muted">{{ t("总开关") }}</Badge></template>
      <div class="space-y-0.5">
        <div class="switch-row has-sub" @click="saveSetting('efmi_injection', !settings.efmi_injection)">
          <span class="switch-row-left">
            <span class="switch-row-label">{{ t("开启皮肤 Mod") }}</span>
            <span class="switch-row-sub">{{ t("关掉后不加载皮肤。") }}</span>
          </span>
          <span class="switch-row-right">
            <span class="switch-state">{{ settings.efmi_injection ? t("已开启") : t("已关闭") }}</span>
            <Switch :model-value="!!settings.efmi_injection" @update:model-value="(v) => saveSetting('efmi_injection', v)" />
          </span>
        </div>
        <div class="switch-row has-sub" @click="saveSetting('allow_same_character_mods', !settings.allow_same_character_mods)">
          <span class="switch-row-left">
            <span class="switch-row-label">{{ t("强行关闭角色 Mod 互斥") }}</span>
            <span class="switch-row-sub">
              {{ t("开启后同角色可同时勾选；两个同时开会崩。") }}
            </span>
          </span>
          <span class="switch-row-right">
            <span class="switch-state">{{ settings.allow_same_character_mods ? t("已开启") : t("已关闭") }}</span>
            <Switch :model-value="!!settings.allow_same_character_mods" @update:model-value="(v) => saveSetting('allow_same_character_mods', v)" />
          </span>
        </div>
      </div>
    </Card>

    <!-- 「角色视图」开关**单独一张卡片**（用户 2026-10-07：「开关单独卡片，其他部分共用一张」）。
         刚才是塞在「皮肤 Mod」卡里的，而那张卡管的是 EFMI / 互斥那些注入开关，
         Mod 库的显示方式跟它们不是一回事，混在一起反而找不到。 -->
    <Card :title="t('Mod 库视图')">
      <div class="switch-row has-sub" @click="setCharacterView(!characterView)">
        <span class="switch-row-left">
          <span class="switch-row-label">{{ t("角色视图") }}</span>
          <span class="switch-row-sub">{{ t("按角色分组显示，点进去看该角色的 Mod。") }}</span>
        </span>
        <span class="switch-row-right">
          <span class="switch-state">{{ characterView ? t("已开启") : t("已关闭") }}</span>
          <!-- 整行可点之外，右侧那个开关本身也要在（2026-12-12：删冗余时把开关控件删没了，用户找不到怎么切） -->
          <Switch :model-value="!!characterView" @update:model-value="(v) => setCharacterView(v)" />
        </span>
      </div>
    </Card>

    <!-- ══════════ Mod 列表（**只有一个卡片**）══════════
         用户 2026-10-07：「你不要返回角色列表单开一个卡片，**全部合成一个卡片**，
         还有**生成控制器那些不要放在角色里面，放在角色列表那里**」——
         于是工具栏落在卡片顶部（属于整个 Mod 区域、不属于某个角色，两层都看得到），
         内容按"角色墙 / 某个角色的 Mod / 全量列表"三态切换，不再各占一张卡。 -->
    <Card :title="listTitle">
      <template #badge>
        <span class="text-xs text-muted">{{ listBadge }}</span>
      </template>

      <!-- 工具栏：控制器由启动流程生成（切开关也会自动同步），这里只留「重新扫描」 -->
      <div class="toolbar">
        <Btn @click="scan" :disabled="busy">{{ t("重新扫描") }}</Btn>
        <span class="toolbar-status">
          <template v-if="store.ready">{{ t("已发现") }} {{ libraryModCount }} {{ t("个 Mod，已按角色分组") }}</template>
          <template v-else>{{ t("正在读取 Mod 库…") }}</template>
        </span>
        <span class="toolbar-search">
          <input v-model="keyword" class="field" :placeholder="t('搜索 Mod / 角色…')" />
        </span>
      </div>

      <!-- ① 角色墙（角色视图 + 还没点进去） -->
      <div v-if="characterView && !character" class="mt-3">
        <div v-if="avatarMissing > 0 && gallery.characters.length" class="badge badge-warn mb-2">
          {{ t("立绘未下载") }}（{{ avatarMissing }} {{ t("张") }}）
          <Btn size="sm" @click="downloadAvatars">{{ t("去下载") }}</Btn>
        </div>
        <div v-if="!gallery.characters.length" class="switch-row-sub">
          {{ t("正在读取角色表…") }}
        </div>
        <div v-else class="char-grid">
          <button v-for="c in gallery.characters" :key="c.name" class="char-cell"
                  :title="`${c.name}${c.codename ? ' · ' + c.codename : ''} · ${c.count} ${t('个 Mod')}`"
                  @click="openCharacter(c.name)">
            <img v-if="avatarSrc(c)" :src="avatarSrc(c)" class="char-avatar" alt="" loading="lazy" decoding="async" />
            <span v-else class="char-avatar is-letter">
              {{ (c.name || "?").slice(0, 1) }}
            </span>
            <span class="char-name">{{ t(c.name) }}</span>
            <span class="char-count">{{ c.count }} {{ t("个 Mod") }}</span>
          </button>
          <!-- 「其他」单列：认不出归属的都挂这儿，不硬塞给任何角色（硬塞会让互斥误判） -->
          <button v-if="gallery.other && gallery.other.count" class="char-cell"
                  :title="`${t('归属未识别')} ${gallery.other.count} ${t('个 Mod —— 点进去看')}`"
                  @click="openCharacter(OTHER_NAME)">
            <span class="char-avatar is-letter is-muted">?</span>
            <span class="char-name">{{ t("其他") }}</span>
            <span class="char-count">{{ gallery.other.count }} {{ t("个 Mod") }}</span>
          </button>
        </div>
      </div>
      <!-- ② 点进去之后：一条明确的回头路 + 这个角色的 Mod（同一张卡片里） -->
      <div v-if="characterView && character" class="back-bar">
        <button class="back-bar-btn" @click="backToCharacters">← {{ t("返回角色列表") }}</button>
        <span class="back-bar-hint">
          {{ t("下面是") }} {{ t(character) }} {{ t("的 Mod，操作和列表一样。") }}
        </span>
      </div>
      <!-- ③ 全量列表 / 某个角色的 Mod（内容按过滤条件走，渲染完全复用）-->
      <div v-if="!characterView || character">
      <!-- ★ **"还没读到" ≠ "库里没有"**（用户 2026-10-07：「我要一进去就能出，要是要等待，
           就显示加载页面」）。首屏那一下 `get_state()` 可能还没回来（首次要扫库 +
           逐个 Mod 补修复状态），以前这里直接显示"还没有发现 Mod" ⇒ 看着像库是空的、
           过一会儿又自己冒出来。现在先给加载态。 -->
      <div v-if="!store.ready" class="empty-state">
        <Library :size="30" class="empty-icon" />
        <div class="empty-title">{{ t("正在读取 Mod 库…") }}</div>
        <div>{{ t("读完后会自动出现。") }}</div>
      </div>
      <div v-else-if="!groups.length" class="empty-state">
        <Library :size="30" class="empty-icon" />
        <!-- 两种/三种情况必须说清楚：搜索没匹配 / 某角色暂无 Mod / 库里真的没有 -->
        <div class="empty-title">{{ keyword ? t("没有匹配的 Mod") : (characterView && character ? t("该角色还没有 Mod") : t("还没有发现 Mod")) }}</div>
        <template v-if="keyword">
          <div>{{ t("当前搜索「") }}{{ keyword }}{{ t("」没有结果，换关键词或清空。") }}</div>
        </template>
        <template v-else-if="characterView && character">
          <div>{{ t("「") }}{{ t(character) }}{{ t("」目前还没有归属的服装 Mod，可拖入压缩包或从「其他」改归属。") }}</div>
        </template>
        <template v-else>
          <div>{{ t("拖入压缩包即可导入，也可粘贴网址。") }}</div>
          <div>{{ t("已经放进 Mod 库的，点「重新扫描」。") }}</div>
        </template>
      </div>
      <div v-else class="mt-3 flex flex-col gap-4">
        <div v-for="g in groups" :key="g.name" class="group-box">
          <div class="group-head">
            <span>{{ t(g.name) }}</span>
            <span class="group-meta">{{ g.mods.length }} {{ t("个 Mod") }} · {{ t("已启用") }} {{ g.enabled }}</span>
          </div>
          <div class="group-body">
            <ModCard
              v-for="m in g.mods"
              :key="m.id"
              :mod="m"
              :cover="covers[m.id] || ''"
              :selected="selected.has(String(m.id))"
              @toggle="toggleMod(m)"
              @menu="openMenu(m, $event)"
              @menu-away="scheduleMenuClose()"
              @assign="menuAct('assign', m)"
            />
          </div>
        </div>
      </div>
      </div>
    </Card>

    <CharacterAssignDialog ref="assignRef" />
    <!-- 2026-10-07：「mod 下载」卡片搬到「下载」页了（用户原话：「服装mod、辅助mod下面的
         **mod下载卡片挪到下载页**」）—— 发起下载与看进度现在都在同一页。 -->

    <!-- 就地菜单（浮层，点空白处关闭）：定位在页面算（按钮矩形 + 实测尺寸） -->
    <div v-if="menu" class="menu-backdrop" @click="closeMenu" @mouseenter="scheduleMenuClose()"></div>
    <ItemMenu
      v-if="menu"
      :ref="(el) => setMenuElement(el)"
      :menu="menu"
      @act="(name) => menuAct(name)"
      @close="closeMenu()"
      @hover-in="cancelMenuClose()"
      @hover-out="scheduleMenuClose()"
    />
  </div>
</template>
