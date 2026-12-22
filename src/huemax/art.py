"""The picker's chameleon, drawn in colour names.

A pixel holds the number of a recipe ("green, 5 tenths towards ink"), so a theme change only
resolves a few hundred recipes again, and the skin moves by turning the hues in that table
(palette cycling). Beside the theme's names a palette needs `ink` and `glint`, its dark and
light end whatever the mode, and `glow`, which the fireflies use.
"""
import math
import random

from .theme import HUE_NAMES as HUES

BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
BANDS = 32  # of skin, head to tail
INK = (0, 0, .18, .38, .64)  # per shade; shade 0 is the highlight


def mix(a, b, t):
  return tuple(int(x + (y - x) * t + .5) for x, y in zip(a, b))


def dither(v, x, y):
  """v as a whole number, the fraction spread over neighbouring pixels."""
  low = math.floor(v)
  return low + ((v - low) * 16 > BAYER[y % 4][x % 4] + .5)


def curve(points, u):
  """The point at u (0 to 1) of a Catmull-Rom spline through points."""
  last = len(points) - 1
  f = min(u * last, last - 1e-6)
  i = int(f)
  f -= i
  near = [points[max(0, min(last, i + j))] for j in (-1, 0, 1, 2)]
  return tuple(.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3)
               for a, b, c, d in zip(*near))


def inside(shape, x, y):
  hit = False
  for (x0, y0), (x1, y1) in zip(shape, shape[1:] + shape[:1]):
    if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
      hit = not hit
  return hit


