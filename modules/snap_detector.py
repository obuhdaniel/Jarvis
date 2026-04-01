import sounddevice as sd
import numpy as np
import time
from modules.config_loader import get as cfg

def start(event_queue):
    last_snap = 0

    def callback(indata, frames, time_info, status):
        nonlocal last_snap
        c = cfg()["triggers"]["snap"]
        if not c.get("enabled", True):
            return
        rms = float(np.sqrt(np.mean(indata**2)))
        now = time.time()
        cooldown = c.get("cooldown_ms", 800) / 1000
        if rms > c.get("threshold", 0.15) and (now - last_snap) > cooldown:
            last_snap = now
            event_queue.put({"type": "snap"})

    conf = cfg()["triggers"]["snap"]
    device = conf.get("device")
    
    # Check if device exists, otherwise try None (system default)
    if device and device != "default":
        try:
            sd.check_input_settings(device=device, channels=1, samplerate=44100)
        except Exception:
            print(f"[SnapDetector] Warning: Device '{device}' not found, using default")
            device = None
    else:
        device = None
    
    try:
        stream = sd.InputStream(
            samplerate=44100,
            channels=1,
            blocksize=512,
            callback=callback,
            device=device
        )
    except Exception as e:
        print(f"[SnapDetector] Error: Could not initialize audio input: {e}")
        print("[SnapDetector] Disabling snap detection.")
        return
    
    with stream:
        while True:
            sd.sleep(1000)
