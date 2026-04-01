# JARVIS Extensions Reference

Extension modules you can add to JARVIS without modifying core files. Each section is self-contained — implement only what the user asks for.

---

## 1. Double-snap for second profile

Detect two snaps within a time window and route to a different profile.

```python
# In snap_detector.py — replace the callback
_snap_times = []

def callback(indata, frames, time_info, status):
    global _snap_times
    c = cfg()["triggers"]["snap"]
    rms = float(np.sqrt(np.mean(indata**2)))
    now = time.time()
    cooldown = c.get("cooldown_ms", 800) / 1000

    if rms > c.get("threshold", 0.15):
        if not _snap_times or (now - _snap_times[-1]) > cooldown:
            _snap_times.append(now)
            _snap_times = _snap_times[-3:]  # keep last 3

            double_window = c.get("double_snap_window_ms", 600) / 1000
            if len(_snap_times) >= 2 and (_snap_times[-1] - _snap_times[-2]) < double_window:
                event_queue.put({"type": "snap", "count": 2})
                _snap_times = []
            else:
                # Delayed emit — wait to see if second snap follows
                def emit_single():
                    time.sleep(double_window)
                    if len(_snap_times) < 2 or (_snap_times[-1] - _snap_times[-2]) >= double_window:
                        event_queue.put({"type": "snap", "count": 1})
                threading.Thread(target=emit_single, daemon=True).start()
```

In config, add:
```json
"snap_profile": "code",
"double_snap_profile": "research"
```

In `handle_event` in `jarvis.py`, use `event.get("count", 1)` to route accordingly.

---

## 2. Profile cycling on snap

Each snap advances to the next profile in a rotation. Good if you have 3+ profiles.

```python
# jarvis.py — add at top
_profile_index = 0

def handle_event(event):
    global _profile_index
    ...
    if etype == "snap":
        cfg_data = config_loader.get()
        profiles = list(cfg_data["workspace_profiles"].keys())
        profile_name = profiles[_profile_index % len(profiles)]
        _profile_index += 1
        _launch_profile(profile_name, cfg_data["workspace_profiles"], cfg_data)
```

Add `"snap_behavior": "cycle"` to config to toggle this vs fixed profile.

---

## 3. System tray icon (pystray)

Puts JARVIS in the Windows taskbar tray with a right-click menu.

```bash
pip install pystray pillow
```

```python
# modules/tray_icon.py
import pystray
from PIL import Image, ImageDraw
import threading
from . import config_loader, voice_reply

def _make_icon():
    img = Image.new("RGB", (64, 64), color=(10, 10, 20))
    d = ImageDraw.Draw(img)
    d.ellipse([8, 8, 56, 56], fill=(0, 180, 255))
    d.text((20, 18), "J", fill=(255, 255, 255))
    return img

def start(event_queue):
    def reload_cfg(icon, item):
        event_queue.put({"type": "reload"})
    
    def quit_jarvis(icon, item):
        voice_reply.say("Shutting down. Goodbye.")
        icon.stop()
        import os; os._exit(0)

    menu = pystray.Menu(
        pystray.MenuItem("Reload Config", reload_cfg),
        pystray.MenuItem("Quit JARVIS", quit_jarvis),
    )
    icon = pystray.Icon("JARVIS", _make_icon(), "JARVIS", menu)
    threading.Thread(target=icon.run, daemon=True).start()
```

Add `tray_icon.start(event_queue)` call in `jarvis.py` main function.

---

## 4. ElevenLabs premium TTS

High-quality JARVIS voice. Requires API key (free tier = 10k chars/month).

```bash
pip install elevenlabs
```

```python
# In voice_reply.py — replace say() when elevenlabs is configured
from elevenlabs.client import ElevenLabs
from elevenlabs import play
import io

def say(text):
    tts = cfg().get("tts", {})
    if tts.get("engine") == "elevenlabs" and tts.get("elevenlabs_api_key"):
        def _speak():
            client = ElevenLabs(api_key=tts["elevenlabs_api_key"])
            audio = client.text_to_speech.convert(
                voice_id=tts["elevenlabs_voice_id"],
                text=text,
                model_id="eleven_turbo_v2"
            )
            play(audio)
        threading.Thread(target=_speak, daemon=True).start()
    else:
        # fallback to pyttsx3 (original implementation)
        ...
```

