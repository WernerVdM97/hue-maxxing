import os
import tempfile
import unittest

from huemax.resolve import resolve
from huemax.theme import NAMES, ThemeError, available, parse

CATPPUCCIN_MOCHA = """
rosewater=#f5e0dc
flamingo=#f2cdcd
pink=#f5c2e7
mauve=#cba6f7
red=#f38ba8
maroon=#eba0ac
peach=#fab387
yellow=#f9e2af
green=#a6e3a1
teal=#94e2d5
sky=#89dceb
sapphire=#74c7ec
blue=#89b4fa
lavender=#b4befe
text=#cdd6f4
subtext1=#bac2de
subtext0=#a6adc8
overlay2=#9399b2
overlay1=#7f849c
overlay0=#6c7086
surface2=#585b70
surface1=#45475a
surface0=#313244
base=#1e1e2e
mantle=#181825
crust=#11111b
"""
# Omarchy 3 and 4, themes/rose-pine/colors.toml, shortened
ROSE_PINE_3 = """
accent = "#56949f"
cursor = "#cecacd"
foreground = "#575279"
background = "#faf4ed"
active_border_color = "rgba(33ccffee) 45deg"
color0 = "#f2e9e1"
color1 = "#b4637a"
color2 = "#286983"
color3 = "#ea9d34"
color4 = "#56949f"
color5 = "#907aa9"
color6 = "#d7827e"
color7 = "#575279"
color8 = "#9893a5"
"""
ROSE_PINE_4 = """
mode = "light"
accent = "#56949f"
muted = "#cecacd"
background = "#faf4ed"
lighter_background = "#f2e9e1"
foreground = "#575279"
red = "#b4637a"
yellow = "#ea9d34"
orange = "#cf8057"
green = "#286983"
cyan = "#d7827e"
blue = "#56949f"
magenta = "#907aa9"
brown = "#67402b"
"""
GRUVBOX_HARD = dict(zip(
  ("base%02X" % i for i in range(16)),
  "1d2021 3c3836 504945 665c54 bdae93 d5c4a1 ebdbb2 fbf1c7 fb4934 fe8019 fabd2f b8bb26 8ec07c 83a598 d3869b d65d0e".split()))
SOLARIZED_LIGHT = dict(zip(
  ("base%02X" % i for i in range(16)),
  "fdf6e3 eee8d5 93a1a1 839496 657b83 586e75 073642 002b36 dc322f cb4b16 b58900 859900 2aa198 268bd2 6c71c4 d33682".split()))


def toml(scheme, sign="#"):
  return "".join('%s = "%s%s"\n' % (key, sign, value) for key, value in scheme.items())


