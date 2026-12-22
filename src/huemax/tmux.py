"""A converted theme as tmux options, @huemax_<name>, for a tmux.conf to build styles from."""
import shutil
import subprocess

FILE = "tmux/huemax.conf"

REBUILD = 'if [ -x "$ONEBAR_ROOT/bin/onebar" ]; then "$ONEBAR_ROOT/bin/onebar" rebuild; fi'


def render(theme, mode, colours):
  lines = ["# huemax theme %s. Generated, edits are overwritten." % theme, "set -g @huemax_mode %s" % mode]
  lines += ['set -g @huemax_%s "%s"' % item for item in colours.items()]
  return "\n".join(lines) + "\n"


def apply(text, path):
  """The running server takes the colours, and tmux-onebar, which reads the palette itself, redraws."""
  if not shutil.which("tmux"):
    return
  for command in (["source-file", path], ["run-shell", "-b", REBUILD]):
    # Fails without a server, and then there is nothing to refresh
    if subprocess.call(["tmux"] + command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL):
      return
