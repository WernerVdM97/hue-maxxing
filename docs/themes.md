# Themes

One folder per theme, with the palette in `colors.toml`. The folder leaves room for wallpapers, a preview image and app-specific files later. Yours go in `~/.config/huemax/themes/<name>/`.

Bundled: `catppuccin-mocha`, `nord`, `gruvbox-dark`.

## colors.toml

A flat TOML file: `mode = "dark"` or `"light"`, then `name = "#rrggbb"` lines. A value may also name a hue or role (`accent = "cyan"`).

| Hues | Roles |
| --- | --- |
| `red` `coral` `orange` `amber` `yellow` `lime` `green` `teal` `cyan` `sky` `blue` `indigo` `purple` `magenta` `pink` `rose` | `bg_sunk` `bg` `surface_1` `surface_2` `surface_3` `border` `fg` `fg_dim` `fg_mute` `fg_faint` `on_accent` `accent` `ok` `warn` `error` `info` `muted` |

## What you can leave out

`bg`, `fg` and at least one hue are required. Anything else is derived:

- a missing hue mixes its nearest defined neighbours on the wheel, in OKLCH;
- a missing grey steps from `bg` towards `fg` in OKLab, at the ratios Catppuccin uses (`bg_sunk` is always a little darker than `bg`);
- `accent` falls back to `orange`, `ok` `warn` `error` `info` to `green` `yellow` `red` `cyan`, `muted` to `fg_mute`, `on_accent` to `bg_sunk`.

`huemax show <name>` prints the result without switching to it.
