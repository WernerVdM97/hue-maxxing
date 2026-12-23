"""huemax | pick | set NAME | list | show NAME | current | path | setup APP"""
import argparse
import os
import subprocess
import sys
import tempfile

from . import delta, eza, iterm2, pi, tmux, zsh
from .files import write
from .resolve import hard_to_read, render, resolve
from .theme import ThemeError, available, bundled_dir, config_dir, find, parse, state_dir

# Apps that cannot read palette.env. Each renders a FILE in the theme's state folder; one that
# wants it elsewhere, or has to be told, also has apply().
APPS = (delta, eza, iterm2, pi, tmux, zsh)

COMMANDS = (
  ("pick", "", "choose a theme with a live preview"),
  ("set", "NAME", "switch to a theme and run your hooks"),
  ("list", "", "the themes you have, light or dark, * marks the current one"),
  ("show", "NAME", "print a theme's palette, change nothing"),
  ("current", "", "the current theme's name"),
  ("path", "", "where huemax reads and writes"),
  ("setup", "APP", "make an app use its huemax theme (pi)"),
)


def _warn(msg):
  print("huemax: " + msg, file=sys.stderr)


def convert(name, warn=_warn):
  """(mode, {path in the theme's state folder: text})"""
  path = find(name)
  mode, colours = resolve(*parse(path, warn=warn))
  weak = hard_to_read(colours)
  if weak:
    warn("low contrast: " + weak)
  files = {app.FILE: app.render(name, mode, colours) for app in APPS}
  return mode, dict(files, **{"palette.env": render(name, mode, colours)})


def current_name():
  link = os.path.join(state_dir(), "current")
  if not os.path.islink(link):
    return None
  return os.path.basename(os.readlink(link).rstrip("/")) or None


def set_theme(name, warn=_warn, hook_out=None):
  """hook_out: a file for what the hooks print, which also keeps them off our stdin."""
  mode, files = convert(name, warn)
  state = state_dir()
  folder = os.path.join(state, "themes", name)
  for path, text in files.items():
    write(os.path.join(folder, path), text)
  current = os.path.join(state, "current")
  if os.path.lexists(current) and not os.path.islink(current):
    raise ThemeError("%s is not a symlink; move it away first" % current)
  # rename(2) replaces the link itself, so readers never see a missing current.
  tmp = "%s.%d.tmp" % (current, os.getpid())
  os.symlink(os.path.join("themes", name), tmp)
  os.replace(tmp, current)
  for app in APPS:
    if hasattr(app, "apply"):
      try:
        app.apply(files[app.FILE], os.path.join(current, app.FILE))
      except OSError as e:
        warn("%s was not updated: %s" % (app.__name__.rpartition(".")[2], e))
  run_hooks(name, mode, os.path.join(current, "palette.env"), warn, hook_out)
  return mode


def run_hooks(name, mode, palette, warn=_warn, out=None):
  folder = os.path.join(config_dir(), "hooks", "theme-set.d")
  try:
    hooks = sorted(os.listdir(folder))
  except OSError:
    return
  env = dict(os.environ, HUEMAX_PALETTE=palette)
  for hook in hooks:
    path = os.path.join(folder, hook)
    if hook.startswith(".") or hook.endswith(".sample") or not os.path.isfile(path):
      continue
    # Not executable: run with bash, as Omarchy does, so its hooks work unchanged.
    cmd = [path] if os.access(path, os.X_OK) else ["bash", path]
    try:
      rc = subprocess.call(cmd + [name, mode], env=env, stdin=out and subprocess.DEVNULL, stdout=out, stderr=out)
    except OSError as e:
      rc = e
    if rc != 0:
      warn("hook %s failed (%s)" % (hook, rc))


