# Terminal Tanks

Two tanks, one battlefield you can blow holes in, one shell each per turn. Read
the wind, set the angle and the power, fire, and watch the ground go. Behind
that wait twenty bosses, fifty missions, an alien fleet, ten sealed vaults and
an old man in an hourglass.

This is the Asciiverse edition: `PATCHES.md` lists what it changes. The game is
made by ethanlabs101, from https://github.com/ethanlabs101/TerminalTanks

## Play

    av install terminal-tanks
    av play terminal-tanks

It runs on Linux, macOS and Windows and needs a UTF-8 terminal with true color,
**96x28 or larger**; at 38 rows and more the menu has its big logo. The game is
written in Python, but you need none: an archive from this repository's releases
has everything in it. Keep its files together and start `terminal-tanks`.

## Controls

| Key | Action |
| --- | --- |
| `A` / `D` or Left / Right | Turn the barrel; with Shift, five degrees at a time |
| `W` / `S` or Up / Down | Power; with Shift, five at a time |
| `Space` or `Enter` | Fire |
| `X` | Give up a turn to charge the special attack, where the rules allow it |
| `Esc` or `P` | Pause, or back |
| `H` or `Tab` | Another home screen, on the main menu |

On Windows use Shift with the letters. The
[player's guide](docs/PLAYING.md) has every mode, the shop, the unlocks and tips.

## Options

- `--seed N`: the same battlefields and the same computer players again
- `--color truecolor|256|16`: when the colors look wrong
- `--save-file PATH`: another save; `--reset-progress`: start over
- `--export-music DIR`: writes the whole soundtrack as WAV files

## Where things are kept

Saves, settings and the sound cache are in `~/.local/state/terminal-tanks`
(`$XDG_STATE_HOME/terminal-tanks` if that is set), on Windows in
`%LOCALAPPDATA%\terminal-tanks`. Saves of an earlier installation are copied
there at the first start. The cache holds the notes of the songs you hear, so
that they start at once the next time; it stays below 240 MB and can be deleted.

## Sound

All music and effects are computed while you play. Windows and macOS play them
themselves; on Linux the game uses `paplay`, `pw-cat`, `aplay`, `play` or
`ffplay`, whichever is there. Without any of them it is silent. `TT_NOAUDIO=1` or
SETTINGS turns the sound off.

## Network

The game opens a connection only in LAN PLAY, to the other player on your own
network. LINKS opens the author's pages in your browser when you ask it to.

If something goes wrong, `LOG_LEVEL=debug terminal-tanks 2>tanks.log` keeps a log.

## Run or build from source

With Python 3.10 or newer, and nothing else:

    git clone https://github.com/theasciiverse/terminal-tanks.git
    cd terminal-tanks
    python3 terminaltanks.py

`python3 -m unittest discover -s tests` runs the tests. `asciiverse/build-linux.sh`
(with docker) and `asciiverse/build.sh` (macOS, Windows) make the packaged game in
`out/`.

## License

MIT, see [LICENSE](LICENSE). The packaged game contains parts of Python; their
license is in `LICENSE-python.txt`.
