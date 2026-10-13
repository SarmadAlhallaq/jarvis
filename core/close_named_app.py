"""Request a graceful close only for windows of an explicitly named app."""
import os
import platform
import psutil

APP_PROCESSES = {
    'claude': 'claude.exe', 'chrome': 'chrome.exe',
    'google chrome': 'chrome.exe', 'notepad': 'notepad.exe',
    'firefox': 'firefox.exe', 'edge': 'msedge.exe',
    'microsoft edge': 'msedge.exe',
    'spotify': 'spotify.exe', 'discord': 'discord.exe',
    'telegram': 'telegram.exe', 'whatsapp': 'whatsapp.exe',
    'localsend': 'localsend_app.exe', 'local send': 'localsend_app.exe',
    'localsend_app.exe': 'localsend_app.exe',
}


def resolve_executable(name):
    from core.app_resolver import resolve
    return resolve(name, APP_PROCESSES)


def target_pids(name):
    from core.app_resolver import running_apps, PROTECTED
    key = str(name or '').strip().lower()
    if key in PROTECTED:
        return set()
    executable = key if key.endswith('.exe') else resolve_executable(name)
    return running_apps().get(executable, {}).get('pids', set())


def close_named_app(name):
    if not str(name or '').strip():
        return 'Name the app to close. No window was closed.'
    try:
        executable = resolve_executable(name)
    except ValueError as exc:
        return str(exc)
    if platform.system() != 'Windows':
        return 'Named application closing is currently configured for Windows only.'
    from core.app_resolver import running_apps
    pids = running_apps().get(executable, {}).get('pids', set())
    if not pids:
        return f'{name} is not running as a desktop application. If it is a browser tab, specify the tab instead.'
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.WinDLL('user32', use_last_error=True)
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    requested = []
    @callback_type
    def visit(hwnd, _):
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value in pids and user32.IsWindowVisible(hwnd):
            if user32.PostMessageW(hwnd, 0x0010, 0, 0):
                requested.append(hwnd)
        return True
    user32.EnumWindows.argtypes = [callback_type, wintypes.LPARAM]
    user32.EnumWindows(visit, 0)
    return (f'Requested {name} to close. Check for any save prompt.' if requested
            else f'No visible {name} desktop window found. No window was closed.')
