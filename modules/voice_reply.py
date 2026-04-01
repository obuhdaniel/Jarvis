import pyttsx3
import threading
from modules.config_loader import get as cfg

_engine = None
_lock = threading.Lock()

def _get_engine():
    global _engine
    if _engine is None:
        _engine = pyttsx3.init()
        tts = cfg().get("tts", {})
        _engine.setProperty("rate", tts.get("rate", 165))
        _engine.setProperty("volume", tts.get("volume", 0.95))
        voices = _engine.getProperty("voices")
        voice_idx = tts.get("voice_index", 0)
        if voices and voice_idx < len(voices):
            _engine.setProperty("voice", voices[voice_idx].id)
    return _engine

def say(text):
    def _speak():
        with _lock:
            e = _get_engine()
            e.say(text)
            e.runAndWait()
    threading.Thread(target=_speak, daemon=True).start()
