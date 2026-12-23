# Themes

One folder per theme, with the palette in `colors.toml`. The folder leaves room for wallpapers, a preview image and app-specific files later. Yours go in `~/.config/huemax/themes/<name>/`.

Bundled: `catppuccin-mocha`, `nord`, `gruvbox-dark`.

## colors.toml

A flat TOML file: `mode = "dark"` or `"light"`, then `name = "#rrggbb"` lines. Without `mode`, huemax works it out from the background. `huemax list` and `huemax pick` show it for every theme. A value may also name a hue or role (`accent = "cyan"`).

| Hues | Roles |
| --- | --- |
| `red` `coral` `orange` `amber` `yellow` `lime` `green` `teal` `cyan` `sky` `blue` `indigo` `purple` `magenta` `pink` `rose` | `bg_sunk` `bg` `surface_1` `surface_2` `surface_3` `border` `fg` `fg_dim` `fg_mute` `fg_faint` `on_accent` `accent` `ok` `warn` `error` `info` `muted` |

## What you can leave out

`bg`, `fg` and at least one hue are required. Anything else is derived:

- a missing hue mixes its nearest defined neighbours on the wheel, in OKLCH;
- a missing grey steps from `bg` towards `fg` in OKLab, at the ratios Catppuccin uses (`bg_sunk` is always a little darker than `bg`);
- `accent` falls back to `orange`, `ok` `warn` `error` `info` to `green` `yellow` `red` `cyan`, `muted` to `fg_mute`, `on_accent` to `bg_sunk`.

`huemax show <name>` prints the result without switching to it.

## Palettes from elsewhere

`colors.toml` may also hold somebody else's palette, unchanged. huemax looks at the key names, translates them and derives the rest as above.

| Format | Known by | What it gives |
| --- | --- | --- |
| Catppuccin's names (`mauve`, `surface0`) | `base` and `text` | every colour but `amber`, `lime` and `magenta`. `sky` is our `cyan`, `sapphire` our `sky` |
| Omarchy's `colors.toml`, or plain `color0` to `color7` | a background and a foreground | `bg`, `fg`, `accent` and the hues it has. A `light.mode` file beside it counts |
| base16 (`base00` to `base0F`, `#` optional) | `base00` and `base05` | `bg`, `fg` and eight hues. `base01` to `base03` become the surfaces if they step from `base00` towards `base05` and stop halfway; otherwise the surfaces are derived |

- A file with `bg` and `fg` is always read as ours.
- Names of ours that the format does not use itself, such as `indigo` or `on_accent`, can be added to the file and win.
- Omarchy's `muted` is a background, so it is skipped.

So an Omarchy theme works as it is:

```sh
mkdir -p ~/.config/huemax/themes/rose-pine
curl -fsSL -o ~/.config/huemax/themes/rose-pine/colors.toml https://raw.githubusercontent.com/basecamp/omarchy/master/themes/rose-pine/colors.toml
huemax set rose-pine
```
