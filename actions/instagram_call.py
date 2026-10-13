"""Attempt a user-requested Instagram call in their ordinary signed-in Chrome."""
import re
import json
import traceback
from pathlib import Path
from core.instagram_desktop import call_in_regular_chrome


def instagram_call(parameters=None, **kwargs):
    requested = str((parameters or {}).get('username', '')).strip().lstrip('@')
    contacts_file = Path(__file__).resolve().parents[1] / 'config' / 'instagram_contacts.json'
    try:
        contacts = json.loads(contacts_file.read_text(encoding='utf-8-sig')) if contacts_file.exists() else {}
    except (ValueError, OSError):
        contacts = {}
    username = contacts.get(requested.lower(), requested)
    if not re.fullmatch(r'[A-Za-z0-9_.]{1,30}', username):
        return 'Provide a valid exact Instagram username. No call placed.'
    try:
        return call_in_regular_chrome(username)
    except Exception as exc:
        frames = traceback.extract_tb(exc.__traceback__)
        location = next((f'{f.name}:{f.lineno}' for f in reversed(frames)
                         if f.filename.endswith('instagram_desktop.py')), 'browser setup')
        message = str(exc).strip()
        if message in ('', 'None'):
            message = 'Windows accessibility did not return a usable control.'
        return ('CALL_FAILED: Instagram call for @' + username + ' is not confirmed: '
                + type(exc).__name__ + ' at ' + location + ': ' + message +
                ' Uses your regular Chrome login; no private or separate automation profile was opened. '
                'No caller-listening mode was started. Do not claim the call was initiated or ask to keep call mode enabled. '
                'Only suggest login or permission steps when those screens are actually observed.')


TOOL = {'name': 'instagram_call',
    'description': 'Attempt an Instagram audio call to an exact username explicitly requested by the local user, using their regular signed-in Chrome window through Windows accessibility. Reuses ordinary Chrome, never the separate Jarvis browser profile. If several Chrome windows match or recipient/control is ambiguous, stop and report the blocker. Does not confirm answer or listen to remote caller.',
    'parameters': {'type': 'OBJECT', 'properties': {
        'username': {'type': 'STRING', 'description': 'Exact Instagram username explicitly named in the latest user request. No default recipient. Ask if only a display name is known; never guess or reuse an earlier recipient.'},
        'purpose': {'type': 'STRING', 'description': 'User request/question to discuss with the person, verbatim enough to preserve intent. Do not invent a purpose. Return their answer to the user afterward.'}},
        'required': ['username']}, 'handler': instagram_call}
