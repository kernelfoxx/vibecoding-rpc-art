import json
import os
import tempfile
import threading
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import main
import tray


class StatsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for name, value in (("LOGS", Path(tmp.name)), ("current_lang", lambda: "en")):
            patch = mock.patch.object(main, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        self.stats = main.Stats()

    def add(self, kind, **message):
        with (main.LOGS / "chat.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps({"type": kind, "timestamp": datetime.now(timezone.utc).isoformat(), "message": message}) + "\n")

    def details(self):
        self.stats.poll()
        return self.stats.presence()["details"]

    def test_nothing_yet_is_a_break(self):
        self.assertEqual(self.details(), "On a break · Claude")

    def test_turn(self):
        self.add("user", content="hi")
        self.assertEqual(self.details(), "Thinking · Claude")
        self.add("assistant", id="1", model="claude-opus-5-6", usage={"output_tokens": 1500},
                 content=[{"type": "tool_use", "name": "Edit", "id": "t"}])
        self.assertEqual(self.details(), "Writing code · Opus 5.6")
        self.assertEqual(self.stats.presence()["state"], "Today: 1.5K tokens · edits: 1")
        self.add("assistant", id="1", model="claude-opus-5-6", content=[], stop_reason="end_turn", usage={"output_tokens": 1500})
        self.assertEqual(self.details(), "Waiting for a prompt · Opus 5.6")

    def test_long_silence_keeps_the_status(self):
        self.add("user", content="hi")
        self.stats.poll()
        self.stats.last -= 10 * 3600
        shown = self.stats.presence()
        self.assertTrue(shown["details"].startswith("On a break"))
        self.assertEqual(shown["start"], int(self.stats.last))

    def test_languages_and_scenes(self):
        for texts in main.TEXTS.values():
            self.assertEqual(set(texts), set(main.TEXTS["en"]))
        self.assertEqual(set(main.NAMES), set(main.TEXTS))
        for scene in main.SCENES.values():
            self.assertTrue((tray.HERE / "art" / f"{scene}.gif").exists())


class StatusTest(unittest.TestCase):
    def test_reconnects_and_closes(self):
        made, seen = [], []

        class Discord:
            def __init__(self, _):
                made.append(self)
                self.closed = False

            def connect(self):
                if len(made) == 1:
                    raise ConnectionRefusedError

            def update(self, **_):
                if len(made) == 2:
                    raise OSError("pipe closed")

            def close(self):
                self.closed = True

        with mock.patch.object(main, "Presence", Discord), mock.patch.object(main, "POLL", 0.01), \
                mock.patch.object(main, "LOGS", Path("no such folder")), mock.patch("builtins.print"):
            status = main.Status(seen.append)
            status.start()
            until = time.time() + 5
            while not (seen and seen[-1]) and time.time() < until:
                time.sleep(0.01)
            status.stop()
        self.assertEqual(len(made), 3)
        self.assertIsNone(seen[0])
        self.assertTrue(seen[-1])
        self.assertTrue(made[-1].closed)


@unittest.skipUnless(os.name == "nt", "Windows only")
class TrayTest(unittest.TestCase):
    def test_opens_builds_a_menu_and_closes(self):
        icon = tray.Tray("test", lambda: [("a", None), None, ("b", [("c", print, True)]), ("d", print)])
        actions = []
        menu = icon._build(icon.menu(), actions)
        self.assertEqual((tray.user32.GetMenuItemCount(menu), len(actions)), (4, 2))
        tray.user32.DestroyMenu(menu)
        icon.tip("x" * 500)
        threading.Timer(0.3, icon.close).start()
        icon.run()

    def test_launch_command(self):
        exe, args, _ = tray.launch_command()
        self.assertTrue(exe.endswith("pythonw.exe") and args.endswith('main.py"'))
        with mock.patch.object(tray, "FROZEN", True), mock.patch("sys.executable", r"C:\My Apps\VibecodingRPC.exe"):
            self.assertEqual(tray.launch_command(), (r"C:\My Apps\VibecodingRPC.exe", "", r"C:\My Apps"))


if __name__ == "__main__":
    unittest.main()
