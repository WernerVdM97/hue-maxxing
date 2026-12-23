import fcntl
import os
import pty
import re
import select
import signal
import struct
import sys
import tempfile
import termios
import time
import unittest
from unittest import mock

from huemax import pick
from huemax.cli import convert

BIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "bin", "huemax")


def text(screen):
  return "\n".join("".join(c[0] for c in row) for row in screen.cells)


class PickerTest(unittest.TestCase):
  def setUp(self):
    self.asked = []
    self.p = pick.Picker(pick.load(lambda problem: self.fail(problem)), "nord", self.asked.append)
    self.names = [name for name, _, _ in self.p.themes]
    self.draw()

  def draw(self, w=120, h=40):
    self.screen = self.p.draw(w, h)
    return text(self.screen)

  def key(self, *keys):
    for k in keys:
      self.assertTrue(self.p.handle(("key", k)))
    return self.draw()

  def selected(self):
    return self.names[self.p.sel]

  def card(self, name):
    """A cell on the theme's card."""
    return next((x, y) for y in range(self.screen.h) for x in range(self.screen.w) if self.screen.at(y, x) == ("theme", self.names.index(name)))

  def test_opens_on_the_current_theme(self):
    self.assertEqual(self.selected(), "nord")
    out = self.draw()
    for name in self.names:
      self.assertIn(name, out)
    self.assertEqual(out.count("\u2713"), 1)

  def test_browsing_only_previews(self):
    before = self.screen.cells[0][-1][2]
    self.key("up")
    self.assertEqual(self.selected(), self.names[self.names.index("nord") - 1])
    self.p.handle(("hover",) + self.card("catppuccin-mocha"))
    self.draw()
    self.assertEqual(self.selected(), "catppuccin-mocha")
    self.assertNotEqual(self.screen.cells[0][-1][2], before)
    self.assertEqual(self.asked, [])

  def test_the_ends_of_the_list(self):
    self.key(*["down"] * 20)
    self.assertEqual(self.selected(), self.names[-1])
    self.key(*["up"] * 20)
    self.assertEqual(self.selected(), self.names[0])

  def test_enter_and_click_set_it(self):
    self.key("up", "enter")
    self.p.handle(("click",) + self.card("nord"))
    self.assertEqual(self.asked, [self.names[self.names.index("nord") - 1], "nord"])

  def test_the_tick_waits_for_the_answer(self):
    self.key("up", "enter")
    self.assertEqual(self.names[self.p.cur], "nord")
    self.p.done(self.selected(), True, [])
    self.assertEqual(self.p.cur, self.p.sel)
    self.assertIn("%s is set" % self.selected(), self.draw())
    self.p.done("nord", True, ["hook 50-x failed (3)"])
    self.assertIn("hook 50-x failed (3)", self.draw())
    self.p.done("catppuccin-mocha", False, ["disk full"])
    self.assertEqual(self.names[self.p.cur], "nord")

  def test_a_warning_is_whole_at_every_width(self):
    problems = []
    convert("catppuccin-latte", problems.append)
    self.p.pick(self.names.index("catppuccin-latte"))
    self.p.done("catppuccin-latte", True, problems)
    for w, h in ((200, 60), (120, 34), (80, 24), (62, 23), (50, 30), (34, 12)):
      room = w - (pick.SIDE if w >= pick.SIDE + pick.SMALL[0] - 3 else 0)
      rows = [line[:room].strip() for line in self.draw(w, h).splitlines()]
      foot = " ".join(rows[next(i for i, r in enumerate(rows) if r.startswith("catppuccin-latte is set")):])
      self.assertEqual(foot, "catppuccin-latte is set, low contrast: 13 of 16 accents under 3:1, worst yellow 1.97, pink 1.99, amber 2.10", (w, h))

  def test_tabs(self):
    self.assertIn("harvest.py", self.key("2"))
    self.assertIn("#5e81ac", self.key("tab"))
    self.key("tab")
    self.assertEqual(self.p.tab, 0)
    x = text(self.screen).splitlines()[0].index("apps")
    self.p.handle(("click", x, 0))
    self.assertIn("harvest.py", self.draw())

  def test_leaving(self):
    for k in ("q", "esc", "ctrl-c"):
      self.assertFalse(self.p.handle(("key", k)))
    self.assertFalse(self.p.handle(("eof",)))
    self.assertEqual(self.asked, [])

  def test_every_tab_at_every_size(self):
    for w, h in ((200, 60), (120, 40), (84, 24), (62, 23), (60, 12), (59, 30), (34, 12)):
      for tab in "123":
        self.p.handle(("key", tab))
        self.draw(w, h)
        self.assertEqual((len(self.screen.cells), {len(r) for r in self.screen.cells}), (h, {w}), (w, h, tab))
        self.assertTrue(all(len(c[0]) == 1 for r in self.screen.cells for c in r))

  def test_no_room_for_cards_names_the_theme_below(self):
    self.assertIn("nord dark", self.draw(50, 30).splitlines()[-1])

  def test_every_card_says_light_or_dark(self):
    out = self.draw()
    self.assertEqual((out.count(" light \u2500"), out.count(" dark \u2500") + out.count(" dark \u2501")), (2, len(self.names) - 2))

  def test_a_half_shown_card_needs_a_click(self):
    self.p.pick(0)
    self.draw(120, 14)  # two cards and a part of the third
    y, x = next((y, x) for y in range(14) for x in range(120) if self.screen.at(y, x) == ("part", 2))
    self.p.handle(("hover", x, y))
    self.assertEqual(self.p.sel, 0)
    self.p.handle(("click", x, y))
    self.assertEqual((self.p.sel, self.asked), (2, []))

  def test_it_rests_when_nothing_moves(self):
    self.key("2")
    self.p.t += 5
    self.assertGreater(self.p.patience(), 1)
    self.key("1")
    self.assertLess(self.p.patience(), .2)
    self.p.still = True
    self.assertGreater(self.p.patience(), 1)

  def test_still_draws_a_change_in_one_frame(self):
    self.p.still = True
    a = self.key("1", "up") and self.screen.cells
    self.p.t += 5
    self.draw()
    self.assertEqual(a, self.screen.cells)

  def test_paint_writes_only_what_changed(self):
    a = self.screen.cells
    self.assertEqual(pick.paint(a, a), "")
    b = [list(r) for r in a]
    b[3][7] = ("x", (1, 2, 3), (4, 5, 6), False)
    self.assertEqual(pick.paint(b, a), "\x1b[4;8H\x1b[0;38;2;1;2;3;48;2;4;5;6mx")


