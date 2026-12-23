"""huemax pick: a preview on the left, a card per theme on the right.

`Picker` turns events into state and state into a grid of cells; `run` is the loop around it.
Browsing only changes the preview. Setting a theme runs hooks, so that happens on a worker
thread and comes back through `done`.
"""
import math
import os
import queue
import textwrap
import time
from concurrent.futures import ThreadPoolExecutor

from . import eza, term
from .art import Chameleon
from .colour import contrast, rgb
from .resolve import resolve
from .theme import HUE_NAMES, ThemeError, available, parse

TABS = ("chameleon", "apps", "hues")
ON_CARD = ("red", "orange", "yellow", "green", "cyan", "blue", "purple", "pink")
GREYS = ("bg_sunk", "bg", "surface_1", "surface_2", "surface_3", "fg_faint", "fg_mute", "fg_dim", "fg")
CARD, SIDE = 5, 29  # rows of a card, columns of the sidebar
SMALL = (34, 12)
CHANGE_S, LICK_S = .55, .42
UPPER, LOWER = "\u2580", "\u2584"


def palette(mode, colours):
  """What resolve() gives as (r, g, b), with the extra names art.py needs."""
  pal = {name: rgb(colour) for name, colour in colours.items()}
  dark, light = ("bg_sunk", "fg") if mode == "dark" else ("fg", "bg")
  pal.update(ink=pal[dark], glint=pal[light], glow=pal["yellow" if mode == "dark" else "accent"])
  return pal


def load(problem):
  """[(name, mode, palette)] of every theme. One that cannot be read goes to problem(text)."""
  out = []
  for name, path in available().items():
    try:
      mode, colours = resolve(*parse(path))
      out.append((name, mode, palette(mode, colours)))
    except (ThemeError, OSError, UnicodeDecodeError) as e:
      problem("%s left out: %s" % (name, e))
  return out


