"""Local Arabic wake-phrase recognition; microphone audio never uploaded."""
from pathlib import Path
import queue
import re
import threading
import time
import numpy as np

MODEL = Path(__file__).resolve().parents[1] / 'models' / 'whisper-tiny'


def matches(text):
    text = re.sub(r'[\u064b-\u065f\u0640]', '', text).strip()
    return bool(re.search(r'(?:مرحبا|مرحباً|اهلا|أهلا)\s+(?:يا\s+)?(?:جارفيس|جارفس|جارفيز|جارفز)', text))


class ArabicWake:
    def __init__(self, callback, logger):
        self.callback, self.logger = callback, logger
        self.queue = queue.Queue(maxsize=60)
        self.ready = False
        self._generation = 0
        self._blocked_until = 0.0
        threading.Thread(target=self.run, daemon=True, name='ArabicWake').start()

    def suspend(self, seconds=1.5):
        self._generation += 1
        self._blocked_until = time.monotonic() + seconds
        while not self.queue.empty():
            try:
                self.queue.get_nowait()
            except queue.Empty:
                break
        self.queue.put_nowait((self._generation, None))

    def feed(self, pcm):
        if not self.ready or time.monotonic() < self._blocked_until:
            return
        try:
            self.queue.put_nowait((self._generation, np.asarray(pcm, dtype=np.int16).reshape(-1).copy()))
        except queue.Full:
            pass

    def run(self):
        try:
            from faster_whisper import WhisperModel
            model = WhisperModel(str(MODEL), device='cpu', compute_type='int8', cpu_threads=2, local_files_only=True)
            self.ready = True
            self.logger('Arabic wake ready: مرحبا جارفيس (local recognition).')
        except Exception as exc:
            self.logger('Arabic wake unavailable: ' + str(exc))
            return
        frames, silence = [], 0
        current_generation = self._generation
        while True:
            generation, pcm = self.queue.get()
            if generation != current_generation:
                frames, silence = [], 0
                current_generation = generation
            if pcm is None or generation != self._generation or time.monotonic() < self._blocked_until:
                continue
            voiced = np.sqrt(np.mean((pcm.astype(np.float32) / 32768) ** 2)) >= .008
            if voiced:
                frames.append(pcm)
                silence = 0
            elif frames:
                frames.append(pcm)
                silence += len(pcm)
            size = sum(len(f) for f in frames)
            if size and (silence >= 4800 or size >= 64000):
                audio = np.concatenate(frames).astype(np.float32) / 32768
                frames, silence = [], 0
                if len(audio) < 6400:
                    continue
                try:
                    segments, _ = model.transcribe(audio, language='ar', beam_size=1,
                        condition_on_previous_text=False, vad_filter=False)
                    text = ' '.join(s.text for s in segments if s.no_speech_prob < .6)
                    if matches(text) and generation == self._generation and time.monotonic() >= self._blocked_until:
                        self.callback()
                except Exception as exc:
                    self.logger('Arabic wake recognition error: ' + str(exc))
