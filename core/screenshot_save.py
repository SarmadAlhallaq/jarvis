from pathlib import Path
from datetime import datetime
from PIL import ImageGrab, Image

SCREENSHOTS = Path(__file__).resolve().parents[1] / 'screenshots'


def save_screenshot(requested=None):
    SCREENSHOTS.mkdir(parents=True, exist_ok=True)
    # Default to the real installation folder instead of a guessed user path.
    path = SCREENSHOTS / ('Jarvis_' + datetime.now().strftime('%Y-%m-%d_%H-%M-%S_%f') + '.png')
    if requested:
        candidate = Path(str(requested)).expanduser()
        if candidate.is_absolute() and candidate.parent.is_dir() and candidate.suffix.lower()=='.png':
            path = candidate
    if path.exists():
        return 'Screenshot not saved: the requested file already exists. Choose a new filename.'
    try:
        capture = ImageGrab.grab(all_screens=True)
        capture.save(path, format='PNG')
        with Image.open(path) as image:
            image.verify()
        return f'Screenshot saved: {path}'
    except Exception as exc:
        return f'Screenshot failed: {exc}. No successful capture confirmed.'
