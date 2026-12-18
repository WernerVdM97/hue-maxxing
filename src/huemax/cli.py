"""huemax list | show NAME | set NAME | current | path"""
import argparse
import os
import subprocess
import sys

from .resolve import render, resolve
from .theme import ThemeError, available, bundled_dir, config_dir, find, parse, state_dir


def _warn(msg):
  print("huemax: " + msg, file=sys.stderr)


def convert(name):
  path = find(name)
  mode, colours = resolve(*parse(path, warn=_warn))
  return mode, render(name, mode, colours)


def _write(path, text):
  tmp = "%s.%d.tmp" % (path, os.getpid())
  with open(tmp, "w", encoding="utf-8") as f:
    f.write(text)
  os.replace(tmp, path)


def current_name():
  link = os.path.join(state_dir(), "current")
  if not os.path.islink(link):
    return None
  return os.path.basename(os.readlink(link).rstrip("/")) or None


def set_theme(name):
  mode, text = convert(name)
  state = state_dir()
  folder = os.path.join(state, "themes", name)
  os.makedirs(folder, exist_ok=True)
  _write(os.path.join(folder, "palette.env"), text)
  current = os.path.join(state, "current")
  if os.path.lexists(current) and not os.path.islink(current):
    raise ThemeError("%s is not a symlink; move it away first" % current)
  # rename(2) replaces the link itself, so readers never see a missing current.
  tmp = "%s.%d.tmp" % (current, os.getpid())
  os.symlink(os.path.join("themes", name), tmp)
  os.replace(tmp, current)
  run_hooks(name, mode, os.path.join(current, "palette.env"))
  return mode


def run_hooks(name, mode, palette):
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
      rc = subprocess.call(cmd + [name, mode], env=env)
    except OSError as e:
      rc = e
    if rc != 0:
      _warn("hook %s failed (%s)" % (hook, rc))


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
  sub.required = True
  sub.add_parser("list", help="themes on the search path, * marks the current one")
  sub.add_parser("show", help="print a theme converted, change nothing").add_argument("name")
  sub.add_parser("set", help="convert a theme, make it current, run the hooks").add_argument("name")
  sub.add_parser("current", help="the current theme's name")
  sub.add_parser("path", help="where huemax reads and writes")
  args = p.parse_args(argv)

  try:
    if args.cmd == "list":
      cur, user = current_name(), os.path.join(config_dir(), "themes")
      for name, path in available().items():
        mark = "*" if name == cur else " "
        print("%s %s%s" % (mark, name, "  (yours)" if path.startswith(user + os.sep) else ""))
    elif args.cmd == "show":
      sys.stdout.write(convert(args.name)[1])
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
  except (ThemeError, OSError) as e:
    _warn(str(e))
    return 1
  return 0
