import os
from unittest import mock

from huemax import conf
from huemax.files import write
from huemax.tests.test_cli import CliCase


class AppThemeTest(CliCase):
  """`huemax set NAME --app APP`, and the same as a line in huemax.conf."""

  def setUp(self):
    super().setUp()
    self.conf = os.path.join(self.config, "huemax", "huemax.conf")
    self.link = os.path.join(self.state, "apps", "swarmdeck")
    self.run_cli("set", "catppuccin-mocha")

  def configure(self, text):
    os.makedirs(os.path.dirname(self.conf), exist_ok=True)
    with open(self.conf, "w") as f:
      f.write(text)

  def read(self, path):
    with open(path) as f:
      return f.read()

  def mine(self, bg):
    folder = os.path.join(self.config, "huemax", "themes", "mine")
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "colors.toml"), "w") as f:
      f.write('red = "#ff0000"\nbg = "%s"\nfg = "#ffffff"\n' % bg)

  def test_set_gives_one_app_its_own_theme(self):
    self.assertEqual(self.run_cli("set", "nord", "--app", "swarmdeck"), (0, "swarmdeck: nord (dark)\n", ""))
    self.assertEqual(self.read(os.path.join(self.link, "palette.env")), self.run_cli("show", "nord")[1])
    self.assertEqual(self.read(self.conf), "swarmdeck=nord\n")
    self.assertEqual(self.run_cli("current")[1], "catppuccin-mocha\n")
    self.assertEqual(self.run_cli("current", "--app", "swarmdeck"), (0, "nord\n", ""))
    self.assertEqual(os.listdir(os.path.dirname(self.link)), ["swarmdeck"])

  def test_the_system_theme_changes_without_it(self):
    self.run_cli("set", "nord", "--app", "swarmdeck")
    self.run_cli("set", "gruvbox-dark")
    self.assertEqual(self.run_cli("current", "--app", "swarmdeck")[1], "nord\n")
    self.assertIn("theme nord.", self.read(os.path.join(self.link, "palette.env")))

  def test_no_hook_runs_for_one_app(self):
    log = os.path.join(self.tmp.name, "log")
    self.hook("50-log", "#!/bin/sh\necho $1 >>%s\n" % log)
    self.run_cli("set", "nord", "--app", "swarmdeck")
    self.assertFalse(os.path.exists(log))

  def test_every_set_converts_it_again(self):
    # As the installer does after an update, which may bring other colours or a new version
    self.mine("#000000")
    self.run_cli("set", "mine", "--app", "swarmdeck")
    self.mine("#101010")
    self.assertEqual(self.run_cli("set", "catppuccin-mocha")[2], "")
    self.assertIn("bg=#101010\n", self.read(os.path.join(self.link, "palette.env")))

  def test_its_contrast_warning_shows_once(self):
    self.assertIn("low contrast", self.run_cli("set", "catppuccin-latte", "--app", "swarmdeck")[2])
    self.assertEqual(self.run_cli("set", "nord")[2], "")

  def test_unset_follows_the_system_theme_again(self):
    self.configure("# mine\nswarmdeck = nord\n")
    self.run_cli("set", "nord")
    self.assertEqual(self.run_cli("unset", "swarmdeck"), (0, "swarmdeck follows nord\n", ""))
    self.assertFalse(os.path.lexists(self.link))
    self.assertEqual(self.read(self.conf), "# mine\n")
    self.assertEqual(self.run_cli("unset", "swarmdeck")[0], 0)
    rc, out, err = self.run_cli("current", "--app", "swarmdeck")
    self.assertEqual((rc, out), (1, ""))
    self.assertIn("no theme of its own", err)

  def test_unset_without_a_config_makes_none(self):
    self.run_cli("unset", "swarmdeck")
    self.assertFalse(os.path.exists(self.conf))

  def test_a_line_in_the_config_counts_from_the_next_set(self):
    self.configure('# dotfiles\nSwarmdeck = "nord"\n')
    self.assertIn('not in effect yet for swarmdeck: huemax set "$(huemax current)"', self.run_cli()[2])
    self.run_cli("set", "catppuccin-mocha")
    self.assertEqual(self.run_cli("current", "--app", "swarmdeck")[1], "nord\n")
    self.assertEqual(self.run_cli()[2], "")
    self.configure("swarmdeck=\n")
    self.run_cli("set", "catppuccin-mocha")
    self.assertFalse(os.path.lexists(self.link))

  def test_the_overview_names_it(self):
    self.assertNotIn("swarmdeck", self.run_cli()[1].split("\n\n")[0])
    self.run_cli("set", "nord", "--app", "swarmdeck")
    self.assertEqual(self.run_cli()[1].split("\n\n")[0], "catppuccin-mocha (dark)\nswarmdeck: nord (dark)")

  def test_unknown_apps_and_themes(self):
    for argv in (("set", "nord", "--app", "onebar"), ("unset", "onebar"), ("current", "--app", "onebar")):
      rc, _, err = self.run_cli(*argv)
      self.assertEqual((rc, err), (1, "huemax: 'onebar' cannot have a theme of its own, only swarmdeck can\n"), argv)
    rc, _, err = self.run_cli("set", "nope", "--app", "swarmdeck")
    self.assertEqual(rc, 1)
    self.assertIn("no theme 'nope'", err)
    self.assertFalse(os.path.exists(self.conf))
    self.assertFalse(os.path.lexists(self.link))

  def test_a_theme_that_is_not_text_never_stops_the_system_theme(self):
    self.mine("#000000")
    self.run_cli("set", "mine", "--app", "swarmdeck")
    with open(os.path.join(self.config, "huemax", "themes", "mine", "colors.toml"), "wb") as f:
      f.write(b"red = \xff\xfe\n")
    rc, _, err = self.run_cli("set", "nord")
    self.assertEqual(rc, 0)
    self.assertIn("swarmdeck's theme was not updated", err)

  def test_a_bad_config_never_stops_the_system_theme(self):
    self.run_cli("set", "nord", "--app", "swarmdeck")
    self.configure("theme=nord\nnonsense\nswarmdeck=nope\n")
    rc, out, err = self.run_cli("set", "gruvbox-dark")
    self.assertEqual((rc, out), (0, "gruvbox-dark (dark)\n"))
    self.assertIn("huemax.conf:1: 'theme' cannot have", err)
    self.assertIn("huemax.conf:2: expected app = theme, not 'nonsense'", err)
    self.assertIn("swarmdeck's theme was not updated: no theme 'nope'", err)
    self.assertEqual(self.run_cli("current", "--app", "swarmdeck")[1], "nord\n")
    os.remove(self.conf)
    os.mkdir(self.conf)
    self.assertEqual(self.run_cli("set", "nord")[0], 0)

  def test_while_a_line_is_bad_no_app_loses_its_theme(self):
    self.run_cli("set", "nord", "--app", "swarmdeck")
    for text in ("swarmdeck nord\n", "swarmdeck: nord\n", "swarmdeck=\nonebar=nord\n"):
      self.configure(text)
      rc, _, err = self.run_cli("set", "gruvbox-dark")
      self.assertEqual(rc, 0)
      self.assertIn("huemax.conf:%d: " % (text.count("\n")), err)
      self.assertEqual(self.run_cli("current", "--app", "swarmdeck")[1], "nord\n", text)
      # `huemax set` would not help, so the overview does not advise it
      self.assertNotIn("not in effect", self.run_cli()[2])
    self.assertEqual(self.run_cli("unset", "swarmdeck")[0], 0)
    self.assertFalse(os.path.lexists(self.link))

  def test_a_comment_after_the_theme_is_kept(self):
    self.configure("  swarmdeck = 'nord'  # calm\r\n")
    self.assertEqual(self.run_cli("set", "gruvbox-dark")[2], "")
    self.assertEqual(self.run_cli("current", "--app", "swarmdeck")[1], "nord\n")
    self.run_cli("set", "gruvbox-dark", "--app", "swarmdeck")
    with open(self.conf, newline="") as f:
      self.assertEqual(f.read(), "swarmdeck=gruvbox-dark  # calm\r\n")
    self.configure("swarmdeck= # none\n")
    self.assertEqual(self.run_cli("set", "nord")[2], "")
    self.assertFalse(os.path.lexists(self.link))

  def test_a_failed_write_leaves_nothing_in_the_dotfiles(self):
    self.configure("# mine\n")
    with mock.patch("os.replace", side_effect=OSError("disk full")), self.assertRaises(OSError):
      conf.set_app("swarmdeck", "nord")
    with self.assertRaises(UnicodeEncodeError):  # half-way, with the file open
      write(self.conf, "x\ud800")
    self.assertEqual(os.listdir(os.path.dirname(self.conf)), ["huemax.conf"])
    self.assertEqual(self.read(self.conf), "# mine\n")

  def test_the_config_keeps_its_other_lines_its_link_and_its_mode(self):
    real = os.path.join(self.tmp.name, "dotfiles.conf")
    text = "# one\nswarmdeck = nord # old\n\n  other=1\nswarmdeck=gruvbox-dark\n# caf\udce9"
    with open(real, "w", encoding="utf-8", errors="surrogateescape") as f:
      f.write(text)
    os.chmod(real, 0o600)
    os.makedirs(os.path.dirname(self.conf), exist_ok=True)
    os.symlink(real, self.conf)
    self.run_cli("set", "catppuccin-latte", "--app", "swarmdeck")
    self.assertTrue(os.path.islink(self.conf))
    self.assertEqual(os.stat(real).st_mode & 0o777, 0o600)
    with open(real, encoding="utf-8", errors="surrogateescape") as f:
      self.assertEqual(f.read(), "# one\n\n  other=1\nswarmdeck=catppuccin-latte\n# caf\udce9")
    before = os.stat(real).st_ino
    self.run_cli("set", "catppuccin-latte", "--app", "swarmdeck")
    self.assertEqual(os.stat(real).st_ino, before)

  def test_only_apps_that_look_for_their_own_file_are_known(self):
    self.assertEqual(conf.APPS, ("swarmdeck",))
