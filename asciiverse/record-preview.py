#!/usr/bin/env python3
"""Records the catalog preview, asciiverse/terminal-tanks.cast (hub/RECORDING.md):
the title, the menu and a match won against the computer at 100x30, played by
asciiverse/tt.py.

    python3 asciiverse/record-preview.py out/terminal-tanks [out.cast]

Plays until a take is right. Needs pyte and ptyprocess.
"""
import json
import os
import sys
import tempfile
import time

from tt import Game

LONGEST = 58
program = os.path.abspath(sys.argv[1])
if program.endswith(".py"):
    program = [sys.executable, program]
here = os.path.dirname(os.path.abspath(__file__))
target = sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, "terminal-tanks.cast")

for take in range(1, 30):
    home = tempfile.mkdtemp()
    os.makedirs(os.path.join(home, "state", "terminal-tanks"))
    with open(os.path.join(home, "state", "terminal-tanks", "save.json"), "w") as file:
        json.dump({"version": 5, "wallet": {"coins": 240, "credits": 0}, "settings": {
            "ANIMATION SPEED": "NORMAL", "AI DIFFICULTY": "EASY",
            "rules_single": "first,4,1,1,4,valley,1,0,1,0,0"}}, file)
    game = Game(program, home, args=["--seed", str(40 + take)])
    game.wait("the first screen", lambda: game.logged("state"))
    game.key("enter")
    game.scene("TitleScene")
    begin = time.time() - game.started - 0.7
    time.sleep(1.5)
    game.key("enter")
    game.scene("MenuScene")
    time.sleep(1.8)
    game.key("enter")
    game.scene("RulesScene")
    time.sleep(0.6)
    game.key("enter")
    game.scene("SetupScene")
    time.sleep(1.0)
    game.key("enter")
    game.scene("RPSScene")
    while not game.logged("scene BattleScene"):
        if game.shows("CHOOSE YOUR HAND") or game.shows("CHOOSE WHO SHOOTS FIRST"):
            game.key("enter")
        time.sleep(0.5)
    result = game.fight()
    time.sleep(3.0)
    end = time.time() - game.started
    length = end - begin
    shots, hits = len(game.logged("shot")), len(game.logged("hit"))
    marks = [(round(float(l.split()[0]) / 1000 - begin, 1), " ".join(l.split()[2:5])) for l in open(game.log, encoding="utf-8")
             if l.split()[2:3] and l.split()[2] in ("shot", "impact", "hit", "scene")]
    game.stop()
    print(f"take {take}: {result}, {length:.0f} s, {shots} shots, {hits} hits\n  {marks}", flush=True)
    if result == "won" and length <= LONGEST:
        break
else:
    sys.exit("none of the takes was right")

header = {"version": 3, "term": {"cols": 100, "rows": 30, "type": "xterm-256color"},
          "timestamp": int(time.time()), "idle_time_limit": 2.0,
          "command": "terminal-tanks", "title": "Terminal Tanks",
          "env": {"TERM": "xterm-256color", "COLORTERM": "truecolor", "LANG": "C.UTF-8"}}
with open(target, "w", encoding="utf-8") as file:
    file.write(json.dumps(header) + "\n")
    before = begin
    early = "".join(text for at, text in game.output if at < begin)
    file.write(json.dumps([0.0, "o", early], ensure_ascii=False) + "\n")
    for at, text in list(game.output):
        if begin <= at <= end:
            file.write(json.dumps([round(at - before, 3), "o", text], ensure_ascii=False) + "\n")
            before = at
print(f"{target}: {length:.0f} s, {os.path.getsize(target) / 1e6:.1f} MB")
