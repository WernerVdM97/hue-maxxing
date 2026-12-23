"""install.sh against a local tarball, or this clone, with a temporary HOME."""
import io
import os
import shutil
import subprocess
import tarfile
import tempfile
import unittest

ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
INSTALL = os.path.join(ROOT, "install.sh")
# /bin/bash is 3.2 on macOS: the installer must run there.
BASH = "/bin/bash" if os.path.exists("/bin/bash") else shutil.which("bash")
SKIP = {".git", "__pycache__"}
_work = {}


def build_tar(dest, version=None):
  def keep(info):
    return None if any(p in SKIP for p in info.name.split("/")) else info
  with tarfile.open(dest, "w:gz") as t:
    t.add(ROOT, arcname="hue-maxxing-test", filter=keep)
    if version:
      data = (version + "\n").encode()
      info = tarfile.TarInfo("hue-maxxing-test/VERSION")
      info.size, info.mode = len(data), 0o644
      t.addfile(info, io.BytesIO(data))


def setUpModule():
  _work["dir"] = tempfile.mkdtemp(prefix="huemax-inst-")
  _work["tar"] = os.path.join(_work["dir"], "a.tar.gz")
  _work["tar2"] = os.path.join(_work["dir"], "b.tar.gz")
  build_tar(_work["tar"])
  build_tar(_work["tar2"], "9.9.9")
  with open(os.path.join(ROOT, "VERSION")) as f:
    _work["version"] = f.read().strip()


def tearDownModule():
  shutil.rmtree(_work["dir"], True)


