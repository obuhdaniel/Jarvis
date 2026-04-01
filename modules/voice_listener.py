import speech_recognition as sr
import threading
from modules.config_loader import get as cfg

def start(event_queue):
    r = sr.Recognizer()
    mic = sr.Microphone()

    with mic as source:
        r.adjust_for_ambient_noise(source, duration=1)

    def listen_loop():
        while True:
            vc = cfg()["triggers"]["voice"]
            if not vc.get("enabled", True):
                threading.Event().wait(2)
                continue
            try:
                with mic as source:
                    audio = r.listen(source, timeout=5, phrase_time_limit=4)
                text = r.recognize_google(audio).lower()
                wake = vc.get("wake_word", "jarvis").lower()
                if wake in text:
                    command = text.replace(wake, "").strip()
                    event_queue.put({"type": "voice", "command": command})
            except sr.WaitTimeoutError:
                pass
            except sr.UnknownValueError:
                pass
            except Exception as e:
                print(f"[Voice] Error: {e}")

    t = threading.Thread(target=listen_loop, daemon=True)
    t.start()
