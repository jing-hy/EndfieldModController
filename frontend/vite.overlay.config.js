// SPDX-License-Identifier: AGPL-3.0-only
// 覆盖层窗口的独立构建：单文件产物 web/dist/overlay/overlay.html。
//
// 为什么不并进主构建：主构建用 viteSingleFile 且是单入口（index.html），
// 多入口会让"一个 html 内联全部资源"的假设失效；覆盖层单独一份配置，两边互不影响。

import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";
import { viteSingleFile } from "vite-plugin-singlefile";

export default defineConfig({
  plugins: [vue(), viteSingleFile()],
  base: "./",
  build: {
    outDir: "../web/dist/overlay",
    emptyOutDir: true,
    target: "es2019",
    cssCodeSplit: false,
    assetsInlineLimit: 100000000,
    rollupOptions: {
      input: "overlay.html",
      output: {
        format: "iife",
        inlineDynamicImports: true,
      },
    },
  },
});
