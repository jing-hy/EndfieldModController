// SPDX-License-Identifier: AGPL-3.0-only
// 前端静态检查：**已迁移到 TypeScript 的目录** + `.vue` 的 `<script>` 块。
// （旧 JS 仍不纳入，避免一次性红；模板与 `<style>` 的颜色守护走 Python 那条：
//   tests/architecture/test_frontend_style_scope.py）
//
// 三条项目规矩写在这里，别靠 code review 记：
//   ① 颜色只能来自令牌（代码里不许写 #hex / rgb() / rgba() / hsl()）；
//   ② 视图与视图模型不许直接碰端口实现（只能经组合根 bridge/index）；
//   ③ 领域层是纯函数（不许 import vue，也不许 import 任何视图/端口）。
import js from "@eslint/js";
import globals from "globals";
import tseslint from "typescript-eslint";
import vueParser from "vue-eslint-parser";

const MIGRATED = ["src/lib/bridge/**/*.ts", "src/domain/**/*.ts", "src/viewmodels/**/*.ts", "tests/**/*.ts"];

// 写死颜色的三种写法：#hex、rgb()/rgba()、hsl()/hsla()（颜色必须来自 var(--…)）
const COLOR_RULES = [
  "error",
  {
    selector: "Literal[value=/#[0-9a-fA-F]{3,8}\\b/]",
    message: "颜色必须来自令牌（var(--…)）：代码里不许写 #hex。",
  },
  {
    selector: "TemplateElement[value.raw=/#[0-9a-fA-F]{3,8}\\b/]",
    message: "颜色必须来自令牌（var(--…)）：代码里不许写 #hex。",
  },
  {
    selector: "Literal[value=/^\\s*rgba?\\(|^\\s*hsla?\\(/]",
    message: "颜色必须来自令牌（var(--…)）：代码里不许写 rgb()/rgba()/hsl() 字面量。",
  },
  {
    selector: "TemplateElement[value.raw=/rgba?\\(|hsla?\\(/]",
    message: "颜色必须来自令牌（var(--…)）：代码里不许写 rgb()/rgba()/hsl() 字面量。",
  },
];

export default tseslint.config(
  {
    ignores: [
      "node_modules/**",
      "../web/dist/**",
      "src/**/*.js",
      "src/lib/bridge/types.gen.ts",
      // 旧用例是 JS，迁移到 TS 之前不纳入（见 docs/dev/前端设计基准.md 的迁移顺序）
      "tests/**/*.js",
    ],
  },
  js.configs.recommended,
  ...tseslint.configs.recommended,
  {
    files: MIGRATED,
    languageOptions: { ecmaVersion: 2022, sourceType: "module", globals: { ...globals.browser } },
    rules: {
      // ① 代码里不许写死颜色值（模板与 CSS 的守护在 tests/architecture/test_frontend_style_scope.py）
      "no-restricted-syntax": COLOR_RULES,
      "@typescript-eslint/no-explicit-any": "warn",
      "@typescript-eslint/no-unused-vars": ["error", { argsIgnorePattern: "^_" }],
    },
  },
  {
    // .vue 只纳入 `<script>` 块（vue-eslint-parser）：模板与 `<style>` 由 Python 守护负责
    // （tests/architecture/test_frontend_style_scope.py —— eslint 解析不到模板里的 style 属性）。
    //
    // 这里**只开颜色这一条**：`.vue` 走的是纯 JS 的 <script setup>，把它套上 TS recommended
    // 会一次冒出 35 条与颜色无关的红（no-unused-vars 的 `catch (e)` / 废弃常量、
    // 不规则空白），那是换个地方制造假红、掩盖真问题。等这些文件迁到 TS 再逐条打开。
    files: ["src/**/*.vue"],
    languageOptions: {
      parser: vueParser,
      ecmaVersion: 2022,
      sourceType: "module",
      globals: { ...globals.browser },
    },
    rules: {
      "no-restricted-syntax": COLOR_RULES,
      "no-unused-vars": "off",
      "@typescript-eslint/no-unused-vars": "off",
      "@typescript-eslint/no-explicit-any": "off",
      "no-irregular-whitespace": "off",
    },
  },
  {
    files: ["src/domain/**/*.ts"],
    rules: {
      // ③ 领域层只做判断：不认识框架、不认识桥接、不认识视图
      "no-restricted-imports": [
        "error",
        {
          patterns: [
            { group: ["vue", "**/lib/**", "**/views/**", "**/viewmodels/**"], message: "领域层必须是纯函数：不许依赖框架、端口与视图。" },
          ],
        },
      ],
    },
  },
  {
    files: ["src/views/**/*.ts", "src/viewmodels/**/*.ts"],
    rules: {
      // ② 视图与视图模型只经组合根拿端口，不许直接 import 实现
      "no-restricted-imports": [
        "error",
        {
          patterns: [
            { group: ["**/lib/bridge/pywebview", "**/lib/bridge/mock", "**/lib/bridge/pywebview.ts", "**/lib/bridge/mock.ts"], message: "端口实现只能由组合根 lib/bridge/index.ts 选择。" },
          ],
        },
      ],
    },
  },
);
