<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 启动页（旧 #tab-launch）：一键启动 + 注入开关 + 诊断工具 + 运行日志。
//
// 这一层只装配：吃 `viewmodels/useLaunch` 的属性、把事件转发回去。
// 判断在 `domain/launch.ts`（开关锁 / 按钮布局 / 状态行 / 日志行着色 / 预警取值），
// 编排与副作用（门禁顺序、轮询、弹窗、跳页）在 `viewmodels/useLaunch.ts`。
//
// 视觉与结构照 design-ref/pages/launch/preview.html：样式整份搬进
// `styles/pages/launch.css`（选择器带 [data-page="launch"] 前缀，根节点带这个属性）。
//
// ⚠️ 锚点不许改名：`#oneclick-launch-btn`（新手引导第三步的高亮落点）、`#hot-reload-btn`，
//    以及 `role=switch` 的开关（用例按它找元素）。
import { useLaunch } from "../viewmodels/useLaunch";
import LaunchControlCard from "../components/launch/LaunchControlCard.vue";
import InjectionSwitchCard from "../components/launch/InjectionSwitchCard.vue";
import LaunchToolsCard from "../components/launch/LaunchToolsCard.vue";
import LaunchLogCard from "../components/launch/LaunchLogCard.vue";

const {
  running, hotReloading, stage, status, layout, renderNotice,
  switchRows, logText, logBadge,
  oneClick, hotReload, toggleSwitch, checkIntegrity, clearLaunchLog, run,
} = useLaunch();
</script>

<template>
  <div class="space-y-4" data-page="launch">
    <!-- ① 启动控制：主操作唯一且第一眼可见（游戏在跑时右侧多一个「热重载」） -->
    <LaunchControlCard
      :status="status"
      :layout="layout"
      :running="running"
      :hot-reloading="hotReloading"
      :stage="stage"
      @launch="oneClick"
      @hot-reload="hotReload"
    />

    <!-- ② 注入开关：8 行（轻量版 5 行），总闸在最上面且明显区别于其它行 -->
    <InjectionSwitchCard :rows="switchRows" @toggle="toggleSwitch" />

    <!-- ③ 诊断与工具：4 个次操作 + 上次启动的渲染 API -->
    <LaunchToolsCard
      :notice="renderNotice"
      @run="(method) => run(method)"
      @integrity="checkIntegrity"
    />

    <!-- ④ 运行日志（主角）：等宽、低对比底、按行着色、贴底才自动跟随 -->
    <LaunchLogCard :text="logText" :badge="logBadge" @clear="clearLaunchLog" />
  </div>
</template>

<style src="../styles/pages/launch.css"></style>
