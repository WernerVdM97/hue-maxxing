"""huemax | pick | set NAME | unset APP | list | show NAME | current | path | setup APP"""
import argparse
import os
import subprocess
import sys
import tempfile

from . import conf, delta, eza, iterm2, pi, tmux, zsh
from .files import write
from .resolve import hard_to_read, render, resolve
from .theme import ThemeError, available, bundled_dir, config_dir, find, parse, state_dir

# Apps that cannot read palette.env. Each renders a FILE in the theme's state folder; one that
# wants it elsewhere, or has to be told, also has apply().
APPS = (delta, eza, iterm2, pi, tmux, zsh)

COMMANDS = (
  ("pick", "", "choose a theme with a live preview"),
  ("set", "NAME", "switch to a theme and run your hooks"),
  ("unset", "APP", "let an app with its own theme follow the current one again"),
  ("list", "", "the themes you have, light or dark, * marks the current one"),
  ("show", "NAME", "print a theme's palette, change nothing"),
  ("current", "", "the current theme's name"),
  ("path", "", "where huemax reads and writes"),
  ("setup", "APP", "make an app use its huemax theme (pi)"),
)
FOR_ONE = ("pick", "set", "current")  # take --app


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


def current_name(app=None):
  """The current theme, or an app's own; None when there is none."""
  link = _link(app)
  if not os.path.islink(link):
    return None
  return os.path.basename(os.readlink(link).rstrip("/")) or None


def _link(app=None):
  return os.path.join(state_dir(), *(("apps", app) if app else ("current",)))


def _install(name, files, app=None):
  """Writes a converted theme and points `current`, or the app's own link, at it."""
  folder, link = os.path.join(state_dir(), "themes", name), _link(app)
  for path, text in files.items():
    write(os.path.join(folder, path), text)
  if os.path.lexists(link) and not os.path.islink(link):
    raise ThemeError("%s is not a symlink; move it away first" % link)
  os.makedirs(os.path.dirname(link), exist_ok=True)
  # rename(2) replaces the link itself, so readers never see it missing.
  tmp = "%s.%d.tmp" % (link, os.getpid())
  os.symlink(os.path.relpath(folder, os.path.dirname(link)), tmp)
  os.replace(tmp, link)


def set_theme(name, warn=_warn, hook_out=None):
  """hook_out: a file for what the hooks print, which also keeps them off our stdin."""
  mode, files = convert(name, warn)
  _install(name, files)
  current = _link()
  sync_apps(warn)
  for app in APPS:
    if hasattr(app, "apply"):
      try:
        app.apply(files[app.FILE], os.path.join(current, app.FILE))
      except OSError as e:
        warn("%s was not updated: %s" % (app.__name__.rpartition(".")[2], e))
  run_hooks(name, mode, os.path.join(current, "palette.env"), warn, hook_out)
  return mode


def set_app_theme(app, name, warn=_warn):
  """A theme for one app; None lets it follow the current one again. No hooks: they recolour the rest."""
  conf.check(app)
  mode, files = convert(name, warn) if name else (None, None)
  conf.set_app(app, name)
  if name:
    _install(name, files, app)
  elif os.path.islink(_link(app)):
    os.remove(_link(app))
  return mode


def sync_apps(warn):
  """Brings the apps' own themes in line with huemax.conf. Converted again each time: the config, a
  theme or huemax itself may have changed. While a line is bad no app loses its theme: it may be its line."""
  try:
    wanted, good = conf.read(warn)
  except OSError as e:
    warn(str(e))
    return
  for app in conf.APPS:
    try:
      if app in wanted:
        _install(wanted[app], convert(wanted[app], lambda _: None)[1], app)
      elif good and os.path.islink(_link(app)):
        os.remove(_link(app))
    except (ThemeError, OSError, UnicodeDecodeError) as e:
      warn("%s's theme was not updated: %s" % (app, e))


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


