"""Plays Terminal Tanks on any system: a whole match against the computer with
the sound going to a file, the state folder, the end, and the tutorial in the
smallest window. Fails when something is not what it should be. For the smoke
workflow, and for a look before a release:

    python play-check.py PATH/TO/terminal-tanks
    (pip install pyte ptyprocess; on Windows pyte pywinpty)

With --device it also starts once with the system's own sound output (never do
that where people sit), or none, and checks that the game goes on.
"""
import array
import json
import os
import sys
import tempfile
import threading
import time

from tt import Game

sys.stdout.reconfigure(line_buffering=True, encoding="utf-8")
program = os.path.abspath(sys.argv[1])
if program.endswith(".py"):
    program = [sys.executable, program]
SAVE = {"version": 5, "wallet": {"coins": 7, "credits": 0}, "settings": {
    "ANIMATION SPEED": "FAST", "AI DIFFICULTY": "EASY", "rules_single": "first,4,1,1,4,valley,1,0,1,0,0"}}


def prepare():
    home = tempfile.mkdtemp(prefix="tanks-check-")
    state = os.path.join(home, "state", "terminal-tanks")
    os.makedirs(state)
    with open(os.path.join(state, "save.json"), "w") as file:
        json.dump(SAVE, file)
    return home


def to_menu(game):
    game.wait("the first screen", lambda: game.logged("state"))
    game.key("enter")  # skips the loading screen, which would end by itself
    game.scene("TitleScene")
    game.key("enter")
    game.scene("MenuScene")


def choose(game, steps):
    for _ in range(abs(steps)):
        game.key("s" if steps > 0 else "w")
        time.sleep(0.05)
    time.sleep(0.2)
    game.key("enter")


def left_over(game):
    """What stays in the temporary folder; Windows needs a moment."""
    for _ in range(40):
        found = [name for name in os.listdir(game.temp) if name.startswith("onefile")]
        if not found:
            return []
        time.sleep(0.25)
    return found


print("--- a match at 100x30, the sound in a file")
home = prepare()
pcm = os.path.join(home, "sound.pcm")
game = Game(program, home, sound="file:" + pcm)
to_menu(game)
assert game.logged("sound") == [" FILE"], game.logged("sound")
game.key("enter")
game.scene("RulesScene")
assert game.shows("FIRST TO 1"), game.lines()
game.key("enter")
game.scene("SetupScene")
game.key("enter")
game.scene("RPSScene")
end = time.time() + 60
while not game.logged("scene BattleScene") and time.time() < end:
    if game.shows("CHOOSE YOUR HAND") or game.shows("CHOOSE WHO SHOOTS FIRST"):
        game.key("enter")
    time.sleep(0.5)
game.scene("BattleScene")
result = game.fight()
assert game.logged("hit"), "nobody was hit"
game.wait("the song's name in the log", lambda: any(" song=None" not in line for line in game.logged("state")))
time.sleep(1.5)
game.key("enter")
game.scene("MatchResultScene")
print("\n".join(game.lines()))
game.key("enter")
game.scene("MenuScene")
frames = [float(line.split(" ", 1)[0]) for line in open(game.log, encoding="utf-8", errors="replace") if " DEBUG state " in line]
print(f"         {len(frames)} states in {(frames[-1] - frames[0]) / 1000:.0f} s, at most {max(b - a for a, b in zip(frames, frames[1:])):.0f} ms apart")
choose(game, -1)  # QUIT is the last line
assert game.leaves() == 0
save = json.load(open(os.path.join(game.state, "save.json"), encoding="utf-8"))
assert save["wallet"]["coins"] > 7, save["wallet"]
found = sorted(os.listdir(home))
assert not {"config", ".config", ".local"} & set(found), found
print(f"         {result}, {save['wallet']['coins']} coins, state folder: {sorted(os.listdir(game.state))}")
sound = array.array("h", open(pcm, "rb").read()[:-4] if os.path.getsize(pcm) % 4 else open(pcm, "rb").read())
seconds = len(sound) / 2 / 22050
print(f"         {seconds:.0f} s of sound, loudest {max(map(abs, sound)) / 32768:.2f}")
assert seconds > 10 and max(map(abs, sound)) > 1000, "no sound was made"
assert not game.logged("sound helper ended") or game.logged("sound helper ended") == [", code 0"], game.logged("sound helper ended")
assert not left_over(game), left_over(game)

print("--- the tutorial at 96x28")
game = Game(program, prepare(), 96, 28)
assert not game.shows("requires a larger terminal")
to_menu(game)
choose(game, 8)
game.scene("TutorialScene")
game.key("enter")
game.scene("PracticeScene")
game.wait("the range", game.my_turn)
correction = 0.0
for _ in range(6):
    correction = game.shoot(correction)
    game.wait("the next turn", lambda: game.my_turn() and "turn=0" in game.logged("state")[-1])
    time.sleep(0.8)
    if game.shows("DONE!"):
        break
assert game.shows("DONE!"), game.lines()
print("\n".join(game.lines()))
game.key("esc")
time.sleep(0.5)
game.key("\x03")
game.leaves()
assert not left_over(game), left_over(game)

if "--device" in sys.argv:
    print("--- the system's sound output, or none")
    game = Game(program, prepare(), env={"TT_AUDIO_SINK": ""})
    to_menu(game)
    time.sleep(6)
    game.key("enter")
    game.scene("RulesScene")
    print("         sound:", game.logged("sound"), "song:", game.logged("state")[-1].split("song=")[1], "ended:", game.logged("sound helper ended"))
    game.key("\x03")
    game.leaves()
    assert not left_over(game), left_over(game)
print("ok")