def pick():
  if not (sys.stdin.isatty() and sys.stdout.isatty()):
    raise ThemeError("pick needs a terminal; huemax set NAME does not")
  from . import pick as picker
  done, problems = [], []
  with tempfile.TemporaryFile() as hook_out:
    def apply(name):
      mine = []
      try:
        done.append((name, set_theme(name, mine.append, hook_out)))
        ok = True
      except (ThemeError, OSError) as e:
        mine.append(str(e))
        ok = False
      problems.extend("%s: %s" % (name, text) for text in mine)
      return ok, mine

    picker.run(current_name(), apply, problems.append)
    hook_out.seek(0)
    sys.stdout.buffer.write(hook_out.read())
  for text in problems:
    _warn(text)
  if done:
    print("%s (%s)" % done[-1])


def _colour():
  return sys.stdout.isatty() and not os.environ.get("NO_COLOR") and os.environ.get("TERM") != "dumb"


def overview():
  """The current theme and the commands."""
  name, colours = current_name(), {}
  try:
    with open(os.path.join(state_dir(), "current", "palette.env"), encoding="utf-8") as f:
      colours = dict(line.strip().split("=", 1) for line in f if "=" in line and not line.startswith("#"))
  except OSError:
    pass
  mode = colours.pop("mode", None)
  ink = (lambda s, code: "\033[%sm%s\033[0m" % (code, s)) if _colour() else (lambda s, code: s)
  block = lambda c: ink("\u2588\u2588", "38;2;%d;%d;%d" % tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)))
  row = [block(colours[h]) for h in ("red", "orange", "yellow", "green", "cyan", "blue", "purple", "pink") if h in colours]
  title = ink(name or "no theme yet", "1") + (" " + ink("(%s)" % mode, "2") if mode else "")
  print("  ".join([title] + [" ".join(row)] * (bool(row) and _colour())))
  print()
  for command, arg, text in COMMANDS:
    call = (command + " " + arg).strip()
    print("%s %s%s  %s" % (ink("huemax", "2"), ink(call, "1"), " " * (9 - len(call)), ink(text, "2")))


def list_themes():
  current, user, themes = current_name(), os.path.join(config_dir(), "themes"), available()
  for name, path in themes.items():
    try:
      mode = resolve(*parse(path))[0]
    except (ThemeError, OSError, UnicodeDecodeError) as e:
      mode = "?"
      _warn("%s cannot be used: %s" % (name, e))
    mark, yours = "*" if name == current else " ", "(yours)" if path.startswith(user + os.sep) else ""
    print(("%s %-*s  %-5s  %s" % (mark, max(map(len, themes)), name, mode, yours)).rstrip())


def version():
  try:
    with open(os.path.join(os.path.dirname(bundled_dir()), "VERSION"), encoding="utf-8") as f:
      return f.readline().strip() or "unknown"
  except OSError:
    return "unknown"


def main(argv):
  p = argparse.ArgumentParser(prog="huemax", description="Switch the colour theme every tool reads.")
  p.add_argument("--version", action="version", version="huemax " + version())
  sub = p.add_subparsers(dest="cmd", metavar="COMMAND")
  for command, arg, text in COMMANDS:
    c = sub.add_parser(command, help=text)
    if arg:
      c.add_argument("name", metavar=arg)
  args = p.parse_args(argv)

  try:
    if not args.cmd:
      overview()
    elif args.cmd == "pick":
      pick()
    elif args.cmd == "list":
      list_themes()
    elif args.cmd == "show":
      sys.stdout.write(convert(args.name)[1]["palette.env"])
    elif args.cmd == "set":
      print("%s (%s)" % (args.name, set_theme(args.name)))
    elif args.cmd == "current":
      cur = current_name()
      if not cur:
        return 1
      print(cur)
    elif args.cmd == "path":
      print("palette  %s" % os.path.join(state_dir(), "current", "palette.env"))
      print("state    %s" % state_dir())
      print("config   %s" % config_dir())
      print("bundled  %s" % bundled_dir())
    elif args.cmd == "setup":
      if args.name != "pi":
        raise ThemeError("setup knows only pi")
      print("pi: huemax (was %s). Open sessions take it after /reload." % pi.setup())
  except (ThemeError, OSError) as e:
    _warn(str(e))
    return 1
  return 0
