// SPDX-License-Identifier: AGPL-3.0-only
import { createApp } from "vue";
import OverlayApp from "./OverlayApp.vue";
import "../styles/tokens.css";
import "../styles/base.css";
import "../styles/components.css";
// 面板自己的页面底色（非 scoped）：上面的基础层给 body 上了不透明底色，会把圆角吃掉。
// 顺序必须在最后 —— 它靠 !important 覆盖 body 规则。
import "./base.css";

// 首屏主题：面板要跟随管理器（用户 2026-11-29：「页面主题色那些要跟随管理器」）。
// 后端值要等 bootstrap 才到，这里先用主界面写在 localStorage 的同一份主题，
// 避免"深色闪一下再变浅色"。
try {
  const base = localStorage.getItem("mc-theme") || "light";
  const accent = localStorage.getItem("mc-theme-accent") || "blue";
  document.documentElement.setAttribute("data-theme", base === "dark" ? "dark" : "light");
  document.documentElement.setAttribute("data-theme-accent", accent);
} catch (e) { /* 隐私模式忽略 */ }

createApp(OverlayApp).mount("#app");
