"""A converted theme as a delta feature called huemax, in a file for git's include.path."""
from .colour import ground

FILE = "delta/huemax.gitconfig"

# delta takes a syntax theme by name only, from the list built into it. Any other theme gets
# "ansi", which is the terminal's 16 colours.
SYNTAX = {"catppuccin-mocha": "Catppuccin Mocha", "catppuccin-latte": "Catppuccin Latte",
          "catppuccin-flatwhite": "Catppuccin Latte", "nord": "Nord", "gruvbox-dark": "gruvbox-dark"}


def render(theme, mode, colours):
  def on(state, step, share):
    return ground(colours["bg"], colours["fg"], colours[state], step, share)

  options = [(mode, "true"), ("syntax-theme", SYNTAX.get(theme, "ansi"))]
  # As delta does it: only added lines keep their syntax colours
  for side, state, text in (("minus", "error", "normal "), ("plus", "ok", "syntax ")):
    options += [(side + "-style", text + on(state, 0.03, 0.35)), (side + "-emph-style", text + on(state, 0.13, 0.6)),
                (side + "-empty-line-marker-style", "normal " + on(state, 0.03, 0.35))]
  options += [
    ("file-style", "bold " + colours["accent"]),
    ("file-decoration-style", colours["border"] + " ul"),
    ("hunk-header-decoration-style", colours["border"] + " box"),
    ("hunk-header-line-number-style", colours["info"]),
    ("line-numbers-minus-style", colours["error"]),
    ("line-numbers-plus-style", colours["ok"]),
    ("line-numbers-zero-style", colours["fg_faint"]),
    ("line-numbers-left-style", colours["border"]),
    ("line-numbers-right-style", colours["border"]),
  ]
  # Quoted: git starts a comment at a bare #
  lines = ["# huemax theme %s. Generated, edits are overwritten." % theme, '[delta "huemax"]']
  return "\n".join(lines + ['  %s = "%s"' % option for option in options]) + "\n"
