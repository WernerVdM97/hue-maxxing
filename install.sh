#!/usr/bin/env bash
# huemax installer. Usage:
#   curl -fsSL https://raw.githubusercontent.com/WernerVdM97/hue-maxxing/main/install.sh | bash
# or from a clone:  ./install.sh   (links the clone, so a git pull is the update)
# Options: --ref REF, --theme NAME, --uninstall, --help.
# No sudo: everything goes under ~/.local. Runs on macOS bash 3.2 and bash 5. Needs Python 3.9+.
OWNER=WernerVdM97
REPO=hue-maxxing
# Overrides, for testing: HUEMAX_TARBALL=<local .tar.gz>, HUEMAX_URL_BASE, HUEMAX_API_BASE.

# Empty when piped into bash: then there is no clone to link.
HERE=""
if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then
  HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
fi

main() {
  set -eu

  local url_base="${HUEMAX_URL_BASE:-https://github.com/$OWNER/$REPO/archive}"
  local api_base="${HUEMAX_API_BASE:-https://api.github.com/repos/$OWNER/$REPO}"
  local data="$HOME/.local/share/huemax"
  case "${XDG_DATA_HOME:-}" in /*) data="$XDG_DATA_HOME/huemax" ;; esac  # a relative one is invalid
  local state="${XDG_STATE_HOME:-$HOME/.local/state}/huemax"
  local bin="$HOME/.local/bin"
  local ref="" theme="catppuccin-mocha" uninstall=0

  while [ $# -gt 0 ]; do
    case "$1" in
      --ref) [ $# -ge 2 ] || die "--ref needs a branch or tag"; ref="$2"; shift 2 ;;
      --ref=*) ref="${1#--ref=}"; shift ;;
      --theme) [ $# -ge 2 ] || die "--theme needs a name"; theme="$2"; shift 2 ;;
      --theme=*) theme="${1#--theme=}"; shift ;;
      --uninstall) uninstall=1; shift ;;
      -h|--help) usage; return 0 ;;
      *) usage >&2; die "unknown option: $1" ;;
    esac
  done

  if [ "$uninstall" = 1 ]; then
    do_uninstall "$data" "$state" "$bin"
    return $?
  fi

  check_python
  check_link "$data" "$bin/huemax"

  local made_bin=0
  if [ ! -d "$bin" ]; then made_bin=1; fi

  if [ -z "$ref" ] && [ -z "${HUEMAX_TARBALL:-}" ] && is_clone "$HERE"; then
    mkdir -p "$bin"
    ln -sfn "$HERE/bin/huemax" "$bin/huemax"
    say "linked    $bin/huemax -> $HERE/bin/huemax"
  else
    install_release "$data" "$bin" "$made_bin" "$ref" "$url_base" "$api_base"
  fi

  # A first install makes a theme current, so tools have a palette to read straight away.
  if ! "$bin/huemax" current >/dev/null 2>&1; then
    "$bin/huemax" set "$theme" >/dev/null || die "could not set $theme; see the message above"
    say "set       $theme"
  else
    theme="$("$bin/huemax" current)"
    # Converted again: a new version may write files the old one did not.
    "$bin/huemax" set "$theme" >/dev/null || warn "could not convert $theme again; see the message above"
    say "kept      $theme as the current theme"
  fi

  case ":$PATH:" in
    *":$bin:"*) ;;
    *) warn "$bin is not on your PATH; add it to your shell profile:  export PATH=\"\$HOME/.local/bin:\$PATH\"" ;;
  esac
  say "tools read $state/current/palette.env; switch with  huemax set <name>  (huemax list shows them)"
  return 0
}

install_release() {
  local data="$1" bin="$2" made_bin="$3" ref="$4" url_base="$5" api_base="$6"
  command -v tar >/dev/null 2>&1 || die "tar is required"
  local tmp stage="$data/.new.$$"
  tmp="$(mktemp -d "${TMPDIR:-/tmp}/huemax-install.XXXXXX")"
  # shellcheck disable=SC2064
  trap "rm -rf '$tmp' '$stage'" EXIT

  local tarball
  if [ -n "${HUEMAX_TARBALL:-}" ]; then
    [ -f "$HUEMAX_TARBALL" ] || die "HUEMAX_TARBALL=$HUEMAX_TARBALL is not a file"
    tarball="$HUEMAX_TARBALL"
  else
    command -v curl >/dev/null 2>&1 || die "curl is required to download huemax"
    [ -n "$ref" ] || ref="$(latest_tag "$api_base")"
    say "downloading $OWNER/$REPO $ref"
    tarball="$tmp/src.tar.gz"
    curl -fsSL -o "$tarball" "$url_base/$ref.tar.gz" || die "could not download $url_base/$ref.tar.gz"
  fi

  mkdir -p "$tmp/x"
  tar -xzf "$tarball" -C "$tmp/x" --strip-components=1 || die "could not unpack $tarball"
  is_clone "$tmp/x" || die "$tarball does not look like a huemax release"

  local version="$ref"
  if [ -z "$version" ]; then
    version="$(head -n 1 "$tmp/x/VERSION" | tr -d '[:space:]')"
    [ -n "$version" ] || version=local
  fi
  version="$(printf '%s' "$version" | tr '/ ' '--')"
  case "$version" in current|.*|-*) die "cannot install a version called $version" ;; esac

  mkdir -p "$data" "$bin"
  if [ ! -f "$data/.installer" ]; then
    : >"$data/.installer"
    if [ "$made_bin" = 1 ]; then echo "created-bin-dir" >>"$data/.installer"; fi
  fi

  mv "$tmp/x" "$stage" || die "could not write to $data"
  put_in_place "$stage" "$data" "$version"
  say "installed $data/$version"

  local d
  for d in "$data"/*; do
    if [ -d "$d" ] && [ ! -L "$d" ] && [ -x "$d/bin/huemax" ] && [ "$(basename "$d")" != "$version" ]; then
      rm -rf "$d"
    fi
  done

  ln -sfn "$data/current/bin/huemax" "$bin/huemax"
  say "linked    $bin/huemax -> $data/current/bin/huemax"
}

usage() {
  cat <<'USAGE'
usage: install.sh [--ref REF] [--theme NAME] [--uninstall]

  --ref REF      download a branch or tag (default: the latest release, or this clone when
                 run from one)
  --theme NAME   theme to make current on a first install (default: catppuccin-mocha)
  --uninstall    remove the command, the downloaded releases and the converted palettes;
                 your ~/.config/huemax stays

Links huemax into ~/.local/bin. Run from a clone it links the clone; otherwise it unpacks a
release under ~/.local/share/huemax.
USAGE
}

say() { printf 'huemax: %s\n' "$*"; }
warn() { printf 'huemax: warning: %s\n' "$*" >&2; }
die() { printf 'huemax: %s\n' "$*" >&2; exit 1; }

is_clone() {
  [ -n "$1" ] && [ -x "$1/bin/huemax" ] && [ -f "$1/VERSION" ] && [ -d "$1/themes" ] && [ -d "$1/src/huemax" ]
}

check_python() {
  command -v python3 >/dev/null 2>&1 || die "python3 is required (3.9 or later)"
  python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' 2>/dev/null \
    || die "huemax needs Python 3.9 or later; python3 is $(python3 -c 'import sys; print(sys.version.split()[0])' 2>/dev/null || echo unknown)"
}

latest_tag() {
  local api="$1" body tag
  body="$(curl -fsSL "$api/releases/latest" 2>/dev/null || true)"
  tag="$(printf '%s' "$body" | sed -n 's/.*"tag_name": *"\([^"]*\)".*/\1/p' | head -n 1)"
  if [ -z "$tag" ]; then
    body="$(curl -fsSL "$api/tags?per_page=1" 2>/dev/null || true)"
    tag="$(printf '%s' "$body" | sed -n 's/.*"name": *"\([^"]*\)".*/\1/p' | head -n 1)"
  fi
  [ -n "$tag" ] || die "no release found; pass --ref main (or another branch or tag)"
  printf '%s\n' "$tag"
}

# put_in_place STAGE DATA VERSION: only renames, so a run that fails or is interrupted leaves the
# version that worked
put_in_place() {
  local stage="$1" data="$2" version="$3" old="$2/.old.$$"
  trap '' INT TERM HUP
  if [ -d "$data/$version" ]; then mv "$data/$version" "$old"; fi
  if ! mv "$stage" "$data/$version"; then
    if [ -d "$old" ]; then mv "$old" "$data/$version"; fi
    die "could not write to $data"
  fi
  ln -sfn "$version" "$data/current"
  trap - INT TERM HUP
  rm -rf "${data:?}"/.old.* "${data:?}"/.new.*
}

# ours DATA LINK: is it a link this installer made, to a release or to a clone
ours() {
  [ -L "$2" ] || return 1
  local to
  to="$(readlink "$2")"
  case "$to" in
    "$1/current/bin/huemax"|*/share/huemax/current/bin/huemax) return 0 ;;
    */bin/huemax) is_clone "${to%/bin/huemax}" || [ ! -e "$to" ]; return $? ;;  # or a clone that moved away
  esac
  return 1
}

