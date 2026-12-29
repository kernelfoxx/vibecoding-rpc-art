"""Discord Rich Presence with live data from Claude Code.

python main.py              run (Discord desktop must be open)
python main.py --lang ua    switch language: en, ru, ua (a running copy picks it up)
python main.py --dry        print the status without connecting to Discord

Reads local logs in ~/.claude/projects. Only the kind of activity, the model and
the counters go to Discord: no project names, file names or chat text.
"""

import argparse
import ctypes
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

from pypresence import Presence

CLIENT_ID = "1587505571769098395"
ICON = "https://claude.ai/apple-touch-icon.png"
ART_BASE = "https://raw.githubusercontent.com/kernelfoxx/vibecoding-rpc-art/main/art"  # empty = plain icon
POLL = 15               # seconds between updates (Discord dislikes faster ones)
IDLE_AFTER = 5 * 60     # no activity for this long: "on a break"
HIDE_AFTER = 30 * 60    # and after this long the status disappears

LOGS = Path.home() / ".claude" / "projects"
CONFIG = Path(__file__).with_name("config.json")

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
        self.reset()

    def reset(self):
        self.day = datetime.now().date()
        self.tokens = {}     # message id -> output tokens (ids repeat in the log)
        self.edits = set()
        self.last = self.start = 0.0
        self.model = ""
        self.action = "think"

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
        if ts - self.last > HIDE_AFTER:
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
        if quiet > HIDE_AFTER:
            return None
        text = TEXTS[current_lang()]
        action = "idle" if quiet > IDLE_AFTER else self.action
        model = pretty_model(self.model)
        state = text["tokens"].format(short(sum(self.tokens.values())))
        if self.edits:
            state += " · " + text["edits"].format(len(self.edits))
        return {
            "details": f"{text[action]} · {model}",
            "state": state,
            "start": int(self.start),
            "large_image": f"{ART_BASE}/{SCENES[action]}.gif" if ART_BASE else ICON,
            "large_text": f"Claude {model}" if model != "Claude" else model,
        }


def connect() -> Presence:
    while True:
        try:
            rpc = Presence(CLIENT_ID)
            rpc.connect()
            print("Connected to Discord", flush=True)
            return rpc
        except Exception as e:
            print(f"Discord is unavailable ({e!r}), retrying in {POLL}s", flush=True)
            time.sleep(POLL)


def main():
    parser = argparse.ArgumentParser(description="Claude Code status for Discord")
    parser.add_argument("--lang", choices=[*TEXTS], help="switch the status language and remember it")
    parser.add_argument("--dry", action="store_true", help="print the status without Discord")
    args = parser.parse_args()
    if args.lang:
        CONFIG.write_text(json.dumps({"lang": args.lang}), encoding="utf-8")
    stats = Stats()
    if args.dry:
        stats.poll()
        print(stats.presence())
        return
    # a second copy would fight the first one over the status
    lock = ctypes.WinDLL("kernel32", use_last_error=True)
    lock.CreateMutexW(None, False, "vibecoding-rpc")
    if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
        print("Already running")
        return
    rpc = connect()
    shown = None
    try:
        while True:
            stats.poll()
            current = stats.presence()
            if current != shown:
                try:
                    rpc.update(**current) if current else rpc.clear()
                    shown = current
                    print(f"{current['details']} | {current['state']}" if current else "Status hidden", flush=True)
                except Exception as e:
                    print(f"Connection lost ({e!r})", flush=True)
                    time.sleep(POLL)
                    rpc, shown = connect(), None
                    continue
            time.sleep(POLL)
    except KeyboardInterrupt:
        pass
    finally:
        try:
            rpc.close()
        except Exception:
            pass


if __name__ == "__main__":
    if sys.stdout is None:  # pythonw has no console, log to a file
        sys.stdout = sys.stderr = open(Path(__file__).with_name("rpc.log"), "w", encoding="utf-8", buffering=1)
    else:
        sys.stdout.reconfigure(encoding="utf-8")
    main()
