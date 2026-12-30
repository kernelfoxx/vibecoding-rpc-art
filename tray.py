"""An icon next to the clock with a menu, and starting with Windows. Plain Win32, no dependencies."""

import ctypes
import os
import signal
import subprocess
import sys
from ctypes import wintypes
from pathlib import Path

HERE = Path(__file__).resolve().parent
FROZEN = getattr(sys, "frozen", False)          # running as the built .exe

user32 = ctypes.WinDLL("user32", use_last_error=True)
shell32 = ctypes.WinDLL("shell32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
WM_DESTROY, WM_CLOSE, WM_TIMER, WM_LBUTTONUP, WM_RBUTTONUP, WM_TRAY = 0x02, 0x10, 0x113, 0x202, 0x205, 0x8001
NIM_ADD, NIM_MODIFY, NIM_DELETE = 0, 1, 2
NIF_MESSAGE, NIF_ICON, NIF_TIP, NIF_INFO = 1, 2, 4, 16


class WNDCLASS(ctypes.Structure):
    _fields_ = [("style", wintypes.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                ("cbWndExtra", ctypes.c_int), ("hInstance", wintypes.HINSTANCE), ("hIcon", wintypes.HICON),
                ("hCursor", wintypes.HANDLE), ("hbrBackground", wintypes.HBRUSH),
                ("lpszMenuName", wintypes.LPCWSTR), ("lpszClassName", wintypes.LPCWSTR)]


class NOTIFYICONDATA(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("hWnd", wintypes.HWND), ("uID", wintypes.UINT), ("uFlags", wintypes.UINT),
                ("uCallbackMessage", wintypes.UINT), ("hIcon", wintypes.HICON), ("szTip", wintypes.WCHAR * 128),
                ("dwState", wintypes.DWORD), ("dwStateMask", wintypes.DWORD), ("szInfo", wintypes.WCHAR * 256),
                ("uVersion", wintypes.UINT), ("szInfoTitle", wintypes.WCHAR * 64), ("dwInfoFlags", wintypes.DWORD),
                ("guidItem", ctypes.c_byte * 16), ("hBalloonIcon", wintypes.HICON)]


user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.DefWindowProcW.restype = LRESULT
user32.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASS)]
user32.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD, ctypes.c_int,
                                   ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HWND, wintypes.HMENU,
                                   wintypes.HINSTANCE, wintypes.LPVOID]
user32.CreateWindowExW.restype = wintypes.HWND
user32.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT]
user32.LoadImageW.restype = wintypes.HANDLE
user32.CreatePopupMenu.restype = wintypes.HMENU
user32.AppendMenuW.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR]
user32.TrackPopupMenu.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                  wintypes.HWND, wintypes.LPVOID]
user32.DestroyMenu.argtypes = [wintypes.HMENU]
user32.DestroyWindow.argtypes = user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.SetTimer.argtypes = [wintypes.HWND, ctypes.c_size_t, wintypes.UINT, wintypes.LPVOID]
user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
user32.DispatchMessageW.restype = LRESULT
shell32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(NOTIFYICONDATA)]
kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
kernel32.GetModuleHandleW.restype = wintypes.HMODULE


