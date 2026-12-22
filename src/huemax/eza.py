"""A converted theme as eza's theme.yml. eza re-reads it on every run, so it needs no reload."""

FILE = "eza/theme.yml"

# "<name> [on <name>] [bold] [underline]". The file name's hue says what it is, everything
# beside it is grey, and warn or error marks what deserves a second look.
STYLES = {
  "filekinds": {
    "normal": "fg",
    "directory": "blue bold",
    "symlink": "cyan",
    "pipe": "teal",
    "block_device": "teal bold",
    "char_device": "teal bold",
    "socket": "teal",
    "special": "teal",
    "executable": "green bold",
    "mount_point": "blue bold underline",
  },
  "perms": {
    "user_read": "fg_dim",
    "user_write": "fg_dim",
    "user_execute_file": "green",
    "user_execute_other": "fg_dim",
    "group_read": "fg_mute",
    "group_write": "fg_mute",
    "group_execute": "fg_mute",
    "other_read": "fg_mute",
    "other_write": "warn",
    "other_execute": "fg_mute",
    "special_user_file": "warn bold",
    "special_other": "fg_dim bold",
    "attribute": "fg_faint",
  },
  # Bigger is brighter.
  "size": {
    "major": "fg_dim",
    "minor": "fg_mute",
    "number_byte": "fg_mute",
    "number_kilo": "fg_dim",
    "number_mega": "fg",
    "number_giga": "fg bold",
    "number_huge": "fg bold",
    "unit_byte": "fg_faint",
    "unit_kilo": "fg_mute",
    "unit_mega": "fg_mute",
    "unit_giga": "fg_mute",
    "unit_huge": "fg_mute",
  },
  "users": {
    "user_you": "fg_mute",
    "user_root": "fg_dim bold",
    "user_other": "fg_dim",
    "group_yours": "fg_mute",
    "group_other": "fg_dim",
    "group_root": "fg_dim bold",
  },
  # eza's own multi_link_file has a yellow ground, which only another ground removes.
  "links": {"normal": "fg_mute", "multi_link_file": "fg on surface_1"},
  "git": {
    "new": "ok",
    "modified": "warn",
    "deleted": "error",
    "renamed": "info",
    "typechange": "purple",
    "ignored": "fg_faint",
    "conflicted": "error bold",
  },
  "git_repo": {
    "branch_main": "fg_dim",
    "branch_other": "purple",
    "git_clean": "ok",
    "git_dirty": "warn",
  },
  "security_context": {
    "none": "fg_faint",
    "selinux": {
      "colon": "fg_faint",
      "user": "fg_mute",
      "role": "fg_mute",
      "typ": "fg_dim",
      "range": "fg_mute",
    },
  },
  "file_type": {
    "image": "purple",
    "video": "purple",
    "music": "purple",
    "lossless": "purple",
    "crypto": "warn",
    "document": "fg",
    "compressed": "orange",
    "temp": "fg_faint",
    "compiled": "fg_faint",
    "build": "yellow underline",
    "source": "fg",
  },
  "punctuation": "fg_faint",
  "date": "fg_mute",
  "inode": "fg_mute",
  "blocks": "fg_mute",
  "header": "fg_dim underline",
  "octal": "fg_mute",
  "flags": "fg_mute",
  "symlink_path": "fg_mute",
  "control_char": "warn",
  "broken_symlink": "error",
  "broken_path_overlay": "error underline",
}


def _style(style, colours):
  name, *rest = style.split()
  parts = ['foreground: "%s"' % colours[name]]
  if "on" in rest:
    parts.append('background: "%s"' % colours[rest[rest.index("on") + 1]])
  # Spelled out, because eza keeps its own theme's flags for the ones left unsaid.
  for flag in ("bold", "dimmed", "underline"):
    parts.append("is_%s: %s" % (flag, "true" if flag in rest else "false"))
  return "{%s}" % ", ".join(parts)


def render(theme, mode, colours):
  lines = ["# huemax theme %s. Generated, edits are overwritten." % theme]

  def walk(tree, indent):
    for key, value in tree.items():
      if isinstance(value, dict):
        lines.append("%s%s:" % (indent, key))
        walk(value, indent + "  ")
      else:
        lines.append("%s%s: %s" % (indent, key, _style(value, colours)))

  walk(STYLES, "")
  return "\n".join(lines) + "\n"
