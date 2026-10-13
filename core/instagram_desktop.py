"""Instagram calling through the user's ordinary Chrome window and Windows UIA."""
import ctypes
import re
import time
import psutil

INBOX = 'https://www.instagram.com/direct/inbox/'
CURRENT_CALL_WINDOW = None


def normalized_label(value):
    return ' '.join(str(value).split()).casefold()


def recipient_names(window, username):
    """Read names only from links identifying the verified conversation profile."""
    label = 'open the profile page of ' + username.casefold()
    names = {username.casefold()}
    for link in window.descendants(control_type='Hyperlink'):
        if normalized_label(link.window_text()) != label:
            continue
        # Chromium headings can be exposed as Text rather than UIA Header.
        # Multiple links to the same recipient can appear in message history;
        # inspect them all so a picture-only link cannot hide the header name.
        for child in link.descendants():
            if child.element_info.control_type in {'Header', 'Text'}:
                value = normalized_label(child.window_text())
                if value and value != label:
                    names.add(value)
    return names


def foreground_is(window):
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
    user32.GetAncestor.restype = wintypes.HWND
    foreground = user32.GetForegroundWindow()
    root = user32.GetAncestor(foreground, 2) if foreground else None
    return int(root or foreground or 0) == int(window.handle)


def focus_chrome(window):
    """Wait for Windows activation instead of checking immediately after focus."""
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    user32.ShowWindowAsync.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    for attempt in range(2):
        if foreground_is(window):
            return
        try:
            if window.is_minimized():
                user32.ShowWindowAsync(window.handle, 9)
            window.set_focus()
            user32.SetForegroundWindow(window.handle)
        except Exception:
            pass
        deadline = time.monotonic() + 1.5
        while time.monotonic() < deadline:
            if foreground_is(window):
                return
            time.sleep(0.1)
    raise RuntimeError('Windows did not bring Chrome forward. Click the regular Chrome window once and repeat the command. This is a focus problem, not a login problem.')


def ordinary_chrome_process(pid):
    try:
        process = psutil.Process(pid)
        if process.name().lower() != 'chrome.exe':
            return False
        args = ' '.join(process.cmdline()).lower()
        return not any(flag in args for flag in
                       ('--incognito', '--enable-automation', '.jarvis_profiles',
                        '--remote-debugging-pipe'))
    except psutil.Error:
        return False


def chrome_window(desktop):
    windows = [w for w in desktop.windows(class_name='Chrome_WidgetWin_1')
               if w.is_visible() and ordinary_chrome_process(w.process_id())]
    instagram = [w for w in windows if 'instagram' in w.window_text().lower()]
    if len(instagram) == 1:
        return instagram[0]
    if len(instagram) > 1 or len(windows) > 1:
        raise RuntimeError('Several regular Chrome windows match. Leave the intended Instagram window open and retry; no account was selected.')
    return windows[0] if windows else None


def exact_control(root, labels, types=None, unique=True):
    labels = {normalized_label(label) for label in labels}
    matches = []
    for item in root.descendants():
        try:
            if (normalized_label(item.window_text()) in labels and item.is_visible()
                    and item.is_enabled()
                    and (types is None or item.element_info.control_type in types)):
                matches.append(item)
        except Exception:
            continue
    # Prefer actual interactive controls to nested images bearing the same label.
    interactive = [m for m in matches if m.element_info.control_type in
                   {'Button', 'Hyperlink', 'ListItem', 'RadioButton', 'CheckBox'}]
    matches = interactive or matches
    if unique and len(matches) > 1:
        raise RuntimeError('More than one matching Instagram control; no ambiguous control was clicked.')
    return matches[0] if matches else None


def wait_control(root, labels, types=None, seconds=12, unique=True):
    deadline = time.monotonic() + seconds
    last_error = None
    while time.monotonic() < deadline:
        try:
            # React navigation can replace the accessibility tree while UIA is
            # reading it. Retry observation, never a click whose outcome is unknown.
            item = exact_control(root, labels, types, unique=unique)
        except RuntimeError:
            raise  # Ambiguous matches remain a hard stop.
        except Exception as exc:
            last_error = type(exc).__name__
            item = None
        if item is not None:
            return item
        time.sleep(0.3)
    detail = ' (accessibility error: ' + last_error + ')' if last_error else ''
    raise RuntimeError('Instagram did not expose the expected control: ' + ', '.join(sorted(labels)) + detail)


def click(window, control):
    # Refuse coordinate input if the user has switched away during the operation.
    if not foreground_is(window):
        raise RuntimeError('Chrome lost focus. No further controls were clicked.')
    control.click_input()


