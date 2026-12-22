# TODO

Tick items rather than renumbering.

## backlog

- [ ] add an interactive terminal theme picker

## Open

- [ ] Overriding one key of a bundled theme (a personal `bg_sunk`) without copying the whole theme
- [ ] `bg` and `fg` are required and a theme needs at least one hue. The spec wants a fallback for every name: decide whether a theme without them falls back to the default theme
- [ ] Light themes: no bundled one yet (Catppuccin Latte first), and pastel accents that fail 3:1 against `on_accent`

## Build

- [ ] First release (`v0.1.0` with a GitHub release; the installer's default needs `releases/latest`)
- [ ] Input adapters: Catppuccin names, ANSI with Omarchy keys, base16
- [ ] Templates for apps that cannot read `palette.env` (Ghostty, pi, Claude Code themes)
- [ ] Omarchy adapter, last
