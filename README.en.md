<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<div align="center">

<h1>EndfieldModController</h1>

<p>An all-in-one mod manager for <b>Arknights: Endfield</b> — one click brings <b>outfit mods + physics +
posing / MMD playback + store downloads</b> together, with the runtime installed from scratch and
<b>zero configuration to get started</b>.</p>

<p>
  <a href="https://www.python.org/"><img alt="Python 3" src="https://img.shields.io/badge/Python-3-3776AB?logo=python&amp;logoColor=white"></a>
  <a href="https://learn.microsoft.com/windows/"><img alt="Windows 10 / 11" src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?logo=windows&amp;logoColor=white"></a>
  <a href="https://github.com/jing-hy/EndfieldModController/releases"><img alt="Latest release" src="https://img.shields.io/github/v/release/jing-hy/EndfieldModController?label=Release&amp;color=f0b429&amp;logo=github"></a>
  <a href="LICENSE"><img alt="AGPL-3.0-only license" src="https://img.shields.io/github/license/jing-hy/EndfieldModController?label=License&amp;color=3DA639"></a>
</p>

<p>Windows desktop app, single exe. Current version <b>1.7.5</b> — <a href="https://github.com/jing-hy/EndfieldModController/releases">download the latest release</a></p>

<p>🌐 <a href="README.md">中文</a> | English</p>

<p>📖 Install, pages and troubleshooting → <b><a href="docs/README.en.md">Detailed docs</a></b>　·　❓ FAQ → <b><a href="docs/FAQ.en.md">FAQ</a></b><br>
🆕 What changed in this release → <b><a href="RELEASE_NOTES.md">Release notes</a></b><br>
🛠 Want to work on the code / open a PR → <b><a href="CONTRIBUTING.md">Contributor guide</a></b></p>

</div>

---

## Highlights

- **One "One-click Launch"**: completes the runtime → maintains the injection library → runs self-checks → starts the injector. Missing pieces are fetched automatically, and progress is visible.
- **Outfit mod library**: drop an archive to import, with automatic character detection (Chinese names, nicknames, English codenames, pinyin), one mod per character to avoid crashes, and append-only full backups of newly imported mods.
- **Mod store + downloads**: browse / search GameBanana, see details and download in one click; downloads run in the background, can be appended, and are imported automatically.
- **In-game unified panel**: the manager's own translucent overlay (no ReShade needed, works in both editions) — press `Ctrl+Alt+F9` in game. When several mods fight over the same key, clicking the panel presses the right one.
- **Crash attribution & game-folder cleanup**: crashes are attributed to resource conflicts or other causes; third-party injections in the game folder are backed up before being moved away, and can be restored with one click.

## Which edition?

**Universal = everything in Lite + the ReShade quality chain + DLSS5 neural rendering** — those two are the only functional differences.
(First-person is not a difference: Universal has the switch, and in Lite the **Poser page** gets you the same look.)

| Your case | Pick |
| --- | --- |
| Outfit / jiggle / posing / store downloads (most people) | **Lite** `EndfieldModController-Lite.exe` — no ReShade at all: never downloaded, installed or injected |
| You also want the ReShade quality chain or DLSS5, your GPU can take it and you accept the risk | **Universal** `EndfieldModController.exe` |
| The game crashes on launch, you got an anti-cheat warning, or you want to rule ReShade out first | **Lite** (ReShade leftovers already in the game folder are moved away with backups and can be restored) |

> ⚠️ **DLSS5 and ReShade are no longer separately adapted or maintained**: they carry a higher risk with the
> game and higher hardware requirements (DLSS5 needs RTX 20 series or newer), and **they are not guaranteed to
> keep working in future versions**. On Universal, the "Disable all ReShade injections" master switch stops the
> whole chain (reversible).

Both editions **share one data root** (`config.json` / `runtime\` / `library\`) — keep both exes in the same folder and swap freely; your mod library, backups and download history carry over.

## Getting started

1. Download the exe from [Releases](https://github.com/jing-hy/EndfieldModController/releases): `EndfieldModController.exe` (Universal) or `EndfieldModController-Lite.exe` (Lite).
2. Put it in a **normal writable folder** (not `Program Files`, not a temp folder) and double-click.
3. Click **One-click Launch**. The first run installs the runtime; if it asks you to click again, do so (the injector generates its own config on first run).

Then start the game: in Lite, outfit mods work directly; on Universal you can check whether "successful NR frames" in the ReShade panel is counting up (no guarantee that it still works). A step-by-step tour runs on first launch.

## Day to day

- **Outfit Mods**: drop an archive → tick the cards (one mod per character is automatic). **No "Generate controller" button any more** — the controller is rebuilt on every One-click Launch. Wallpapers / UI / shared prerequisites live on the **Assist Mods** page, with the same controls.
- **Store / downloads**: browse the store or paste URLs; every progress bar lives on the **Downloads** page, running in the background and appendable at any time.
- **Launch**: the big **One-click Launch** button + 8 injection switches (5 in Lite) + the runtime log.
- **Settings** (gear at the bottom-left): General / Appearance / Paths / Downloads / Web service / Maintenance / Debug / About; the language switch (中文 / English) is under General.

## FAQ

Which edition, the panel hotkey not working, mods not taking effect, antivirus eating files, crashes — all in the **[FAQ](docs/FAQ.en.md)**;
for step-by-step repair see "Troubleshooting" in the **[detailed docs](docs/README.en.md)**.

## Third-party components & license

This project only **distributes and orchestrates** components without modifying them: XXMI Launcher / XXMI Libraries / EFMI (MIT), 3DMigoto (MIT), ReShade (BSD-3, Universal only), RenoDX / Endfield Enhancer (MIT), iMMERSE (MIT), SecondaryMotion, Endfield Poser (AGPL-3.0, not shipped in Releases), NVIDIA NGX runtimes and community DLSS NR variants — see the [detailed docs](docs/README.en.md).

This project itself is **AGPL-3.0-only** (see [LICENSE](LICENSE)). Copyright (c) 2026 jing-hy.

## Disclaimer

- Not an official tool; not affiliated with Hypergryph.
- Using mods may violate the game's terms of service — **you take the risk**.
- Only injection files in the game folder are touched, always with a backup and one-click restore; the game itself, assets and saves are never modified.

## Feedback

Settings → Maintenance → "Export diagnostics" bundles logs and device info. Report via [Issues](https://github.com/jing-hy/EndfieldModController/issues) or the QQ group **1045239747** (verification answer `jing_hy`). Please include the **symptoms** (when, what you clicked, what you saw).
