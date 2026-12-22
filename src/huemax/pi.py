"""A converted theme as pi's theme file. pi watches <agent dir>/themes/<name>.json for a new
file, so open sessions follow; a link through `current` would not wake it."""
import json
import os
import time

from .colour import ground
from .files import write
from .theme import ThemeError

FILE = "pi/huemax.json"

# pi's colour to one of ours, "" for the terminal's own. Only the names every pi knows: it
# refuses a theme with one it does not, and fills in the newer ones itself.
COLOURS = {
  "accent": "accent",
  "border": "surface_2",
  "borderAccent": "accent",
  "borderMuted": "surface_1",
  "success": "ok",
  "error": "error",
  "warning": "warn",
  "muted": "muted",
  "dim": "fg_faint",
  "text": "",
  "thinkingText": "muted",
  "selectedBg": "surface_1",
  "userMessageBg": "bg",
  "userMessageText": "",
  "customMessageBg": "surface_1",
  "customMessageText": "",
  "customMessageLabel": "purple",
  "toolPendingBg": "surface_1",
  "toolSuccessBg": "ok_ground",
  "toolErrorBg": "error_ground",
  "toolTitle": "blue",
  "toolOutput": "",
  "mdHeading": "orange",
  "mdLink": "blue",
  "mdLinkUrl": "muted",
  "mdCode": "teal",
  "mdCodeBlock": "",
  "mdCodeBlockBorder": "surface_2",
  "mdQuote": "muted",
  "mdQuoteBorder": "purple",
  "mdHr": "surface_2",
  "mdListBullet": "purple",
  "toolDiffAdded": "ok",
  "toolDiffRemoved": "error",
  "toolDiffContext": "muted",
  "syntaxComment": "fg_faint",
  "syntaxKeyword": "purple",
  "syntaxFunction": "blue",
  "syntaxVariable": "coral",
  "syntaxString": "green",
  "syntaxNumber": "orange",
  "syntaxType": "yellow",
  "syntaxOperator": "cyan",
  "syntaxPunctuation": "muted",
  "thinkingOff": "fg_faint",
  "thinkingMinimal": "purple",
  "thinkingLow": "blue",
  "thinkingMedium": "teal",
  "thinkingHigh": "orange",
  "thinkingXhigh": "red",
  "bashMode": "yellow",
}


def render(theme, mode, colours):
  grounds = {state + "_ground": ground(colours["bg"], colours["fg"], colours[state], 0.03, 0.25)
             for state in ("ok", "error")}
  return json.dumps({"name": "huemax", "vars": dict(colours, **grounds), "colors": COLOURS}, indent=2) + "\n"


def _agent_dir():
  """pi's folder, None without pi."""
  path = os.path.expanduser(os.environ.get("PI_CODING_AGENT_DIR") or "~/.pi/agent")
  return path if os.path.isdir(path) else None


def apply(text, path):
  if _agent_dir():
    write(os.path.join(_agent_dir(), "themes", "huemax.json"), text)


def setup():
  """Make huemax pi's theme. Returns the one it had."""
  if not _agent_dir():
    raise ThemeError("pi is not set up here: no ~/.pi/agent")
  if not os.path.isfile(os.path.join(_agent_dir(), "themes", "huemax.json")):
    raise ThemeError("pi has no huemax theme yet; run huemax set NAME first")
  path = os.path.join(_agent_dir(), "settings.json")
  lock = path + ".lock"  # pi's own lock, a folder. It writes back only what it changed, so ours stays.
  for attempt in range(10):
    try:
      os.mkdir(lock)
      break
    except FileExistsError:
      time.sleep(0.05)
  else:
    raise ThemeError("pi is busy with %s; try again" % path)
  try:
    settings = {}
    if os.path.exists(path):
      with open(path, encoding="utf-8") as f:
        settings = json.load(f)
    if not isinstance(settings, dict):
      raise ValueError("not an object")
    before = settings.get("theme", "system")
    if before != "huemax":
      settings["theme"] = "huemax"
      # Into the file itself, as pi does: it may be a link into a dotfiles repo
      with open(path, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2, ensure_ascii=False)
    return before
  except ValueError as e:
    raise ThemeError("%s is not valid JSON, left alone: %s" % (path, e))
  finally:
    os.rmdir(lock)
