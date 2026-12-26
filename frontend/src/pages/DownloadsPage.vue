<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 下载页（旧 #tab-downloads）：**唯一**看下载进度的地方 —— Mod 队列 + 依赖/组件任务 +
// 角色立绘 + 官方文件修复都在这里。
//
// 这一页只装配：模板、属性、事件。判断在 domain/downloads（纯函数），
// 编排（轮询 / 控制动作 / 从别的页送来的标志 / 弹窗）在 viewmodels/useDownloads。
//
// 两条设计约束（都是踩过坑之后定的，改之前先读）：
// ① 数据只来自后端快照 downloads_snapshot —— 前端不自己累积日志（否则切走再回来日志就空了）；
// ② 进度一律字节口径优先（项数口径下 138 MB 资产包只算 1 项，进度条会长时间不动）。
import { t } from "../lib/i18n.js";
import Card from "../components/ui/Card.vue";
import ModDownloadCard from "../components/ModDownloadCard.vue";
import DownloadSummaryCard from "../components/downloads/DownloadSummaryCard.vue";
import QueueCard from "../components/downloads/QueueCard.vue";
import TaskProgressCard from "../components/downloads/TaskProgressCard.vue";
import OfficialRepairCard from "../components/downloads/OfficialRepairCard.vue";
import DownloadedCard from "../components/downloads/DownloadedCard.vue";
import DepsTaskCard from "../components/downloads/DepsTaskCard.vue";
import { useDownloads } from "../viewmodels/useDownloads";

const {
  // 输入（粘贴网址下载）
  draft, starting, setDraft, submit, openDir, openPath,
  // 汇总
  summaryState, summaryBadge, summaryCells, errorMessage, retry,
  // Mod 队列
  hasQueue, modTask, pendingItems, stalls, controlBusy, control, queueAllDone,
  // 已下载
  hasDone, doneItems,
  // 角色立绘
  avatarTask, avatarDone, avatars,
  // 官方文件修复
  officialTask, official, officialRows, officialPercent, officialText, officialBadge,
  officialCanRetry, cancelOfficialRepair, retryOfficialRepair,
  // 依赖 / 组件
  depTask, depPercent, depText, depBadge, logEntries,
  // 空态
  nothing,
} = useDownloads();
</script>

<template>
  <!-- 粘网址下载（用户 2026-10-07：从「服装 Mod / 辅助 Mod」页搬到这里）。
       卡片 id 仍是 mod-download-box —— 它是这条路的功能标识，别改。 -->
    <ModDownloadCard
      :value="draft"
      :busy="starting"
      @update:value="setDraft"
      @submit="submit"
      @open-dir="openDir"
    />

    <!-- 汇总：现在到底有没有在下载、多快、队列里几件 -->
    <DownloadSummaryCard
      :state="summaryState"
      :badge="summaryBadge"
      :cells="summaryCells"
      :error-message="errorMessage"
      @open-dir="openDir"
      @retry="retry"
    />

    <!-- Mod 下载队列（有内容才画：干过活的记录哪怕已结束也留着，方便回看结果） -->
    <QueueCard
      v-if="hasQueue"
      :task="modTask"
      :pending="pendingItems"
      :stalls="stalls"
      :busy-action="controlBusy"
      :all-done="queueAllDone"
      @control="control"
    />

    <!-- 角色立绘下载（进行中显示进度；完成后自动归入下方「已下载」） -->
    <TaskProgressCard
      v-if="avatarTask && !avatarDone"
      :title="t('角色立绘')"
      :badge="avatars.text"
      :message="avatarTask.message"
      :percent="avatars.percent"
      :text="''"
    />

    <!-- 官方文件修复（还原游戏本体后，与官方大小不一致的文件从这里补回） -->
    <OfficialRepairCard
      v-if="officialTask"
      :title="t('官方文件修复')"
      :badge="officialBadge"
      :message="officialTask.message"
      :warning="official.remaining.length > 0"
      :percent="officialPercent"
      :text="officialText"
      :rows="officialRows"
      :remaining="official.remaining"
      :running="Boolean(officialTask.running)"
      :can-retry="officialCanRetry"
      @cancel="cancelOfficialRepair"
      @retry="retryOfficialRepair"
    />

    <!-- 已下载：本次运行里下完并入库的（重启后清空；单独一张卡，用户 2026-11-28 要求） -->
    <DownloadedCard v-if="hasDone" :items="doneItems" @open-path="openPath" />

    <!-- 依赖 / 组件下载（含自更新）：没有暂停语义，所以不给按钮 -->
    <DepsTaskCard
      v-if="depTask"
      :title="t('依赖 / 组件')"
      :badge="depBadge"
      :message="depTask.message"
      :percent="depPercent"
      :text="depText"
      :entries="logEntries"
      :chunks="depTask.chunks || []"
    />

    <!-- 空态：说清"这里会出现什么"，而不是一片空白 -->
    <Card v-if="nothing" :title="t('还没有下载任务')">
      <div class="empty-state">
        <svg width="40" height="40" fill="none" stroke="currentColor" stroke-width="1.2" viewBox="0 0 24 24" style="opacity:.4;color:var(--text-muted)"><path d="M12 3v12m-5-5l5 5 5-5M4 21h16"/></svg>
        <div class="empty-title">{{ t("还没有下载任务") }}</div>
        <div class="empty-desc">
          {{ t("粘贴网址或点「下载」，任务都会出现在这里。") }}
          {{ t("一键启动补齐的组件也在这儿。") }}
        </div>
        <div class="empty-desc">
          {{ t("后台下载，切页不中断，可随时追加。") }}
        </div>
      </div>
    </Card>
</template>

<!-- 本页样式 = 设计稿 components.css 整份搬入（styles/pages/downloads.css） -->
<style src="../styles/pages/downloads.css"></style>