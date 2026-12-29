<div align="center">

# Vibecoding RPC

Discord status that shows what Claude Code is doing right now, with an animated pixel mascot.

<b>English</b> · <a href="README.ru.md">Русский</a> · <a href="README.ua.md">Українська</a>

<img src="docs/preview-en.gif" width="540" alt="Vibecoding RPC">

</div>

## Features

- **Live data.** Current activity, model, tokens written today and the number of file edits.
- **All local chats at once.** Every Claude Code session on this computer is counted, new ones are picked up automatically.
- **Three languages.** English, Russian and Ukrainian, switchable without a restart.
- **Always on your profile.** After 5 quiet minutes the mascot falls asleep and the timer shows for how long. It wakes up when you come back.
- **Private.** Project names, file names and chat text never go to Discord.

## Mascot

| Animation | When |
|:---:|---|
| <img src="art/typing.gif" width="96" alt=""> | Writes code or runs commands |
| <img src="art/reading.gif" width="96" alt=""> | Reads code or searches the web |
| <img src="art/thinking.gif" width="96" alt=""> | Thinks or hands work to agents |
| <img src="art/waiting.gif" width="96" alt=""> | Waits for your prompt |
| <img src="art/sleeping.gif" width="96" alt=""> | You are on a break |

## Installation

You need Windows, [Python 3.9+](https://www.python.org/downloads/) (tick **Add python.exe to PATH** in the installer), [Git](https://git-scm.com/downloads), the Discord desktop app and Claude Code.

```powershell
git clone https://github.com/kernelfoxx/vibecoding-rpc-art.git
cd vibecoding-rpc-art
python -m pip install -r requirements.txt
python main.py
```

**The Application ID is already in the code**, so you do not need to create anything in Discord: download, run, done. It is a public ID, not a password, and it gives no access to anyone's account.

Discord should be open. `Connected to Discord` in the console means it works. Stop it with Ctrl+C.

## Language

By default the language follows Windows. To change it:

```powershell
python main.py --lang en
python main.py --lang ru
python main.py --lang ua
```

The choice is remembered. If the status is already running, it switches within 15 seconds.

## Start with Windows

Adds the status to startup and launches it without a console window:

```powershell
powershell -ExecutionPolicy Bypass -File autostart.ps1
```

Remove it from startup:

```powershell
powershell -ExecutionPolicy Bypass -File autostart.ps1 -Remove
```

Do not move the folder afterwards. If you do, run the first command again.

## Customise

- **Your own name in the header (optional).** The built-in ID shows “Vibecoding”. To change it, create an application in the [Discord Developer Portal](https://discord.com/developers/applications): its name appears after “Playing”. Put its Application ID into `CLIENT_ID` in `main.py`.
- **Texts.** Edit `TEXTS` in `main.py`.
- **Mascot.** Edit `make_art.py`, then run `pip install pillow` and `python make_art.py`. Upload the GIFs somewhere public and put the folder address into `ART_BASE`: Discord cannot load images from your disk.

## If something is wrong

**No status in the profile**<br>
In Discord settings, find the activity privacy section and allow sharing your activity. Also check that you are not set to Invisible.

**`Discord is unavailable`**<br>
Open the desktop app. The browser version does not support this. The script reconnects by itself.

**`Already running`**<br>
One copy is already working, a second one is not needed.

**The picture does not move**<br>
Hover over it.

**Cloud sessions are not counted**<br>
Their logs are not on your computer, so the script cannot see them. The same goes for claude.ai chats.

**Started with Windows, but silent**<br>
Look into `rpc.log` next to `main.py`.

## How it works

Claude Code keeps session logs in `~/.claude/projects`. Every 15 seconds the script reads the new lines and sends Discord only the kind of activity, the model, the counters and the session start time.

---

Unofficial fan project. Not affiliated with Anthropic or Discord.

License: [MIT](LICENSE).
