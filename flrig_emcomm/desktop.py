"""Hiding the Windows console window. (Desktop and menu icons are made by the installers:
Setup.exe on Windows, linux_install.sh on Linux.)"""

import logging
import os
import sys

log = logging.getLogger(__name__)


def hide_console_window():
    """Windows: double-clicking the .py opens a black command window that stays open
    while the app runs. Hide it - but only when the app opened that window itself, never
    when it was started from a Command Prompt or PowerShell window you're using."""
    if sys.platform != "win32" or "--console" in sys.argv:
        return
    try:
        import ctypes
        from ctypes import wintypes
        k32, user32 = ctypes.windll.kernel32, ctypes.windll.user32
        hwnd = k32.GetConsoleWindow()
        if not hwnd:
            return  # started with pythonw / pyw: there is no window to hide
        pids = (wintypes.DWORD * 16)()
        count = k32.GetConsoleProcessList(pids, 16)
        shells = ("cmd.exe", "powershell.exe", "pwsh.exe", "windowsterminal.exe",
                  "openconsole.exe", "conhost.exe")
        for pid in pids[:min(count, 16)]:
            h = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
            if not h:
                continue
            buf = ctypes.create_unicode_buffer(520)
            size = wintypes.DWORD(520)
            ok = k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size))
            k32.CloseHandle(h)
            if ok and os.path.basename(buf.value).lower() in shells[:4]:
                return  # someone's own command window: leave it alone
        user32.ShowWindow(hwnd, 0)  # SW_HIDE
    except Exception:
        log.debug("Optional step skipped", exc_info=True)
