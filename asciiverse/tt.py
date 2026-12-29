"""Terminal Tanks in a pseudo-terminal on any system, and a gunner that plays
it, for play-check.py and record-preview.py. Needs pyte and ptyprocess (on
Windows pywinpty).

Every start has a home, a state folder and a temporary folder of its own, and
no sound device: TT_AUDIO_SINK is "none" or a file.
"""
import ctypes
import math
import os
import re
import sys
import threading
import time

import pyte

WINDOWS = sys.platform == "win32"
KEYS = {"enter": "\r", "esc": "\x1b", "fire": " "}
QUERIES = (("\x1b[6n", "\x1b[1;1R"), ("\x1b[c", "\x1b[?62;22c"))
# the shells of tanks/config.py: gravity, and how many widths full power covers
GRAVITY, RANGE = 32.0, 1.16


class Game:
    def __init__(self, program, home, cols=100, rows=30, args=(), log="debug", sound="none", env=()):
        self.home = home
        self.log = os.path.join(home, "tanks.log")
        open(self.log, "w").close()
        self.temp = os.path.join(home, "temp")
        self.state = os.path.join(home, "state", "terminal-tanks")
        os.makedirs(self.temp, exist_ok=True)
        self.screen = pyte.Screen(cols, rows)
        self.stream = pyte.Stream(self.screen)
        self.lock = threading.Lock()
        self.asking = threading.Lock()
        self.output = []  # (seconds since the start, text)
        environment = {k: v for k, v in os.environ.items()
                       if not k.startswith(("VTE_", "TERM_PROGRAM", "KITTY_", "WT_", "TMUX", "TERMINALTANKS_"))}
        environment.update(
            HOME=home, USERPROFILE=home, XDG_STATE_HOME=os.path.join(home, "state"),
            XDG_CONFIG_HOME=os.path.join(home, "config"), APPDATA=os.path.join(home, "config"),
            TMPDIR=self.temp, TEMP=self.temp, TMP=self.temp, LOG_LEVEL=log, TT_AUDIO_SINK=sound,
            TERM="xterm-256color", COLORTERM="truecolor", LANG="C.UTF-8", USER="player", LOGNAME="player")
        environment.update(env)
        command = [*([program] if isinstance(program, str) else program), *args]
        self.started = time.time()
        if WINDOWS:
            from winpty import PtyProcess
            # programs started by a CI runner are told to ignore Ctrl+C, and hand that on
            ctypes.windll.kernel32.SetConsoleCtrlHandler(None, False)
            # not a batch file: cmd would ask "Terminate batch job?" after Ctrl+C
            self.pty = PtyProcess.spawn(["cmd.exe", "/c", *command, "2>" + self.log], dimensions=(rows, cols), env=environment)
        else:
            from ptyprocess import PtyProcessUnicode
            self.pty = PtyProcessUnicode.spawn(
                ["/bin/sh", "-c", 'log=$1; shift; exec "$@" 2>"$log"', "sh", self.log, *command],
                dimensions=(rows, cols), env=environment)
        threading.Thread(target=self.read, daemon=True).start()
        threading.Thread(target=self.draw, daemon=True).start()

    def read(self):
        while True:
            try:
                text = self.pty.read(65536)
            except Exception:
                return
            for query, answer in QUERIES:
                if query in text:
                    self.pty.write(answer)
            self.output.append((time.time() - self.started, text))

    def draw(self):
        """Interprets the output beside the reading, so that a slow pyte falls
        behind here and doesn't hold up the game."""
        done, rest = 0, ""
        while True:
            new = len(self.output)
            if new == done:
                if not self.alive():
                    return
                time.sleep(0.005)
                continue
            text = rest + "".join(text for _, text in self.output[done:new])
            done = new
            cut = text.rfind("\x1b")
            rest = text[cut:] if cut >= 0 and len(text) - cut < 40 and not re.match(
                r"\x1b\[[0-9;<>?]*[a-zA-Z]|\x1b\][^\x07]*\x07", text[cut:]) else ""
            text = text[:len(text) - len(rest)] if rest else text
            with self.lock:
                self.stream.feed(re.sub(r"\x1b\][^\x07]*\x07", "", text))

    def alive(self):
        with self.asking:  # two threads ask, and ptyprocess can't take that
            return self.pty.isalive()

    def key(self, name):
        self.pty.write(KEYS.get(name, name))

    def lines(self):
        with self.lock:
            return list(self.screen.display)

    def shows(self, text):
        return any(text in line for line in self.lines())

    def logged(self, what):
        """The log's lines that start with these words, without them."""
        with open(self.log, encoding="utf-8", errors="replace") as file:
            return re.findall(rf"^\d+ [A-Z]+ {what}\b(.*)$", file.read(), re.M)

    def wait(self, what, ready, seconds=30):
        end = time.time() + seconds
        while not ready():
            if time.time() > end or not self.alive():
                print("\n".join(self.lines()))
                with open(self.log, encoding="utf-8", errors="replace") as file:
                    print(file.read()[-3000:])
                self.stop()
                sys.exit(f"MISSING: {what}")
            time.sleep(0.05)
        print(f"{time.time() - self.started:5.1f} s  {what}", flush=True)

    def scene(self, name, seconds=30):
        self.wait(name, lambda: (self.logged("scene") or [""])[-1].split()[:1] == [name], seconds)
        time.sleep(0.7)  # screens fade in and take no keys before that

    def leaves(self, seconds=15):
        end = time.time() + seconds
        while self.alive() and time.time() < end:
            time.sleep(0.05)
        if self.alive():
            self.stop()
            sys.exit("MISSING: it ends")
        print(f"{time.time() - self.started:5.1f} s  ended, code {self.pty.exitstatus}", flush=True)
        return self.pty.exitstatus

    def stop(self):
        if self.alive():
            self.pty.terminate(force=True)

    def battle(self):
        """The newest state line of a battle, as numbers."""
        line = self.logged("state")[-1]
        found = dict(re.findall(r"(\w+)=([\w.]+|-[\d.]+)", line.split(" phase=")[0] + " " + re.search(r"phase=\S+ turn=\S+ width=\S+ wind=\S+", line)[0]))
        found["tanks"] = [dict(zip(("name", "x", "y", "hp", "angle", "power"), [t[0], *map(float, t[1:])])) for t in re.findall(
            r"(\S+):x=([-\d.]+),y=([-\d.]+),hp=(-?\d+),angle=([-\d.]+),power=([-\d.]+)", line)]
        return found

    def shoot(self, correction, angle=62):
        """Aims a high shot at the other tank and fires. correction is what to
        add to the distance after the shots before; returns the new one."""
        see = self.battle()
        me, foe = see["tanks"][0], see["tanks"][1]
        way = 1 if foe["x"] > me["x"] else -1
        wind, width = float(see["wind"]) * way, float(see["width"])
        distance = abs(foe["x"] - me["x"]) - 4 + correction
        climb = foe["y"] - me["y"] - 2
        best = None
        for power in range(10, 101):
            speed = math.sqrt(GRAVITY * width * RANGE) * power / 100
            vx, vy = speed * math.cos(math.radians(angle)), speed * math.sin(math.radians(angle))
            root = vy * vy - 2 * GRAVITY * climb
            if root < 0:
                continue
            t = (vy + math.sqrt(root)) / GRAVITY
            miss = abs(vx * t + wind * t * t / 2 - distance)
            if best is None or miss < best[0]:
                best = miss, power
        keys = []
        for value, goal, more, less in ((me["angle"], angle, "a" if way > 0 else "d", "d" if way > 0 else "a"),
                                        (me["power"], best[1], "w", "s")):
            steps = round(goal - value)
            keys += [more if steps > 0 else less] * abs(steps)
        for key in keys:
            self.key(key)
            time.sleep(0.04)
        time.sleep(0.8)
        shots, impacts = len(self.logged("shot")), len(self.logged("impact"))
        self.key("fire")
        self.wait(f"a shot, power {best[1]}", lambda: len(self.logged("shot")) > shots)
        self.wait("its impact", lambda: len(self.logged("impact")) > impacts)
        kind, x = re.match(r" (\w+) x=([-\d.]+)", self.logged("impact")[impacts]).groups()
        miss = (float(x) - foe["x"]) * way
        print(f"         {kind.lower()}, {miss:+.0f} from the target", flush=True)
        return correction - (0 if kind == "TANK" else max(-25, min(25, miss)) * 0.8)

    def my_turn(self):
        states = self.logged("state")
        if not states or " phase=AIMING turn=0 " not in states[-1] + " ":
            return False
        return True

    def fight(self, angle=62, seconds=240):
        """Plays the rounds of a match to their end; returns "won" or "lost"."""
        correction, end = 0.0, time.time() + seconds
        rounds = 0
        while time.time() < end and self.alive():
            time.sleep(0.1)
            done = self.logged("round")
            if len(done) > rounds:
                rounds = len(done)
                correction = 0.0
                print(f"{time.time() - self.started:5.1f} s  round{done[-1]}", flush=True)
                if done[-1].endswith("over"):
                    return done[-1].split(",")[0].strip()
                time.sleep(1.5)
                self.key("enter")
                time.sleep(1.0)
                continue
            if self.my_turn():
                correction = self.shoot(correction, angle)
                time.sleep(1.0)
        print("\n".join(self.lines()))
        self.stop()
        sys.exit("MISSING: the end of the match")
