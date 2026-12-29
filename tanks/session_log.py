"""The session log. LOG_LEVEL=info writes screens, shots, hits and sound to standard error, LOG_LEVEL=debug also every
key and the state twice a second:

    LOG_LEVEL=debug terminal-tanks 2>tanks.log

Without the variable, or when standard error is the terminal the game draws on, nothing is written."""
from __future__ import annotations

import logging
import os
import sys

log = logging.getLogger("terminaltanks")
log.addHandler(logging.NullHandler())
log.propagate = False
log.setLevel(logging.CRITICAL + 1)

SNAPSHOT_EVERY = 0.5


def start_log() -> None:
    level = {"debug": logging.DEBUG, "info": logging.INFO, "warn": logging.WARNING, "warning": logging.WARNING,
             "error": logging.ERROR}.get(os.environ.get("LOG_LEVEL", "").strip().lower())
    if level is None or sys.stderr is None or sys.stderr.isatty():
        return
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter("%(relativeCreated)d %(levelname)s %(message)s"))
    log.addHandler(handler)
    log.setLevel(level)


def snapshot(app) -> str:
    """One line about what is on screen; in a battle also whose turn it is, the wind and every tank."""
    top = app.stack[-1] if app.stack else None
    line = f"state scene={type(top).__name__} size={app.screen.cols}x{app.screen.rows} coins={app.save.coins} song={app.audio.now_sid}"
    world = getattr(top, "world", None)
    if world is None or not hasattr(top, "phase"):
        return line
    tanks = " ".join(f"{t.name.replace(' ', '_')}:x={t.x:.1f},y={t.y:.1f},hp={t.hp},angle={t.rel_angle:.1f},power={t.power:.0f}"
                     for t in world.tanks)
    return f"{line} phase={top.phase.name} turn={top.turn} width={world.width} wind={world.wind:.2f} {tanks}"
