<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<div align="center">

<h1>EndfieldModController</h1>

<p><i>✨ An all-in-one mod manager for Arknights: Endfield ✨</i></p>

<p>Outfit swaps, physics, posing and screenshots — without setting up the runtime yourself or installing mods by hand.</p>

<p>
  <a href="https://www.python.org/"><img alt="Python 3" src="https://img.shields.io/badge/Python-3-3776AB?logo=python&amp;logoColor=white"></a>
  <a href="https://learn.microsoft.com/windows/"><img alt="Windows 10 / 11" src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?logo=windows&amp;logoColor=white"></a>
  <a href="https://github.com/jing-hy/EndfieldModController/releases"><img alt="Latest release" src="https://img.shields.io/github/v/release/jing-hy/EndfieldModController?label=Release&amp;color=f0b429&amp;logo=github"></a>
  <a href="LICENSE"><img alt="AGPL-3.0-only license" src="https://img.shields.io/github/license/jing-hy/EndfieldModController?label=License&amp;color=3DA639"></a>
</p>

<p>Single exe · Windows 10 / 11 · Current version <b>1.7.5</b> — <a href="https://github.com/jing-hy/EndfieldModController/releases">download the latest release</a></p>

<p>🌐 <a href="README.md">中文</a> | English</p>

<p>📖 <a href="docs/README.en.md">Detailed docs</a>　·　❓ <a href="docs/FAQ.en.md">FAQ</a>　·　🆕 <a href="RELEASE_NOTES.md">Release notes</a>　·　🛠 <a href="CONTRIBUTING.md">Contributor guide</a></p>

</div>

---

## ✨ What you get

- 👗 **Outfit swaps**: drop a mod archive into the window and you are done. Characters are recognised automatically (Chinese names, community nicknames, English codenames, pinyin), and only one mod per character stays active so two mods never fight over the same assets and crash the game.
- 🌊 **Physics**: add jiggle to a character with one switch, and turn it off whenever you like.
- 🕺 **Posing / MMD**: once Endfield Poser is installed, press `L` in game to pose and play animations — handy for screenshots too.
- 🛒 **Browsing for mods**: GameBanana is built in; click what you like and it downloads, unpacks and files itself into your library.
- 🎛 **Switching in game**: no need to memorise every mod's own hotkey — press `Ctrl+Alt+F9` and click the set you want.
- 🧹 **Crashes are not a dead end**: the app tells you whether a mod conflict is to blame and hands you a crash bundle; if the game folder got cluttered, restore it cleanly in one click.
- 🚀 **No environment setup**: click "One-click Launch" once, missing pieces install themselves, and then you just play.

## 🚀 Getting started

1. Download the exe from [Releases](https://github.com/jing-hy/EndfieldModController/releases) and put it in a **normal writable folder** (not `Program Files`, not a temp folder).
2. Double-click it (it asks for admin rights) and click **One-click Launch**.
3. If it asks you to click again, do so — outfits and posing are then ready in game.

## 🧩 Two editions

Both editions do outfits, physics, posing, the store and the in-game panel. Universal adds the ReShade quality chain and DLSS5 neural rendering (first-person can ride on that too; in Lite the Poser page gives the same look).

- Outfits / posing / the store only → **Lite** `EndfieldModController-Lite.exe`, no ReShade: nothing extra is downloaded or injected;
- You also want the ReShade chain or DLSS5, your GPU can take it (RTX 20 series or newer) and you accept the risk → **Universal** `EndfieldModController.exe`.

> DLSS5 and ReShade are no longer separately adapted or maintained, and are not guaranteed to keep working in future versions.

## 💬 Feedback

Settings → Maintenance → "Export diagnostics", then report via [Issues](https://github.com/jing-hy/EndfieldModController/issues) or the QQ group **1045239747** (verification answer `jing_hy`), with the symptoms.

## License & disclaimer

This project only distributes and orchestrates components without modifying their sources (full list in the [detailed docs](docs/README.en.md)) and is **AGPL-3.0-only** itself. Not an official tool; not affiliated with Hypergryph. Using mods is your own risk under the game's terms; everything done to the game folder is backed up first and restorable with one click.
