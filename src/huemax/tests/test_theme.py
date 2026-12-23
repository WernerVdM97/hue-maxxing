import os
import tempfile
import unittest
from unittest import mock

from huemax.theme import HUES, NAMES, ROLES, ThemeError, available, find, parse


def write(folder, name, text, file="colors.toml"):
  path = os.path.join(folder, name, file)
  os.makedirs(os.path.dirname(path), exist_ok=True)
  with open(path, "w", encoding="utf-8") as f:
    f.write(text)
  return path


class ParseTest(unittest.TestCase):
  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.addCleanup(self.tmp.cleanup)

  def parse(self, text, warn=None):
    return parse(write(self.tmp.name, "t", text), warn=warn)

  def test_names(self):
    self.assertEqual(len(HUES), 16)
    self.assertEqual(len(ROLES), 17)
    self.assertEqual(len(set(NAMES)), 33)

  def test_forms(self):
    mode, values = self.parse(
      '# comment\n\nmode = "dark"\nred = "#F38BA8"  # red\nblue=#89b4fa\r\n'
      'info = "sky"\nbg = #1e1e2e # base\n'
    )
    self.assertEqual(mode, "dark")
    self.assertEqual(values, {"red": "#f38ba8", "blue": "#89b4fa", "info": "sky", "bg": "#1e1e2e"})

  def test_unknown_key_warns(self):
    seen = []
    _, values = self.parse('mauve = "#cba6f7"\nred = "#ff0000"\n', warn=seen.append)
    self.assertEqual(values, {"red": "#ff0000"})
    self.assertIn("mauve", seen[0])
    self.assertIn(":1:", seen[0])

  def test_capitals_in_a_key(self):
    self.assertEqual(self.parse("Red = '#F38BA8'\n")[1], {"red": "#f38ba8"})

  def test_errors_name_the_line(self):
    bad = {
      '[colors]\n': "key = value",
      'red = "#ff0000\n': "unclosed",
      'red = "#ff00"\n': "#rrggbb",
      'red = "mauve"\n': "#rrggbb",
      'red = "#ff0000" extra\n': "unexpected",
      'mode = "dim"\n': "dark or light",
      'mode = "dark\n': "unclosed",
      'mode = "dark" extra\n': "unexpected",
    }
    for text, msg in bad.items():
      with self.subTest(text=text):
        with self.assertRaises(ThemeError) as e:
          self.parse("# ok\n" + text)
        self.assertIn(":2:", str(e.exception))
        self.assertIn(msg, str(e.exception))


class SearchPathTest(unittest.TestCase):
  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.addCleanup(self.tmp.cleanup)
    env = {"XDG_CONFIG_HOME": os.path.join(self.tmp.name, "config")}
    patcher = mock.patch.dict(os.environ, env)
    patcher.start()
    self.addCleanup(patcher.stop)
    self.user = os.path.join(self.tmp.name, "config", "huemax", "themes")

  def test_bundled(self):
    self.assertEqual(sorted(available()), ["catppuccin-flatwhite", "catppuccin-latte", "catppuccin-mocha", "gruvbox-dark", "nord"])

  def test_user_theme_wins(self):
    mine = write(self.user, "nord", 'red = "#ff0000"\n')
    write(self.user, "mine", 'red = "#ff0000"\n')
    self.assertEqual(find("nord"), mine)
    self.assertEqual(available()["nord"], mine)
    self.assertIn("mine", available())

  def test_a_scheme_file_counts_when_there_is_no_colors_toml(self):
    scheme = write(self.user, "mine", "", "base16.yaml")
    self.assertEqual((find("mine"), available()["mine"]), (scheme, scheme))
    toml = write(self.user, "mine", "")
    self.assertEqual((find("mine"), available()["mine"]), (toml, toml))

  def test_bad_names(self):
    for name in ("../nord", "Nord", "", ".hidden", "a/b"):
      with self.subTest(name=name):
        with self.assertRaises(ThemeError):
          find(name)

  def test_missing(self):
    with self.assertRaises(ThemeError) as e:
      find("nope")
    self.assertIn("nope", str(e.exception))

  def test_relative_xdg_is_ignored(self):
    with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": "relative"}):
      from huemax.theme import config_dir
      self.assertEqual(config_dir(), os.path.join(os.path.expanduser("~"), ".config", "huemax"))


if __name__ == "__main__":
  unittest.main()
