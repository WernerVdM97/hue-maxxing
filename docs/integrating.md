# Integrating

## Reading the palette

Tools read `~/.local/state/huemax/current/palette.env` (`$XDG_STATE_HOME/huemax/current/palette.env`): `mode=dark|light` on the first line, then one `name=#rrggbb` per line for all 16 hues and 17 roles ([themes.md](themes.md)). Parse it, never source it. A tool without the file should fall back to a built-in palette.

## One app on its own theme

An app can use another theme than the rest of the system. For now that is only [swarmdeck](https://github.com/WernerVdM97/swarmdeck).

| | |
| --- | --- |
| `huemax set nord --app swarmdeck` | gives it its own theme; `huemax pick --app swarmdeck` does it with a preview |
| `huemax current --app swarmdeck` | prints that theme; fails when it has none |
| `huemax unset swarmdeck` | lets it follow the current theme again |

The command keeps one line per app in `~/.config/huemax/huemax.conf`, which can live in a dotfiles repo (a symlink stays one):

```ini
# app = theme
swarmdeck = nord   # a comment may follow
```

After editing the file yourself, run `huemax set "$(huemax current)"`. While it has a line that huemax cannot read, no app loses its theme. Every `huemax set` converts the apps' themes again, so they keep up with an update of huemax or an edited theme. Hooks do not run for one app.

swarmdeck uses its own theme for the dashboard only. Its tabs and tile sit in the tmux bar, so they stay with the current theme.

To support this in a tool of yours, look for `apps/<tool>/palette.env` in the state folder before `current/palette.env`, and add its name to `APPS` in `src/huemax/conf.py`.

## eza

[eza](https://github.com/eza-community/eza) cannot read the palette, so `huemax set` also writes its `theme.yml`. Point eza at it from your shell's startup file:

```sh
export EZA_CONFIG_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/huemax/current/eza"
alias ls='LS_COLORS= eza'
```

- eza reads the file on every run, so open shells follow without a hook.
- `LS_COLORS=` matters: when that variable is set (oh-my-zsh sets it), it beats the theme for folders, links and executables. Do the same in every alias that calls eza.
- `EZA_CONFIG_DIR` replaces eza's own config folder, so a `theme.yml` you keep there is no longer read.
- Updating a clone with `git pull`: run `huemax set "$(huemax current)"` once. The installer does it for you.

## tmux

`huemax set` writes every colour as a tmux option, `@huemax_<name>`, plus `@huemax_mode`. Load the file in `~/.tmux.conf` and build your styles from the options:

```tmux
source-file -q ~/.local/state/huemax/current/tmux/huemax.conf
set -wg pane-active-border-style "fg=#{@huemax_accent}"
set -wg pane-border-style "fg=#{@huemax_border}"
```

A running tmux server follows every `huemax set`, and so does [tmux-onebar](https://github.com/WernerVdM97/tmux-onebar) in it: neither needs a hook. If you have the `50-onebar` hook from an earlier version, delete it.

tmux expands no `#{...}` in `clock-mode-colour` and the `menu-*` styles. Set those with `set -gF`; they then follow on the next reload of `~/.tmux.conf`.

## zsh-syntax-highlighting

Source the generated styles from `~/.zshrc`:

```sh
source ~/.local/state/huemax/current/zsh/syntax-highlighting.zsh
```

Open shells keep their colours until they source it again.

## delta

[delta](https://github.com/dandavison/delta) gets a feature called `huemax`, for git and for tools that run delta, such as lazygit:

```gitconfig
[include]
  path = ~/.local/state/huemax/current/delta/huemax.gitconfig
[delta]
  features = huemax
```

delta only knows the syntax themes built into it. The bundled huemax themes use the one of the same name (`catppuccin-flatwhite` uses Latte's); with your own theme the code takes the terminal's 16 colours.

## iTerm2

On a Mac with iTerm2, `huemax set` writes a dynamic profile called `huemax`: the background, the text and the 16 ANSI colours. Everything else comes from your profile called Default. Make it yours once: Settings, Profiles, `huemax`, Other Actions, Set as Default. Then open a new window. Sessions on that profile follow every `huemax set`.

## pi

[pi](https://github.com/earendil-works/pi) cannot read the palette, so `huemax set` also writes a pi theme called `huemax` to `~/.pi/agent/themes/huemax.json` (or under `PI_CODING_AGENT_DIR`). Make it pi's theme once, with `huemax setup pi` or in pi under `/settings`, **Theme**.

- Open pi sessions on that theme follow by themselves, without a hook.
- `huemax setup pi` changes only `theme` in pi's `settings.json`. `huemax set` never touches that file.
- Nothing is written when pi's folder does not exist. After installing pi, run `huemax set "$(huemax current)"` once.
- The file is generated and edits are overwritten. If you keep `~/.pi` in a dotfiles repo, ignore it there.

## Hooks

Files in `~/.config/huemax/hooks/theme-set.d/` run after every `huemax set` and every theme you set in `huemax pick`, sorted by name. `*.sample` is skipped.

- Arguments: the theme name and its mode.
- `HUEMAX_PALETTE` holds the path of the palette file.
- A hook without the executable bit runs with bash, as Omarchy's do, so the same script works under both.
- A failing hook is reported and skipped.
- `huemax pick` shows what hooks print once you leave it, and gives them no input.

This one recolours a tool that reads the palette only when it starts. Save it as `50-mytool`:

```sh
#!/bin/sh
pkill -HUP mytool || true
```
