<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<div align="center">

<h1>EndfieldModController</h1>

<p>An all-in-one mod manager for <b>Arknights: Endfield</b> — outfit mods, physics, posing / MMD playback and
store downloads, all set up by one "One-click Launch" with the runtime installed from scratch.</p>

<p>
  <a href="https://www.python.org/"><img alt="Python 3" src="https://img.shields.io/badge/Python-3-3776AB?logo=python&amp;logoColor=white"></a>
  <a href="https://learn.microsoft.com/windows/"><img alt="Windows 10 / 11" src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?logo=windows&amp;logoColor=white"></a>
  <a href="https://github.com/jing-hy/EndfieldModController/releases"><img alt="Latest release" src="https://img.shields.io/github/v/release/jing-hy/EndfieldModController?label=Release&amp;color=f0b429&amp;logo=github"></a>
  <a href="LICENSE"><img alt="AGPL-3.0-only license" src="https://img.shields.io/github/license/jing-hy/EndfieldModController?label=License&amp;color=3DA639"></a>
</p>

<p>Windows desktop app, single exe. Current version <b>1.7.5</b> — <a href="https://github.com/jing-hy/EndfieldModController/releases">download the latest release</a></p>

<p>🌐 <a href="README.md">中文</a> | English</p>

<p>📖 <a href="docs/README.en.md">Detailed docs</a>　·　❓ <a href="docs/FAQ.en.md">FAQ</a>　·　🆕 <a href="RELEASE_NOTES.md">Release notes</a>　·　🛠 <a href="CONTRIBUTING.md">Contributor guide</a></p>

</div>

---

## What it does

- **One-click Launch** (Launch page): completes the runtime, runs self-checks and starts the injector, fetching whatever is missing; the same page holds the injection switches, diagnostics and the log.
- **Outfit Mods**: drop an archive to import, with automatic character detection and one mod per character to avoid crashes; ticking saves, and it takes effect on the next launch. Character view is one switch away.
- **Assist Mods**: wallpapers, hidden UI and shared prerequisites — mods that are not bound to a character get their own page.
- **Store & downloads**: browse GameBanana, search and download in one click, imported automatically; all progress lives on the Downloads page.
- **Dependencies**: component status and one-click completion.
- **In-game panel**: press `Ctrl+Alt+F9` in game and pick a mod's slot directly.
- **Crashes & cleanup**: crashes are attributed; third-party injections in the game folder are backed up before being moved away, restorable with one click.

## Two editions

Both editions look and work the same — outfit swapping, physics, posing, the store and the in-game panel. **Universal adds the ReShade quality chain and DLSS5 neural rendering**, and with them a "First-person view" switch; in Lite the Poser page gives you the same look.

- Outfits / posing / the store → **Lite** `EndfieldModController-Lite.exe`, no ReShade: never downloaded or injected;
- You also want the ReShade chain or DLSS5, your GPU can take it and you accept the risk → **Universal** `EndfieldModController.exe`.

> DLSS5 and ReShade are no longer separately adapted or maintained (higher risk with the game, higher hardware requirements — DLSS5 needs RTX 20 series or newer) and are not guaranteed to keep working in future versions.

Both editions share one data root (`config.json` / `runtime\` / `library\`); keep both exes in the same folder and swap freely.

## Getting started

1. Download the exe from [Releases](https://github.com/jing-hy/EndfieldModController/releases) and put it in a **normal writable folder** (not `Program Files`, not a temp folder).
2. Double-click it (it asks for admin rights) and click **One-click Launch**; if it asks you to click again, do so.
3. Language, paths, download lines and the rest live under the gear at the bottom-left (**Settings**).

## License & disclaimer

This project only distributes and orchestrates components without modifying their sources; copyright stays with their authors (full list in the [detailed docs](docs/README.en.md)). The project itself is **AGPL-3.0-only** (see [LICENSE](LICENSE)).

Not an official tool; not affiliated with Hypergryph. Using mods may violate the game's terms of service — you take the risk. Only injection files in the game folder are touched, always with a backup and one-click restore; the game itself, assets and saves are never modified.

## Feedback

Settings → Maintenance → "Export diagnostics" bundles logs and device info. Report via [Issues](https://github.com/jing-hy/EndfieldModController/issues) or the QQ group **1045239747** (verification answer `jing_hy`), with the symptoms.
