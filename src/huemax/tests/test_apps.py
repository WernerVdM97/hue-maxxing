"""The files for apps that cannot read the palette, checked with the app itself where it is installed."""
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from unittest import mock

from huemax import delta, iterm2, tmux, zsh
from huemax.cli import APPS, convert, main
from huemax.theme import NAMES

DIFF = """diff --git a/a.py b/a.py
--- a/a.py
+++ b/a.py
@@ -1 +1 @@
-def total(rows): return 41
+def total(rows): return 42
"""


def run(*cmd, **kw):
  return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, timeout=30, **kw)


def rgb(colour):
  return ";".join(str(int(colour[i:i + 2], 16)) for i in (1, 3, 5))


class AppsTest(unittest.TestCase):
  def setUp(self):
    self.home = os.path.realpath(tempfile.mkdtemp(prefix="hm", dir="/tmp"))
    self.addCleanup(shutil.rmtree, self.home, True)
    patcher = mock.patch.dict(os.environ, {"HOME": self.home, "TMUX_TMPDIR": self.home, "XDG_CONFIG_HOME": self.home + "/config",
                                           "XDG_STATE_HOME": self.home + "/state"})
    patcher.start()
    self.addCleanup(patcher.stop)
    self.current = self.home + "/state/huemax/current/"

  def set(self, name):
    err = StringIO()
    with redirect_stdout(StringIO()), redirect_stderr(err):
      self.assertEqual(main(["set", name]), 0)
    return err.getvalue()

  def colours(self):
    with open(self.current + "palette.env") as f:
      return dict(re.findall(r"(?m)^(\w+)=(#\w+)$", f.read()))

  def theme(self, name, text):
    os.makedirs(self.home + "/config/huemax/themes/" + name)
    with open(self.home + "/config/huemax/themes/%s/colors.toml" % name, "w") as f:
      f.write(text)

  def test_every_file_is_written_and_follows_the_theme(self):
    self.assertEqual(self.set("nord"), "")
    first = {}
    for app in APPS:
      with open(self.current + app.FILE) as f:
        first[app.FILE] = f.read()
    self.set("gruvbox-dark")
    for app in APPS:
      with open(self.current + app.FILE) as f:
        self.assertNotEqual(f.read(), first[app.FILE], app.FILE)

  def test_a_minimal_and_a_light_theme_render_everywhere(self):
    self.theme("tiny", 'bg = "#fafafa"\nfg = "#202020"\nred = "#c00000"\n')
    mode, files = convert("tiny")
    self.assertEqual(mode, "light")
    self.assertIn('light = "true"', files[delta.FILE])
    self.assertIn('syntax-theme = "ansi"', files[delta.FILE])

  # tmux

  def test_tmux_names_every_colour(self):
    self.set("nord")
    with open(self.current + tmux.FILE) as f:
      self.assertEqual(re.findall(r'(?m)^set -g @huemax_(\w+) "#[0-9a-f]{6}"$', f.read()), list(NAMES))

  @unittest.skipUnless(shutil.which("tmux"), "tmux is not installed")
  def test_a_running_tmux_and_onebar_follow(self):
    onebar, log = self.home + "/onebar", self.home + "/log"
    os.makedirs(onebar + "/bin")
    with open(onebar + "/bin/onebar", "w") as f:
      f.write('#!/bin/sh\necho "$1 $(tmux show -gv @huemax_mode)" >> %s\n' % log)
    os.chmod(onebar + "/bin/onebar", 0o755)
    self.assertEqual(run("tmux", "-f", "/dev/null", "new-session", "-d", "-s", "t", "sleep 60").returncode, 0)
    self.addCleanup(run, "tmux", "kill-server", env=dict(os.environ))
    self.set("nord")  # no onebar in this server
    self.assertEqual(run("tmux", "show", "-gv", "@huemax_accent").stdout, "#88c0d0\n")
    run("tmux", "set-environment", "-g", "ONEBAR_ROOT", onebar)
    self.set("gruvbox-dark")
    self.assertEqual(run("tmux", "show", "-gv", "@huemax_accent").stdout, "#fe8019\n")
    end = time.time() + 5
    while not os.path.exists(log) and time.time() < end:
      time.sleep(0.05)
    time.sleep(0.1)
    with open(log) as f:
      self.assertEqual(f.read(), "rebuild dark\n")

  # zsh

  @unittest.skipUnless(shutil.which("zsh"), "zsh is not installed")
  def test_zsh_takes_the_styles(self):
    self.set("nord")
    p = run("zsh", "-fc", 'source "$1" && print -r -- "$ZSH_HIGHLIGHT_STYLES[command]|$ZSH_HIGHLIGHT_STYLES[path]|${#ZSH_HIGHLIGHT_STYLES}"',
            "zsh", self.current + zsh.FILE)
    tokens = " ".join(tokens for _, tokens in zsh.STYLES).split()
    self.assertEqual(len(tokens), len(set(tokens)))
    self.assertEqual(p.stdout, "fg=#a3be8c|fg=#d8dee9,underline|%d\n" % len(tokens))

  # delta

  @unittest.skipUnless(shutil.which("delta"), "delta is not installed")
  def test_delta_takes_the_feature_through_gits_include(self):
    with open(self.home + "/.gitconfig", "w") as f:
      f.write("[include]\n  path = %s\n" % (self.current + delta.FILE))
    env = dict(os.environ, COLORTERM="truecolor", GIT_CONFIG_NOSYSTEM="1")
    for name in delta.SYNTAX:
      self.set(name)
      p = run("delta", "--paging=never", "--features=huemax", input=DIFF, env=env)
      self.assertEqual(p.returncode, 0, p.stdout)
      self.assertIn("1;38;2;" + rgb(self.colours()["accent"]), p.stdout)
      with open(self.current + delta.FILE) as f:
        minus = re.search(r'minus-style = "normal (#\w+)"', f.read()).group(1)
      self.assertIn("48;2;" + rgb(minus), p.stdout)

  @unittest.skipUnless(shutil.which("delta"), "delta is not installed")
  def test_deltas_syntax_themes_exist(self):
    known = {line.split("\t")[-1] for line in run("delta", "--list-syntax-themes").stdout.splitlines()}
    self.assertEqual(set(delta.SYNTAX.values()) - known, set())

  # iTerm2

  def test_iterm2_gets_one_whole_file(self):
    app = self.home + "/Library/Application Support/iTerm2"
    self.set("nord")
    self.assertFalse(os.path.exists(app), "no iTerm2 here, so nothing to write")
    os.makedirs(app)
    self.set("nord")
    self.assertEqual(os.listdir(app + "/DynamicProfiles"), ["huemax.json"])
    self.assertEqual(os.listdir(app), ["DynamicProfiles"])
    with open(app + "/DynamicProfiles/huemax.json") as f:
      (profile,) = json.load(f)["Profiles"]
    self.assertEqual({n for n in range(16) if "Ansi %d Color" % n in profile}, set(range(16)))
    self.assertEqual(profile["Background Color"], {"Red Component": 0.180392, "Green Component": 0.203922, "Blue Component": 0.25098,
                                                   "Alpha Component": 1, "Color Space": "sRGB"})

  def test_iterm2_black_stays_darker_than_white_in_a_light_theme(self):
    self.theme("paper", 'bg = "#fafafa"\nfg = "#202020"\nred = "#c00000"\n')
    for name in ("paper", "nord"):
      (profile,) = json.loads(convert(name)[1][iterm2.FILE])["Profiles"]
      light = [sum(v for k, v in profile["Ansi %d Color" % n].items() if k.startswith(("Red", "Green", "Blue"))) for n in (0, 8, 7, 15)]
      self.assertEqual(light, sorted(light), name)


if __name__ == "__main__":
  unittest.main()
