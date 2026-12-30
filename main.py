"""Discord Rich Presence with live data from Claude Code.

python main.py              run (Discord desktop must be open)
python main.py --lang ua    switch language: en, ru, ua (a running copy picks it up)
python main.py --dry        print the status without connecting to Discord

Reads local logs in ~/.claude/projects. Only the kind of activity, the model and
the counters go to Discord: no project names, file names or chat text.
"""

import argparse
import asyncio
import ctypes
import json
import os
import re
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

from pypresence import Presence

import tray

CLIENT_ID = "1587505571769098395"
ICON = "https://claude.ai/apple-touch-icon.png"
ART_BASE = "https://raw.githubusercontent.com/kernelfoxx/vibecoding-rpc-art/main/art"  # empty = plain icon
POLL = 15               # seconds between updates (Discord dislikes faster ones)
IDLE_AFTER = 5 * 60     # no activity for this long: "on a break"
NEW_SESSION = 30 * 60   # the timer starts over after a pause this long
RESEND = 60             # repeat an unchanged status, so it returns after Discord restarts

LOGS = Path.home() / ".claude" / "projects"
# the .exe unpacks into a temporary folder, so its settings live in the user's profile
DATA = Path(os.environ["LOCALAPPDATA"]) / "VibecodingRPC" if tray.FROZEN else tray.HERE
CONFIG = DATA / "config.json"

EDIT_TOOLS = {"Edit", "Write", "NotebookEdit"}
ACTIONS = {
    **dict.fromkeys(EDIT_TOOLS, "code"),
    **dict.fromkeys(["Bash", "PowerShell"], "run"),
    **dict.fromkeys(["Read", "Grep", "Glob"], "read"),
    **dict.fromkeys(["WebSearch", "WebFetch"], "search"),
    "Agent": "agents",
}
SCENES = {
    "code": "typing",
    "run": "typing",
    "read": "reading",
    "search": "reading",
    "agents": "thinking",
    "think": "thinking",
    "wait": "waiting",
    "idle": "sleeping",
}
TEXTS = {
    "en": {
        "language": "Language", "autostart": "Start with Windows", "quit": "Quit",
        "offline": "Waiting for Discord", "hello": "The status is on. This icon has the language, startup and quit settings.",
        "running": "Already running: look for the icon next to the clock.",
        "code": "Writing code",
        "run": "Running commands",
        "read": "Reading code",
        "search": "Searching the web",
        "agents": "Delegating to agents",
        "think": "Thinking",
        "wait": "Waiting for a prompt",
        "idle": "On a break",
        "tokens": "Today: {} tokens",
        "edits": "edits: {}",
    },
    "ru": {
        "language": "Язык", "autostart": "Запускать с Windows", "quit": "Выйти",
        "offline": "Жду Discord", "hello": "Статус включён. В меню этой иконки язык, автозапуск и выход.",
        "running": "Уже запущено: ищи иконку возле часов.",
        "code": "Пишет код",
        "run": "Гоняет команды",
        "read": "Читает код",
        "search": "Гуглит",
        "agents": "Раздаёт задачи агентам",
        "think": "Думает",
        "wait": "Ждёт промпт",
        "idle": "Перерыв",
        "tokens": "Сегодня: {} токенов",
        "edits": "правок: {}",
    },
    "ua": {
        "language": "Мова", "autostart": "Запускати з Windows", "quit": "Вийти",
        "offline": "Чекаю на Discord", "hello": "Статус увімкнено. У меню цієї іконки мова, автозапуск і вихід.",
        "running": "Уже запущено: шукай іконку біля годинника.",
        "code": "Пише код",
        "run": "Ганяє команди",
        "read": "Читає код",
        "search": "Гуглить",
        "agents": "Роздає задачі агентам",
        "think": "Думає",
        "wait": "Чекає на промпт",
        "idle": "Перерва",
        "tokens": "Сьогодні: {} токенів",
        "edits": "правок: {}",
    },
}


