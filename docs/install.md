# Install

huemax needs Python 3.9 or later, standard library only.

## Installer

```sh
curl -fsSL https://raw.githubusercontent.com/WernerVdM97/hue-maxxing/main/install.sh | bash
```

The command lands in `~/.local/bin/huemax`. A first install makes `catppuccin-mocha` current.

| Option | Does |
| --- | --- |
| `--ref REF` | install a branch or tag instead of the latest release (`--ref dev` for the cutting edge, which may break) |
| `--theme NAME` | the theme to make current on a first install |
| `--uninstall` | remove the command, downloaded releases, converted palettes and the pi and iTerm2 themes; `~/.config/huemax` stays |
| `--help` | usage |

## From a clone

```sh
./install.sh
```

links the clone instead of downloading, so `git pull` is the update.

## Where things live

| Path | What | Who writes it |
| --- | --- | --- |
| `<install>/themes/<name>/` | bundled themes | this repo |
| `~/.config/huemax/themes/<name>/` | your themes; same name as a bundled one wins | you |
| `~/.config/huemax/hooks/theme-set.d/*` | your [hooks](integrating.md#hooks) | you |
| `~/.config/huemax/huemax.conf` | which [apps have their own theme](integrating.md#one-app-on-its-own-theme) | you, and `huemax set --app` |
| `~/.local/state/huemax/themes/<name>/palette.env` | a converted theme | huemax |
| `~/.local/state/huemax/themes/<name>/eza/theme.yml` | the same theme for [eza](integrating.md#eza) | huemax |
| `~/.local/state/huemax/themes/<name>/{delta,tmux,zsh}/` | the same theme for [delta](integrating.md#delta), [tmux](integrating.md#tmux) and [zsh](integrating.md#zsh-syntax-highlighting) | huemax |
| `~/Library/Application Support/iTerm2/DynamicProfiles/huemax.json` | the current theme for [iTerm2](integrating.md#iterm2), if you have it | huemax |
| `~/.pi/agent/themes/huemax.json` | the current theme for [pi](integrating.md#pi), if you have pi | huemax |
| `~/.local/state/huemax/current` | symlink to the current theme's folder | huemax |
| `~/.local/state/huemax/apps/<app>` | the same for an app with its own theme | huemax |

`huemax path` prints these for your machine. `~/.config/huemax/` is optional. The state folder is machine-local: never stow or commit it. Both follow `XDG_CONFIG_HOME` and `XDG_STATE_HOME`.

## Tests

`python3 -m unittest discover -s src/huemax/tests -t src` runs the suite, as CI does. `python3 src/huemax/tests/run.py` runs the same tests in a fraction of the time: one process per test file, several at once. Add names to run only the files, classes or tests that contain them. A check that compares the end of the suite with its start sees only its own file here; `discover` covers the whole run.

| Setting | Meaning | Default |
| --- | --- | --- |
| `-j N` or `TEST_JOBS` | test files at once, never more than there are slots | one per core, at most 6 |
| `TEST_SLOTS=N` or `auto` | share N slots with every other run of yours on the machine; `auto` is one per core, at most 6 | off |
| `TEST_SLOTS_DIR` | the folder with the slots | `/tmp/test-slots-<uid>` |

`TEST_SLOTS` helps when several test runs go on at once, in this project or in others: together they never run more test files than there are slots, and they take turns. Use the same number everywhere, as `auto` does: a run with fewer slots can hold up one with more. Any tool can join, the rules are at the top of `src/huemax/tests/run.py`.
