"""Temporary speaker loopback input for a voice call; never writes recordings."""
import audioop
import numpy as np
import pyaudiowpatch as pa


class CallCapture:
    def __init__(self, speaker_name, send_rate, deliver, blocked):
        self.audio = pa.PyAudio()
        self.stream = None
        self.active = False
        self.error = None
        self.state = None
        try:
            devices = list(self.audio.get_loopback_device_info_generator())
            matches = [d for d in devices if speaker_name and
                       speaker_name.lower() in d['name'].lower() and
                       'cable' not in d['name'].lower()]
            if len(matches) != 1:
                raise RuntimeError('Select one physical speaker/headset in Jarvis settings; its loopback must be available.')
            device = matches[0]
            self.name = device['name']
            rate = int(device['defaultSampleRate'])
            channels = int(device['maxInputChannels'])
            def receive(data, frames, timing, status):
                try:
                    if not self.active or blocked():
                        self.state = None
                        return (None, pa.paContinue)
                    samples = np.frombuffer(data, dtype='<i2').reshape(-1, channels)
                    mono = np.rint(samples.astype(np.float32).mean(axis=1)).astype('<i2').tobytes()
                    pcm, self.state = audioop.ratecv(mono, 2, 1, rate, send_rate, self.state)
                    deliver(pcm)
                    return (None, pa.paContinue)
                except Exception as exc:
                    self.error = str(exc)
                    self.active = False
                    return (None, pa.paAbort)
            self.stream = self.audio.open(format=pa.paInt16, channels=channels,
                rate=rate, input=True, input_device_index=int(device['index']),
                frames_per_buffer=max(256, rate // 50), stream_callback=receive,
                start=False)
            self.active = True
            self.stream.start_stream()
        except Exception:
            self.close()
            raise

    def close(self):
        self.active = False
        if self.stream is not None:
            try:
                self.stream.stop_stream()
            finally:
                self.stream.close()
                self.stream = None
        if self.audio is not None:
            self.audio.terminate()
            self.audio = None


def classify_call(labels):
    labels = {' '.join(x.lower().split()) for x in labels}
    for phrase in ('no answer', 'did not answer', "didn't answer", 'call declined', 'declined', 'busy', 'call ended', 'connection lost'):
        if phrase in labels:
            return phrase
    controls = bool(labels & {'end call', 'leave call', 'hang up', 'cancel call', 'leave'})
    import re
    if controls and (labels & {'connected', 'call connected'} or
                     any(re.fullmatch(r'\d{1,2}:\d{2}(?::\d{2})?', x) for x in labels)):
        return 'connected'
    return 'active' if controls else 'unknown'


def call_visible():
    """Read only Chrome call controls; absence/unknown is distinct from active."""
    from pywinauto import Desktop
    from core.instagram_desktop import ordinary_chrome_process
    from core import instagram_desktop
    windows = [w for w in Desktop(backend='uia').windows(class_name='Chrome_WidgetWin_1')
               if w.is_visible() and ordinary_chrome_process(w.process_id())
               and w.handle == instagram_desktop.CURRENT_CALL_WINDOW]
    for window in windows:
        if 'instagram' not in window.window_text().lower():
            continue
        labels = [item.window_text() for item in window.descendants()
                  if item.is_visible() and item.element_info.control_type in {'Button', 'Text', 'Header'}]
        return classify_call(labels)
    return 'unknown'
