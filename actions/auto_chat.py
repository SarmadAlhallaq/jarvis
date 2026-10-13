from core import auto_chat as chat


def auto_chat(parameters=None, player=None, **kwargs):
    p = parameters or {}
    if p.get('action') in {'inspect', 'status'}:
        import json
        return json.dumps({'open_conversations': chat.inspect_open(), 'worker': chat.status()}, ensure_ascii=False)
    if p.get('action') == 'stop':
        return chat.stop()
    if p.get('action') != 'start':
        return 'Specify start or stop.'
    recipient = str(p.get('recipient', '')).strip().lstrip('@')
    purpose = str(p.get('purpose', '')).strip()
    if not purpose:
        return 'AUTO_CHAT_NOT_STARTED: Ask for the exact recipient and purpose/boundaries before enabling automatic replies.'
    try:
        result = chat.start(str(p.get('platform') or 'auto').casefold(), recipient, purpose)
        if player:
            player.write_log('SYS: ' + result)
        return result
    except Exception as exc:
        return 'AUTO_CHAT_NOT_STARTED: ' + str(exc)


TOOL = {'name': 'auto_chat', 'description': 'Explicitly enable or stop automatic text replies in ONE currently open Instagram or WhatsApp conversation. Owner must name recipient and authorize purpose. Confirms identity and sender-labelled incoming messages before starting; otherwise refuses honestly. Does not start calls or speak call audio. No automatic replies merely from ordinary reply watches. Introduces itself as an AI assistant. Switching conversation stops it; no arbitrary tools or personal account data available to reply generator.',
    'parameters': {'type': 'OBJECT', 'properties': {
        'action': {'type': 'STRING', 'description': 'inspect (read selected conversation, never sends) | status (verify active worker) | start | stop'},
        'platform': {'type': 'STRING', 'description': 'auto (default: inspect actual selected chat) | instagram | whatsapp. Never guess a platform for an already open chat.'},
        'recipient': {'type': 'STRING', 'description': 'Exact Instagram username or exact WhatsApp conversation heading.'},
        'purpose': {'type': 'STRING', 'description': 'Owner-authorized topic and boundaries; required for start.'}}, 'required': ['action']}, 'handler': auto_chat}
