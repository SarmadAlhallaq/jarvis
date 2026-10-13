"""Optional call output; the primary headset output always remains audible."""
import sounddevice as sd
from core import audio_devices


class CallAudio:
    def __init__(self, rate, channels, blocksize):
        self.rate, self.channels, self.blocksize = rate, channels, blocksize
        self.enabled = False
        self.stream = None

    def enable(self):
        devices = sd.query_devices()
        candidates = [d['name'] for d in devices
                      if d['max_output_channels'] and 'CABLE' in d['name']]
        if not candidates:
            raise RuntimeError('VB-CABLE playback device is unavailable')
        name = max(candidates, key=len)
        dev = audio_devices.resolve(name, 'output')
        if dev is None:
            raise RuntimeError('VB-CABLE could not be resolved')
        self.stream = sd.RawOutputStream(samplerate=self.rate,
            channels=self.channels, dtype='int16', blocksize=self.blocksize,
            device=dev)
        self.stream.start()
        self.enabled = True

    def close(self):
        self.enabled = False
        if self.stream is not None:
            self.stream.stop()
            self.stream.close()
            self.stream = None

    def write(self, data):
        if self.enabled and self.stream is not None:
            self.stream.write(data)