NAMES = {"en": "English", "ru": "Русский", "ua": "Українська"}


def current_lang() -> str:
    """Language from config.json, otherwise the Windows display language."""
    try:
        lang = json.loads(CONFIG.read_text(encoding="utf-8"))["lang"]
        if lang in TEXTS:
            return lang
    except (OSError, ValueError, KeyError, TypeError):
        pass
    primary = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
    return {0x19: "ru", 0x22: "ua"}.get(primary, "en")


def pretty_model(model: str) -> str:
    """claude-opus-5-6 -> Opus 5.6"""
    m = re.match(r"claude-([a-z]+)-(\d+)(?:-(\d{1,2}))?(?!\d)", model)
    if not m:
        return "Claude"
    return f"{m[1].title()} {m[2]}" + (f".{m[3]}" if m[3] else "")


def short(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    return f"{n / 1000:.1f}K" if n >= 1000 else str(n)


class Stats:
    def __init__(self):
        self.offsets = {}
        self.last = self.start = 0.0
        self.born = time.time()
        self.model = ""
        self.action = "think"
        self.reset()

    def reset(self):
        """A new day: counters start from zero."""
        self.day = datetime.now().date()
        self.tokens = {}     # message id -> output tokens (ids repeat in the log)
        self.edits = set()

    def poll(self):
        if datetime.now().date() != self.day:
            self.reset()
        midnight = datetime.combine(self.day, datetime.min.time()).timestamp()
        events = []
        for path in LOGS.rglob("*.jsonl"):
            try:
                stat = path.stat()
                offset = self.offsets.get(path, 0)
                if stat.st_mtime < midnight or stat.st_size == offset:
                    continue
                with path.open("rb") as f:
                    if offset > stat.st_size:
                        offset = 0  # the file was rewritten
                    f.seek(offset)
                    for line in f:
                        if not line.endswith(b"\n"):
                            break  # still being written
                        offset += len(line)
                        self._collect(line, midnight, events)
                self.offsets[path] = offset
            except OSError:
                continue
        for ts, event in sorted(events, key=lambda e: e[0]):
            self._apply(ts, event)

    @staticmethod
    def _collect(line, midnight, events):
        try:
            event = json.loads(line)
            if event.get("type") not in ("user", "assistant"):
                return
            ts = datetime.fromisoformat(event["timestamp"].replace("Z", "+00:00")).timestamp()
        except (ValueError, KeyError, AttributeError):
            return
        if ts >= midnight:
            events.append((ts, event))

    def _apply(self, ts, event):
        if ts - self.last > NEW_SESSION:
            self.start = ts  # the timer restarts after a long pause
        self.last = max(self.last, ts)
        msg = event.get("message") or {}
        if event["type"] == "user":
            content = msg.get("content")
            if isinstance(content, str) or not any(
                isinstance(b, dict) and b.get("type") == "tool_result" for b in content or []
            ):
                self.action = "think"
            return
        if str(msg.get("model", "")).startswith("claude-"):
            self.model = msg["model"]
        out = (msg.get("usage") or {}).get("output_tokens") or 0
        mid = msg.get("id")
        self.tokens[mid] = max(self.tokens.get(mid, 0), out)
        for block in msg.get("content") or []:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use":
                name = block.get("name")
                self.action = ACTIONS.get(name, self.action)
                if name in EDIT_TOOLS:
                    self.edits.add(block.get("id"))
        if msg.get("stop_reason") == "end_turn":
            self.action = "wait"

    def presence(self):
        quiet = time.time() - self.last
        text = TEXTS[current_lang()]
        action = "idle" if quiet > IDLE_AFTER else self.action
        model = pretty_model(self.model)
        state = text["tokens"].format(short(sum(self.tokens.values())))
        if self.edits:
            state += " · " + text["edits"].format(len(self.edits))
        return {
            "details": f"{text[action]} · {model}",
            "state": state,
            "start": int((self.last or self.born) if action == "idle" else self.start),
            "large_image": f"{ART_BASE}/{SCENES[action]}.gif" if ART_BASE else ICON,
            "large_text": f"Claude {model}" if model != "Claude" else model,
        }


class Status(threading.Thread):
    """Keeps Discord up to date in the background."""

    def __init__(self, on_change):
        super().__init__(daemon=True)
        self.on_change = on_change          # called with the status text, None while Discord is away
        self.stopping = threading.Event()
        self.poke = threading.Event()       # update right now

    def stop(self):
        self.stopping.set()
        self.poke.set()
        self.join(5)

    def pause(self):
        self.poke.wait(POLL)
        self.poke.clear()

    def connect(self):
        while not self.stopping.is_set():
            try:
                rpc = Presence(CLIENT_ID)
                rpc.connect()
                print("Connected to Discord", flush=True)
                return rpc
            except Exception as e:
                print(f"Discord is unavailable ({e!r}), retrying in {POLL}s", flush=True)
                self.on_change(None)
                self.pause()

    def run(self):
        asyncio.set_event_loop(asyncio.new_event_loop())        # pypresence needs one in this thread
        stats, rpc, shown, sent = Stats(), self.connect(), None, 0.0
        while not self.stopping.is_set():
            try:
                stats.poll()
                current = stats.presence()
                if current != shown or time.time() - sent > RESEND:
                    rpc.update(**current)
                    if current != shown:
                        print(f"{current['details']} | {current['state']}", flush=True)
                        self.on_change(f"{current['details']}\n{current['state']}")
                    shown, sent = current, time.time()
            except Exception as e:
                print(f"Connection lost ({e!r})", flush=True)
                self.pause()
                rpc, shown = self.connect(), None
                continue
            self.pause()
        if rpc:
            try:
                rpc.close()
            except Exception:
                pass


def save_lang(lang):
    CONFIG.write_text(json.dumps({"lang": lang}), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Claude Code status for Discord")
    parser.add_argument("--lang", choices=[*TEXTS], help="switch the status language and remember it")
    parser.add_argument("--dry", action="store_true", help="print the status without Discord")
    args = parser.parse_args()
    if args.lang:
        save_lang(args.lang)
    if args.dry:
        stats = Stats()
        stats.poll()
        print(stats.presence())
        return
    # a second copy would fight the first one over the status
    tray.kernel32.CreateMutexW(None, False, "vibecoding-rpc")
    if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
        print("Already running")
        if tray.FROZEN:
            tray.user32.MessageBoxW(None, TEXTS[current_lang()]["running"], "Vibecoding RPC", 0x40)
        return

    first_run = not CONFIG.exists()

    def set_lang(lang):
        save_lang(lang)
        status.poke.set()

    def menu():
        t, lang, auto = TEXTS[current_lang()], current_lang(), tray.startup_link().exists()
        return [
            ("Vibecoding RPC", None),
            None,
            (t["language"], [(name, lambda k=key: set_lang(k), key == lang) for key, name in NAMES.items()]),
            (t["autostart"], lambda: tray.set_autostart(not auto), auto),
            None,
            (t["quit"], icon.close),
        ]

    icon = tray.Tray("Vibecoding RPC", menu)
    status = Status(lambda text: icon.tip(text or TEXTS[current_lang()]["offline"]))
    status.start()
    if tray.FROZEN and first_run:
        save_lang(current_lang())
        icon.notify(TEXTS[current_lang()]["hello"])
    icon.run()
    status.stop()


if __name__ == "__main__":
    DATA.mkdir(parents=True, exist_ok=True)
    if sys.stdout is None:  # no console, log to a file
        sys.stdout = sys.stderr = open(DATA / "rpc.log", "w", encoding="utf-8", buffering=1)
    else:
        sys.stdout.reconfigure(encoding="utf-8")
    main()