class AdapterTest(unittest.TestCase):
  def setUp(self):
    tmp = tempfile.TemporaryDirectory()
    self.addCleanup(tmp.cleanup)
    self.folder = tmp.name

  def parse(self, text, name="colors.toml"):
    path = os.path.join(self.folder, name)
    with open(path, "w", encoding="utf-8") as f:
      f.write(text)
    return parse(path, warn=lambda msg: self.fail(msg))

  def resolve(self, text, name="colors.toml"):
    mode, colours = resolve(*self.parse(text, name))
    self.assertEqual(list(colours), list(NAMES))
    return mode, colours

  def test_catppuccin_names_give_the_bundled_theme(self):
    self.assertEqual(self.resolve(CATPPUCCIN_MOCHA), resolve(*parse(available()["catppuccin-mocha"])))

  def test_the_bar_a_catppuccin_file_for_onebar_or_nocap_could_have(self):
    self.assertEqual(self.resolve(CATPPUCCIN_MOCHA + "bar=#1c1c1c\n")[1]["bg_sunk"], "#1c1c1c")

  def test_our_names_beside_foreign_ones_win(self):
    _, c = self.resolve(CATPPUCCIN_MOCHA + "accent=blue\nindigo=#010203\n")
    self.assertEqual((c["accent"], c["indigo"], c["cyan"]), ("#89b4fa", "#010203", "#89dceb"))

  def test_a_native_file_is_left_alone(self):
    _, values = self.parse('bg = "#000000"\nfg = "#ffffff"\nsky = "#0000ff"\nmuted = "#777777"\n')
    self.assertEqual(values, {"bg": "#000000", "fg": "#ffffff", "sky": "#0000ff", "muted": "#777777"})

  def test_bg_and_fg_cannot_be_added_to_a_foreign_file(self):
    ansi = "".join("color%d=#%06x\n" % (i, i * 0x101010) for i in range(8))
    for text, name in ((CATPPUCCIN_MOCHA, "Catppuccin"), (ansi, "Omarchy"), (toml(GRUVBOX_HARD), "base16")):
      with self.assertRaises(ThemeError) as e:
        self.parse(text + "bg=#000000\nfg=#ffffff\n")
      self.assertIn("the other names are %s's; take bg and fg out" % name, str(e.exception))
      self.assertEqual(self.resolve(text + "bg=#000000\n")[1]["bg"], "#000000")

  def test_an_omarchy_file_made_ours_with_bg_and_fg(self):
    # How to use one before huemax could read it as it is
    path = os.path.join(self.folder, "colors.toml")
    with open(path, "w", encoding="utf-8") as f:
      f.write(ROSE_PINE_4 + 'bg = "#000000"\nfg = "#ffffff"\n')
    _, values = parse(path)
    self.assertEqual((values["bg"], values["red"]), ("#000000", "#b4637a"))

  def test_omarchy(self):
    for text in (ROSE_PINE_3, ROSE_PINE_4):
      mode, c = self.resolve(text)
      self.assertEqual(mode, "light")
      self.assertEqual([c[n] for n in ("bg", "fg", "red", "green", "blue", "cyan", "purple", "magenta", "accent")],
                       ["#faf4ed", "#575279", "#b4637a", "#286983", "#56949f", "#d7827e", "#907aa9", "#907aa9", "#56949f"])
      self.assertNotEqual(c["muted"], "#cecacd")
    self.assertEqual(c["orange"], "#cf8057")

  def test_omarchy_3_marks_a_light_theme_with_a_file(self):
    self.assertIsNone(self.parse(ROSE_PINE_3)[0])
    open(os.path.join(self.folder, "light.mode"), "w").close()
    self.assertEqual(self.parse(ROSE_PINE_3)[0], "light")

  def test_plain_ansi(self):
    _, c = self.resolve("".join("color%d=#%06x\n" % (i, i * 0x101010) for i in range(8)))
    self.assertEqual((c["bg"], c["red"], c["cyan"], c["fg"]), ("#000000", "#101010", "#606060", "#707070"))

  def test_base16(self):
    for sign in ("#", ""):
      mode, c = self.resolve(toml(GRUVBOX_HARD, sign))
      self.assertEqual(mode, "dark")
      self.assertEqual([c[n] for n in ("bg", "surface_1", "surface_3", "fg", "red", "yellow", "purple", "magenta", "accent")],
                       ["#1d2021", "#3c3836", "#665c54", "#d5c4a1", "#fb4934", "#fabd2f", "#d3869b", "#d3869b", "#fe8019"])

  def test_base16_grounds_that_are_none_are_derived(self):
    mode, c = self.resolve(toml(SOLARIZED_LIGHT))
    self.assertEqual((mode, c["bg"], c["fg"]), ("light", "#fdf6e3", "#586e75"))
    self.assertNotIn(c["surface_2"], ("#93a1a1", "#839496"))  # its text greys
    _, c = self.resolve(toml(dict(GRUVBOX_HARD, base01="101010")))
    self.assertNotEqual(c["surface_1"], "#101010")

  def test_base16_scheme_files(self):
    want = self.resolve(toml(SOLARIZED_LIGHT))
    for sign, quote in (("#", '"'), ("", '"'), ("", "'"), ("#", ""), ("", "")):
      lines = ["%s: %s%s%s%s # note" % (key, quote, sign, value, quote) for key, value in SOLARIZED_LIGHT.items()]
      flat = ['scheme: "Solarized Light"', "author: Ethan Schoonover (http://ethanschoonover.com/solarized)"] + lines
      block = ["---", 'system: "base16"', "tags:", "  - warm", 'variant: "light"', "palette:"] + ["  " + line for line in lines]
      for scheme in (flat, block):
        self.assertEqual(self.resolve("\n".join(scheme) + "\n", "base16.yaml"), want, scheme[-1])

  def test_a_value_over_several_lines_under_a_key_it_does_not_use(self):
    want = self.resolve(toml(SOLARIZED_LIGHT))
    scheme = "".join('%s: "%s"\n' % pair for pair in SOLARIZED_LIGHT.items())
    for text in ('description: "warm,\n  and easy: on the eyes"\n', "description: 'warm,\n\n  not cold'\n"):
      self.assertEqual(self.resolve(text + scheme, "base16.yaml"), want)
      self.assertEqual(self.resolve(scheme + text, "base16.yaml"), want)
    with self.assertRaises(ThemeError) as e:
      self.parse(scheme + 'base08: "dc322f\n', "base16.yaml")
    self.assertIn(":17: unclosed quote", str(e.exception))

  def test_other_yaml_is_refused(self):
    with self.assertRaises(ThemeError) as e:
      self.parse("bg: red\nfg: blue\n", "base16.yaml")
    self.assertIn("not a base16 scheme", str(e.exception))

  def test_a_bad_colour_names_its_line(self):
    for text in ('base00 = "#000000"\nbase05 = "white"\n', "base=#000000\ntext=#fff\n"):
      with self.assertRaises(ThemeError) as e:
        self.parse(text)
      self.assertIn(":2:", str(e.exception))


if __name__ == "__main__":
  unittest.main()
