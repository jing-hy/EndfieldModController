<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 依赖页：组件状态 + 补齐入口。
//
// 分工：本文件只装配模板（吃属性、发事件）；判断在 `domain/deps`，编排在 `viewmodels/useDeps`。
// 下载进度 / 速度 / 日志**不在这一页**（整体归「下载」页，两个真相会打架）。
//
// 模板照设计稿 `design-ref/pages/deps/preview.html`：操作条 → 摘要三格 → 组件状态卡 → 被引用依赖名卡。
// 页面级样式在 `styles/pages/deps.css`（设计稿 components.css 整份搬入），这里不再叠 scoped 视觉。
import { t } from "../lib/i18n.js";
import { store } from "../store.js";
import { PackageCheck, TriangleAlert } from "lucide-vue-next";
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
  <div data-page="deps">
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
    <div class="card">
      <div class="card-head">
        {{ t("组件状态") }}
        <!-- 后端依赖任务在跑时，如实给出**阶段百分比**（不是进度条，也不重复「下载」页的
             逐字节进度）：本页是「检查并补齐」的就地反馈，干等一个字最像卡死。 -->
        <span :class="['card-badge', { 'card-badge--accent': busy || running }]">
          {{ running ? `${headline} ${percent}%` : headline }}
        </span>
      </div>
      <div class="card-body" style="padding: 0">
        <!-- 出错优先于加载：读失败时要能重试，而不是一直显示"正在读取…" -->
        <div v-if="loadError" class="empty-state">
          <TriangleAlert :size="30" class="empty-icon" style="color: var(--danger); opacity: 1" />
          <div class="empty-title">{{ t("读取组件状态失败") }}</div>
          <div class="empty-desc">{{ loadError }}</div>
          <button type="button" class="btn btn-secondary btn-sm" @click="refresh">{{ t("重试") }}</button>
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
          <button type="button" class="btn btn-secondary btn-sm" @click="refresh">{{ t("重新扫描") }}</button>
        </div>

        <template v-else>
          <DepRow
            v-for="item in components"
            :key="item.key"
            :component="item"
            :busy="busy || running"
            @update="updateComponent"
            @variant="installVariant"
          />
        </template>
      </div>
    </div>

    <!-- ④ 被引用的依赖名（别的组件声明的前置） -->
    <div v-if="required.length" class="card">
      <div class="card-head">{{ t("被引用的依赖名") }}</div>
      <div class="card-body">
        <div class="dep-ref-row">
          <span v-for="name in required" :key="name" class="badge badge-muted">{{ name }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<style src="../styles/pages/deps.css"></style>
