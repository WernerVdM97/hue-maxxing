# TODO

Tick items rather than renumbering.

## backlog

- [x] add an interactive terminal theme picker
- [ ] integrate pi.dev
- [ ] create code styler, i.e. assing colours to different code parts, (quotes, functions, variables, syntax, etc)

## Open

- [ ] Overriding one key of a bundled theme (a personal `bg_sunk`) without copying the whole theme
- [ ] `bg` and `fg` are required and a theme needs at least one hue. The spec wants a fallback for every name: decide whether a theme without them falls back to the default theme
- [x] Light themes: no bundled one yet (Catppuccin Latte first), and pastel accents that fail 3:1 against `on_accent`

- [ ] `huemax doctor`: list the apps huemax knows that are installed here and say which do not follow the current theme, with the fix. Read-only. What to look at: pi's `theme` setting, `EZA_CONFIG_DIR`, a `palette=` line in nocap, swarmdeck and lidless, `@onebar_palette`, git's include for delta, iTerm2's default profile, a leftover `50-onebar` hook
- [x] `<app>=<theme>` in `~/.config/huemax/huemax.conf` gives one app a different theme: swarmdeck
- [ ] The same for onebar, nocap, lidless and over9k: each reads `apps/<app>/palette.env` before `current/palette.env`, and joins `APPS` in `src/huemax/conf.py`. And for the generated files (delta, eza, iTerm2, pi, tmux, zsh): `apps/<app>/` already holds them, but the apps are pointed at `current/`
- [ ] `theme=nord` in `huemax.conf`, for a machine that has no theme yet

## Build

- [x] First release (`v0.1.0` with a GitHub release; the installer's default needs `releases/latest`)
- [x] Input adapters: Catppuccin names, ANSI with Omarchy keys, base16
- [ ] Templates for apps that cannot read `palette.env` (Ghostty, Claude Code, bat; delta, eza, iTerm2, pi, tmux and zsh are done)
- [ ] Omarchy adapter, last
