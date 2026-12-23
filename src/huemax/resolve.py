"""A parsed theme to every hue and role as hex, and that as palette.env text."""
from .colour import contrast, lightness, mix_lab, mix_lch, rgb
from .theme import HUE_NAMES, HUES, NAMES, ROLES, ThemeError

# Greys a theme leaves out: t along bg -> fg in OKLab, (dark, light). Read off Catppuccin
# Mocha and Latte, whose greys are an even ramp in OKLab lightness. bg_sunk is darker than
# bg in both modes, which is away from fg in dark and towards it in light.
STEPS = {
  "bg_sunk": (-0.045, 0.045),
  "surface_1": (0.13, 0.19),
  "surface_2": (0.25, 0.29),
  "surface_3": (0.37, 0.38),
  "border": (0.48, 0.48),
  "fg_faint": (0.48, 0.48),
  "fg_mute": (0.59, 0.58),
  "fg_dim": (0.80, 0.79),
}
TEXT, ACCENT = 4.5, 3  # the least contrast before huemax warns
ALIASES = {
  "on_accent": "bg_sunk", "accent": "orange", "ok": "green", "warn": "yellow",
  "error": "red", "info": "cyan", "muted": "fg_mute",
}


def resolve(mode, values):
  """(mode, {name: hex}) for all 16 hues and 17 roles, in output order."""
  given = [h for h in HUE_NAMES if h in values]
  if not given:
    raise ThemeError("the theme defines no hues")
  for need in ("bg", "fg"):
    if need not in values:
      raise ThemeError("the theme needs %s" % need)

  memo, stack = {}, []

  def get(name):
    if name in memo:
      return memo[name]
    if name in stack:
      raise ThemeError("reference loop: %s" % " -> ".join(stack[stack.index(name):] + [name]))
    stack.append(name)
    if name in values:
      v = values[name]
      out = v if v.startswith("#") else get(v)
    elif name in HUE_NAMES:
      out = hue(name)
    elif name in STEPS:
      dark, light = STEPS[name]
      out = mix_lab(get("bg"), get("fg"), dark if is_dark() else light)
    else:
      out = get(ALIASES[name])
    stack.pop()
    memo[name] = out
    return out

  def hue(name):
    # Nearest defined hue each way round the wheel, weighted by slots, not degrees.
    i, n = HUE_NAMES.index(name), len(HUE_NAMES)
    dl = next(d for d in range(1, n + 1) if HUE_NAMES[(i - d) % n] in given)
    dr = next(d for d in range(1, n + 1) if HUE_NAMES[(i + d) % n] in given)
    left, right = (i - dl) % n, (i + dr) % n
    span = (HUES[right][2] - HUES[left][2]) % 360 or 360
    return mix_lch(get(HUE_NAMES[left]), get(HUE_NAMES[right]), dl / (dl + dr), span)

  def is_dark():
    if mode:
      return mode == "dark"
    return lightness(get("bg")) < lightness(get("fg"))

  colours = {name: get(name) for name in NAMES}
  return ("dark" if is_dark() else "light"), colours


def hard_to_read(colours):
  """One line on text and accents with too little contrast, "" when all is well."""
  def ratio(name, on):
    # Cut, not rounded: 2.996 is under 3
    return int(contrast(rgb(colours[name]), rgb(colours[on])) * 100) / 100

  found = []
  if ratio("fg", "bg") < TEXT:
    found.append("fg on bg is %.2f:1, text needs %s" % (ratio("fg", "bg"), TEXT))
  # A role is usually one of the hues, and one colour counts once
  accents = {colours[name]: name for name in reversed(HUE_NAMES + ("accent", "ok", "warn", "error", "info"))}
  weak = sorted((ratio(name, "on_accent"), name) for name in accents.values() if ratio(name, "on_accent") < ACCENT)
  if weak:
    found.append("%d of %d accents are under %d:1 against on_accent, worst %s" % (
      len(weak), len(accents), ACCENT, ", ".join("%s %.2f" % (name, r) for r, name in weak[:3])))
  return "; ".join(found)


def render(theme, mode, colours):
  lines = ["mode=%s" % mode, "# huemax theme %s. Generated, edits are overwritten." % theme]
  lines += ["%s=%s" % (name, colours[name]) for name in HUE_NAMES]
  lines += ["%s=%s" % (name, colours[name]) for name in ROLES]
  return "\n".join(lines) + "\n"
