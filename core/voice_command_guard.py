"""Require evidence of a matching local command before consequential tools."""
import re

RULES = {
    'weather_report': r'\b(weather|forecast|temperature|rain|raining|wind|humidity|sunrise|sunset)\b|طقس|الجو|حرارة|مطر|رياح|رطوبة|شروق|غروب',
    'auto_chat': r'\b(chat|conversation|reply|stop|talk|start|begin)\b|محادثة|محادثه|احكي|يحكي|رد|وقف|تلقائي|ابدأ|ابدا|إبدأ|بلش|بلّش',
    'instagram_call': r'\b(call|phone|ring)\b|اتصل|احكي مع|رن|كلم',
    'instagram_message': r'\b(message|send|reply|watch|monitor|stop)\b|ابعث|ابعت|ارسل|أرسل|رسالة|رد|راقب|بلغني|خبرني|وقف',
    'send_message': r'\b(message|send|reply)\b|ابعث|ابعت|ارسل|أرسل|رسالة|رد',
    'chrome_tabs': r'\b(close|shut|list|show|tabs)\b|سكر|سكّر|اغلق|أغلق|اقفل|تبويبات|التابات|اعرض|ورجيني',
    'install_app': r'\b(install|download)\b|ثبت|ثبّت|نزل|نزّل|حمل|حمّل',
    'uninstall_app': r'\b(uninstall|remove|delete)\b|احذف|امسح|شيل|أزل',
    'end_task': r'\b(end|kill|stop|close|terminate)\b|سكر|سكّر|اغلق|أغلق|وقف|انهي|أنهي',
    'self_update': r'\b(add|fix|repair|update|change|implement)\b|ضيف|أضف|صلح|صلّح|عدل|عدّل|حدث|حدّث',
}


def check(name, args, text, age):
    if name == 'auto_chat' and args.get('action') in {'inspect', 'status'}:
        return None  # Read-only inspection must not require a sending command.
    rule = RULES.get(name)
    if name == 'browser_control' and str(args.get('action', '')).startswith('close'):
        rule = RULES['chrome_tabs']
    if name == 'computer_settings' and args.get('action') in {'close_app', 'close_window', 'end_task'}:
        rule = RULES['end_task']
    if name == 'desktop_interact' and args.get('action') != 'inspect':
        rule = r'\b(click|type|press|scroll|write|enter|select|open|close)\b|اضغط|اكبس|انقر|اكتب|افتح|سكر|سكّر|اختار|انزل|اطلع'
    if rule is None:
        return None
    if not text or age > 120:
        return 'No recent local command transcript is available for this action.'
    if not re.search(rule, text.casefold()):
        return 'The captured words do not clearly request this action: ' + repr(text)
    return None
