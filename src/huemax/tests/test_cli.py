import io
import os
import stat
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from huemax.cli import main


class CliTest(unittest.TestCase):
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

  def test_current_before_any_set(self):
    self.assertEqual(self.run_cli("current")[0], 1)

  def test_list_marks_current_and_yours(self):
    mine = os.path.join(self.config, "huemax", "themes", "mine")
    os.makedirs(mine)
    with open(os.path.join(mine, "colors.toml"), "w") as f:
      f.write('red = "#ff0000"\nbg = "#000000"\nfg = "#ffffff"\n')
    self.run_cli("set", "mine")
    out = self.run_cli("list")[1].splitlines()
    self.assertIn("* mine  (yours)", out)
    self.assertIn("  nord", out)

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
