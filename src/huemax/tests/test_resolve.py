import math
import unittest

from huemax.colour import contrast, lightness, rgb, to_lab
from huemax.resolve import hard_to_read, render, resolve
from huemax.theme import HUE_NAMES, NAMES, ROLES, ThemeError, available, parse

MOCHA = dict(
  bg_sunk="#181825", bg="#1e1e2e", surface_1="#313244", surface_2="#45475a", surface_3="#585b70",
  border="#6c7086", fg="#cdd6f4", fg_dim="#a6adc8", fg_mute="#7f849c", fg_faint="#6c7086",
)
LATTE = dict(
  bg_sunk="#e6e9ef", bg="#eff1f5", surface_1="#ccd0da", surface_2="#bcc0cc", surface_3="#acb0be",
  border="#9ca0b0", fg="#4c4f69", fg_dim="#6c6f85", fg_mute="#8c8fa1", fg_faint="#9ca0b0",
)


def distance(h1, h2):
  return 100 * math.sqrt(sum((x - y) ** 2 for x, y in zip(to_lab(h1), to_lab(h2))))


class ResolveTest(unittest.TestCase):
  def test_bundled_themes_resolve_completely(self):
    for name, path in available().items():
      with self.subTest(theme=name):
        mode, colours = resolve(*parse(path))
        self.assertEqual(list(colours), list(NAMES))
        self.assertTrue(all(len(v) == 7 and v.startswith("#") for v in colours.values()))
        self.assertEqual(mode, "light" if name in ("catppuccin-latte", "catppuccin-flatwhite") else "dark")

  def test_only_official_latte_is_hard_to_read(self):
    weak = {name: hard_to_read(resolve(*parse(path))[1]) for name, path in available().items()}
    self.assertIn("13 of 16", weak.pop("catppuccin-latte"))
    self.assertEqual(set(weak.values()), {""})

  def test_flatwhite_differs_from_latte_in_accents_and_muted_text_only(self):
    latte, flat = (resolve(*parse(available()["catppuccin-" + name]))[1] for name in ("latte", "flatwhite"))
    changed = {name for name in ROLES if latte[name] != flat[name]}
    self.assertEqual(changed, {"fg_mute", "muted", "accent", "ok", "warn", "info"})
    self.assertGreaterEqual(contrast(rgb(flat["fg_mute"]), rgb(flat["on_accent"])), 3)
    for name in HUE_NAMES:
      (_, *was), (_, *now) = to_lab(latte[name]), to_lab(flat[name])
      self.assertLess(math.dist(was, now), .02, name)
      self.assertLessEqual(lightness(flat[name]), lightness(latte[name]), name)

  def test_given_values_are_kept(self):
    _, values = parse(available()["gruvbox-dark"])
    _, colours = resolve(None, values)
    for k, v in values.items():
      if v.startswith("#"):
        self.assertEqual(colours[k], v, k)

  def test_mocha_extended_hues_match_the_tools_fallbacks(self):
    # tmux-onebar and nocap ship these as fixed values until they read huemax.
    _, colours = resolve(*parse(available()["catppuccin-mocha"]))
    self.assertEqual((colours["amber"], colours["lime"], colours["magenta"]), ("#facb97", "#d8e29d", "#e4b3ee"))

  def test_greys_from_bg_and_fg_alone(self):
    # The ramp is read off Catppuccin, so it must rebuild both flavours closely.
    for ref in (MOCHA, LATTE):
      _, colours = resolve(None, {"red": "#ff0000", "bg": ref["bg"], "fg": ref["fg"]})
      for k, v in ref.items():
        self.assertLess(distance(colours[k], v), 1.0, (ref["bg"], k))

  def test_bg_sunk_is_darker_in_both_modes(self):
    for bg, fg in (("#1e1e2e", "#cdd6f4"), ("#eff1f5", "#4c4f69")):
      _, c = resolve(None, {"red": "#ff0000", "bg": bg, "fg": fg})
      self.assertLess(lightness(c["bg_sunk"]), lightness(c["bg"]))
      self.assertNotEqual(c["bg_sunk"], c["surface_1"])

  def test_mode_inferred_or_given(self):
    self.assertEqual(resolve(None, {"red": "#ff0000", "bg": "#eff1f5", "fg": "#4c4f69"})[0], "light")
    self.assertEqual(resolve(None, {"red": "#ff0000", "bg": "#1e1e2e", "fg": "#cdd6f4"})[0], "dark")
    self.assertEqual(resolve("light", {"red": "#ff0000", "bg": "#1e1e2e", "fg": "#cdd6f4"})[0], "light")

  def test_one_hue_fills_the_wheel(self):
    _, c = resolve(None, {"blue": "#5e81ac", "bg": "#000000", "fg": "#ffffff"})
    self.assertTrue(all(c[h] == "#5e81ac" for h in HUE_NAMES))

  def test_role_defaults_and_references(self):
    _, c = resolve(None, {"red": "#bf616a", "green": "#a3be8c", "bg": "#2e3440", "fg": "#d8dee9", "accent": "amber", "info": "fg_dim"})
    self.assertEqual(c["error"], "#bf616a")
    self.assertEqual(c["ok"], "#a3be8c")
    self.assertEqual(c["accent"], c["amber"])
    self.assertEqual(c["info"], c["fg_dim"])
    self.assertEqual(c["on_accent"], c["bg_sunk"])
    self.assertEqual(c["muted"], c["fg_mute"])

  def test_low_contrast_is_one_line(self):
    base = {"bg": "#ffffff", "fg": "#000000", "on_accent": "#ffffff"}
    self.assertEqual(hard_to_read(resolve(None, dict(base, red="#aa0000"))[1]), "")
    # 4.48 and 4.54 on white, 2.85 and 3.03
    self.assertEqual(hard_to_read(resolve(None, dict(base, red="#aa0000", fg="#777777"))[1]), "fg on bg is 4.47:1, text needs 4.5")
    self.assertEqual(hard_to_read(resolve(None, dict(base, red="#aa0000", fg="#767676"))[1]), "")
    self.assertEqual(hard_to_read(resolve(None, dict(base, red="#999999"))[1]), "1 of 1 accents are under 3:1 against on_accent, worst red 2.84")
    self.assertEqual(hard_to_read(resolve(None, dict(base, red="#949494"))[1]), "")

  def test_low_contrast_names_the_worst_and_counts_roles_of_their_own(self):
    _, c = resolve(None, {"bg": "#ffffff", "fg": "#777777", "on_accent": "#000000", "red": "#cccccc", "accent": "#111111", "ok": "#222222"})
    self.assertEqual(hard_to_read(c), "fg on bg is 4.47:1, text needs 4.5; 2 of 3 accents are under 3:1 against on_accent, worst accent 1.11, ok 1.31")

  def test_reference_loop(self):
    with self.assertRaises(ThemeError) as e:
      resolve(None, {"red": "#ff0000", "bg": "#000000", "fg": "#ffffff", "accent": "info", "info": "accent"})
    self.assertIn("accent -> info -> accent", str(e.exception))

  def test_required(self):
    for values, msg in (({"bg": "#000000", "fg": "#ffffff"}, "no hues"), ({"red": "#ff0000", "fg": "#ffffff"}, "bg"), ({"red": "#ff0000", "bg": "#000000"}, "fg")):
      with self.assertRaises(ThemeError) as e:
        resolve(None, values)
      self.assertIn(msg, str(e.exception))

  def test_render(self):
    mode, colours = resolve(*parse(available()["nord"]))
    lines = render("nord", mode, colours).splitlines()
    self.assertEqual(lines[0], "mode=dark")
    pairs = [l.split("=") for l in lines if not l.startswith("#")][1:]
    self.assertEqual([k for k, _ in pairs], list(HUE_NAMES) + list(ROLES))


if __name__ == "__main__":
  unittest.main()
