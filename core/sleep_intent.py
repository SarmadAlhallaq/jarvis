import re


def assistant_sleep(text):
    value = re.sub(r'[^\w\s]', ' ', str(text).casefold())
    value = re.sub(r'\b(hey|jarvis|please)\b|جارفس|جارفيس', ' ', value)
    value = ' '.join(value.split())
    return value in {'sleep', 'go to sleep', 'sleep now', 'go to sleep now', 'stand down', 'نام', 'روح نام', 'نام هلا'}


def explicit_device(text):
    return bool(re.search(r'\b(pc|computer|laptop|laptob|device)\b|الكمبيوتر|اللابتوب|الجهاز|كمبيوتري|جهازي', str(text), re.I))
