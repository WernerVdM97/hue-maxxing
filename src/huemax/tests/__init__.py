"""Isolation guard: no test may touch the real home, where `huemax set` writes for the apps it
knows, nor the running tmux server, which it refreshes."""
import atexit
import os
import shutil
import tempfile

# Short, because a tmux socket path is limited to about 100 bytes.
_home = tempfile.mkdtemp(prefix="hm", dir="/tmp")
atexit.register(shutil.rmtree, _home, True)
os.environ["HOME"] = os.environ["TMUX_TMPDIR"] = _home
os.environ["XDG_CONFIG_HOME"] = os.path.join(_home, "config")
os.environ["XDG_STATE_HOME"] = os.path.join(_home, "state")
for _name in ("PI_CODING_AGENT_DIR", "TMUX"):
  os.environ.pop(_name, None)
