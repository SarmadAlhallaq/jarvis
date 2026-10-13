"""Resolve desktop apps from running executables and Windows product metadata."""
import os
import re
from functools import lru_cache
from pathlib import Path
import psutil

PROTECTED = {'system', 'registry', 'idle', 'smss.exe', 'csrss.exe', 'wininit.exe',
             'winlogon.exe', 'services.exe', 'lsass.exe', 'svchost.exe', 'dwm.exe',
             'explorer.exe', 'python.exe', 'pythonw.exe', 'node.exe', 'powershell.exe',
             'pwsh.exe', 'cmd.exe', 'msedgewebview2.exe'}


def normalized(value):
    return re.sub(r'[^a-z0-9]', '', str(value).lower().removesuffix('.exe'))


@lru_cache(maxsize=512)
def product_names(path):
    try:
        import win32api
        translations = win32api.GetFileVersionInfo(path, r'\VarFileInfo\Translation')
        names = set()
        for language, codepage in translations:
            for field in ('ProductName', 'FileDescription'):
                try:
                    value = win32api.GetFileVersionInfo(
                        path, f'\\StringFileInfo\\{language:04x}{codepage:04x}\\{field}')
                    if value:
                        names.add(normalized(value))
                except Exception:
                    pass
        return names
    except Exception:
        return set()


def running_apps():
    apps = {}
    try:
        ancestors = {p.pid for p in psutil.Process(os.getpid()).parents()}
    except psutil.Error:
        ancestors = set()
    for proc in psutil.process_iter(['pid', 'name', 'exe']):
        try:
            info = proc.info
            name = (info.get('name') or '').lower()
            path = info.get('exe') or ''
            if not name.endswith('.exe') or name in PROTECTED:
                continue
            if info['pid'] == os.getpid() or info['pid'] in ancestors:
                continue
            # Unknown Windows components are not desktop application targets.
            windows = os.environ.get('WINDIR', r'C:\Windows')
            if path and Path(path).is_relative_to(Path(windows)) and name != 'notepad.exe':
                continue
            entry = apps.setdefault(name, {'pids': set(), 'names': {normalized(name)}})
            entry['pids'].add(info['pid'])
            if path:
                entry['names'].update(product_names(path))
        except (psutil.Error, OSError, ValueError):
            continue
    return apps


def resolve(name, aliases, apps=None):
    key = str(name or '').strip().lower()
    if not key:
        raise ValueError('Name the application. No process was targeted.')
    mapped = aliases.get(key)
    if mapped:
        return mapped
    apps = running_apps() if apps is None else apps
    if key in PROTECTED:
        raise ValueError('This runtime or Windows component is protected. No process was targeted.')
    if key in apps:
        return key
    wanted = normalized(key)
    matches = [exe for exe, entry in apps.items() if wanted in entry['names']]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        raise ValueError('Several apps match. Ask the user for the exact executable: ' + ', '.join(sorted(matches)))
    raise ValueError('No exact running app matched. Read task_manager_read and ask for its executable name; do not guess or claim completion.')
