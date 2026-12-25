<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 一张 Mod 卡（服装 Mod 列表里的最小单元）：只吃属性、只发事件。
//
// 判据都来自后端：`char_confidence`（不是 confidence）决定黄标要不要出现；
// `duplicate_of` 决定"重复副本"标记；`site_category_root` 决定分类徽章的颜色。
import { ImageOff } from "lucide-vue-next";
import { t } from "../../lib/i18n.js";
import { siteRootLabel } from "../../domain/modlib";
import Switch from "../ui/Switch.vue";

// 默认给空对象：界面要能容忍"数据还没到"（挂载用例也按空 props 渲染一遍）。
const props = defineProps({
  mod: { type: Object, default: () => ({}) },
  cover: { type: String, default: "" },
  selected: { type: Boolean, default: false },
});
const emit = defineEmits(["toggle", "menu", "menu-away", "assign"]);

const needsAssign = () =>
  !props.mod.group || props.mod.char_confidence === "none" || props.mod.char_confidence === "low";
</script>
<template>
  <div :class="['mod-card', { selected }]"
       :aria-pressed="selected ? 'true' : 'false'"
       @click="emit('toggle')">
    <div class="mod-cover">
      <img v-if="cover" :src="cover" alt="" loading="lazy" decoding="async" style="width: 100%; height: 100%; object-fit: cover" />
      <span v-else style="display: flex; flex-direction: column; align-items: center; gap: 4px; color: var(--text-muted)">
        <ImageOff :size="20" />
        <span style="font-size: var(--fs-xs)">{{ t("无封面") }}</span>
      </span>
    </div>
    <div class="mod-info">
      <div class="mod-name" :title="mod.name">{{ mod.name }}</div>
      <div class="mod-status-row">
        <span style="font-size: var(--fs-sm)"
              :style="{ color: selected ? 'var(--accent)' : 'var(--text-muted)' }">
          {{ selected ? t("已启用") : t("未启用") }}
        </span>
        <span v-if="mod.requires_eff" class="badge badge-accent"
              :title="t('该 Mod 依赖 EFF 框架，需开启「EFF 资源替换框架」才能生效。')">
          {{ t("需要 EFF") }}
        </span>
        <span v-if="mod.site_category_root"
              :class="['badge', mod.site_category_root === 'Skins' ? 'badge-accent' : 'badge-muted']"
              :title="`${t('分类：')}${mod.site_category}`"
              style="max-width: 96px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap">
          {{ t(siteRootLabel(mod.site_category_root)) }}
        </span>
      </div>
      <span v-if="needsAssign()" class="badge badge-cond" @click.stop="emit('assign')"
            :title="t('角色没认出，点这里选一个。')">
        {{ t("未识别 · 选角色") }}
      </span>
      <span v-else-if="mod.kind === 'unknown'" class="badge badge-cond" @click.stop="emit('assign')"
            :title="t('认不出类型，点这里指定角色。')">
        {{ t("类型待确认") }}
      </span>
      <span v-if="mod.duplicate_of" class="mod-dup"
            :title="`${t('与「')}${mod.duplicate_of}${t('」内容相同，重复副本。')}`">⚠ {{ t("重复") }}</span>
      <div class="mod-footer">
        <Switch :model-value="selected" @update:model-value="emit('toggle')" />
        <button class="btn btn-ghost btn-mini"
                :title="t('更多（角色 / 重命名 / 预览图 / 移出库）')"
                @mouseenter="emit('menu', $event)" @click="emit('menu', $event)"
                @mouseleave="emit('menu-away')">⋯</button>
      </div>
    </div>
  </div>
</template>
