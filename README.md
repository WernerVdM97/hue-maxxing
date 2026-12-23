<div align="center">

<h1>🎨<br>hue-maxxing</h1>

**One theme. Every tool.**

`huemax set nord` writes one flat palette that all your tools read,<br>
then runs your hooks so whatever is open reloads.

<img alt="Python 3.9 or later" src="https://img.shields.io/badge/python-3.9%2B-89b4fa?style=flat-square&labelColor=1e1e2e">
<img alt="No dependencies" src="https://img.shields.io/badge/dependencies-none-a6e3a1?style=flat-square&labelColor=1e1e2e">
<img alt="Runs on macOS and Linux" src="https://img.shields.io/badge/runs%20on-macOS%20%C2%B7%20Linux-cba6f7?style=flat-square&labelColor=1e1e2e">
<a href="LICENSE"><img alt="MIT licence" src="https://img.shields.io/badge/licence-MIT-fab387?style=flat-square&labelColor=1e1e2e"></a>

[Install](#install) · [Use](#use) · [Your own theme](#your-own-theme) · [Works with](#works-with) · [Docs](#docs)

<img src="docs/assets/hero.png" alt="One tmux session cut into three slices: Catppuccin Mocha, Nord and Gruvbox" width="100%">

<sub>One tmux session, three themes. swarmdeck, nocap and onebar all read the same file.</sub>

</div>

## Why

<table>
<tr>
<td width="33%" valign="top">

### 🎯 One command

Set a theme once instead of editing a config per tool.

</td>
<td width="33%" valign="top">

### 📄 One plain file

`name=#rrggbb`, one per line. Anything can read it.

</td>
<td width="33%" valign="top">

### 🪄 Fills the gaps

Give it a background, a foreground and one hue. It works out the rest.

</td>
</tr>
</table>

## Install

```sh
curl -fsSL https://raw.githubusercontent.com/WernerVdM97/hue-maxxing/main/install.sh | bash
```

You start on Catppuccin Mocha. Nord, Gruvbox Dark and two light ones, Catppuccin Latte and Flatwhite, come with it. Installing from a clone, picking another first theme, and uninstalling: [docs/install.md](docs/install.md).

## Use

| | |
| --- | --- |
| `huemax pick` | choose with a live preview |
| `huemax list` | the themes you have, light or dark; `*` marks the current one |
| `huemax show nord` | print a palette, change nothing |
| `huemax set nord` | switch to it and run your hooks |
| `huemax current` | what you are on now |
| `huemax set nord --app swarmdeck` | [one app](docs/integrating.md#one-app-on-its-own-theme) on another theme; `huemax unset swarmdeck` undoes it |
| `huemax path` | where everything lives |

On its own, `huemax` shows the current theme, any app with its own, and these commands.

<p align="center">
<img src="docs/assets/picker.webp" alt="huemax pick: a pixel chameleon changes from Catppuccin Mocha to Gruvbox to Nord as the themes are browsed, and grabs the chosen one with its tongue" width="100%">
<br>
<sub><code>huemax pick</code>. Browsing only previews; <kbd>Enter</kbd> or a click sets the theme. The mouse works everywhere.</sub>
</p>

<table>
<tr>
<td width="50%"><img src="docs/assets/apps.webp" alt="The apps preview: an editor, an eza listing and a tmux bar in each theme in turn"></td>
<td width="50%"><img src="docs/assets/hues.webp" alt="The hues preview: all sixteen hues with their contrast and the greys, in each theme in turn"></td>
</tr>
<tr>
<td align="center"><sub><kbd>Tab</kbd>: the theme at work</sub></td>
<td align="center"><sub><kbd>Tab</kbd> again: every hue, with weak contrast marked</sub></td>
</tr>
</table>

> [!NOTE]
> Of the terminals, only iTerm2's own colours, such as the window background, follow. In another one a [hook](docs/integrating.md#hooks) can set them.

## Your own theme

Save it as `~/.config/huemax/themes/midnight/colors.toml`:

```toml
mode = "dark"
bg = "#11131a"
fg = "#d5d9e6"
blue = "#7aa2f7"
orange = "#ff9e64"
accent = "blue"
```

Then `huemax set midnight`. Every other colour is mixed from the ones you gave. An Omarchy theme, a Catppuccin palette or a base16 scheme works there as it is. The full format: [docs/themes.md](docs/themes.md).

<p align="center">
<img src="docs/assets/palette.png" alt="Sixteen hues and ten greys for each dark bundled theme: Catppuccin Mocha, Nord and Gruvbox Dark" width="100%">
<br>
<sub>The three dark bundled themes. Same names in each, so a tool asks for <code>green</code> and gets the right one.</sub>
</p>

## Works with

| | |
| --- | --- |
| 👾 [swarmdeck](https://github.com/WernerVdM97/swarmdeck) | the dashboard for your agents; follows on its next frame, or has [its own theme](docs/integrating.md#one-app-on-its-own-theme) |
| 🧢 [nocap](https://github.com/WernerVdM97/nocap) | the Claude Code statusline; follows on its next draw |
| 💍 [tmux-onebar](https://github.com/WernerVdM97/tmux-onebar) | the tmux bar; follows by itself, and so can [the rest of tmux](docs/integrating.md#tmux) |
| 📁 [eza](https://github.com/eza-community/eza) | the `ls` replacement; follows on its next run, after [two lines of shell](docs/integrating.md#eza) |
| 🥧 [pi](https://github.com/earendil-works/pi) | the coding agent; open sessions follow, once you [pick the theme](docs/integrating.md#pi) |
| 🔀 [delta](https://github.com/dandavison/delta) | diffs in git and lazygit, after [an include](docs/integrating.md#delta) |
| 🐚 [zsh-syntax-highlighting](https://github.com/zsh-users/zsh-syntax-highlighting) | the command line; follows in [new shells](docs/integrating.md#zsh-syntax-highlighting) |
| 🖥️ [iTerm2](https://iterm2.com) | background and ANSI colours, as [a profile](docs/integrating.md#iterm2) |
| your tool | [read the file](docs/integrating.md#reading-the-palette) |

## Docs

| | |
| --- | --- |
| [Install](docs/install.md) | installer options, clone, uninstall, where files live |
| [Themes](docs/themes.md) | the format, all 33 names, how gaps are filled, palettes from elsewhere |
| [Integrating](docs/integrating.md) | reading the palette, hooks |

## Licence

[MIT](LICENSE)
