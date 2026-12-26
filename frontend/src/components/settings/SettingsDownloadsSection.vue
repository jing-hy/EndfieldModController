<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 下载：代理 / 加速 / 线路 / GitHub 镜像源 / 线路状况。
// 结构照设计稿 preview.html 的 §4：镜像源是单选列表 .mirror-item（实心点 .mirror-dot），
// 线路状况是 .line-badges 徽章组；读不到镜像表用 .block-warning，加载中是 .mirror-loading。
import { t } from "../../lib/i18n.js";
import Card from "../ui/Card.vue";
import Btn from "../ui/Btn.vue";
import SettingsSection from "./SettingsSection.vue";
import SettingsRowInput from "./SettingsRowInput.vue";
import SettingsRowSelect from "./SettingsRowSelect.vue";
import SettingsRowSwitch from "./SettingsRowSwitch.vue";

defineProps({
  values: { type: Object, default: () => ({}) },
  download: { type: Object, default: () => ({ lines: [], mirrors: [], selected: "", lastLine: "" }) },
  mirrorsRead: { type: Boolean, default: false },
  boostOptions: { type: Array, default: () => [] },
  lineOptions: { type: Array, default: () => [] },
});
const emit = defineEmits(["save", "pick-mirror", "clear-lines"]);

function set(key, value) {
  emit("save", key, value);
}

/** 徽章文案：「线路 — 状态（失败 N 次）」。*/
function lineText(line) {
  // ⚠️ 线路名也是后端给的中文（「直连」等），且失败次数那句话要按语言拼 ——
  //    原来把 "（" / "次" / "）" 直接写在代码里，英文界面下永远冒出全角中文括号
  //    和「次」字（2026-12-13 反馈）。
  const fails = line.fails ? t("（失败 {n} 次）").replace("{n}", String(line.fails)) : "";
  // name 与 status 都是后端/领域层给的中文（「直连」「未测速」…），一律再过一次 t()：
  // 已经是英文的串查不到键会原样返回，所以重复翻译是安全的。
  return t(line.name) + " — " + t(line.status) + fails;
}

/** 镜像源是否选中（设计稿 .mirror-item.selected）*/
function isSelected(name, selected) {
  return name === selected;
}
</script>

<template>
  <SettingsSection id="downloads" :title="t('下载')">
    <Card :title="t('下载与网络')">
      <div style="display: flex; flex-direction: column; gap: var(--sp-3)">
        <SettingsRowInput :label="t('下载代理')" :placeholder="t('留空 = 自动识别系统代理。')" :model-value="String(values.download_proxy ?? '')" @update="(v) => set('download_proxy', v)" />
        <SettingsRowSwitch :label="t('GitHub 镜像站不使用代理')" :hint="t('开启后访问镜像中转站直接走本地网络，避免代理绕路变慢或触发限流。')" :model-value="values.download_mirror_bypass_proxy !== false" @update="(v) => set('download_mirror_bypass_proxy', v)" />
        <SettingsRowSelect :label="t('下载加速')" :options="boostOptions" :auto-option="false" :model-value="String(values.download_boost ?? '')" @update="(v) => set('download_boost', v)" />
        <SettingsRowSelect :label="t('下载线路')" :options="lineOptions" :auto-option="false" :model-value="String(values.download_line ?? '')" @update="(v) => set('download_line', v)" />

        <hr />

        <!-- GitHub 镜像源 -->
        <div>
          <div class="text-muted text-xs" style="margin-bottom: var(--sp-2)">
            {{ t("选「自动」就自己挑快的源。") }}
          </div>
          <div class="mirror-list" role="radiogroup" :aria-label="t('GitHub 镜像源')">
            <button
              v-for="mirror in download.mirrors"
              :key="mirror.name || 'auto'"
              type="button"
              role="radio"
              :aria-checked="String(download.selected === mirror.name)"
              class="mirror-item"
              :class="isSelected(mirror.name, download.selected) ? 'selected' : ''"
              @click="emit('pick-mirror', mirror.name)"
            >
              <span class="mirror-dot" aria-hidden="true"></span>
              <div class="mirror-info">
                <div class="mirror-name">{{ t(mirror.label) }}</div>
                <div v-if="mirror.url" class="mirror-url">{{ mirror.url }}</div>
              </div>
              <span class="mirror-last">{{ mirror.hint }}</span>
            </button>
          </div>
          <!-- 读不到镜像表 = 失败态，必须显眼（灰字容易被当成"这里本来就没东西"）：
               失败给警告色侧边框块，加载中才是安静的一行灰字。 -->
          <div v-if="!download.mirrors.length">
            <div v-if="mirrorsRead" class="block-warning">
              {{ t("读不到镜像源，稍后重试；不影响下载。") }}
            </div>
            <div v-else class="mirror-loading">{{ t("正在读取镜像表…") }}</div>
          </div>
        </div>

        <hr />

        <!-- 线路状况 -->
        <div>
          <div class="text-muted text-xs" style="margin-bottom: var(--sp-1)">{{ t("线路状况") }}</div>
          <div class="text-xs" style="margin-bottom: var(--sp-1)">
            {{ download.lastLine ? t("上次下载：") + download.lastLine : t("（暂无记录，下次下载后显示）") }}
          </div>
          <!-- 线路徽章：已封锁 / 有速度 / 可用 / 未测速（设计稿的四个 .badge-line-* 变体） -->
          <div v-if="download.lines.length" class="line-badges">
            <template v-for="line in download.lines" :key="line.name">
              <span v-if="line.tone === 'danger'" class="badge-line-blocked">{{ lineText(line) }}</span>
              <span v-else-if="line.tone === 'success'" class="badge-line-ok">{{ lineText(line) }}</span>
              <span v-else-if="line.tone === 'warning'" class="badge-line-available">{{ lineText(line) }}</span>
              <span v-else class="badge-line-untested">{{ lineText(line) }}</span>
            </template>
          </div>
          <div v-if="download.lines.length" class="mt-3">
            <Btn size="sm" @click="emit('clear-lines')">{{ t("清除线路") }}</Btn>
          </div>
        </div>
      </div>
    </Card>
  </SettingsSection>
</template>
