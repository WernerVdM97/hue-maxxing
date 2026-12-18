"""Theme names, the search path and the colors.toml parser."""
import os
import re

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

THEME_NAME = re.compile(r"^[a-z0-9][a-z0-9._+-]*$")
_KEY = re.compile(r"^[a-z][a-z0-9_]*$")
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


def find(name):
  if not THEME_NAME.match(name):
    raise ThemeError("not a theme name: %r" % name)
  for root in search_path():
    path = os.path.join(root, name, "colors.toml")
    if os.path.isfile(path):
      return path
  raise ThemeError("no theme %r in %s" % (name, " or ".join(search_path())))


def available():
  """{name: colors.toml path}, user themes shadowing bundled ones."""
  found = {}
  for root in reversed(search_path()):
    try:
      entries = os.listdir(root)
    except OSError:
      continue
    for name in entries:
      path = os.path.join(root, name, "colors.toml")
      if THEME_NAME.match(name) and os.path.isfile(path):
        found[name] = path
  return dict(sorted(found.items()))


def parse(path, warn=None):
  """colors.toml to (mode or None, {name: '#rrggbb' or another name}).

  Flat TOML only: `key = "value"` or `key = value`, `#` comments. Unknown keys go to
  `warn` and are skipped.
  """
  mode, values = None, {}
  with open(path, encoding="utf-8") as f:
    lines = f.read().splitlines()
  for n, raw in enumerate(lines, 1):
    line = raw.strip()
    if not line or line.startswith("#"):
      continue
    where = "%s:%d" % (path, n)
    key, sep, rest = line.partition("=")
    key, rest = key.strip(), rest.strip()
    if not sep or not _KEY.match(key):
      raise ThemeError("%s: expected key = value" % where)
    if rest.startswith('"'):
      value, close, tail = rest[1:].partition('"')
      if not close:
        raise ThemeError("%s: unclosed quote" % where)
    else:
      value, _, tail = rest.partition(" ")
    tail = tail.strip()
    if tail and not tail.startswith("#"):
      raise ThemeError("%s: unexpected %r after the value" % (where, tail))
    if key == "mode":
      if value not in ("dark", "light"):
        raise ThemeError("%s: mode is dark or light" % where)
      mode = value
    elif key not in NAMES:
      if warn:
        warn("%s: unknown key %r, skipped" % (where, key))
    elif _HEX.match(value):
      values[key] = value.lower()
    elif value in NAMES:
      values[key] = value
    else:
      raise ThemeError("%s: %s is #rrggbb or a hue or role name, not %r" % (where, key, value))
  return mode, values
