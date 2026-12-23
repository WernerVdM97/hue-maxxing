import os


def write(path, text, via=None):
  """Whole or not at all. `via` holds the temporary file, for a folder whose app loads all it finds."""
  os.makedirs(os.path.dirname(path), exist_ok=True)
  tmp = "%s.%d.tmp" % (os.path.join(via, os.path.basename(path)) if via else path, os.getpid())
  try:
    with open(tmp, "w", encoding="utf-8", errors="surrogateescape") as f:
      f.write(text)
    os.replace(tmp, path)
  except BaseException:
    try:
      os.remove(tmp)
    except OSError:
      pass
    raise
