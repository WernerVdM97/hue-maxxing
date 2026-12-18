import unittest

from huemax.colour import from_lab, lightness, mix_lab, mix_lch, to_lab


class ColourTest(unittest.TestCase):
  def test_round_trip(self):
    for h in ("#000000", "#ffffff", "#f38ba8", "#1e1e2e", "#5e81ac", "#b8bb26"):
      self.assertEqual(from_lab(to_lab(h)), h)

  def test_mix_ends(self):
    for mix in (mix_lab, mix_lch):
      self.assertEqual(mix("#f38ba8", "#89b4fa", 0), "#f38ba8")
      self.assertEqual(mix("#f38ba8", "#89b4fa", 1), "#89b4fa")

  def test_mix_lab_extrapolates_and_clamps(self):
    self.assertLess(lightness(mix_lab("#1e1e2e", "#cdd6f4", -0.05)), lightness("#1e1e2e"))
    self.assertEqual(mix_lab("#000000", "#ffffff", 2), "#ffffff")

  def test_span_picks_the_arc(self):
    # Gruvbox blue (OKLCH hue about 180) and purple (about 0) are almost opposite.
    blue, purple = "#83a598", "#d3869b"
    via_violet = mix_lch(blue, purple, 0.5, span=50)
    self.assertLess(to_lab(via_violet)[2], 0, via_violet)  # OKLab b < 0 is the blue side, > 0 yellow


if __name__ == "__main__":
  unittest.main()
