<script setup>
// 说明：由左栏底部的「说明」打开，同一浮窗内切换、左上角可返回。
// 内容按版本分支：完整版讲三件套，轻量版只讲换装 / 插件，并说明两版怎么切换。
//
// 结构照设计稿 settings/preview.html 的「说明页」那一段：一张卡 = 一个 .about-card。
// 文案口径（2026-12-12 #64）：只写"怎么做"和"要注意什么"，删掉 dll 名 / 注入链路 /
// staging 原理这类实现细节 —— 那些属于日志与开发文档，不属于用户说明书。
import { computed } from "vue";
import { store } from "../store.js";
import { t } from "../lib/i18n.js";
import { showToast } from "../lib/dialog.js";
import Btn from "../components/ui/Btn.vue";

const AI_PROMPT = "我在使用终末地 Mod 管理器，请你先读 https://github.com/jing-hy/EndfieldModController/blob/main/AGENTS.md ，再按它排查；需要时可以问我要程序位置和游戏位置。我的问题是：";
async function copyAiPrompt() {
  const text = t(AI_PROMPT);
  try {
    await navigator.clipboard.writeText(text);
    showToast(t("已复制提示词"), "success");
  } catch {
    showToast(t("复制失败，请手动选中复制"), "warn");
  }
}

const REPO = "https://github.com/jing-hy/EndfieldModController";
const repo = computed(() => store.state.repo_url || REPO);
const issues = computed(() => store.state.issues_url || REPO + "/issues");
const releases = computed(() => store.state.releases_url || REPO + "/releases");
const isLite = computed(() => ((store.state && store.state.edition) || "full") === "lite");
</script>
<template>
  <div class="text-muted text-xs" style="line-height: 1.6; margin-bottom: var(--sp-3)">
    {{ t("本程序做什么、进游戏怎么用、出问题去哪反馈。每一项开关的说明在「设置」里。") }}
  </div>

  <div v-if="!isLite" class="about-card">
    <h3>{{ t('当前路线：三件套') }}</h3>
    <ul>
      <li>{{ t("DLSS5、第一人称与服装 Mod 由同一套底座承载，底座随程序内置。") }}</li>
      <li>{{ t("注入交给 XXMI 完成，游戏目录里不额外放文件。") }}</li>
      <li>{{ t("启动页的「禁用 ReShade 注入」开关：开 = 清走注入更安全，关 = DLSS5 与第一人称可用。") }}</li>
    </ul>
  </div>

  <div v-else class="about-card">
    <h3>{{ t('轻量版：只保留换装与插件') }}</h3>
    <ul>
      <li>{{ t("不含 ReShade / DLSS5 / 第一人称，相关开关与路径不显示。") }}</li>
      <li>{{ t("游戏目录里已有的 ReShade 残留会在启动时移走（有备份）。") }}</li>
      <li>{{ t("想用 DLSS5 / 第一人称，换回完整版 exe 即可。") }}</li>
    </ul>
  </div>

  <div v-if="!isLite" class="about-card">
    <h3>{{ t('进游戏后') }}</h3>
    <ul>
      <li>{{ t("按") }} <kbd>Home</kbd> {{ t("打开 ReShade：插件页里应有 DLSS5 与 Endfield Enhancer。") }}</li>
      <li>{{ t("DLSS5：勾「启用 DLSS 神经渲染」与「启用超分」。") }}</li>
      <li>{{ t("第一人称：Camera Controls 打开，战斗时不强制第三人称。") }}</li>
      <li>{{ t("快捷键：") }}<kbd>F6</kbd> {{ t("神经渲染、") }}<kbd>F11</kbd> {{ t("Mod 显示、") }}<kbd>F1</kbd> {{ t("第一人称、") }}<kbd>F12</kbd> {{ t("帮助。") }}</li>
    </ul>
  </div>

  <div class="about-card">
    <h3>{{ t('Endfield Poser（摆姿 / 可选）') }}</h3>
    <ul>
      <li>{{ t("上游") }} <a href="https://github.com/OedoSoldier/Endfield-Poser" target="_blank" rel="noopener">OedoSoldier/Endfield-Poser</a>{{ t("，二进制不随包分发。") }}</li>
      <li>{{ t("用启动页的「打开摆姿页（Poser）」打开，游戏要在运行中。") }}</li>
      <li>{{ t("快捷键：") }}<kbd>L</kbd> {{ t("面板、") }}<kbd>P</kbd> {{ t("冻结、") }}<kbd>Alt</kbd> {{ t("光标、") }}<kbd>Ctrl</kbd>+<kbd>F5</kbd>–<kbd>F8</kbd> {{ t("播放控制。") }}</li>
      <li>{{ t("关掉只把插件改名，随时能开回来。") }}</li>
    </ul>
  </div>

  <div class="about-card">
    <h3>{{ t('EFF（Endfield Framework）') }}</h3>
    <ul>
      <li>{{ t("上游") }} <a href="https://github.com/ssice-a/EFF" target="_blank" rel="noopener">ssice-a/EFF</a>{{ t("（AGPL-3.0），二进制不随包分发。") }}</li>
      <li>{{ t("部分 Mod 依赖 EFF 启动；开启后在游戏目录加载 EFF 类 Mod。") }}</li>
      <li>{{ t("快捷键：") }}<kbd>Ins</kbd> {{ t("控制面板、") }}<kbd>F10</kbd> {{ t("重载、") }}<kbd>F11</kbd> {{ t("临时隐藏全部 Mod。") }}</li>
      <li>{{ t("关掉仅停用框架，你的配置与 Mod 仍保留。") }}</li>
    </ul>
  </div>

  <div class="about-card">
    <h3>{{ t('注意') }}</h3>
    <ul>
      <li>{{ t("游戏目录里别的工具留下的插件可在「设置 → 维护 → 还原游戏本体」中一并备份移走。") }}</li>
    </ul>
    <div class="about-warning-block">
      <b>{{ t("Mod 有 ToS / 账号风险") }}</b>：{{ t("显卡压力也比单开大，请自行判断是否使用。") }}
    </div>
  </div>

  <div v-if="!isLite" class="about-card">
    <h3>{{ t('致谢') }}</h3>
    <ul>
      <li><b>{{ t("第一人称插件（Endfield Enhancer）") }}</b>{{ t("由 B 站 UP 主 Hirahido 制作，感谢授权。") }}</li>
      <li>{{ t("其余第三方组件版权归各自作者，见 README。") }}</li>
    </ul>
  </div>

  <div class="about-card">
    <h3>{{ t('完整版与轻量版怎么切换') }}</h3>
    <ul>
      <li>{{ t("两个 exe 放同一个目录即可切换，配置、Mod 库与备份共用。") }}</li>
      <li>{{ t("两版各自检查更新，互不覆盖。") }}</li>
    </ul>
  </div>

  <div class="about-card">
    <h3>{{ t('反馈与源码') }}</h3>
    <ul>
      <li>{{ t("问题反馈（附现象与诊断包）：") }}<a :href="issues" target="_blank" rel="noopener">{{ issues }}</a></li>
      <li>{{ t("QQ 群：") }}<code>1045239747</code>{{ t("（验证答案 ") }}<code>jing_hy</code>{{ t("）") }}</li>
      <li>{{ t("新版下载：") }}<a :href="releases" target="_blank" rel="noopener">{{ releases }}</a></li>
    </ul>
  </div>

  <div class="about-card">
    <h3>{{ t('也可以让 AI 帮你修') }}</h3>
    <ul>
      <li>{{ t("把下面这段发给 AI，最后一句换成你的问题并附上诊断包：") }}</li>
    </ul>
    <pre class="result-mono">{{ t("我在使用终末地 Mod 管理器，请你先读 https://github.com/jing-hy/EndfieldModController/blob/main/AGENTS.md ，再按它排查；需要时可以问我要程序位置和游戏位置。我的问题是：") }}</pre>
    <div style="margin-top: var(--sp-2)">
      <Btn size="sm" @click="copyAiPrompt">{{ t("复制提示词") }}</Btn>
    </div>
    <div class="text-muted text-xs" style="line-height: 1.75">
      {{ t("确认是程序的问题就提 PR，没账号就在群里发。") }}
    </div>
  </div>
</template>
