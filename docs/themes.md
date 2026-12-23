# Themes

One folder per theme, with the palette in `colors.toml` (or [`base16.yaml`](#palettes-from-elsewhere)). The folder leaves room for wallpapers, a preview image and app-specific files later. Yours go in `~/.config/huemax/themes/<name>/`.

Bundled:

| | |
| --- | --- |
| dark | `catppuccin-mocha`, `nord`, `gruvbox-dark` |
| light | `catppuccin-latte` in its official colours, and `catppuccin-flatwhite`, our own version of it with accents dark enough to read |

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

## Contrast

`huemax show`, `set` and `pick` warn when a theme is hard to read: `fg` on `bg` under 4.5:1, or accents under 3:1 against `on_accent`, the colour of text on a filled block. It is only a warning, and `catppuccin-latte` gets one: 13 of its 16 hues are too pale. The third preview in `huemax pick` lists every hue's contrast with `bg`.

## Palettes from elsewhere

`colors.toml` may also hold somebody else's palette, unchanged. huemax looks at the key names, translates them and derives the rest as above.

| Format | Known by | What it gives |
| --- | --- | --- |
| Catppuccin's names (`mauve`, `surface0`) | `base` and `text` | every colour but `amber`, `lime` and `magenta`. `sky` is our `cyan`, `sapphire` our `sky` |
| Omarchy's `colors.toml`, or plain `color0` to `color7` | a background and a foreground | `bg`, `fg`, `accent` and the hues it has. A `light.mode` file beside it counts |
| base16 (`base00` to `base0F`, `#` optional) | `base00` and `base05` | `bg`, `fg` and eight hues. `base01` to `base03` become the surfaces if they step from `base00` towards `base05` and stop halfway; otherwise the surfaces are derived |

- `bg` and `fg` together mark a file as ours, so do not add both to one of these. To change the background or the text, edit the format's own key, such as `base` or `text`.
- Other names of ours that the format does not use itself, such as `indigo` or `on_accent`, can be added to the file and win.
- Omarchy's `muted` is a background, so it is skipped.

A [base16 scheme](https://github.com/tinted-theming/schemes/tree/spec-0.11/base16) works as it is too: save its YAML as `base16.yaml` in the theme's folder. `colors.toml` wins when both are there.

```sh
themes=~/.config/huemax/themes
mkdir -p $themes/rose-pine-omarchy $themes/solarized-light
curl -fsSL -o $themes/rose-pine-omarchy/colors.toml https://raw.githubusercontent.com/basecamp/omarchy/master/themes/rose-pine/colors.toml
curl -fsSL -o $themes/solarized-light/base16.yaml https://raw.githubusercontent.com/tinted-theming/schemes/spec-0.11/base16/solarized-light.yaml
huemax pick
```