class Tray:
    """menu() returns items: None is a separator, (label, action) or (label, action, checked);
    action is a function, a list of items for a submenu, or None for a grey line."""

    def __init__(self, title, menu):
        self.title, self.menu = title, menu
        self.hwnd = None
        self.proc = WNDPROC(self._message)              # must outlive the window
        instance = kernel32.GetModuleHandleW(None)
        self.restarted = user32.RegisterWindowMessageW("TaskbarCreated")
        cls = WNDCLASS(lpfnWndProc=self.proc, hInstance=instance, lpszClassName="VibecodingRPCTray")
        user32.RegisterClassW(ctypes.byref(cls))
        self.hwnd = user32.CreateWindowExW(0, cls.lpszClassName, title, 0, 0, 0, 0, 0, None, None, instance, None)
        if not self.hwnd:
            raise ctypes.WinError(ctypes.get_last_error())
        size = user32.GetSystemMetrics(49)              # SM_CXSMICON
        icon = user32.LoadImageW(None, str(HERE / "icon.ico"), 1, size, size, 0x10)
        self.data = NOTIFYICONDATA(cbSize=ctypes.sizeof(NOTIFYICONDATA), hWnd=self.hwnd, uID=1,
                                   uFlags=NIF_MESSAGE | NIF_ICON | NIF_TIP, uCallbackMessage=WM_TRAY, hIcon=icon, szTip=title)
        self.visible = bool(shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(self.data)))

    def tip(self, text):
        self.data.szTip = text[:127]
        shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(self.data))

    def notify(self, text):
        self.data.uFlags |= NIF_INFO
        self.data.szInfoTitle, self.data.szInfo = self.title, text[:255]
        shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(self.data))
        self.data.uFlags &= ~NIF_INFO

    def close(self, *_):
        user32.PostMessageW(self.hwnd, WM_CLOSE, 0, 0)

    def run(self):
        """Handle messages until close(). Call from the main thread."""
        signal.signal(signal.SIGINT, self.close)
        user32.SetTimer(self.hwnd, 1, 500, None)        # wake up so that Python notices Ctrl+C
        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user32.DispatchMessageW(ctypes.byref(msg))

    def _message(self, hwnd, message, wparam, lparam):
        if message == WM_TRAY and lparam in (WM_LBUTTONUP, WM_RBUTTONUP):
            self._popup()
        elif message == self.restarted and self.hwnd:   # Explorer restarted and lost the icon
            shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(self.data))
        elif message == WM_CLOSE:
            shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(self.data))
            user32.DestroyWindow(hwnd)
        elif message == WM_DESTROY:
            user32.PostQuitMessage(0)
        else:
            return user32.DefWindowProcW(hwnd, message, wparam, lparam)
        return 0

    def _popup(self):
        actions = []
        menu = self._build(self.menu(), actions)
        at = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(at))
        user32.SetForegroundWindow(self.hwnd)           # otherwise the menu does not close on a click outside
        chosen = user32.TrackPopupMenu(menu, 0x100 | 0x2, at.x, at.y, 0, self.hwnd, None)
        user32.DestroyMenu(menu)
        if chosen:
            actions[chosen - 1]()

    def _build(self, items, actions):
        menu = user32.CreatePopupMenu()
        for item in items:
            if item is None:
                user32.AppendMenuW(menu, 0x800, 0, None)
                continue
            label, action, checked = (*item, False)[:3]
            if isinstance(action, list):
                user32.AppendMenuW(menu, 0x10, self._build(action, actions), label)
            elif action is None:
                user32.AppendMenuW(menu, 0x1, 0, label)
            else:
                actions.append(action)
                user32.AppendMenuW(menu, 0x8 if checked else 0, len(actions), label)
        return menu


def startup_link():
    return Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs/Startup/Vibecoding RPC.lnk"


def launch_command():
    """(program, arguments, working folder) that start the status without a console."""
    if FROZEN:
        exe = Path(sys.executable)
        return str(exe), "", str(exe.parent)
    return str(Path(sys.executable).with_name("pythonw.exe")), f'"{HERE / "main.py"}"', str(HERE)


def set_autostart(on):
    link = startup_link()
    if not on:
        link.unlink(missing_ok=True)
        return
    exe, args, folder = launch_command()
    env = {**os.environ, "RPC_LINK": str(link), "RPC_EXE": exe, "RPC_ARGS": args, "RPC_DIR": folder}
    script = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:RPC_LINK);"
              "$s.TargetPath=$env:RPC_EXE;$s.Arguments=[string]$env:RPC_ARGS;"
              "$s.WorkingDirectory=$env:RPC_DIR;$s.Save()")
    subprocess.run(["powershell", "-NoProfile", "-Command", script], env=env, creationflags=0x08000000, check=False)
