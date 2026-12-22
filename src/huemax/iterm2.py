"""A converted theme as an iTerm2 dynamic profile called huemax: the colours only, the rest comes
from the profile called Default. iTerm2 watches the folder, so open sessions on it follow."""
import json
import os

from .files import write

FILE = "iterm2/huemax.json"

# ANSI 0, 8, 7 and 15: black, bright black, white, bright white
GREYS = {"dark": ("surface_2", "fg_faint", "fg_dim", "fg"), "light": ("fg_dim", "fg_mute", "surface_3", "surface_2")}
HUES = ("red", "green", "yellow", "blue", "purple", "cyan")
COLOURS = {
  "Background": "bg",
  "Foreground": "fg",
  "Bold": "fg",
  "Cursor": "fg",
  "Cursor Text": "bg",
  "Selection": "surface_3",
  "Selected Text": "fg",
  "Link": "blue",
}


def _colour(value):
  parts = zip(("Red", "Green", "Blue"), (1, 3, 5))
  return dict({name + " Component": round(int(value[i:i + 2], 16) / 255, 6) for name, i in parts},
              **{"Alpha Component": 1, "Color Space": "sRGB"})


def render(theme, mode, colours):
  black, bright_black, white, bright_white = GREYS[mode]
  names = dict(COLOURS)
  names.update({"Ansi %d" % n: name for n, name in ((0, black), (8, bright_black), (7, white), (15, bright_white))})
  for n, hue in enumerate(HUES, 1):
    names["Ansi %d" % n] = names["Ansi %d" % (n + 8)] = hue
  profile = {"Name": "huemax", "Guid": "huemax", "Dynamic Profile Parent Name": "Default",
             "Use Separate Colors for Light and Dark Mode": False}
  profile.update({key + " Color": _colour(colours[name]) for key, name in names.items()})
  return json.dumps({"Profiles": [profile]}, indent=2) + "\n"


def apply(text, path):
  app = os.path.expanduser("~/Library/Application Support/iTerm2")
  if os.path.isdir(app):
    # One file it cannot read stops iTerm2 loading any, so nothing half-written goes in there
    write(os.path.join(app, "DynamicProfiles", "huemax.json"), text, via=app)
