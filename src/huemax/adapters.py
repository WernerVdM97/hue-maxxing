"""Palettes written for something else, read as ours: Catppuccin's names, ANSI with Omarchy's keys, base16.

Each table maps our name to the keys it comes from, the first one present wins. What a table
leaves out is derived in resolve.py, as for any theme.
"""
from .colour import lightness

CATPPUCCIN = {
  "red": ("red",), "coral": ("flamingo",), "orange": ("peach",), "yellow": ("yellow",), "green": ("green",),
  "teal": ("teal",), "cyan": ("sky",), "sky": ("sapphire",), "blue": ("blue",), "indigo": ("lavender",),
  "purple": ("mauve",), "pink": ("pink",), "rose": ("maroon",),
  "bg_sunk": ("bar", "mantle"), "bg": ("base",),
  "surface_1": ("surface0",), "surface_2": ("surface1",), "surface_3": ("surface2",), "border": ("overlay0",),
  "fg": ("text",), "fg_dim": ("subtext0",), "fg_mute": ("overlay1",), "fg_faint": ("overlay0",),
  "on_accent": ("crust",),
}
# ANSI has one colour between blue and red. Themes use it as either purple or magenta.
ANSI = {
  "bg": ("background", "color0"), "fg": ("foreground", "color7"),
  "red": ("red", "color1"), "green": ("green", "color2"), "yellow": ("yellow", "color3"),
  "blue": ("blue", "color4"), "purple": ("purple", "magenta", "color5"), "magenta": ("magenta", "purple", "color5"),
  "cyan": ("cyan", "color6"), "orange": ("orange",), "accent": ("accent",),
}
BASE16 = {
  "bg": ("base00",), "surface_1": ("base01",), "surface_2": ("base02",), "surface_3": ("base03",), "fg": ("base05",),
  "red": ("base08",), "orange": ("base09",), "yellow": ("base0a",), "green": ("base0b",), "cyan": ("base0c",),
  "blue": ("base0d",), "purple": ("base0e",), "magenta": ("base0e",),
}
TABLES = {"catppuccin": CATPPUCCIN, "ansi": ANSI, "base16": BASE16}
LABELS = {"catppuccin": "Catppuccin", "ansi": "Omarchy", "base16": "base16"}
SURFACES = ("surface_1", "surface_2", "surface_3")
IGNORED = {"muted"}  # a ground in Omarchy, text here


def detect(keys):
  """Which of TABLES a file with these keys is written in, None for our own names."""
  if {"bg", "fg"} <= keys:
    return None
  if {"base00", "base05"} <= keys:
    return "base16"
  if {"base", "text"} <= keys:
    return "catppuccin"
  if keys & {"background", "color0"} and keys & {"foreground", "color7"}:
    return "ansi"
  return None


def translate(kind, keys, names, colour):
  """{our name: colour}. colour(key) gives the file's value. `names` are ours: one that means
  nothing else in this format counts as written, over the translation."""
  table = TABLES[kind]
  values = {}
  for ours, theirs in table.items():
    key = next((k for k in theirs if k in keys), None)
    if key:
      values[ours] = colour(key)
  if kind == "base16" and not _is_ramp(values):
    for name in SURFACES:
      values.pop(name, None)
  if kind == "catppuccin":
    values["info"] = "sky"
  theirs = {k for source in table.values() for k in source} | (IGNORED if kind == "ansi" else set())
  values.update((key, colour(key)) for key in keys if key in names and key not in theirs)
  return values


def _is_ramp(values):
  """Whether base01 to 03 can be our grounds: one after the other from bg, not past halfway to fg.
  Some schemes put a darker panel at base01, or text greys at base02 and 03."""
  start, end = lightness(values["bg"]), lightness(values["fg"])
  steps = [(lightness(values[name]) - start) / ((end - start) or 1) for name in SURFACES if name in values]
  return steps == sorted(set(steps)) and all(0 < step <= .5 for step in steps)
