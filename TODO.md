# TODO

Tick items rather than renumbering.

## Decided

- [x] Folders: user themes and hooks in `~/.config/huemax/` (optional, huemax never creates it), converted palettes and the `current` link in `~/.local/state/huemax/`, both following `XDG_CONFIG_HOME` and `XDG_STATE_HOME`
- [x] Readers read `~/.local/state/huemax/current/palette.env` (replaces `huemax/palette.env` in the extract spec, §7 item 1)
- [x] One folder per theme, palette in `colors.toml`; user themes shadow bundled ones by name
- [x] Derivation: missing hues mix their nearest defined neighbours in OKLCH, weighted by slots, along the arc closest to the wheel's; missing greys step from `bg` to `fg` in OKLab at ratios read off Catppuccin Mocha and Latte

## Open

- [ ] Overriding one key of a bundled theme (a personal `bg_sunk`) without copying the whole theme
- [ ] `bg` and `fg` are required and a theme needs at least one hue. The spec wants a fallback for every name: decide whether a theme without them falls back to the default theme
- [ ] Light themes: no bundled one yet (Catppuccin Latte first), and pastel accents that fail 3:1 against `on_accent`

## Build

- [x] Converter (Python 3.9 stdlib): parse `colors.toml`, derive missing hues and roles, write `palette.env`
- [x] `huemax list | show | set | current | path`; atomic `current` swap; `theme-set.d` hooks with `<name> <mode>` and `HUEMAX_PALETTE`
- [x] Installer: release download or clone link, first `set`, `--uninstall`; CI on macOS and Ubuntu, Python 3.9 and 3.13, shellcheck
- [ ] First release (`v0.1.0` with a GitHub release; the installer's default needs `releases/latest`)
- [ ] Input adapters: Catppuccin names, ANSI with Omarchy keys, base16
- [ ] Templates for apps that cannot read `palette.env` (Ghostty, pi, Claude Code themes)
- [x] swarmdeck R4: table mapping every Catppuccin-name use to a hue or role, approved before code changes. Done: swarmdeck `0c9d42f`
- [x] tmux-onebar and nocap default to the huemax palette when it exists, before their built-in table. Done: tmux-onebar `d0254dd`, nocap `e129311`
- [ ] Omarchy adapter, last
