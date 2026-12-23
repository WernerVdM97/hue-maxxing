"""Theme names, the search path and the theme file parser."""
import os
import re

from . import adapters

# (name, core, position on the wheel in degrees); order is the wheel.
HUES = (
  ("red", True, 0), ("coral", False, 15), ("orange", True, 30), ("amber", False, 45),
  ("yellow", True, 60), ("lime", False, 90), ("green", True, 120), ("teal", False, 160),
  ("cyan", True, 185), ("sky", False, 200), ("blue", True, 220), ("indigo", False, 240),
  ("purple", True, 270), ("magenta", False, 300), ("pink", True, 330), ("rose", False, 350),
)
HUE_NAMES = tuple(h[0] for h in HUES)
ROLES = (
  "bg_sunk", "bg", "surface_1", "surface_2", "surface_3", "border",
  "fg", "fg_dim", "fg_mute", "fg_faint", "on_accent",
  "accent", "ok", "warn", "error", "info", "muted",
)
NAMES = HUE_NAMES + ROLES
MODES = ("dark", "light")
FILES = ("colors.toml", "base16.yaml")  # in a theme's folder, first match wins

THEME_NAME = re.compile(r"^[a-z0-9][a-z0-9._+-]*$")
_KEY = re.compile(r"^[a-z][a-z0-9_-]*$")
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


class ThemeError(Exception):
  pass


def _xdg(var, fallback):
  v = os.environ.get(var, "")
  return v if os.path.isabs(v) else os.path.join(os.path.expanduser("~"), fallback)


def config_dir():
  return os.path.join(_xdg("XDG_CONFIG_HOME", ".config"), "huemax")


def state_dir():
  return os.path.join(_xdg("XDG_STATE_HOME", ".local/state"), "huemax")


def bundled_dir():
  return os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "themes")


def search_path():
  """Folders holding theme folders, first match wins."""
  return [os.path.join(config_dir(), "themes"), bundled_dir()]


def _file(folder):
  return next((path for path in (os.path.join(folder, name) for name in FILES) if os.path.isfile(path)), None)


def find(name):
  if not THEME_NAME.match(name):
    raise ThemeError("not a theme name: %r" % name)
  for root in search_path():
    path = _file(os.path.join(root, name))
    if path:
      return path
  raise ThemeError("no theme %r in %s" % (name, " or ".join(search_path())))


def available():
  """{name: path of its file}, user themes shadowing bundled ones."""
  found = {}
  for root in reversed(search_path()):
    try:
      entries = os.listdir(root)
    except OSError:
      continue
    for name in entries:
      path = _file(os.path.join(root, name))
      if THEME_NAME.match(name) and path:
        found[name] = path
  return dict(sorted(found.items()))


def _read(path):
  """{key: (where, value, what follows it)} of a flat TOML file: `key = "value"` or `key = value`, `#` comments.
  What follows is None when a quote is not closed, which only matters if the key is used.

  Or of a base16 scheme: the same with colons, in a `palette:` block or not. Other YAML is skipped.
  """
  yaml = path.endswith(".yaml")
  with open(path, encoding="utf-8") as f:
    lines = f.read().splitlines()
  entries = {}
  for n, raw in enumerate(lines, 1):
    line = raw.strip()
    if not line or line.startswith("#"):
      continue
    where = "%s:%d" % (path, n)
    key, sep, rest = line.partition(":" if yaml else "=")
    key, rest = key.strip().lower(), rest.strip()
    if not sep or not _KEY.match(key):
      if yaml:
        continue
      raise ThemeError("%s: expected key = value" % where)
    if rest[:1] in ('"', "'"):
      value, close, tail = rest[1:].partition(rest[0])
    else:
      value, _, tail = rest.partition(" ")
      close = True
    entries[key] = (where, value, tail.strip() if close else None)
  return entries


def parse(path, warn=None):
  """A theme file to (mode or None, {name: '#rrggbb' or another name}).

  Our own names, or a format adapters.py knows. In a file with our names unknown keys go to
  `warn` and are skipped.
  """
  entries = _read(path)
  kind = adapters.detect(set(entries))
  other = not kind and adapters.detect(set(entries) - {"bg", "fg"})
  # Its `sky` would be taken for ours. The others only fail, when the file has no hue of ours.
  if other == "catppuccin" or (other and not entries.keys() & set(HUE_NAMES)):
    raise ThemeError("%s: bg and fg mark a file as huemax's own, but the other names are %s's; take bg and fg out" % (
      path, adapters.LABELS[other]))
  if path.endswith(".yaml") and kind != "base16":
    raise ThemeError("%s: not a base16 scheme, it needs base00 and base05" % path)

  def text(key):
    where, value, tail = entries[key]
    if tail is None:
      raise ThemeError("%s: unclosed quote" % where)
    if tail and not tail.startswith("#"):
      raise ThemeError("%s: unexpected %r after the value" % (where, tail))
    return where, value

  def colour(key):
    where, value = text(key)
    if kind == "base16" and _HEX.match("#" + value):
      value = "#" + value
    if _HEX.match(value):
      return value.lower()
    if value in NAMES and key in NAMES:
      return value
    raise ThemeError("%s: %s is #rrggbb or a hue or role name, not %r" % (where, key, value))

  if kind:
    modes = [entries[key][1] for key in ("mode", "theme_type", "variant") if key in entries]
    if kind == "ansi" and os.path.exists(os.path.join(os.path.dirname(path), "light.mode")):
      modes.append("light")  # how Omarchy marked a light theme before it had a key for it
    mode = next((m for m in modes if m in MODES), None)
    return mode, adapters.translate(kind, set(entries), NAMES, colour)

  mode, values = None, {}
  for key in entries:
    if key == "mode":
      where, mode = text(key)
      if mode not in MODES:
        raise ThemeError("%s: mode is dark or light" % where)
    elif key in NAMES:
      values[key] = colour(key)
    elif warn:
      warn("%s: unknown key %r, skipped" % (entries[key][0], key))
  return mode, values