class LoadTest(unittest.TestCase):
  def test_a_broken_theme_is_reported_and_left_out(self):
    with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, XDG_CONFIG_HOME=tmp):
      os.makedirs(os.path.join(tmp, "huemax", "themes", "bad"))
      with open(os.path.join(tmp, "huemax", "themes", "bad", "colors.toml"), "w") as f:
        f.write("nonsense\n")
      problems = []
      names = [n for n, _, _ in pick.load(problems.append)]
    self.assertNotIn("bad", names)
    self.assertIn("nord", names)
    self.assertEqual(len(problems), 1)


class TerminalTest(unittest.TestCase):
  """The real command on a pseudo terminal."""

  def setUp(self):
    tmp = tempfile.TemporaryDirectory()
    self.addCleanup(tmp.cleanup)
    self.tmp, self.pid, self.fd, self.out = tmp.name, 0, None, ""
    hooks = os.path.join(tmp.name, "config", "huemax", "hooks", "theme-set.d")
    os.makedirs(hooks)
    with open(os.path.join(hooks, "10-loud"), "w") as f:
      f.write("cat\necho loud hook $1\n")  # reads stdin, which must not be the picker's
    env = dict(os.environ, TERM="xterm-256color", XDG_CONFIG_HOME=os.path.join(tmp.name, "config"), XDG_STATE_HOME=os.path.join(tmp.name, "state"))
    env.pop("SSH_CONNECTION", None)
    self.env = env

  def start(self, *args):
    self.pid, self.fd = pty.fork()
    if not self.pid:
      os.execve(sys.executable, [sys.executable, BIN, "pick"] + list(args), self.env)
    self.addCleanup(self.close)
    fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", 30, 100, 0, 0))
    os.kill(self.pid, signal.SIGWINCH)

  def close(self):
    if self.pid:
      os.kill(self.pid, signal.SIGKILL)
      os.waitpid(self.pid, 0)
    os.close(self.fd)

  def read(self, until=None, seconds=20):
    end = time.time() + seconds
    while time.time() < end:
      if until and until in self.out:
        return
      if select.select([self.fd], [], [], .1)[0]:
        try:
          got = os.read(self.fd, 65536)
        except OSError:
          got = b""
        if not got:
          if until is None:
            return
          break
        self.out += re.sub(r"\x1b\[[\d;]*[Hm]", "", got.decode("utf-8", "replace"))
    self.fail("waited for %r in %r" % (until, self.out[-1500:]))

  def test_pick_for_one_app(self):
    self.start("--app", "swarmdeck")
    self.read("themes for swarmdeck")
    self.read("enter")
    os.write(self.fd, b"\x1b[B\r")
    self.read("is set for swarmdeck")
    os.write(self.fd, b"q")
    self.read()
    _, status = os.waitpid(self.pid, 0)
    self.pid = 0
    self.assertEqual(status, 0)
    left = self.out.split("\x1b[?1049l")[1]
    self.assertIn("swarmdeck: catppuccin-latte (light)", left)
    self.assertNotIn("loud hook", self.out)
    state = os.path.join(self.tmp, "state", "huemax")
    self.assertEqual(os.path.basename(os.readlink(os.path.join(state, "apps", "swarmdeck"))), "catppuccin-latte")
    self.assertFalse(os.path.lexists(os.path.join(state, "current")))

  def test_pick_set_and_leave(self):
    self.start()
    self.read("enter")
    os.write(self.fd, b"\x1b[B\r")
    self.read("is set")
    self.assertNotIn("loud hook", self.out)
    os.write(self.fd, b"q")
    self.read()
    _, status = os.waitpid(self.pid, 0)
    self.pid = 0
    self.assertEqual(status, 0)
    left = self.out.split("\x1b[?1049l")[1]
    link = os.readlink(os.path.join(self.tmp, "state", "huemax", "current"))
    self.assertIn("loud hook %s" % os.path.basename(link), left)
    self.assertEqual(os.path.basename(link), "catppuccin-latte")
    self.assertIn("catppuccin-latte: low contrast", left)
    self.assertIn("catppuccin-latte (light)", left)


if __name__ == "__main__":
  unittest.main()
