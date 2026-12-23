"""sRGB hex to OKLab and back, and the two mixes huemax uses.

Same maths as research/hue-preview.html, so derived hues match the values tmux-onebar
and nocap ship as fixed fallbacks.
"""
import math


def _lin(v):
  return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def _gam(v):
  return 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055


def _clamp(v):
  return min(1.0, max(0.0, v))


def to_lab(hexstr):
  r, g, b = (_lin(v / 255) for v in rgb(hexstr))
  l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
  m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
  s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
  return (
    0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
    1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
    0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s,
  )


def from_lab(lab):
  L, a, b = lab
  l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
  m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
  s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
  rgb = (
    4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
    -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
    -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s,
  )
  # int(x + 0.5) rounds halves up, as the preview's Math.round does.
  return "#" + "".join("%02x" % int(_clamp(_gam(_clamp(v))) * 255 + 0.5) for v in rgb)


def rgb(hexstr):
  return tuple(int(hexstr[i:i + 2], 16) for i in (1, 3, 5))


def contrast(a, b):
  """WCAG's ratio of two (r, g, b), 1 to 21."""
  low, high = sorted(sum(w * _lin(v / 255) for w, v in zip((.2126, .7152, .0722), colour)) for colour in (a, b))
  return (high + .05) / (low + .05)


def lightness(hexstr):
  return to_lab(hexstr)[0]


def mix_lab(h1, h2, t):
  """Straight line in OKLab. t outside 0..1 extrapolates. Used for greys."""
  a, b = to_lab(h1), to_lab(h2)
  return from_lab(tuple(x + (y - x) * t for x, y in zip(a, b)))


def mix_lch(h1, h2, t, span=None):
  """OKLCH, so a mix keeps its chroma. Used for hues.

  The hue goes the shorter way round, or with `span` (the expected arc in degrees) the
  way closer to it: two colours almost opposite each other would otherwise mix through
  whichever side rounding favours.
  """
  L1, a1, b1 = to_lab(h1)
  L2, a2, b2 = to_lab(h2)
  C1, C2 = math.hypot(a1, b1), math.hypot(a2, b2)
  H1 = math.degrees(math.atan2(b1, a1)) % 360
  H2 = math.degrees(math.atan2(b2, a2)) % 360
  if span is None:
    d = ((H2 - H1 + 540) % 360) - 180
  else:
    fwd = (H2 - H1) % 360
    d = fwd if abs(fwd - span) <= abs(fwd - 360 - span) else fwd - 360
  L, C, H = L1 + (L2 - L1) * t, C1 + (C2 - C1) * t, math.radians((H1 + d * t) % 360)
  return from_lab((L, C * math.cos(H), C * math.sin(H)))


def ground(bg, fg, hue, step, share):
  """bg, `step` lighter towards fg, with `share` of the hue's chroma. A plain mix goes grey on a blue bg."""
  base, text, tint = to_lab(bg), to_lab(fg), to_lab(hue)
  return from_lab((base[0] + (step if text[0] > base[0] else -step), tint[1] * share, tint[2] * share))
