"""A converted theme as styles for zsh-syntax-highlighting. A script to source, like the plugin's own themes."""

FILE = "zsh/syntax-highlighting.zsh"

STYLES = (
  ("green", "alias suffix-alias global-alias function command builtin reserved-word hashed-command"),
  ("green,italic", "precommand"),
  ("orange", "single-hyphen-option double-hyphen-option"),
  ("orange,italic", "autodirectory"),
  ("yellow", "single-quoted-argument double-quoted-argument rc-quote command-substitution-quoted "
             "command-substitution-delimiter-quoted"),
  ("purple", "back-quoted-argument history-expansion"),
  ("red", "commandseparator back-quoted-argument-delimiter back-double-quoted-argument back-dollar-quoted-argument"),
  ("red,underline", "path_pathseparator path_prefix_pathseparator"),
  ("rose", "unknown-token single-quoted-argument-unclosed double-quoted-argument-unclosed "
           "dollar-quoted-argument-unclosed back-quoted-argument-unclosed"),
  ("fg", "default arg0 assign cursor globbing redirection named-fd numeric-fd dollar-quoted-argument "
         "dollar-double-quoted-argument command-substitution-delimiter command-substitution-delimiter-unquoted "
         "process-substitution-delimiter"),
  ("fg,underline", "path path_prefix"),
  ("fg_faint", "comment"),
)


def render(theme, mode, colours):
  lines = ["# huemax theme %s. Generated, edits are overwritten." % theme, "typeset -gA ZSH_HIGHLIGHT_STYLES"]
  for style, tokens in STYLES:
    name, sep, flag = style.partition(",")
    lines += ["ZSH_HIGHLIGHT_STYLES[%s]='fg=%s%s%s'" % (token, colours[name], sep, flag) for token in tokens.split()]
  return "\n".join(lines) + "\n"