class InstallTest(unittest.TestCase):
  def setUp(self):
    self.home = os.path.realpath(tempfile.mkdtemp(prefix="huemax-home-"))
    self.addCleanup(shutil.rmtree, self.home, True)
    self.data = self.home + "/.local/share/huemax"
    self.state = self.home + "/.local/state/huemax"
    self.bin = self.home + "/.local/bin"

  def env(self, **extra):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("XDG_", "HUEMAX_", "PI_"))}
    env.update(HOME=self.home, TMPDIR=self.home)
    env.update(extra)
    return env

  def install(self, *args, tar=True, **extra):
    if tar:
      extra["HUEMAX_TARBALL"] = tar if isinstance(tar, str) else _work["tar"]
    p = subprocess.run([BASH, INSTALL] + list(args), env=self.env(**extra), stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, universal_newlines=True, timeout=60)
    return p.returncode, p.stdout, p.stderr

  def huemax(self, *args):
    p = subprocess.run([self.bin + "/huemax"] + list(args), env=self.env(), stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, universal_newlines=True, timeout=30)
    return p.returncode, p.stdout.strip()

  def test_release_install(self):
    rc, out, err = self.install()
    self.assertEqual(rc, 0, err)
    v = _work["version"]
    self.assertTrue(os.access("%s/%s/bin/huemax" % (self.data, v), os.X_OK))
    self.assertEqual(os.readlink(self.data + "/current"), v)
    self.assertEqual(os.readlink(self.bin + "/huemax"), self.data + "/current/bin/huemax")
    self.assertEqual(self.huemax("--version"), (0, "huemax " + v))
    self.assertEqual(os.readlink(self.state + "/current"), "themes/catppuccin-mocha")
    self.assertTrue(os.path.isfile(self.state + "/current/palette.env"))
    self.assertIn("set       catppuccin-mocha", out)

  def test_theme_option(self):
    self.install("--theme", "nord")
    self.assertEqual(self.huemax("current"), (0, "nord"))

  def test_upgrade_keeps_the_theme(self):
    self.install()
    self.huemax("set", "gruvbox-dark")
    os.remove(self.state + "/current/eza/theme.yml")  # as if the old version did not write it
    rc, out, err = self.install(tar=_work["tar2"])
    self.assertEqual(rc, 0, err)
    self.assertEqual(os.readlink(self.data + "/current"), "9.9.9")
    self.assertFalse(os.path.exists(self.data + "/" + _work["version"]))
    self.assertEqual(self.huemax("current"), (0, "gruvbox-dark"))
    self.assertIn("kept      gruvbox-dark", out)
    self.assertTrue(os.path.isfile(self.state + "/current/eza/theme.yml"))

  def test_upgrade_converts_the_themes_of_single_apps_again(self):
    self.install()
    self.huemax("set", "nord", "--app", "swarmdeck")
    palette = self.state + "/apps/swarmdeck/palette.env"
    with open(palette, "w") as f:
      f.write("from an older version\n")
    self.assertEqual(self.install()[0], 0)
    with open(palette) as f:
      self.assertIn("huemax theme nord", f.read())
    self.install("--uninstall")
    self.assertFalse(os.path.exists(self.state))
    self.assertTrue(os.path.isfile(self.home + "/.config/huemax/huemax.conf"))

  def test_a_clone_is_linked(self):
    rc, out, err = self.install(tar=False)
    self.assertEqual(rc, 0, err)
    self.assertEqual(os.readlink(self.bin + "/huemax"), ROOT + "/bin/huemax")
    self.assertFalse(os.path.exists(self.data))
    self.assertEqual(self.huemax("current"), (0, "catppuccin-mocha"))

  def test_a_foreign_command_is_not_overwritten(self):
    os.makedirs(self.bin)
    with open(self.bin + "/huemax", "w") as f:
      f.write("mine\n")
    rc, out, err = self.install()
    self.assertEqual(rc, 1)
    self.assertIn("not a link", err)
    self.assertFalse(os.path.exists(self.data))

  def test_a_failed_or_interrupted_run_keeps_the_version_that_worked(self):
    self.assertEqual(self.install()[0], 0)
    stubs = self.home + "/stubs"
    os.makedirs(stubs)
    for stub in ("exit 1", 'case "$1" in */x) kill -INT $PPID; sleep 1; exit 1;; esac; exec /bin/mv "$@"',
                 'case "$1" in */.new.*) exit 1;; esac; exec /bin/mv "$@"'):
      with open(stubs + "/mv", "w") as f:
        f.write("#!/bin/sh\n" + stub + "\n")
      os.chmod(stubs + "/mv", 0o755)
      self.assertNotEqual(self.install(PATH=stubs + ":" + os.environ["PATH"])[0], 0, stub)
      self.assertEqual(self.huemax("--version"), (0, "huemax " + _work["version"]), stub)
      self.assertEqual([n for n in os.listdir(self.data) if n.startswith((".new", ".old"))], [], stub)
    self.assertEqual(self.install()[0], 0)

  def test_a_link_to_something_else_is_left_alone(self):
    other = self.home + "/venv/bin/huemax"
    os.makedirs(os.path.dirname(other))
    open(other, "w").close()
    os.makedirs(self.bin)
    os.symlink(other, self.bin + "/huemax")
    self.assertEqual(self.install()[0], 1)
    self.install("--uninstall")
    self.assertEqual(os.readlink(self.bin + "/huemax"), other)
    os.remove(other)  # a clone that moved leaves a dead link, which may be replaced
    self.assertEqual(self.install()[0], 0)

  def test_a_link_to_a_clone_can_become_a_release_and_back(self):
    self.install(tar=False)
    self.assertEqual(self.install()[0], 0)
    self.assertEqual(os.readlink(self.bin + "/huemax"), self.data + "/current/bin/huemax")
    self.assertEqual(self.install(tar=False)[0], 0)
    self.assertEqual(os.readlink(self.bin + "/huemax"), ROOT + "/bin/huemax")

  def test_odd_refs_and_a_relative_data_home(self):
    for ref in ("current", "..", ".x", "-x"):
      self.assertEqual(self.install("--ref=" + ref)[0], 1, ref)
    self.assertEqual(self.install(XDG_DATA_HOME="rel")[0], 0)
    self.assertEqual(self.huemax("--version")[0], 0)

  def test_a_tarball_that_is_not_huemax_is_refused(self):
    bad = os.path.join(self.home, "bad.tar.gz")
    with tarfile.open(bad, "w:gz") as t:
      t.add(INSTALL, arcname="x/install.sh")
    rc, out, err = self.install(tar=bad)
    self.assertEqual(rc, 1)
    self.assertIn("does not look like a huemax release", err)

  def test_uninstall_keeps_config(self):
    pi_theme = self.home + "/.pi/agent/themes/huemax.json"
    os.makedirs(self.home + "/.pi/agent")
    self.install()
    self.assertTrue(os.path.isfile(pi_theme))
    mine = self.home + "/.config/huemax/themes/mine"
    os.makedirs(mine)
    rc, out, err = self.install("--uninstall", tar=False)
    self.assertEqual(rc, 0, err)
    for gone in (self.bin + "/huemax", self.data, self.state, pi_theme):
      self.assertFalse(os.path.lexists(gone), gone)
    self.assertTrue(os.path.isdir(mine))
    self.assertFalse(os.path.exists(self.bin), "the installer made ~/.local/bin, so it goes too")

  def test_options(self):
    self.assertEqual(self.install("--help")[0], 0)
    rc, out, err = self.install("--nope")
    self.assertEqual(rc, 1)
    self.assertIn("unknown option", err)


if __name__ == "__main__":
  unittest.main()
