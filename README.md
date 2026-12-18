# hue-maxxing

One colour theme for the terminal, tmux, Claude Code and anything else that can read a file. `huemax set nord` converts a theme into a flat palette every tool reads, then runs your hooks so running apps reload.

Status: pre-release. Needs Python 3.9 or later, standard library only.

## Install

```sh
curl -fsSL https://raw.githubusercontent.com/WernerVdM97/hue-maxxing/main/install.sh | bash -s -- --ref dev
```

Until the first release, pass `--ref dev` (or `--ref main`). From a clone, `./install.sh` links the clone instead, so `git pull` is the update. Either way the command lands in `~/.local/bin/huemax`, and a first install makes `catppuccin-mocha` current (`--theme NAME` for another). `--uninstall` removes the command, downloaded releases and converted palettes, and keeps `~/.config/huemax`.

## Use

```sh
huemax list           # themes, * marks the current one
huemax show nord      # print the converted palette, change nothing
huemax set nord       # convert, make current, run the hooks
huemax current
huemax path           # where huemax reads and writes
```

## Where things live

| Path | What | Who writes it |
| --- | --- | --- |
| `<clone>/themes/<name>/` | bundled themes | this repo |
| `~/.config/huemax/themes/<name>/` | your themes; same name as a bundled one wins | you |
| `~/.config/huemax/hooks/theme-set.d/*` | run after every `set` with `<name> <mode>`, sorted, `*.sample` skipped | you |
| `~/.local/state/huemax/themes/<name>/palette.env` | a converted theme | huemax |
| `~/.local/state/huemax/current` | symlink to the current theme's folder | huemax |

`~/.config/huemax/` is optional. The state folder is machine-local: never stow or commit it. Both follow `XDG_CONFIG_HOME` and `XDG_STATE_HOME`.

A hook gets the theme name and mode as arguments and the palette path in `HUEMAX_PALETTE`. A hook without the executable bit runs with bash, as Omarchy's do, so the same script works under both. A failing hook is reported and skipped.

## Reading the palette

Tools read `~/.local/state/huemax/current/palette.env`: `mode=dark|light` on the first line, then one `name=#rrggbb` per line for all 16 hues and 17 roles. Parse it, never source it. A tool without the file should fall back to a built-in palette.

## Themes

One folder per theme, with the palette in `colors.toml`. The folder leaves room for wallpapers, a preview image and app-specific files later.

`colors.toml` is a flat TOML file: `mode = "dark"` or `"light"`, then `name = "#rrggbb"` lines. A value may also name a hue or role (`accent = "cyan"`). `bg`, `fg` and at least one hue are required; anything else left out is derived:

- a missing hue mixes its nearest defined neighbours on the wheel, in OKLCH;
- a missing grey steps from `bg` towards `fg` in OKLab, at the ratios Catppuccin uses (`bg_sunk` is always a little darker than `bg`);
- `accent` falls back to `orange`, `ok` `warn` `error` `info` to `green` `yellow` `red` `cyan`, `muted` to `fg_mute`, `on_accent` to `bg_sunk`.

| Hues | Roles |
| --- | --- |
| `red` `coral` `orange` `amber` `yellow` `lime` `green` `teal` `cyan` `sky` `blue` `indigo` `purple` `magenta` `pink` `rose` | `bg_sunk` `bg` `surface_1` `surface_2` `surface_3` `border` `fg` `fg_dim` `fg_mute` `fg_faint` `on_accent` `accent` `ok` `warn` `error` `info` `muted` |

Bundled: `catppuccin-mocha`, `nord`, `gruvbox-dark`.

## Tests

```sh
python3 -m unittest discover -s src/huemax/tests -t src
```

## Licence

MIT
