"""List/close requested site tabs in ordinary Chrome, verify URL before closing."""
import json
import time
from urllib.parse import urlsplit


def site_matches(url, site):
    host = (urlsplit(url).hostname or '').lower()
    return host == site or host.endswith('.' + site)


def chrome_tabs(parameters=None, **kwargs):
    params = parameters or {}
    action = params.get('action', 'list')
    site = str(params.get('site', '')).lower().strip()
    site = {'youtube': 'youtube.com', 'instagram': 'instagram.com'}.get(site, site)
    if action not in {'list', 'close_site', 'close_all', 'close_others', 'close_current'}:
        return 'Unsupported tab action. Nothing closed.'
    if action == 'close_site' and (not site or '/' in site or '.' not in site):
        return 'Specify the site domain, such as youtube.com. Nothing closed.'
    try:
        from pywinauto import Desktop
        from pywinauto.keyboard import send_keys
        import pyperclip
        from core.instagram_desktop import ordinary_chrome_process, focus_chrome, foreground_is
        windows = [w for w in Desktop(backend='uia').windows(class_name='Chrome_WidgetWin_1')
                   if w.is_visible() and ordinary_chrome_process(w.process_id())]
        if action == 'list':
            return json.dumps([{'window': w.window_text(), 'tabs': [t.window_text() for t in w.descendants(control_type='TabItem')]}
                               for w in windows], ensure_ascii=False)
        if not windows:
            return 'No regular Chrome window was found. Nothing closed; do not claim all tabs are closed.'
        if action != 'close_site':
            focused = [w for w in windows if foreground_is(w)]
            if len(focused) == 1:
                windows = focused
            elif len(windows) != 1:
                return 'Several Chrome windows are open. Bring the intended window forward first. Nothing closed.'
        closed = []
        failures = []
        token = site.split('.')[0]
        for window in windows:
            # Snapshot IDs, re-find controls after each close so shifted indexes are never used.
            initial = window.descendants(control_type='TabItem')
            selected = [t for t in initial if t.is_selected()]
            if action in {'close_others', 'close_current'} and len(selected) != 1:
                failures.append('The active tab could not be uniquely identified. Nothing closed in this window.')
                continue
            selected_id = selected[0].element_info.runtime_id if len(selected) == 1 else None
            targets = [t.element_info.runtime_id for t in initial
                       if (action == 'close_all'
                           or action == 'close_others' and t.element_info.runtime_id != selected_id
                           or action == 'close_current' and t.element_info.runtime_id == selected_id
                           or action == 'close_site' and token in t.window_text().lower())]
            if not initial:
                failures.append('Chrome did not expose its tab controls. No closures attempted.')
            for target in targets:
                tabs = window.descendants(control_type='TabItem')
                matches = [t for t in tabs if t.element_info.runtime_id == target]
                if len(matches) != 1:
                    failures.append('A target tab changed; skipped.')
                    continue
                tab = matches[0]
                title = tab.window_text()
                focus_chrome(window)
                tab.click_input()
                time.sleep(.2)
                if action == 'close_site':
                    previous = pyperclip.paste()
                    try:
                        pyperclip.copy('')
                        send_keys('^l^c')
                        time.sleep(.15)
                        url = pyperclip.paste()
                    finally:
                        send_keys('{ESC}')
                        pyperclip.copy(previous)
                    if not site_matches(url, site):
                        continue
                if not foreground_is(window):
                    failures.append('Chrome lost focus; skipped closing.')
                    continue
                send_keys('^w')
                time.sleep(.3)
                try:
                    remaining = window.descendants(control_type='TabItem')
                except Exception:
                    import ctypes
                    remaining = [] if not ctypes.windll.user32.IsWindow(window.handle) else None
                if remaining is not None and not any(t.element_info.runtime_id == target for t in remaining):
                    closed.append(title)
                else:
                    failures.append('Tab closure was not verified: ' + title)
            if action == 'close_others' and selected_id is not None:
                kept = [t for t in window.descendants(control_type='TabItem') if t.element_info.runtime_id == selected_id]
                if len(kept) == 1:
                    focus_chrome(window)
                    kept[0].click_input()
                else:
                    failures.append('The original active tab could not be restored.')
        return json.dumps({'closed_count': len(closed), 'closed_tabs': closed, 'problems': failures,
            'note': 'Verified each tab disappearance. close_others keeps the original active tab; close_all closes tabs in the chosen Chrome window. Hidden tab groups may need expanding. Never claim all tabs closed if problems remain.'}, ensure_ascii=False)
    except Exception as exc:
        return 'Chrome tab operation failed: ' + str(exc) + '. Report the blocker; closure is not confirmed.'


TOOL = {'name': 'chrome_tabs', 'description': 'Manage real open Chrome tabs: close_all for close all tabs, close_others for close all other tabs (preserves original active tab), close_current for current tab, close_site for requested site, list for tab list. Uses ordinary Chrome, not automation browser sessions. Reports verified count and problems. Never infer no real tabs from missing automation sessions.',
    'parameters': {'type': 'OBJECT', 'properties': {
        'action': {'type': 'STRING', 'description': 'list | close_site | close_all | close_others | close_current'},
        'site': {'type': 'STRING', 'description': 'Domain such as youtube.com; required for close_site.'}}, 'required': ['action']}, 'handler': chrome_tabs}
