"""~/.config/huemax/huemax.conf: `app = theme` lines, parsed and never run, to keep in a dotfiles repo."""
import os
import re

from .files import write
from .theme import ThemeError, config_dir

# Those that read apps/<app>/palette.env in the state folder before current/palette.env
APPS = ("swarmdeck",)
# app, theme, and what follows it: a comment after a space, a carriage return
_LINE = re.compile(r"([^=#]*)=(.*?)((?:\s+#.*)?\s*)$")


def path():
  return os.path.join(config_dir(), "huemax.conf")


def check(app):
  if app not in APPS:
    raise ThemeError("%r cannot have a theme of its own, only %s can" % (app, " and ".join(APPS)))


def _lines():
  try:
    # surrogateescape: a byte that is not UTF-8 is written back as it was
    with open(path(), encoding="utf-8", errors="surrogateescape", newline="") as f:
      return f.read().split("\n")
  except FileNotFoundError:
    return []


def _pair(line):
  """(app, theme, what follows it), or None for a blank line, a comment or something else."""
  m = _LINE.match(line)
  return m and (m.group(1).strip().lower(), m.group(2).strip().strip("\"'"), m.group(3))


def read(warn):
  """({app: theme}, whether all lines were good). A line that means nothing goes to `warn`."""
  out, good = {}, True
  for n, line in enumerate(_lines(), 1):
    pair = _pair(line)
    try:
      if pair:
        check(pair[0])
        out[pair[0]] = pair[1]
      elif line.strip() and not line.strip().startswith("#"):
        raise ThemeError("expected app = theme, not %r" % line.strip())
    except ThemeError as e:
      good = False
      warn("%s:%d: %s" % (path(), n, e))
  return {app: theme for app, theme in out.items() if theme}, good


def set_app(app, theme):
  """Puts the app's line in place of its last one, or takes it out for theme None. Other lines stay."""
  old = _lines()
  at = [i for i, line in enumerate(old) if (_pair(line) or ("",))[0] == app]
  new = [line for i, line in enumerate(old) if i not in at[:-1 if theme else None]]
  if theme:
    line = "%s=%s" % (app, theme)
    if at:
      new[at[-1] - len(at) + 1] = line + _pair(old[at[-1]])[2]
    else:
      new[len(new) - (new[-1:] == [""]):] = [line, ""]
  if new == old:
    return
  target = os.path.realpath(path())  # often a link into the dotfiles
  mode = os.stat(target).st_mode & 0o777 if os.path.exists(target) else None
  write(target, "\n".join(new))
  if mode is not None:
    os.chmod(target, mode)
