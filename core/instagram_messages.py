"""Verified ordinary-Chrome messaging and read-only conversation polling."""
import collections
import queue
import threading
import time
from core import instagram_desktop as ui

EVENTS = queue.Queue()
WATCHES = {}
LOCK = threading.RLock()


def identity(window, username):
    return ui.exact_control(window, {'open the profile page of ' + username.lower()},
                            {'Hyperlink'}, unique=False) is not None


def incoming(window, username):
    """Only attribute text from containers explicitly labelled with sender identity."""
    result = collections.Counter()
    label = 'react to message from ' + username.casefold()
    for button in window.descendants(control_type='Button'):
        if ui.normalized_label(button.window_text()) != label:
            continue
        node = button
        for _ in range(6):
            node = node.parent()
            children = node.descendants()
            reactions = [c for c in children if ui.normalized_label(c.window_text()).startswith('react to message from ')]
            if len(reactions) > 1:
                break
            texts = [c.window_text().strip() for c in children
                     if c.element_info.control_type == 'Text' and c.window_text().strip()]
            if texts and len(reactions) == 1:
                result['\n'.join(dict.fromkeys(texts))] += 1
                break
    return result


def new_messages(seen, current):
    result = list((current - seen).elements())
    seen |= current
    return result


def open_conversation(username):
    from pywinauto import Desktop
    from pywinauto.keyboard import send_keys
    window = ui.chrome_window(Desktop(backend='uia'))
    if window is None:
        raise RuntimeError('Open your regular signed-in Chrome window first.')
    ui.focus_chrome(window)
    send_keys('^l')
    send_keys('https://www.instagram.com/' + username + '/', with_spaces=True)
    send_keys('{ENTER}')
    ui.wait_control(window, {username.lower()}, {'Text', 'Hyperlink', 'Button', 'Header'})
    ui.click(window, ui.wait_control(window, {'message'}, {'Button'}))
    ui.wait_control(window, {'open the profile page of ' + username.lower()}, {'Hyperlink'}, unique=False)
    expand = ui.exact_control(window, {'expand'}, {'Button'})
    if expand is not None:
        ui.click(window, expand)
    ui.wait_control(window, {'open the profile page of ' + username.lower()}, {'Hyperlink'}, unique=False)
    return window


def draft(edit):
    try:
        return edit.get_value()
    except Exception:
        return edit.legacy_properties().get('Value', '')


def send(username, message, watch, window=None):
    import pyperclip
    from pywinauto.keyboard import send_keys
    window = window if window is not None else open_conversation(username)
    if not identity(window, username):
        raise RuntimeError('The selected conversation changed; nothing sent.')
    edit = ui.wait_control(window, {'message...', 'message…', 'message'}, {'Edit'})
    if draft(edit):
        raise RuntimeError('An existing draft is present. Save or clear it yourself; nothing sent.')
    baseline = incoming(window, username)
    count_before = sum(c.window_text() == message for c in window.descendants(control_type='Text'))
    ui.click(window, edit)
    previous = pyperclip.paste()
    try:
        pyperclip.copy(message)
        send_keys('^v')
        time.sleep(.3)
        if draft(edit) != message or not identity(window, username) or not ui.foreground_is(window):
            raise RuntimeError('Draft or recipient verification failed; Enter was not pressed.')
        send_keys('{ENTER}')  # Never retry a send whose outcome is unknown.
    finally:
        pyperclip.copy(previous)
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        count = sum(c.window_text() == message for c in window.descendants(control_type='Text'))
        if identity(window, username) and not draft(edit) and count > count_before:
            status = start_watch(window, username, baseline) if watch else 'Reply monitoring not requested.'
            return 'MESSAGE_SENT: Instagram @' + username + '. Message appeared in the verified conversation; delivery/read not confirmed. ' + status
        time.sleep(.4)
    return 'SEND_UNVERIFIED: Enter was pressed once, but message appearance was not verified. Do not resend automatically or claim success. Reply monitoring not started.'


def start_watch(window, username, baseline=None):
    if not identity(window, username):
        raise RuntimeError('Conversation identity is unavailable; monitoring not started.')
    with LOCK:
        old = WATCHES.pop(username, None)
        if old:
            old.set()
        stop = threading.Event()
        WATCHES[username] = stop
    threading.Thread(target=_watch, args=(window.handle, username, baseline if baseline is not None else incoming(window, username), stop), daemon=True).start()
    return 'WATCH_STARTED: Keep Chrome open with this conversation selected. Checks every 10 seconds while Jarvis runs; switching tabs pauses monitoring. Text replies only; never automatically reply.'


def stop_watch(username):
    with LOCK:
        stop = WATCHES.pop(username, None)
    if stop:
        stop.set()
        return 'Reply monitoring stopped for @' + username
    return 'No active reply watch for @' + username


def _watch(handle, username, seen, stop):
    from pywinauto import Desktop
    paused = False
    while not stop.wait(10):
        try:
            window = Desktop(backend='uia').window(handle=handle).wrapper_object()
            if not identity(window, username):
                raise RuntimeError('The watched conversation is not available in the selected Chrome tab.')
            current = incoming(window, username)
            if paused:
                EVENTS.put(('status', username, 'Reply monitoring resumed.'))
                paused = False
            for text in new_messages(seen, current):
                EVENTS.put(('reply', username, text))
        except Exception as exc:
            if not paused:
                EVENTS.put(('status', username, 'Reply monitoring paused: ' + str(exc) + ' Open the watched conversation to resume. Replies cannot be checked while paused.'))
                paused = True
