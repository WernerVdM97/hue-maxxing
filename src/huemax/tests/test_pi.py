import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from unittest import mock

from huemax import pi
from huemax.cli import main
from huemax.theme import NAMES

# "required" under "colors" in https://pi.dev/schemas/theme.schema.json, 22 Dec 2026. pi refuses a
# theme that misses one.
REQUIRED = """
accent border borderAccent borderMuted success error warning muted dim text thinkingText selectedBg
userMessageBg userMessageText customMessageBg customMessageText customMessageLabel toolPendingBg
toolSuccessBg toolErrorBg toolTitle toolOutput mdHeading mdLink mdLinkUrl mdCode mdCodeBlock
mdCodeBlockBorder mdQuote mdQuoteBorder mdHr mdListBullet toolDiffAdded toolDiffRemoved
toolDiffContext syntaxComment syntaxKeyword syntaxFunction syntaxVariable syntaxString syntaxNumber
syntaxType syntaxOperator syntaxPunctuation thinkingOff thinkingMinimal thinkingLow thinkingMedium
thinkingHigh thinkingXhigh bashMode
""".split()


class RenderTest(unittest.TestCase):
  def setUp(self):
    self.theme = json.loads(pi.render("nord", "dark", {name: "#%06x" % (0x404040 + i) for i, name in enumerate(NAMES)}))

  def test_has_exactly_what_pi_requires(self):
    self.assertEqual(sorted(self.theme), ["colors", "name", "vars"])
    self.assertEqual(sorted(self.theme["colors"]), sorted(REQUIRED))

  def test_every_colour_is_a_var_or_the_terminals(self):
    self.assertEqual(set(self.theme["colors"].values()) - set(self.theme["vars"]), {""})
    for value in self.theme["vars"].values():
      self.assertRegex(value, r"^#[0-9a-f]{6}$")


  def test_a_finished_tool_call_shows_its_state(self):
    for bg, fg in (("#1e1e2e", "#cdd6f4"), ("#eff1f5", "#4c4f69")):
      colours = dict({name: "#808080" for name in NAMES}, bg=bg, fg=fg, ok="#40a02b", error="#d20f39")
      made = json.loads(pi.render("nord", "dark", colours))["vars"]
      ok, error = ([int(made[k][i:i + 2], 16) for i in (1, 3, 5)] for k in ("ok_ground", "error_ground"))
      self.assertEqual((max(ok), max(error)), (ok[1], error[0]), (bg, made["ok_ground"], made["error_ground"]))


class SetTest(unittest.TestCase):
  def setUp(self):
    tmp = tempfile.TemporaryDirectory()
    self.addCleanup(tmp.cleanup)
    self.agent = os.path.join(tmp.name, "agent")
    self.file = os.path.join(self.agent, "themes", "huemax.json")
    patcher = mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": tmp.name + "/config", "XDG_STATE_HOME": tmp.name + "/state",
                                           "PI_CODING_AGENT_DIR": self.agent})
    patcher.start()
    self.addCleanup(patcher.stop)

  def run_cli(self, *argv):
    out, err = StringIO(), StringIO()
    with redirect_stdout(out), redirect_stderr(err):
      rc = main(list(argv))
    return rc, out.getvalue(), err.getvalue()

  def set(self, name):
    rc, _, err = self.run_cli("set", name)
    self.assertEqual(rc, 0)
    return err

  def settings(self, text=None):
    path = os.path.join(self.agent, "settings.json")
    if text is not None:
      with open(path, "w") as f:
        f.write(text)
    with open(path) as f:
      return f.read()

  def test_without_pi_nothing_is_made(self):
    self.set("nord")
    self.assertFalse(os.path.exists(self.agent))

  def test_every_set_puts_a_new_file_in_place(self):
    os.makedirs(self.agent)
    self.set("nord")
    first = os.stat(self.file).st_ino
    with open(self.file) as f:
      self.assertEqual(json.load(f)["vars"]["blue"], "#5e81ac")
    self.set("gruvbox-dark")
    # pi wakes on the name appearing in the folder, not on a write to the old file
    self.assertNotEqual(os.stat(self.file).st_ino, first)
    self.assertEqual(os.listdir(os.path.dirname(self.file)), ["huemax.json"])

  def test_a_folder_that_cannot_be_written_does_not_fail_set(self):
    os.makedirs(self.agent)
    open(os.path.join(self.agent, "themes"), "w").close()
    self.assertIn("pi was not updated", self.set("nord"))

  def test_set_leaves_pis_settings_alone(self):
    os.makedirs(self.agent)
    self.settings('{"theme": "dark"}')
    self.set("nord")
    self.assertEqual(self.settings(), '{"theme": "dark"}')

  def test_setup_changes_only_the_theme(self):
    os.makedirs(self.agent)
    self.settings('{"theme": "light/dark", "defaultModel": "m", "note": "\u00e9"}')
    self.set("nord")
    rc, out, _ = self.run_cli("setup", "pi")
    self.assertEqual(rc, 0)
    self.assertIn("was light/dark", out)
    self.assertEqual(json.loads(self.settings()), {"theme": "huemax", "defaultModel": "m", "note": "\u00e9"})
    self.assertEqual(sorted(os.listdir(self.agent)), ["settings.json", "themes"])

  def test_setup_before_pi_has_settings(self):
    os.makedirs(self.agent)
    self.set("nord")
    self.assertEqual(self.run_cli("setup", "pi")[0], 0)
    self.assertEqual(json.loads(self.settings()), {"theme": "huemax"})

  def test_setup_refuses_what_it_cannot_do_safely(self):
    self.assertIn("pi is not set up here", self.run_cli("setup", "pi")[2])
    os.makedirs(self.agent)
    self.assertIn("run huemax set NAME first", self.run_cli("setup", "pi")[2])
    self.set("nord")
    self.settings("{broken")
    self.assertIn("left alone", self.run_cli("setup", "pi")[2])
    self.assertEqual(self.settings(), "{broken")
    self.settings("{}")
    os.mkdir(os.path.join(self.agent, "settings.json.lock"))
    rc, _, err = self.run_cli("setup", "pi")
    self.assertEqual((rc, self.settings()), (1, "{}"))
    self.assertIn("busy", err)
    self.assertIn("knows only pi", self.run_cli("setup", "vim")[2])


if __name__ == "__main__":
  unittest.main()
