"""Isolation guard: no test may read or write the real ~/.config/huemax or ~/.local/state/huemax."""
import atexit
import os
import shutil
import tempfile

_home = tempfile.mkdtemp(prefix="huemax-test-")
atexit.register(shutil.rmtree, _home, True)
os.environ["XDG_CONFIG_HOME"] = os.path.join(_home, "config")
os.environ["XDG_STATE_HOME"] = os.path.join(_home, "state")