class Screen:
  """Cells of (character, colour, ground, bold) and the places that react to the mouse."""

  def __init__(self, w, h, ground):
    self.w, self.h, self.hits = w, h, []
    self.cells = [[(" ", None, ground, False)] * w for _ in range(h)]

  def put(self, y, x, s, fg, bg=None, bold=False, end=None):
    """Draws s, not past column `end`, and gives the column after it."""
    end = min(self.w, self.w if end is None else end)
    for ch in s:
      if 0 <= y < self.h and 0 <= x < end:
        self.cells[y][x] = (ch, fg, bg or self.cells[y][x][2], bold)
      x += 1
    return x

  def box(self, y, x, h, w, fg, bg=None, heavy=False):
    tl, tr, bl, br, flat, up = "\u250f\u2513\u2517\u251b\u2501\u2503" if heavy else "\u256d\u256e\u2570\u256f\u2500\u2502"
    self.put(y, x, tl + flat * (w - 2) + tr, fg, bg)
    for r in range(y + 1, y + h - 1):
      if bg:
        self.put(r, x, " " * w, None, bg)
      self.put(r, x, up, fg)
      self.put(r, x + w - 1, up, fg)
    self.put(y + h - 1, x, bl + flat * (w - 2) + br, fg, bg)

  def hit(self, y, x, h, w, act):
    self.hits.append((y, x, y + h, x + w, act))

  def at(self, y, x):
    return next((act for y0, x0, y1, x1, act in reversed(self.hits) if y0 <= y < y1 and x0 <= x < x1), None)

  def picture(self, y, x, pixels):
    """Two pixels to a cell, one above the other."""
    for r in range(len(pixels) // 2):
      top, low = pixels[2 * r], pixels[2 * r + 1]
      self.cells[y + r][x:x + len(top)] = [(" ", None, a, False) if a == b else (UPPER, a, b, False) for a, b in zip(top, low)]

  def dot(self, x, y, colour):
    """One pixel over whatever is there; y counts half cells."""
    x, y = int(x), int(y)
    if 0 <= x < self.w and 0 <= y // 2 < self.h:
      ch, fg, bg, _ = self.cells[y // 2][x]
      top = fg if ch == UPPER else bg
      self.cells[y // 2][x] = (UPPER, top, colour, False) if y % 2 else (UPPER, colour, bg, False)


class Picker:
  def __init__(self, themes, current, ask, still=False, app=None):
    """ask(name) starts setting a theme; done() gets the answer. still: nothing moves by itself.
    app: the one the theme is for."""
    self.themes, self.ask, self.still = themes, ask, still
    self.whose = " for " + app if app else ""
    self.names = [name for name, _, _ in themes]
    self.cur = self.names.index(current) if current in self.names else -1
    self.sel, self.tab, self.top = max(0, self.cur), 0, 0
    self.t, self.changed, self.old = 1.0, -9.0, self.pal
    self.mouse = self.tongue = self.art = self.screen = None
    self.note = ("", "fg")

  @property
  def pal(self):
    return self.themes[self.sel][2]

  def pick(self, i):
    i = max(0, min(len(self.themes) - 1, i))
    if i != self.sel:
      self.old, self.changed, self.sel, self.note = self.pal, self.t, i, ("", "fg")

  def set(self):
    name = self.names[self.sel]
    self.note = ("setting %s" % name, "fg_mute")
    if self.tab == 0 and not self.still and self.screen.w > SIDE + SMALL[0]:
      self.tongue = (self.t, self.screen.w - SIDE + 3, (self._card_y(self.sel) + 2) * 2)
    self.ask(name)

  def done(self, name, ok, problems):
    if ok:
      self.cur = self.names.index(name)
      self.note = (", ".join(["%s is set%s" % (name, self.whose)] + problems), "warn" if problems else "ok")
    else:
      self.note = ("%s is not set: %s" % (name, ", ".join(problems)), "error")

  # input
  def handle(self, ev):
    """False when it is time to leave."""
    kind = ev[0]
    if kind == "key":
      self.mouse = None
      return self._key(ev[1])
    if kind == "wheel":
      self.pick(self.sel + ev[1])
    elif kind in ("hover", "click") and self.screen:
      self.mouse = ev[1:]
      act, value = self.screen.at(ev[2], ev[1]) or ("", None)
      if act == "theme" or (act == "part" and kind == "click"):  # a part under the pointer would scroll away from it
        self.pick(value)
      if kind == "click":
        if act == "theme":
          self.set()
        elif act == "tab":
          self.tab = value
        elif act == "art" and not self.still:
          self.tongue = (self.t, ev[1], ev[2] * 2 + 1)
    return kind != "eof"

  def _key(self, k):
    if k in ("q", "esc", "ctrl-c"):
      return False
    if k in ("up", "k"):
      self.pick(self.sel - 1)
    elif k in ("down", "j"):
      self.pick(self.sel + 1)
    elif k in ("home", "g"):
      self.pick(0)
    elif k in ("end", "G"):
      self.pick(len(self.themes) - 1)
    elif k in ("tab", "right", "l"):
      self.tab = (self.tab + 1) % len(TABS)
    elif k in ("btab", "left", "h"):
      self.tab = (self.tab - 1) % len(TABS)
    elif k in ("1", "2", "3"):
      self.tab = int(k) - 1
    elif k in ("enter", "space"):
      self.set()
    return True

  def patience(self):
    """Seconds until the screen has to change by itself."""
    if self.still or self.tab:
      return 30
    return 1 / 30 if self.tongue or self.t - self.changed < CHANGE_S else 1 / Chameleon.FPS

  # frames
  def draw(self, w, h):
    pal, side = self.pal, SIDE if w >= SIDE + SMALL[0] - 3 else 0
    s = self.screen = Screen(w, h, pal["bg"])
    room = w - side
    if self.tab == 0:
      self._chameleon(s, room, h - 2)
    else:
      (apps if self.tab == 1 else hues)(s, 1, room, h - 2, pal)
    x = 1
    for i, name in enumerate(TABS):
      on = i == self.tab
      s.hit(0, x, 1, len(name) + 2, ("tab", i))
      x = s.put(0, x, " %s " % name, pal["on_accent" if on else "fg_mute"], pal["accent"] if on else None, on, room) + 1
    self._foot(s, room, h - 1, pal, side)
    if side:
      self._cards(s, room, w, h, pal)
    if self.tongue and self.tab == 0:
      self._lick(s)
    return s

  def _chameleon(self, s, w, h):
    if not self.art or (self.art.w, self.art.h) != (w, h * 2):
      self.art = Chameleon(w, h * 2)
    f = 1 if self.still else max(0, min(1, (self.t - self.changed) / CHANGE_S))
    look = (self.mouse[0], self.mouse[1] * 2 - 1) if self.mouse else (w + 10, self._card_y(self.sel) * 2 + 2)
    s.picture(1, 0, self.art.frame(self.pal, self.old, f * f * (3 - 2 * f), 1.0 if self.still else self.t, look))
    s.hit(1, 0, h, w, ("art", None))

  def _foot(self, s, w, y, pal, side):
    text, colour = self.note
    if text:
      lines = textwrap.wrap(text, w - 2, break_on_hyphens=False)[:s.h // 3]
      for r, line in enumerate(lines, y + 1 - len(lines)):
        s.put(r, 0, " " * w, None, pal["bg"], False, w)
        s.put(r, 1, line, pal[colour], None, True, w)
      return
    x = 1
    if not side:
      x = s.put(y, x, self.names[self.sel], pal["fg"], None, True, w)
      x = s.put(y, x + 1, "%s %d/%d" % (self.themes[self.sel][1], self.sel + 1, len(self.names)), pal["fg_mute"], None, False, w) + 2
    for key, what in (("\u2191\u2193", "browse"), ("tab", "preview"), ("enter", "set"), ("esc", "leave")):
      if x + len(key) + len(what) + 1 > w:
        break
      x = s.put(y, x, key, pal["fg"], None, True, w)
      x = s.put(y, x + 1, what, pal["fg_mute"], None, False, w) + 2

  def _card_y(self, i):
    return 1 + (i - self.top) * CARD

  def _cards(self, s, x, w, h, pal):
    fit = max(1, (h - 1) // CARD)
    self.top = max(self.sel - fit + 1, min(self.top, self.sel, max(0, len(self.themes) - fit)))
    s.put(0, x + 1, "%d themes%s" % (len(self.themes), self.whose), pal["fg_mute"], None, False, w - 4)
    if self.top:
      s.put(0, w - 3, "\u25b2", pal["fg_mute"])
    x, cw = x + 1, SIDE - 2
    for i in range(self.top, min(len(self.themes), self.top + fit + 1)):
      (name, mode, own), y, on = self.themes[i], self._card_y(i), i == self.sel
      s.box(y, x, CARD, cw, own["accent" if on else "surface_2"], own["bg"], heavy=on)
      s.put(y + 1, x + 2, name, own["fg" if on else "fg_dim"], None, on, x + cw - 4)
      s.put(y + CARD - 1, x + cw - len(mode) - 4, " %s " % mode, own["fg_mute"])
      if i == self.cur:
        s.put(y + 1, x + cw - 3, "\u2713", own["ok"], None, True)
      for j, hue in enumerate(ON_CARD):
        s.put(y + 2, x + 2 + j * 3, LOWER * 2, own[hue])
        s.put(y + 3, x + 2 + j * 3, UPPER * 2, own[hue])
      s.hit(y, x, CARD, cw, ("theme" if i < self.top + fit else "part", i))
    if self.top + fit < len(self.themes):
      s.put(h - 1, w - 3, "\u25bc", pal["fg_mute"])

  def _lick(self, s):
    since, x1, y1 = self.tongue
    f = (self.t - since) / LICK_S
    if f >= 1:
      self.tongue = None
      return
    reach = math.sin(f * math.pi) ** .6
    x0, y0 = self.art.mouth()
    y0 += 2  # the picture starts a row down
    size, far = self.art.scale, max(1, math.hypot(x1 - x0, y1 - y0))
    for i in range(int(far * reach)):
      g = i / far
      for thick in range(max(1, round(size * 1.4))):
        s.dot(x0 + (x1 - x0) * g, y0 + (y1 - y0) * g + thick + math.sin(g * 9) * .8, self.pal["pink"])
    r = max(1.6, size * 2.4)
    for dy in range(int(-r), int(r) + 1):
      for dx in range(int(-r), int(r) + 1):
        if math.hypot(dx, dy) <= r:
          s.dot(x0 + (x1 - x0) * reach + dx, y0 + (y1 - y0) * reach + dy, self.pal["red"])


# apps: lines of (text, style) parts, a style as in eza.py
_KIND, _TYPE = eza.STYLES["filekinds"], eza.STYLES["file_type"]
_PROMPT = [("orchard ", "blue bold"), ("main ", "purple"), ("\u276f ", "ok")]
EDITOR = [
  [("from ", "purple"), ("orchard ", "fg"), ("import ", "purple"), ("Block, Crew", "yellow")],
  [],
  [("RIPE ", "orange"), ("= ", "cyan"), ("18.5", "orange"), ("  # degrees brix", "fg_mute")],
  [],
  [],
  [("def ", "purple"), ("harvest", "blue"), ("(block, crew=", "fg"), ("4", "orange"), ("):", "fg")],
  [("  # pick before the heat", "fg_mute")],
  [("  bins ", "fg"), ("= ", "cyan"), ("[]", "fg")],
  [("  for ", "purple"), ("row ", "fg"), ("in ", "purple"), ("block.rows:", "fg")],
  [("    if ", "purple"), ("row.brix ", "fg"), (">= ", "cyan"), ("RIPE", "orange"), (":", "fg")],
  [("      bins.", "fg"), ("append", "blue"), ("(row.", "fg"), ("pick", "blue"), ("(crew))", "fg")],
  [("  if not ", "purple"), ("bins:", "fg")],
  [("    raise ", "purple"), ("TooEarly", "yellow"), ("(", "fg"), ('"wait a week"', "green"), (")", "fg")],
  [("  return ", "purple"), ("len", "teal"), ("(bins)", "fg")],
]
CURSOR = 9
DIFF = [
  [("@@ -8,3 +8,4 @@", "info")],
  [("   for row in block.rows:", "fg_dim")],
  [("-    if row.brix > 17:", "error")],
  [("+    if row.brix >= RIPE:", "ok")],
  [("+      log(row)", "ok")],
]
LISTING = [_PROMPT + [("ls", "fg")]] + [
  [(mode + " ", "fg_mute"), (size + " ", "fg_dim"), ("22 Dec ", "fg_mute"), (name, style)] for mode, size, name, style in (
    ("drwxr-xr-x", "  -", "blocks", _KIND["directory"]), (".rw-r--r--", " 4k", "harvest.py", _TYPE["source"]),
    (".rwxr-xr-x", " 1k", "pick.sh", _KIND["executable"]), (".rw-r--r--", " 2M", "block-7.png", _TYPE["image"]),
    (".rw-r--r--", " 9M", "season.zip", _TYPE["compressed"]), ("lrwxr-xr-x", "  -", "latest", _KIND["symlink"]))]
TESTS = [
  _PROMPT + [("make test", "fg")],
  [("\u2713 ", "ok bold"), ("picks ripe rows", "fg_dim")],
  [("\u2713 ", "ok bold"), ("counts bins", "fg_dim")],
  [("! ", "warn bold"), ("slow: weighs bins", "fg_dim")],
  [("\u2717 ", "error bold"), ("skips frost", "fg")],
  [("  expected ", "fg_mute"), ("0", "ok"), (" got ", "fg_mute"), ("3", "error")],
  [],
  [("load ", "fg_mute")] + [("\u2588" * 3, name) for name in ("teal", "green", "yellow", "orange", "rose", "red")],
]
LOG = [[(at + " ", "fg_mute"), (level.ljust(6), level), (text, "fg_dim")] for at, level, text in (
  ("20:11:40", "info", "48 bins weighed"), ("20:12:02", "ok", "cold room at 2 \u00b0C"),
  ("20:13:31", "warn", "truck is late"), ("20:14:00", "error", "scale is offline"))]
AGENT = [
  [("\u276f ", "accent bold"), ("why did the frost test fail?", "fg")],
  [],
  [("\u25cf ", "purple"), ("Read ", "fg bold"), ("harvest.py", "fg_dim")],
  [("\u25cf ", "ok"), ("Nothing checks the night's low.", "fg")],
  [("  Add a guard before the loop?", "fg")],
  [],
  [("  1 yes", "accent bold"), ("  2 not now", "fg_dim")],
]


def _line(s, y, x, parts, end, pal):
  for text, style in parts:
    name, *flags = style.split()
    x = s.put(y, x, text, pal[name], None, "bold" in flags, end)


def _pane(s, y, x, h, w, title, lines, pal, active=False):
  s.box(y, x, h, w, pal["accent" if active else "surface_3"])
  s.put(y, x + 2, " %s " % title, pal["fg" if active else "fg_mute"], None, active, x + w - 1)
  for i, parts in enumerate(lines[:h - 2]):
    if active:
      on = i == CURSOR
      if on:
        s.put(y + 1 + i, x + 1, " " * (w - 2), None, pal["surface_1"])
      s.put(y + 1 + i, x + 1, "%3d" % (i + 1), pal["accent" if on else "fg_faint"], None, False, x + w - 1)
    _line(s, y + 1 + i, x + (6 if active else 2), parts, x + w - 1, pal)


def apps(s, y, w, h, pal):
  """A made-up desk: an editor, git, eza, tests, an agent and a tmux bar. What does not fit is left out."""
  editor, diff, listing, tests = ("harvest.py", EDITOR), ("git diff", DIFF), ("eza", LISTING), ("tests", TESTS)
  log, agent = ("log", LOG), ("claude", AGENT)
  half = w // 2
  columns = [(0, half, (editor, diff, log)), (half, w - half, (listing, tests, agent))] if w >= 78 else [(0, w, (editor, listing, tests))]
  for x, cw, panes in columns:
    top, left = y, h - 1
    for i, (title, lines) in enumerate(panes):
      last = i == len(panes) - 1 or left - len(lines) - 2 < 4
      ph = left if last else len(lines) + 2
      _pane(s, top, x, ph, cw, title, lines, pal, active=title == "harvest.py")
      top, left = top + ph, left - ph
      if last:
        break
  bar = y + h - 1
  s.put(bar, 0, " " * w, None, pal["surface_1"], False, w)
  x = s.put(bar, 0, " orchard ", pal["on_accent"], pal["accent"], True, w)
  for label, name in ((" 1 nvim ", "fg"), (" 2 claude ", "warn"), (" 3 zsh ", "fg_mute")):
    x = s.put(bar, x, label, pal[name], None, False, w)
  if w >= 60:
    s.put(bar, w - 13, " 48% ", pal["ok"], None, False, w)
    s.put(bar, w - 7, " 20:14 ", pal["fg"], pal["surface_2"], False, w)


def hues(s, y, w, h, pal):
  """Every hue with its contrast on the theme's own ground, under 4.5 marked, and the greys."""
  columns = 1 if h >= 20 else 2
  rows, cw = len(HUE_NAMES) // columns, w // columns
  tall = 2 if h >= 40 else 1
  bar = cw - 27
  wide = bar > 3
  for c in range(columns):
    if wide:
      s.put(y, (c + 1) * cw - 11, "contrast", pal["fg_mute"], None, False, w)
  for i, name in enumerate(HUE_NAMES):
    r, x = y + 1 + i % rows * tall, 2 + i // rows * cw
    s.put(r, x, name, pal[name], None, True, w)
    ratio = contrast(pal[name], pal["bg"])
    if wide:
      for k in range(tall):
        s.put(r + k, x + 9, "\u2588" * bar, pal[name], None, False, w)
      s.put(r, x + 10 + bar, "#%02x%02x%02x" % pal[name], pal["fg_mute"], None, False, w)
    s.put(r, x + (18 + bar if wide else 8), "%4.1f" % ratio, pal["fg_dim" if ratio >= 4.5 else "warn"], None, ratio < 4.5, w)
  r, end = y + 2 + rows * tall, y + h
  gw = (w - 4) // len(GREYS)
  for i, name in enumerate(GREYS):
    for k in range(min(3, end - r)):
      s.put(r + k, 2 + i * gw, " " * gw, None, pal[name], False, w)
    if gw >= 10 and r + 3 < end:
      s.put(r + 3, 2 + i * gw, name, pal["fg_mute"], None, False, w)


# the terminal
def paint(new, old):
  """What to write to get from the cells `old` (or None) to `new`."""
  out, pen = [], None
  for y, row in enumerate(new):
    was, at = old[y] if old else None, None
    if row == was:
      continue
    for x, cell in enumerate(row):
      if was and was[x] == cell:
        continue
      if x != at:
        out.append("\x1b[%d;%dH" % (y + 1, x + 1))
      if cell[1:] != pen:
        _, fg, bg, bold = cell
        out.append("\x1b[0%s%s%sm" % (";1" * bold, ";38;2;%d;%d;%d" % fg if fg else "", ";48;2;%d;%d;%d" % bg if bg else ""))
        pen = cell[1:]
      out.append(cell[0])
      at = x + 1
  return "".join(out)


def run(current, apply, problem, whose=None):
  """Until the user leaves. apply(name) sets a theme and gives (ok, [problems])."""
  themes, answers = load(problem), queue.Queue()
  still = bool(os.environ.get("SSH_CONNECTION"))  # 70 kB a second is a lot for a phone
  with ThreadPoolExecutor(1) as pool, term.Terminal() as t:
    def work(name):
      answers.put((name,) + apply(name))
      t.wake()

    app = Picker(themes, current, lambda name: pool.submit(work, name), still, whose)
    start, size, last = time.monotonic(), None, None
    while True:
      while not answers.empty():
        app.done(*answers.get())
      app.t = time.monotonic() - start
      if t.size() != size:
        size, last = t.size(), None
        t.write("\x1b[0m\x1b[2J")
      if size[0] < SMALL[0] or size[1] < SMALL[1]:
        t.write("\x1b[Htoo small")
      else:
        cells = app.draw(*size).cells
        out = paint(cells, last)
        last = cells
        if out:
          t.write("\x1b[?2026h%s\x1b[?2026l" % out)
      for ev in t.wait(app.patience()):
        if not app.handle(ev):
          return
