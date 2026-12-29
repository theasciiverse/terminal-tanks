"""Tests for the changes of the Asciiverse edition: the state folder, saves of an earlier installation, the session log
and the audio helper. Like the others they only touch temporary folders and make no sound."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["TT_NOAUDIO"] = "1"

from tanks import save  # noqa: E402
from tanks.audio import clients, mixer  # noqa: E402


class StateFolder(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        env = {"HOME": str(self.home), "USERPROFILE": str(self.home), "XDG_STATE_HOME": str(self.home / "state"),
               "XDG_CONFIG_HOME": str(self.home / "config"), "APPDATA": str(self.home / "config")}
        patch = mock.patch.dict(os.environ, env)
        patch.start()
        self.addCleanup(patch.stop)
        os.environ.pop("TERMINALTANKS_SAVE", None)
        os.environ.pop("TT_AUDIO_DIR", None)

    def test_everything_is_in_the_state_folder(self):
        state = self.home / "state" / "terminal-tanks"
        self.assertEqual(save.default_save_path(), state / "save.json")
        self.assertEqual(mixer.audio_dir().parent.parent, state)

    def test_a_relative_state_home_is_not_used(self):
        with mock.patch.dict(os.environ, {"XDG_STATE_HOME": "here", "LOCALAPPDATA": str(self.home / "local")}):
            self.assertTrue(save.default_save_path().is_absolute())

    def test_earlier_saves_are_copied_once(self):
        old = save.upstream_save_dir()
        old.mkdir(parents=True)
        (old / "save.json").write_text(json.dumps({"version": 5, "wallet": {"coins": 9, "credits": 1}}))
        (old / "profiles.json").write_text("{}")
        (old / "save_profile2.json").write_text("{}")
        save.adopt_upstream_saves()
        new = save.state_dir()
        self.assertEqual(sorted(p.name for p in new.iterdir()), ["profiles.json", "save.json", "save_profile2.json"])
        self.assertEqual(save.SaveData.load(new / "save.json").coins, 9)
        self.assertTrue((old / "save.json").exists())
        (new / "save.json").unlink()
        save.adopt_upstream_saves()
        self.assertFalse((new / "save.json").exists(), "progress that was reset came back")

    def test_without_earlier_saves_nothing_is_made(self):
        save.adopt_upstream_saves()
        self.assertEqual(list(self.home.iterdir()), [])


class Program(unittest.TestCase):
    def test_the_log_is_off_unless_asked_for(self):
        code = "import tanks.session_log as s; s.start_log(); s.log.info('hello')"
        for level, expected in ((None, False), ("info", True), ("error", False)):
            env = {k: v for k, v in os.environ.items() if k != "LOG_LEVEL"}
            if level:
                env["LOG_LEVEL"] = level
            out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True, timeout=60)
            self.assertEqual("hello" in out.stderr, expected, (level, out.stderr))
            self.assertEqual(out.stdout, "")

    def test_the_audio_helper_is_the_program_itself(self):
        self.assertEqual(clients.helper_command(), [sys.executable, str(ROOT / "terminaltanks.py"), "--audio-server"])
        with mock.patch.object(clients, "__compiled__", mock.Mock(process_exe="/opt/terminal-tanks"), create=True):
            self.assertEqual(clients.helper_command(), ["/opt/terminal-tanks", "--audio-server"])

    def test_no_sound_device_ends_the_helper_quietly(self):
        env = dict(os.environ, TT_AUDIO_SINK="none")
        out = subprocess.run([sys.executable, str(ROOT / "terminaltanks.py"), "--audio-server"], env=env, stdin=subprocess.DEVNULL,
                             capture_output=True, timeout=60)
        self.assertEqual((out.returncode, out.stderr), (3, b""))


if __name__ == "__main__":
    unittest.main()
