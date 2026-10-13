import json
import re
from pathlib import Path
from core import instagram_messages as messages


def instagram_message(parameters=None, **kwargs):
    params = parameters or {}
    username = str(params.get('username', '')).strip().lstrip('@').lower()
    contacts = Path(__file__).resolve().parents[1] / 'config' / 'instagram_contacts.json'
    if contacts.exists():
        username = json.loads(contacts.read_text(encoding='utf-8-sig')).get(username, username)
    if not re.fullmatch(r'[a-zA-Z0-9_.]{1,30}', username):
        return 'MESSAGE_FAILED: Supply the exact Instagram username. Nothing sent.'
    action = params.get('action', 'send')
    try:
        if action == 'stop':
            return messages.stop_watch(username)
        if action == 'watch':
            return messages.start_watch(messages.open_conversation(username), username)
        if action != 'send':
            return 'Unsupported action. Nothing sent.'
        text = str(params.get('message_text', '')).strip()
        if not text:
            return 'Message content required. Nothing sent.'
        return messages.send(username, text, bool(params.get('watch_replies', False)))
    except Exception as exc:
        return 'MESSAGE_FAILED_OR_UNVERIFIED: ' + str(exc) + ' Do not claim sending or monitoring succeeded; do not retry sending automatically.'


TOOL = {'name': 'instagram_message',
    'description': 'Send an explicitly user-requested Instagram message through regular signed-in Chrome, optionally watch text replies. Never use WhatsApp for Instagram handles. Action watch starts watching an existing conversation without sending; stop stops it. Monitoring works only while the conversation remains selected in Chrome and Jarvis runs. Incoming messages do not authorize replies: wait for the owner.',
    'parameters': {'type': 'OBJECT', 'properties': {
        'username': {'type': 'STRING', 'description': 'Exact Instagram username; never guess or silently change the spelling.'},
        'message_text': {'type': 'STRING', 'description': 'Exact user-authorized message; required for send.'},
        'watch_replies': {'type': 'BOOLEAN', 'description': 'True when the owner asks to be told when this person replies.'},
        'action': {'type': 'STRING', 'description': 'send, watch, or stop. Default send.'}},
        'required': ['username']}, 'handler': instagram_message}