class Chameleon:
  """w by h square pixels. Shapes are placed on a 104 by 72 board and scaled to fit.

  Recipes: ("mix", name, name, tenths) and ("skin", band, shade).
  """
  FPS = 12

  def __init__(self, w, h):
    self.w, self.h = w, h
    if w < h:  # narrow: head and shoulders, the tail runs off the edge
      self.scale = s = min(w / 66, h / 72)
      self.x0 = w - 101 * s
    else:
      self.scale = s = min(w / 104, h / 72)
      self.x0 = (w - 104 * s) / 2 + 2 * s
    self.y0 = (h - 72 * s) / 2 + 2 * s
    self.recipes, self._ids = [], {}
    self.pixels = [[self._id(("mix", "bg", "bg", 0))] * w for _ in range(h)]
    rnd = random.Random(7)
    self._jungle(rnd)
    self._branch()
    self._body()
    self.flies = [(rnd.random() * 6.28, rnd.random() * 6.28, rnd.uniform(.08, .92), rnd.uniform(.06, .6)) for _ in range(9)]

  def at(self, x, y):
    """The pixel for a place on the board."""
    return self.x0 + x * self.scale, self.y0 + y * self.scale

  def mouth(self):
    return self.at(97, 31.5)

  # drawing, once per size
  def _id(self, recipe):
    if recipe not in self._ids:
      self._ids[recipe] = len(self.recipes)
      self.recipes.append(recipe)
    return self._ids[recipe]

  def _set(self, x, y, recipe):
    if 0 <= x < self.w and 0 <= y < self.h:
      self.pixels[y][x] = self._id(recipe)

  def _tube(self, points, radii, paint, steps, crest=False):
    """A tapered tube. paint(u along it, distance from its middle, up, x, y) gives the recipe,
    where distance is 0 to 1 and up is -1 to 1."""
    s, best = self.scale, {}
    spikes = 2.6 * s if crest else 0
    steps = int(steps * max(.5, s))
    for i in range(steps + 1):
      u = i / steps
      cx, cy = self.at(*curve(points, u))
      r = curve([(v,) for v in radii], u)[0] * s
      out = r + spikes
      for y in range(max(0, int(cy - out)), min(self.h, int(cy + out) + 2)):
        for x in range(max(0, int(cx - out)), min(self.w, int(cx + out) + 2)):
          dx, dy = x + .5 - cx, y + .5 - cy
          d = math.hypot(dx, dy)
          if d <= out and ((x, y) not in best or d / r < best[x, y][0]):
            best[x, y] = (d / r, u, -dy / r, d - r)
    for (x, y), (d, u, up, over) in best.items():
      if d <= 1:
        self._set(x, y, paint(u, d, up, x, y))
      elif u < .56 and up > .55 and over < spikes * abs((u * 44) % 1 - .5) * 2:
        self._set(x, y, ("skin", self._band(u), 0))

  def _leaf(self, x, y, size, angle, name, dark):
    px, py = self.at(x, y)
    size *= self.scale
    cos, sin = math.cos(angle), math.sin(angle)
    for i in range(int(size * 2) + 1):
      f = i / (size * 2)
      half = math.sin(f * math.pi) * size * .24
      for o in range(-int(half), int(half) + 1):
        self._set(int(px + cos * f * size - sin * o), int(py + sin * f * size + cos * o), ("mix", name, "ink", dark + (o > 0) + (o == 0)))

  def _jungle(self, rnd):
    """A moon and big leaves in the theme's greys."""
    mx, my, mr = self.w * .24, self.h * .17, min(self.w, self.h) * .11
    away = [[math.hypot(x - mx, y - my) for x in range(self.w)] for y in range(self.h)]
    for y in range(self.h):
      for x in range(self.w):
        if away[y][x] < mr * 3.4:
          self._set(x, y, ("mix", "bg", "surface_1", dither(8 * (1 - max(0, away[y][x] - mr) / (mr * 2.4)), x, y)))
    for name, count, size in (("surface_1", 9, 40), ("surface_2", 6, 30)):
      for _ in range(count):
        if rnd.random() < .7:
          x, y = rnd.choice((rnd.uniform(-16, 10), rnd.uniform(94, 122))), rnd.uniform(-8, 76)
        else:
          x, y = rnd.uniform(0, 104), 78
        self._leaf(x, y, size * rnd.uniform(.6, 1.1), math.atan2(30 - y, 52 - x) + rnd.uniform(-.7, .7), name, 0)
    for y in range(self.h):
      for x in range(self.w):
        if away[y][x] < mr:
          self._set(x, y, ("mix", "fg", "surface_3", dither(1 + 3.4 * max(0, (x - mx + y - my) / mr + .4), x, y)))

  def _branch(self):
    def bark(u, d, up, x, y):
      return ("mix", "orange", "ink", max(3, min(9, dither(6 + d * 2 - up * 2.5 + math.sin(x * .7 + y * 2) * .6, x, y))))
    self._tube([(-60, 63), (20, 60), (60, 58), (170, 49)], [2.6, 3, 2.7, 2], bark, 160)
    for x, angle in ((8, -2.6), (90, -2.6), (97, 1.8), (19, 1.8)):
      self._leaf(x, 60 - x * .06, 9, angle, "green", 5)

  @staticmethod
  def _band(u):
    return int(u ** .6 * BANDS) % BANDS  # most of the hues on the body, the rest in the tail

  def _body(self):
    def far(u, d, up, x, y):
      return ("skin", int(3 + u * 6), 3 if d < .75 else 4)

    def near(u, d, up, x, y):
      return ("skin", int(8 + u * 5), max(0, dither(1.2 + d * 1.6 - up * .9, x, y)))

    def skin(u, d, up, x, y):
      band = self._band(max(0, u + math.sin(up * 3 + u * 40) * .012))
      return ("skin", band, max(0, min(4, dither(1.4 + d * d * 2 - up * 1.5, x, y))))

    self._tube([(36, 40), (27, 47), (34, 55)], [5, 3.2, 2.4], far, 60)
    self._tube([(66, 38), (74, 47), (68, 54)], [4.5, 3, 2.2], far, 60)
    spine = [(80, 28), (72, 29), (62, 26), (50, 24), (38, 28), (28, 35), (19, 41), (11, 44)]
    radii = [7, 8.5, 11.5, 13, 12, 9, 5.5, 4]
    for i in range(15):  # the tail curls in on itself
      a, r = -math.pi / 2 - i * .62, 8.4 * (1 - i / 17)
      spine.append((10 + r * math.cos(a), 52 + r * math.sin(a)))
      radii.append(3.6 - i * .17)
    self._tube(spine, radii, skin, 420, crest=True)
    self._head()
    self._tube([(58, 40), (64, 49), (57, 57)], [5.5, 3.6, 2.8], near, 70)
    self._tube([(30, 40), (22, 47), (28, 58)], [5.5, 3.6, 2.8], near, 70)
    for x, y in ((55, 59), (60, 58.5), (26, 60.5), (31, 60)):
      self._tube([(x, y - 2), (x, y + 1.6)], [2, 1.7], near, 12)

  def _head(self):
    shape = [self.at(*p) for p in ((66, 17), (70, 8), (74, 6), (80, 13), (87, 20), (96, 27), (98, 31), (95, 34), (86, 37), (76, 40), (68, 36))]
    lip = .55 / min(1, self.scale)
    for y in range(self.h):
      for x in range(self.w):
        px, py = x + .5, y + .5
        if inside(shape, px, py):
          bx, by = (x - self.x0) / self.scale, (y - self.y0) / self.scale
          rim = by < 26 and not all(inside(shape, px + dx, py + dy) for dx, dy in ((1.4, 0), (-1.4, 0), (0, 1.4), (0, -1.4)))
          smile = bx > 80 and abs(by - 32.5 - (97 - bx) * .1) < lip
          shade = 4 if smile else 0 if rim else max(0, min(3, dither(.9 + (by - 14) / 15, x, y)))
          self._set(x, y, ("skin", int(max(0, (84 - bx) / 4)), shade))

  # frames
  @staticmethod
  def _skin(band, shade, pal, t):
    h = (band / 2 - t * .8) % 16 % 16  # a hair under 0 leaves the first % as 16.0
    i = int(h)
    c = mix(pal[HUES[i]], pal[HUES[(i + 1) % 16]], .5 if h - i >= .5 else 0)
    return mix(c, pal["glint"], .28) if shade == 0 else mix(c, pal["ink"], INK[shade])

  def _resolve(self, recipe, pal, old, morph, t):
    kind, a, b = recipe[:3]
    if kind == "mix":
      new = mix(pal[a], pal[b], recipe[3] / 10)
      return new if morph >= 1 else mix(mix(old[a], old[b], recipe[3] / 10), new, morph)
    new = self._skin(a, b, pal, t)
    here = morph * 1.6 - a / BANDS * .6  # the change runs from head to tail
    return new if here >= 1 else mix(self._skin(a, b, old, t), new, max(0, here))

  def frame(self, pal, old, morph, t, look):
    """Rows of (r, g, b). morph is how far (0 to 1) the change from `old` to `pal` is, t the
    time in seconds, look the pixel the eye is on."""
    table = [self._resolve(r, pal, old, morph, t) for r in self.recipes]
    px = [[table[i] for i in row] for row in self.pixels]
    for a, b, fx, fy in self.flies:
      x, y = int((fx + .05 * math.sin(t * .7 + a)) * self.w), int((fy + .05 * math.sin(t * .9 + b)) * self.h)
      light = .5 + .5 * math.sin(t * 2.2 + a * 5)
      if light > .25 and 0 <= x < self.w and 0 <= y < self.h:
        px[y][x] = mix(px[y][x], pal["glow"], light)
    self._eye(px, pal, t, look)
    return px

  def _eye(self, px, pal, t, look):
    s = self.scale

    def disc(x, y, r, colour):
      for yy in range(max(0, int(y - r)), min(self.h, int(y + r) + 2)):
        for xx in range(max(0, int(x - r)), min(self.w, int(x + r) + 2)):
          if math.hypot(xx + .5 - x, yy + .5 - y) <= r:
            px[yy][xx] = colour

    x, y = self.at(82, 23)
    disc(x, y, 6.4 * s, self._skin(1, 3, pal, t))
    disc(x, y, 5.5 * s, self._skin(1, 0, pal, t))
    if t % 5.3 <= .16:  # a blink
      disc(x, y, 1.2 * s, self._skin(1, 2, pal, t))
      return
    dx, dy = look[0] - x, look[1] - y
    far = math.hypot(dx, dy) or 1
    reach = min(2.2 * s, far)
    x, y = x + dx / far * reach, y + dy / far * reach
    disc(x, y, 3.1 * s, pal["accent"])
    disc(x, y, 2 * s, pal["ink"])
    if s > .55:
      disc(x + .9 * s, y - .9 * s, .75 * s, pal["glint"])
