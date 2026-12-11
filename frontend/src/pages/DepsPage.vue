<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 依赖页：组件状态 + 补齐入口。
//
// 分工：本文件只装配模板（吃属性、发事件）；判断在 `domain/deps`，编排在 `viewmodels/useDeps`。
// 下载进度 / 速度 / 日志**不在这一页**（整体归「下载」页，两个真相会打架）。
import { t } from "../lib/i18n.js";
import { store } from "../store.js";
import { PackageCheck, TriangleAlert } from "lucide-vue-next";
import Badge from "../components/ui/Badge.vue";
import Btn from "../components/ui/Btn.vue";
import Card from "../components/ui/Card.vue";
import DepsToolbar from "../components/deps/DepsToolbar.vue";
import DepSummaryTiles from "../components/deps/DepSummaryTiles.vue";
import DepRow from "../components/deps/DepRow.vue";
import { useDeps } from "../viewmodels/useDeps";

const {
  components, required, summary, downloading, headline, busy, running, loadError, percent,
  refresh, goDownloads, startDownloadAll, checkAndComplete, dryRunCheck,
  importDepsBundle, installVariant, updateComponent,
} = useDeps();
</script>

<template>
  <div class="deps-page">
    <!-- ① 操作条：主操作只有一个（下载并补齐组件），其余全次按钮 -->
    <DepsToolbar
      :busy="busy"
      :running="running"
      @rescan="refresh"
      @check="checkAndComplete"
      @dryrun="dryRunCheck"
      @start="startDownloadAll"
      @import-bundle="importDepsBundle"
      @downloads="goDownloads"
    />

    <!-- ② 状态摘要三格（第三格 = 去「下载」页的入口） -->
    <DepSummaryTiles
      :ok="summary.ready"
      :missing="summary.missing"
      :downloading="downloading"
      @navigate="goDownloads"
    />

    <!-- ③ 组件状态卡：加载 / 出错 / 空 / 列表 四态都在同一张卡里切换，不新开卡 -->
    <Card :title="t('组件状态')">
      <template #badge>
        <!-- 后端依赖任务在跑时，如实给出**阶段百分比**（不是进度条，也不重复「下载」页的
             逐字节进度）：本页是「检查并补齐」的就地反馈，干等一个字最像卡死。 -->
        <span class="card-badge">
          {{ running ? `${headline} ${percent}%` : headline }}
        </span>
      </template>

      <!-- 出错优先于加载：读失败时要能重试，而不是一直显示"正在读取…" -->
      <div v-if="loadError" class="empty-state">
        <TriangleAlert :size="30" class="empty-icon" style="color: var(--danger); opacity: 1" />
        <div class="empty-title">{{ t("读取组件状态失败") }}</div>
        <div class="empty-desc">{{ loadError }}</div>
        <Btn size="sm" @click="refresh">{{ t("重试") }}</Btn>
      </div>

      <div v-else-if="!store.ready" class="empty-state">
        <PackageCheck :size="30" class="empty-icon" />
        <div class="empty-title">{{ t("正在读取组件状态…") }}</div>
        <div class="empty-desc">{{ t("读完后列表会自动出现（首次启动要扫一遍库）。") }}</div>
      </div>

      <div v-else-if="!components.length" class="empty-state">
        <PackageCheck :size="30" class="empty-icon" />
        <div class="empty-title">{{ t("没有需要检查的组件") }}</div>
        <div class="empty-desc">{{ t("点「重新扫描」重读一次；组件清单来自程序的依赖报告。") }}</div>
        <Btn size="sm" @click="refresh">{{ t("重新扫描") }}</Btn>
      </div>

      <div v-else class="dep-list">
        <DepRow
          v-for="item in components"
          :key="item.key"
          :component="item"
          :busy="busy || running"
          @update="updateComponent"
          @variant="installVariant"
        />
      </div>
    </Card>

    <!-- ④ 被引用的依赖名（别的组件声明的前置） -->
    <Card v-if="required.length" :title="t('被引用的依赖名')">
      <div class="dep-required">
        <Badge v-for="name in required" :key="name" tone="muted">{{ name }}</Badge>
      </div>
    </Card>
  </div>
</template>

<style scoped>
.deps-page {
  display: flex;
  flex-direction: column;
  gap: var(--sp-4);
}

.dep-list {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.dep-required {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-1);
}
</style>