Good free ElevenLabs voices to try: "Adam", "Josh", "Arnold". Get voice IDs from their website.

---

## 5. Offline voice recognition (Vosk)

No internet needed. Lower accuracy than Google but works without connection.

```bash
pip install vosk
# Download model: https://alphacephei.com/vosk/models
# Recommend: vosk-model-small-en-us-0.15 (~40MB) for speed
```

```python
# modules/voice_listener_vosk.py
import sounddevice as sd
import queue as q
import json
from vosk import Model, KaldiRecognizer
from .config_loader import get as cfg

def start(event_queue):
    vc = cfg()["triggers"]["voice"]
    model_path = vc.get("vosk_model_path", "vosk-model-small-en-us-0.15")
    model = Model(model_path)
    rec = KaldiRecognizer(model, 16000)
    audio_q = q.Queue()
    wake = vc.get("wake_word", "jarvis").lower()

    def audio_cb(indata, frames, time_info, status):
        audio_q.put(bytes(indata))

    with sd.RawInputStream(samplerate=16000, blocksize=8000, dtype="int16",
                           channels=1, callback=audio_cb):
        while True:
            data = audio_q.get()
            if rec.AcceptWaveform(data):
                result = json.loads(rec.Result())
                text = result.get("text", "").lower()
                if wake in text:
                    command = text.replace(wake, "").strip()
                    event_queue.put({"type": "voice", "command": command})
```

Set `"engine": "vosk"` in config and point `vosk_model_path` at your downloaded model folder.

---

## 6. Auto-start on Windows login

Run this once to register JARVIS as a startup task (no admin needed for Task Scheduler basic trigger):

```python
# scripts/install_startup.py
import subprocess, sys, os

jarvis_path = os.path.abspath("jarvis.py")
python_path = sys.executable

task_xml = f"""<?xml version="1.0"?>
<Task xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <Triggers><LogonTrigger><Enabled>true</Enabled></LogonTrigger></Triggers>
  <Actions>
    <Exec>
      <Command>{python_path}</Command>
      <Arguments>{jarvis_path}</Arguments>
      <WorkingDirectory>{os.path.dirname(jarvis_path)}</WorkingDirectory>
    </Exec>
  </Actions>
  <Settings><Hidden>true</Hidden></Settings>
</Task>"""

with open("jarvis_task.xml", "w") as f:
    f.write(task_xml)

subprocess.run(["schtasks", "/Create", "/TN", "JARVIS", "/XML", "jarvis_task.xml", "/F"])
os.remove("jarvis_task.xml")
print("JARVIS registered as a startup task.")
```

Run: `python scripts/install_startup.py`
Remove: `schtasks /Delete /TN JARVIS /F`

---

## 7. Gesture detection via webcam (MediaPipe)

Advanced trigger — uses your webcam to detect a snap or pinch gesture.

```bash
pip install mediapipe opencv-python
```

This is a significant addition. Only implement if user explicitly requests it.
The core idea: MediaPipe Hands detects hand landmarks → calculate distance between thumb tip and middle finger tip → if distance < threshold and decreasing, it's a snap gesture → emit event.

Full implementation: create `modules/gesture_detector.py` following the same `start(event_queue)` pattern as other listeners.

---

## 8. App-already-running detection

Skip re-launching apps that are already open — just rearrange their existing windows.

Add to each app in config:
```json
"skip_if_running": true
```

In `window_manager.py`:
```python
import psutil

def is_running(process_name):
    for proc in psutil.process_iter(['name']):
        try:
            if process_name.lower() in proc.info['name'].lower():
                return True
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return False

# In launch_profile, before launch_app:
if app.get("skip_if_running") and is_running(app.get("process_name", "")):
    print(f"[JARVIS] {app['name']} already running, will rearrange.")
    proc = None  # don't launch
else:
    proc = launch_app(app)
```