def pick(app=None):
  if not (sys.stdin.isatty() and sys.stdout.isatty()):
    raise ThemeError("pick needs a terminal; huemax set NAME does not")
  from . import pick as picker
  done, problems = [], []
  with tempfile.TemporaryFile() as hook_out:
    def apply(name):
      mine = []
      try:
        done.append((name, set_app_theme(app, name, mine.append) if app else set_theme(name, mine.append, hook_out)))
        ok = True
      except (ThemeError, OSError) as e:
        mine.append(str(e))
        ok = False
      problems.extend("%s: %s" % (name, text) for text in mine)
      return ok, mine

    picker.run(app and current_name(app) or current_name(), apply, problems.append, app)
    hook_out.seek(0)
    sys.stdout.buffer.write(hook_out.read())
  for text in problems:
    _warn(text)
  if done:
    print(_said(*done[-1], app=app))


def _said(name, mode, app=None):
  return "%s%s (%s)" % (app + ": " if app else "", name, mode)


def _colour():
  return sys.stdout.isatty() and not os.environ.get("NO_COLOR") and os.environ.get("TERM") != "dumb"


def overview():
  """The current theme, the apps with their own, and the commands."""
  ink = (lambda s, code: "\033[%sm%s\033[0m" % (code, s)) if _colour() else (lambda s, code: s)
  _swatch(ink)
  try:
    wanted, good = conf.read(_warn)
  except OSError as e:
    _warn(str(e))
    wanted, good = {}, False
  for app in conf.APPS:
    own = current_name(app)
    if own:
      _swatch(ink, app)
    if wanted.get(app) != own and (good or app in wanted):
      _warn('huemax.conf is not in effect yet for %s: huemax set "$(huemax current)"' % app)
  print()
  for command, arg, text in COMMANDS:
    call = (command + " " + arg).strip()
    print("%s %s%s  %s" % (ink("huemax", "2"), ink(call, "1"), " " * (9 - len(call)), ink(text, "2")))
  print("\n" + ink("%s and %s take --app APP for one app: %s" % (", ".join(FOR_ONE[:-1]), FOR_ONE[-1], ", ".join(conf.APPS)), "2"))


def _swatch(ink, app=None):
  name, colours = current_name(app), {}
  try:
    with open(os.path.join(_link(app), "palette.env"), encoding="utf-8") as f:
      colours = dict(line.strip().split("=", 1) for line in f if "=" in line and not line.startswith("#"))
  except OSError:
    pass
  mode = colours.pop("mode", None)
  block = lambda c: ink("\u2588\u2588", "38;2;%d;%d;%d" % tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)))
  row = [block(colours[h]) for h in ("red", "orange", "yellow", "green", "cyan", "blue", "purple", "pink") if h in colours]
  title = (ink(app + ": ", "2") if app else "") + ink(name or "no theme yet", "1") + (" " + ink("(%s)" % mode, "2") if mode else "")
  print("  ".join([title] + [" ".join(row)] * (bool(row) and _colour())))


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
    if command in FOR_ONE:
      c.add_argument("--app", metavar="APP", help="only for this app: " + ", ".join(conf.APPS))
  args = p.parse_args(argv)
  app = getattr(args, "app", None)

  try:
    if app is not None:
      conf.check(app)
    if not args.cmd:
      overview()
    elif args.cmd == "pick":
      pick(app)
    elif args.cmd == "list":
      list_themes()
    elif args.cmd == "show":
      sys.stdout.write(convert(args.name)[1]["palette.env"])
    elif args.cmd == "set":
      print(_said(args.name, set_app_theme(app, args.name) if app else set_theme(args.name), app))
    elif args.cmd == "unset":
      set_app_theme(args.name, None)
      print("%s follows %s" % (args.name, current_name() or "the current theme"))
    elif args.cmd == "current":
      cur = current_name(app)
      if not cur:
        if app:
          _warn("%s has no theme of its own, it follows %s" % (app, current_name() or "the current one"))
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
