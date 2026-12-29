"""Measures a build: sizes, start-up time (the first run from a fresh folder,
then later ones), what it needs from the system, and what it leaves in the
temporary folder.

    python measure.py LABEL FOLDER [LABEL FOLDER ...]

FOLDER is an archive's contents with terminal-tanks in it. Needs pyte and
ptyprocess (on Windows pywinpty and pefile), as tt.py does.
"""
import os
import re
import shutil
import signal
import statistics
import subprocess
import sys
import tempfile
import time

from tt import WINDOWS, Game

sys.stdout.reconfigure(line_buffering=True, encoding="utf-8")
NAME = "terminal-tanks.exe" if WINDOWS else "terminal-tanks"


def size(folder):
    return sum(os.path.getsize(os.path.join(at, name)) for at, _, names in os.walk(folder) for name in names
               if not os.path.islink(os.path.join(at, name)))


def mb(count):
    return f"{count / 1e6:.1f} MB"


def packed(folder):
    kind = "zip" if WINDOWS else "gztar"
    return os.path.getsize(shutil.make_archive(os.path.join(tempfile.mkdtemp(), "a"), kind, folder))


def version(program):
    start = time.perf_counter()
    done = subprocess.run([program, "--version"], capture_output=True, text=True, timeout=120)
    assert done.returncode == 0 and "TerminalTanks" in done.stdout, done
    return time.perf_counter() - start


def picture(program):
    """Seconds until the game has drawn, the temporary files while it runs,
    those left after its end, and after it was killed."""
    game = Game(program, tempfile.mkdtemp())
    while not any("LOADING" in text or "TERMINALTANKS" in text for _, text in list(game.output)):
        assert game.alive() and time.time() < game.started + 120, "it doesn't start"
        time.sleep(0.005)
    taken = time.time() - game.started
    time.sleep(0.5)
    during = size(game.temp)
    game.key("\x03")
    game.leaves()
    time.sleep(1.5)
    return taken, during, size(game.temp)


def killed(program):
    game = Game(program, tempfile.mkdtemp())
    game.wait("it runs", lambda: game.logged("state"))
    if WINDOWS:
        subprocess.run(["taskkill", "/F", "/IM", NAME], capture_output=True)
    else:
        os.killpg(game.pty.pid, signal.SIGKILL)
    time.sleep(4)
    return size(game.temp)


def needs(folder):
    files = [os.path.join(at, name) for at, _, names in os.walk(folder) for name in names]
    found, own = set(), {os.path.basename(f) for f in files}
    if sys.platform == "linux":
        versions = set()
        for file in files:
            with open(file, "rb") as data:
                if data.read(4) != b"\x7fELF":
                    continue
            text = subprocess.run(["objdump", "-p", file], capture_output=True, text=True).stdout
            found |= set(re.findall(r"NEEDED\s+(\S+)", text))
            versions |= {tuple(map(int, v.split("."))) for v in re.findall(r"GLIBC_([\d.]+)", text)}
        return f"glibc {'.'.join(map(str, max(versions)))}; " + ", ".join(sorted(found - own))
    if sys.platform == "darwin":
        oldest = set()
        for file in files:
            text = subprocess.run(["otool", "-L", file], capture_output=True, text=True).stdout
            # a library's own name comes first in its list
            found |= {line for line in re.findall(r"^\s+(/\S+)", text, re.M) if os.path.basename(line) not in own}
            oldest |= {tuple(map(int, v.split("."))) for v in re.findall(
                r"(?:minos|LC_VERSION_MIN_MACOSX\n.*\n\s+version) ([\d.]+)", subprocess.run(["otool", "-l", file], capture_output=True, text=True).stdout)}
        return f"macOS {'.'.join(map(str, max(oldest)))}; " + ", ".join(sorted(found))
    import pefile
    for file in files:
        if file.endswith((".exe", ".dll", ".pyd")):
            for entry in getattr(pefile.PE(file), "DIRECTORY_ENTRY_IMPORT", []):
                found.add(entry.dll.decode().lower())
    return ", ".join(sorted(found - {name.lower() for name in own}))


for label, folder in zip(sys.argv[1::2], sys.argv[2::2]):
    fresh = os.path.join(tempfile.mkdtemp(), "game")
    shutil.copytree(folder, fresh)
    program = os.path.join(fresh, NAME)
    print(f"== {label}")
    print(f"MEASURE {label} archive {mb(packed(folder))}, unpacked {mb(size(folder))}, {sum(len(n) for _, _, n in os.walk(folder))} files")
    first = version(program)
    later = [version(program) for _ in range(7)]
    print(f"MEASURE {label} --version: first {first:.2f} s, later {statistics.median(later):.2f} s")
    again = os.path.join(tempfile.mkdtemp(), "game")
    shutil.copytree(folder, again)
    program = os.path.join(again, NAME)
    runs = [picture(program) for _ in range(5)]
    print(f"MEASURE {label} first picture: first {runs[0][0]:.2f} s, later {statistics.median(r[0] for r in runs[1:]):.2f} s")
    print(f"MEASURE {label} temporary files: running {mb(runs[-1][1])}, after its end {mb(runs[-1][2])}, after it was killed {mb(killed(program))}")
    print(f"MEASURE {label} needs {needs(folder)}")
