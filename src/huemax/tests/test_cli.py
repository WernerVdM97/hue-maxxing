import io
import os
import stat
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from huemax.cli import main


class CliCase(unittest.TestCase):
  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.addCleanup(self.tmp.cleanup)
    self.config = os.path.join(self.tmp.name, "config")
    self.state = os.path.join(self.tmp.name, "state", "huemax")
    env = {"XDG_CONFIG_HOME": self.config, "XDG_STATE_HOME": os.path.dirname(self.state)}
    patcher = mock.patch.dict(os.environ, env)
    patcher.start()
    self.addCleanup(patcher.stop)

  def run_cli(self, *argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
      rc = main(list(argv))
    return rc, out.getvalue(), err.getvalue()

  def hook(self, name, body, executable=True):
    folder = os.path.join(self.config, "huemax", "hooks", "theme-set.d")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name)
    with open(path, "w") as f:
      f.write(body)
    if executable:
      os.chmod(path, stat.S_IRWXU)
    return path


class CliTest(CliCase):
  def test_show_changes_nothing(self):
    rc, out, _ = self.run_cli("show", "nord")
    self.assertEqual(rc, 0)
    self.assertTrue(out.startswith("mode=dark\n"))
    self.assertFalse(os.path.exists(self.state))

  def test_set_writes_and_links(self):
    rc, out, _ = self.run_cli("set", "nord")
    self.assertEqual((rc, out), (0, "nord (dark)\n"))
    current = os.path.join(self.state, "current")
    self.assertEqual(os.readlink(current), os.path.join("themes", "nord"))
    with open(os.path.join(current, "palette.env")) as f:
      self.assertIn("fg=#d8dee9\n", f.read())
    self.run_cli("set", "gruvbox-dark")
    self.assertEqual(self.run_cli("current")[1], "gruvbox-dark\n")
    self.assertTrue(os.path.isfile(os.path.join(self.state, "themes", "nord", "palette.env")))
    self.assertEqual([f for f in os.listdir(self.state) if f.endswith(".tmp")], [])

  def test_set_writes_the_eza_theme(self):
    theme = os.path.join(self.state, "current", "eza", "theme.yml")
    self.run_cli("set", "nord")
    with open(theme) as f:
      self.assertIn("#5e81ac", f.read())
    self.run_cli("set", "gruvbox-dark")
    with open(theme) as f:
      self.assertIn("theme gruvbox-dark", f.readline())

  def test_current_before_any_set(self):
    self.assertEqual(self.run_cli("current")[0], 1)

  def test_list_marks_current_and_yours(self):
    mine = os.path.join(self.config, "huemax", "themes", "mine")
    os.makedirs(mine)
    with open(os.path.join(mine, "colors.toml"), "w") as f:
      f.write('red = "#ff0000"\nbg = "#000000"\nfg = "#ffffff"\n')
    self.run_cli("set", "mine")
    out = [" ".join(line.split()) for line in self.run_cli("list")[1].splitlines()]
    self.assertIn("* mine dark (yours)", out)
    self.assertIn("nord dark", out)

  def test_list_tags_light_themes_and_ones_it_cannot_read(self):
    for name, text in (("paper", 'red = "#ff0000"\nbg = "#ffffff"\nfg = "#000000"\n'), ("broken", "nonsense\n")):
      folder = os.path.join(self.config, "huemax", "themes", name)
      os.makedirs(folder)
      with open(os.path.join(folder, "colors.toml"), "w") as f:
        f.write(text)
    rc, out, err = self.run_cli("list")
    self.assertEqual(rc, 0)
    self.assertEqual([line.split()[:2] for line in out.splitlines() if "yours" in line], [["broken", "?"], ["paper", "light"]])
    self.assertIn("broken cannot be used", err)

  def test_low_contrast_warns_and_the_theme_is_set_all_the_same(self):
    folder = os.path.join(self.config, "huemax", "themes", "pale")
    os.makedirs(folder)
    with open(os.path.join(folder, "colors.toml"), "w") as f:
      f.write('red = "#ffcccc"\nbg = "#ffffff"\nfg = "#aaaaaa"\n')
    for command in ("show", "set"):
      rc, _, err = self.run_cli(command, "pale")
      self.assertEqual((rc, err.count("\n")), (0, 1), err)
      self.assertIn("low contrast: fg on bg 2.32:1", err)
    self.assertEqual(self.run_cli("current")[1], "pale\n")
    self.assertEqual(self.run_cli("set", "nord")[2], "")

  def test_hooks_get_name_mode_and_palette(self):
    log = os.path.join(self.tmp.name, "log")
    self.hook("10-exec", '#!/bin/sh\necho "exec $1 $2 $HUEMAX_PALETTE" >> %s\n' % log)
    self.hook("20-bash", 'echo "bash $1 $2" >> %s\n' % log, executable=False)
    self.hook("30-skip.sample", 'echo sample >> %s\n' % log)
    self.run_cli("set", "nord")
    with open(log) as f:
      lines = f.read().splitlines()
    palette = os.path.join(self.state, "current", "palette.env")
    self.assertEqual(lines, ["exec nord dark %s" % palette, "bash nord dark"])

  def test_failing_hook_does_not_fail_set(self):
    self.hook("10-fail", "#!/bin/sh\nexit 3\n")
    rc, _, err = self.run_cli("set", "nord")
    self.assertEqual(rc, 0)
    self.assertIn("10-fail failed (3)", err)

  def test_alone_it_shows_the_theme_and_the_commands(self):
    rc, out, err = self.run_cli()
    self.assertEqual((rc, err), (0, ""))
    self.assertIn("no theme yet", out)
    self.run_cli("set", "nord")
    out = self.run_cli()[1]
    self.assertEqual(out.splitlines()[0], "nord (dark)")
    for command in ("pick", "set NAME", "list", "show NAME", "current", "path"):
      self.assertIn("huemax %s " % command, out)
    self.assertNotIn("\x1b", out)

  def test_alone_on_a_terminal_it_is_in_the_themes_colours(self):
    self.run_cli("set", "nord")
    with mock.patch("huemax.cli._colour", return_value=True):
      self.assertIn("38;2;94;129;172m", self.run_cli()[1])

  def test_pick_needs_a_terminal(self):
    rc, _, err = self.run_cli("pick")
    self.assertEqual(rc, 1)
    self.assertIn("needs a terminal", err)

  def test_errors(self):
    rc, _, err = self.run_cli("set", "nope")
    self.assertEqual(rc, 1)
    self.assertIn("no theme 'nope'", err)
    os.makedirs(os.path.join(self.state, "current"))
    rc, _, err = self.run_cli("set", "nord")
    self.assertEqual(rc, 1)
    self.assertIn("not a symlink", err)


if __name__ == "__main__":
  unittest.main()
