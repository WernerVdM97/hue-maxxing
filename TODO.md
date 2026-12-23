# TODO

Tick items rather than renumbering.

## backlog

- [x] add an interactive terminal theme picker

## Open

- [ ] Overriding one key of a bundled theme (a personal `bg_sunk`) without copying the whole theme
- [ ] `bg` and `fg` are required and a theme needs at least one hue. The spec wants a fallback for every name: decide whether a theme without them falls back to the default theme
- [x] Light themes: no bundled one yet (Catppuccin Latte first), and pastel accents that fail 3:1 against `on_accent`

- [ ] `huemax doctor`: list the apps huemax knows that are installed here and say which do not follow the current theme, with the fix. Read-only. What to look at: pi's `theme` setting, `EZA_CONFIG_DIR`, a `palette=` line in nocap, swarmdeck and lidless, `@onebar_palette`, git's include for delta, iTerm2's default profile, a leftover `50-onebar` hook
- [ ] `~/.config/huemax/huemax.conf`, to keep in a dotfiles repo: `theme=nord` for a machine that has none yet, and `<app>=<theme>` to give one app a different theme. Generated files (delta, eza, iTerm2, pi, tmux, zsh) can take it straight away; onebar, nocap, swarmdeck and lidless read `current/palette.env`, so they need a path of their own to look at first

## Build

- [x] First release (`v0.1.0` with a GitHub release; the installer's default needs `releases/latest`)
- [x] Input adapters: Catppuccin names, ANSI with Omarchy keys, base16
- [ ] Templates for apps that cannot read `palette.env` (Ghostty, Claude Code, bat; delta, eza, iTerm2, pi, tmux and zsh are done)
- [ ] Omarchy adapter, last
