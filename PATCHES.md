# Changes from upstream

This is the Asciiverse packaging of
[Terminal Tanks](https://github.com/ethanlabs101/TerminalTanks) by ethanlabs101,
an artillery game for the terminal in Python (MIT, `LICENSE`). Upstream is the
`upstream` remote; this build is `main` at c8f97ba (October 30, 2026), which is
v2.0.1 and changes to its README. The `asciiverse` branch carries the changes
below. The battles, the computer players, the content and the music are upstream's.

## Code

- **State folder** (`tanks/save.py`, `tanks/app.py`): saves and the sound cache are
  in `$XDG_STATE_HOME/terminal-tanks` (`~/.local/state`, on Windows
  `%LOCALAPPDATA%\terminal-tanks`) instead of the config folder. The first start
  copies the saves of an earlier installation; the originals stay.
- **Session log** (`tanks/session_log.py`, new; `tanks/app.py`,
  `tanks/scenes/battle.py`, `tanks/scenes/rounds.py`, `tanks/audio/clients.py`):
  `LOG_LEVEL=info terminal-tanks 2>tanks.log` has the screens, shots, hits and
  results; `debug` adds keys and the state twice a second.
- **Sound helper** (`tanks/audio/clients.py`): the game plays its sound in a second
  process, started with the Python that runs it. A compiled game has none, so it
  starts itself.
- **Sound on macOS** (`tanks/audio/output.py`): through the system's Audio Queue.
  Upstream looks for player programs that macOS doesn't have.
- **Settings** (`tanks/scenes/settings.py`): MASTER unlocks after tournament level
  20; the screen said 10.
- `tests/test_asciiverse.py` (new): tests for the above.

The game opens connections only for LAN PLAY and looks for no updates.

## Packaging

- `asciiverse/build.sh`, `asciiverse/build-linux.sh` (new): compile the game with
  Nuitka into a folder that needs no Python. `asciiverse/measure.py` (new)
  measures its size and start.
- `.github/workflows/asciiverse-release.yml` (new): av archives for Linux, macOS and
  Windows, on x86-64 and ARM64, plus SHA256SUMS, on a `*-av.*` tag.
- `.github/workflows/asciiverse-smoke.yml`, `asciiverse/smoke-local.py`,
  `asciiverse/play-check.py`, `asciiverse/tt.py` (new): hub's smoke test against
  this repo's own release, then a whole match by script.
- `asciiverse/record-preview.py` (new): the catalog preview.
- `asciiverse/terminal-tanks.toml`, `.md`, `.cast` (new): the catalog manifest,
  store page and preview.
- `README.md` is about this edition; `CLAUDE.md`, `PATCHES.md` and `UPSTREAM.md`
  are new.
