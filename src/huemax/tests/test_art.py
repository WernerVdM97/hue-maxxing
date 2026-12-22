import unittest

from huemax.art import HUES, Chameleon
from huemax.pick import palette
from huemax.resolve import resolve
from huemax.theme import find, parse


def theme(name):
  return palette(*resolve(*parse(find(name))))


class ChameleonTest(unittest.TestCase):
  def setUp(self):
    self.nord, self.gruvbox = theme("nord"), theme("gruvbox-dark")

  def frame(self, pic, morph=1, t=1.0, look=(0, 0)):
    return pic.frame(self.nord, self.gruvbox, morph, t, look)

  def test_fills_any_size(self):
    for w, h in ((111, 84), (33, 42), (300, 40), (20, 20)):
      px = self.frame(Chameleon(w, h))
      self.assertEqual((len(px), {len(row) for row in px}), (h, {w}))
      self.assertTrue(all(len(c) == 3 and all(0 <= v <= 255 for v in c) for row in px for c in row))

  def test_the_skin_wears_every_hue(self):
    seen = {c for row in self.frame(Chameleon(111, 84)) for c in row}
    self.assertEqual([h for h in HUES if self.nord[h] not in seen], [])

  def test_it_moves_but_stands_still_at_one_moment(self):
    pic = Chameleon(80, 60)
    self.assertEqual(self.frame(pic, t=1), self.frame(pic, t=1))
    self.assertNotEqual(self.frame(pic, t=1), self.frame(pic, t=3))

  def test_a_moment_just_short_of_a_whole_turn(self):
    self.frame(Chameleon(40, 30), t=1e-18)  # -1e-18 % 16 is 16.0, one past the last hue

  def test_a_change_runs_from_head_to_tail(self):
    pic = Chameleon(111, 84)
    old, half, new = (self.frame(pic, m) for m in (0, .5, 1))
    head, tail = pic.at(90, 33), pic.at(4, 49)
    at = lambda px, p: px[int(p[1])][int(p[0])]
    gone = lambda p: sum(abs(a - b) for a, b in zip(at(half, p), at(new, p))) / sum(abs(a - b) for a, b in zip(at(old, p), at(new, p)))
    self.assertLess(gone(head), gone(tail))

  def test_the_eye_follows(self):
    pic = Chameleon(111, 84)
    self.assertNotEqual(self.frame(pic, look=(0, 0)), self.frame(pic, look=(110, 83)))


if __name__ == "__main__":
  unittest.main()