def start_call_preview(desktop, expected_names, seconds=15):
    """Complete Instagram's separate pre-call screen, never a second recipient."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        windows = [w for w in desktop.windows(class_name='Chrome_WidgetWin_1')
                   if w.is_visible() and ordinary_chrome_process(w.process_id())]
        matches = []
        for candidate in windows:
            # The call preview can be a new Chrome window or the same tab.
            if 'instagram' not in candidate.window_text().lower():
                continue
            try:
                start = exact_control(candidate, {'start call'}, {'Button'})
                if start is not None:
                    identity = exact_control(candidate, expected_names,
                                             {'Header', 'Text'}, unique=False)
                    if identity is None:
                        raise RuntimeError('Call preview recipient does not match the selected profile. No call started.')
                    matches.append((candidate, start))
            except RuntimeError:
                raise
            except Exception:
                continue
        if len(matches) > 1:
            raise RuntimeError('Several Instagram call previews are open. No Start call button was clicked.')
        if len(matches) == 1:
            candidate, start = matches[0]
            focus_chrome(candidate)
            click(candidate, start)
            global CURRENT_CALL_WINDOW
            CURRENT_CALL_WINDOW = candidate.handle
            return
        time.sleep(0.3)
    raise RuntimeError('Audio-call screen opened, but its Start call button was not found. No outgoing call is confirmed.')


def end_current_call():
    from pywinauto import Desktop
    matches = [w for w in Desktop(backend='uia').windows(class_name='Chrome_WidgetWin_1')
               if w.handle == CURRENT_CALL_WINDOW and w.is_visible()]
    if len(matches) != 1:
        return 'Call window is unavailable. Hang-up was not verified.'
    window = matches[0]
    button = exact_control(window, {'end call', 'leave call', 'hang up', 'leave'}, {'Button'})
    if button is None:
        return 'No unique hang-up control was found. Call ending is not verified.'
    focus_chrome(window)
    click(window, button)
    return 'Clicked the current call hang-up control.'


def call_in_regular_chrome(username):
    from pywinauto import Desktop
    from pywinauto.keyboard import send_keys
    from actions.browser_control import _open_native
    desktop = Desktop(backend='uia')
    window = chrome_window(desktop)
    if window is None:
        _open_native(INBOX, 'chrome')
        deadline = time.monotonic() + 15
        while window is None and time.monotonic() < deadline:
            time.sleep(0.4)
            window = chrome_window(desktop)
    if window is None:
        raise RuntimeError('Regular Chrome could not be located. Open your signed-in Chrome window and retry.')
    focus_chrome(window)
    # Navigate to the exact profile first, avoiding search/display-name ambiguity.
    send_keys('^l')
    send_keys('https://www.instagram.com/' + username + '/', with_spaces=True)
    send_keys('{ENTER}')
    wait_control(window, {username.lower()}, {'Text', 'Hyperlink', 'Button', 'Header'})
    message = wait_control(window, {'message'}, {'Button'})
    click(window, message)
    profile_label = 'open the profile page of ' + username.lower()
    # This exact accessible link identifies the conversation recipient, rather
    # than unrelated username mentions in the inbox or earlier conversation.
    wait_control(window, {profile_label}, {'Hyperlink'}, unique=False)
    # Popup controls may appear after the recipient link renders. Allow the
    # popup or full conversation controls time to finish loading.
    wait_control(window, {'expand', 'audio call', 'start audio call', 'voice call'},
                 {'Button', 'Hyperlink', 'Image'}, unique=False)
    expand = exact_control(window, {'expand'}, {'Button'})
    if expand is not None:
        click(window, expand)
    audio = wait_control(window, {'audio call', 'start audio call', 'voice call'},
                         {'Button', 'Hyperlink', 'Image'})
    # Recheck identity after the popup expands and the thread changes.
    wait_control(window, {profile_label}, {'Hyperlink'}, unique=False)
    expected_names = recipient_names(window, username)
    if expected_names == {username.casefold()}:
        raise RuntimeError('The selected conversation profile was verified, but its display name was unavailable. No call preview opened.')
    click(window, audio)
    start_call_preview(desktop, expected_names)
    return ('Clicked Instagram audio call for @' + username + ' and clicked Start call' +
            ' in your regular signed-in Chrome window. This does not confirm an answer. '
            'Check the call screen; microphone permission prompts require the user. '
            'Do not claim connection or speak a greeting until connection is confirmed.')