check_link() {
  if ours "$1" "$2"; then return 0; fi
  if [ -L "$2" ]; then die "$2 exists and is not a link this installer made; move it away and re-run"; fi
  if [ -e "$2" ]; then die "$2 exists and is not a link; move it away and re-run"; fi
}

do_uninstall() {
  local data="$1" state="$2" bin="$3" found=0 made_bin=0
  if ours "$data" "$bin/huemax"; then rm -f "$bin/huemax"; say "removed   $bin/huemax"; found=1; fi
  if [ -d "$data" ]; then
    if [ -f "$data/.installer" ] && grep -q '^created-bin-dir$' "$data/.installer"; then made_bin=1; fi
    local d
    for d in "$data"/*; do
      if [ -L "$d" ] && [ "$(basename "$d")" = current ]; then
        rm -f "$d"
      elif [ -d "$d" ] && [ -x "$d/bin/huemax" ]; then
        rm -rf "${d:?}"
      fi
    done
    rm -rf "${data:?}"/.old.* "${data:?}"/.new.*
    rm -f "$data/.installer"
    if rmdir "$data" 2>/dev/null; then say "removed   $data"; else say "kept      $data (it holds files huemax did not put there)"; fi
    found=1
    if [ "$made_bin" = 1 ] && rmdir "$bin" 2>/dev/null; then say "removed   $bin (it was empty)"; fi
  fi
  if [ -d "$state" ]; then
    rm -rf "${state:?}"
    say "removed   $state (tools fall back to their built-in palette)"
    found=1
  fi
  local pi_theme="${PI_CODING_AGENT_DIR:-$HOME/.pi/agent}/themes/huemax.json"
  local iterm="$HOME/Library/Application Support/iTerm2/DynamicProfiles/huemax.json" f
  for f in "$pi_theme" "$iterm"; do
    if [ -f "$f" ]; then rm -f "$f"; say "removed   $f"; found=1; fi
  done
  [ "$found" = 1 ] || say "nothing to remove"
  say "kept your config: delete ~/.config/huemax yourself if you want it gone"
}

main "$@"
