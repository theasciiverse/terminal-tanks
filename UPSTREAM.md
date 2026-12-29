# For upstream

What could go back to
[ethanlabs101/TerminalTanks](https://github.com/ethanlabs101/TerminalTanks).
Nothing has been sent; David decides.

1. Sound on macOS: none of the player programs the game looks for comes with the
   system, so most Macs are silent. `_MacSink` in `tanks/audio/output.py` plays
   through Audio Queue with ctypes only.
2. `AudioClient.start` starts `sys.executable` with `terminaltanks.py`; in a game
   compiled with Nuitka or packed with PyInstaller there is no such Python.
   `helper_command()` in `tanks/audio/clients.py` handles Nuitka.
3. SETTINGS said "MASTER unlocks after Tournament Level 10"; it is level 20
   (`tanks/scenes/settings.py`, fixed here).
4. The archive could be offered ready to run on every system: the build scripts are in
   `asciiverse/`.
