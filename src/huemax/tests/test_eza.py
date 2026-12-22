import os
import re
import shutil
import subprocess
import tempfile
import unittest

from huemax import eza
from huemax.resolve import resolve
from huemax.theme import NAMES, find, parse


def rgb(colour):
  return ";".join(str(int(colour[i:i + 2], 16)) for i in (1, 3, 5))


def leaves(tree):
  for value in tree.values():
    if isinstance(value, dict):
      yield from leaves(value)
    else:
      yield value


class RenderTest(unittest.TestCase):
  def setUp(self):
    self.colours = {name: "#%06x" % i for i, name in enumerate(NAMES)}
    self.lines = eza.render("nord", "dark", self.colours).splitlines()

  def test_names_the_theme_and_warns_off_edits(self):
    self.assertEqual(self.lines[0], "# huemax theme nord. Generated, edits are overwritten.")

  def test_nested_and_top_level_styles(self):
    blue, mute = self.colours["blue"], self.colours["fg_mute"]
    self.assertEqual(self.lines[1], "filekinds:")
    self.assertIn('  directory: {foreground: "%s", is_bold: true, is_dimmed: false, is_underline: false}' % blue, self.lines)
    self.assertIn('date: {foreground: "%s", is_bold: false, is_dimmed: false, is_underline: false}' % mute, self.lines)
    self.assertIn("  selinux:", self.lines)
    self.assertIn("    user: ", "\n".join(self.lines))

  def test_background(self):
    line = next(l for l in self.lines if l.startswith("  multi_link_file:"))
    self.assertIn('background: "%s"' % self.colours["surface_1"], line)

  def test_every_style_uses_our_names(self):
    words = {w for style in leaves(eza.STYLES) for w in style.split()}
    self.assertEqual(words - set(NAMES) - {"on", "bold", "underline"}, set())


@unittest.skipUnless(shutil.which("eza"), "eza is not installed")
class RealEzaTest(unittest.TestCase):
  """eza ignores a theme it cannot parse without a word, so ask eza itself."""

  def setUp(self):
    tmp = tempfile.TemporaryDirectory()
    self.addCleanup(tmp.cleanup)
    self.config = os.path.join(tmp.name, "config")
    self.files = os.path.join(tmp.name, "files")
    os.makedirs(self.config)
    os.makedirs(os.path.join(self.files, "folder"))
    self.colours = resolve(*parse(find("nord")))[1]
    with open(os.path.join(self.config, "theme.yml"), "w") as f:
      f.write(eza.render("nord", "dark", self.colours))
    for name in ("a.png", "a.mp4", "a.mp3", "a.flac", "a.pem", "a.pdf", "a.zip", "a.tmp", "a.pyc",
                 "Makefile", "a.py", "plain", "run", "open", "linked"):
      with open(os.path.join(self.files, name), "w") as f:
        f.write("x")
    os.chmod(os.path.join(self.files, "run"), 0o4755)
    os.chmod(os.path.join(self.files, "open"), 0o666)
    os.link(os.path.join(self.files, "linked"), os.path.join(self.files, "linked2"))
    os.symlink("folder", os.path.join(self.files, "good"))
    os.symlink("nowhere", os.path.join(self.files, "broken"))
    os.mkfifo(os.path.join(self.files, "pipe"))

  def eza(self, *args):
    env = dict(os.environ, EZA_CONFIG_DIR=self.config, LS_COLORS="", EZA_COLORS="", EXA_COLORS="")
    env.pop("NO_COLOR", None)
    return subprocess.run(["eza", "--color=always"] + list(args) + [self.files], env=env, check=True,
                          stdout=subprocess.PIPE, universal_newlines=True).stdout

  def test_kinds_take_the_palette(self):
    out = self.eza("-1")
    self.assertIn("\x1b[1;38;2;%smfolder" % rgb(self.colours["blue"]), out)
    self.assertIn("\x1b[1;38;2;%smrun" % rgb(self.colours["green"]), out)
    self.assertIn("\x1b[38;2;%smgood" % rgb(self.colours["cyan"]), out)

  def test_no_colour_comes_from_ezas_own_theme(self):
    out = self.eza("-la", "--header", "--group", "--links", "--inode", "--blocksize", "--octal-permissions")
    used = set()
    for sgr in re.findall(r"\x1b\[([0-9;]*)m", out):
      used.update(re.sub(r"[34]8;2;\d+;\d+;\d+", "", sgr).split(";"))
    self.assertEqual(used - {"", "0", "1", "4"}, set())


if __name__ == "__main__":
  unittest.main()
