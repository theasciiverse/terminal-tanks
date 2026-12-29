# Terminal Tanks (Asciiverse packaging)

ethanlabs101's artillery game (Python 3.10+, standard library only, MIT),
packaged for the Asciiverse catalog (id and binary `terminal-tanks`, kind `game`,
genre `artillery`). The first Python title built with our own recipe, Nuitka.
Not our code: keep our changes small and separate, and list every one in
PATCHES.md. The play stays as upstream made it.

- `upstream` is github.com/ethanlabs101/TerminalTanks (branch `main`; its tags are
  not fetched or pushed); ours is branch `asciiverse`, `origin`
  github.com/theasciiverse/terminal-tanks.
- Run: `python3 terminaltanks.py`; test: `python3 -m unittest discover -s tests`
  (temporary folders, silent). By hand always with a throwaway `HOME` and
  `XDG_STATE_HOME`, and `TT_NOAUDIO=1` or `TT_AUDIO_SINK=file:/path`.
- Build: `asciiverse/build-linux.sh` (docker, four minutes on eight cores),
  `asciiverse/build.sh` elsewhere; both leave the archive's contents in `out/`.
  It is a folder on purpose, not one file. `asciiverse/measure.py` measures it.
- Play it by script: `python3 asciiverse/play-check.py out/terminal-tanks` (about a
  minute). `asciiverse/tt.py` aims from the log's state lines.
- `__compiled__.process_exe` is the running program in a Nuitka build;
  `sys.executable` names a Python that is not there. The sound helper is the
  program started again with `--audio-server`.
- Release: tag `v<version>+<date of upstream's last commit>-av.<n>`, push it, then
  run `asciiverse-smoke.yml` with that tag.
- Preview: `python3 asciiverse/record-preview.py`.
- Catalog drafts: `asciiverse/terminal-tanks.toml` and `.md`, copied to hub. After an
  upstream merge read all new texts (missions, story, shop, songs) and the LINKS
  screen, which names the author's pages and a planned Steam release.
