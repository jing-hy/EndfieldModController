// SPDX-License-Identifier: AGPL-3.0-only
// 前端单元/组件测试（2026-12-06 起）：把"源码里有没有这行字"换成"渲染/调用有没有这个结果"。
//
// 与 vite.config.js 分开：构建产物是单文件 iife（给 pywebview 加载），测试要的是 jsdom + ESM，
// 两套目标不能混在同一个 config 里（viteSingleFile 会把测试也打包成单文件）。
import { defineConfig } from "vitest/config";
import vue from "@vitejs/plugin-vue";

export default defineConfig({
  plugins: [vue()],
  define: {
    __UI_DEMO__: "false",
  },
  test: {
    environment: "jsdom",
    include: ["tests/**/*.test.{js,ts}"],
    setupFiles: ["tests/setup.js"],
    restoreMocks: true,
    clearMocks: true,
  },
});
