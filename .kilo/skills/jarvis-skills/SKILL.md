---
name: jarvis-windows-automation
description: >
  Full implementation skill for JARVIS — a lightweight, always-on Windows desktop automation
  system that responds to finger snaps, voice commands, or hotkeys to launch apps and arrange
  windows into custom layouts. Use this skill whenever the user wants to: build a voice/snap
  activated workspace launcher, automate window layouts on Windows, create a JARVIS-style
  assistant for their PC, configure which apps open and how windows are arranged, build a
  background process that listens for triggers, or extend/modify their existing JARVIS setup.
  Trigger this skill even if the user just says "add a new layout", "make JARVIS open X", 
  or "change my snap trigger". This skill covers the full stack: audio detection, speech
  recognition, window management, TTS voice response, and config-driven workspace profiles.
---

# JARVIS — Windows Automation Agent Skill

You are implementing a **config-driven, always-on JARVIS system** for Windows. The system is:
- **Lightweight**: runs as a background process, near-zero CPU when idle
- **Open/configurable**: users define apps, layouts, triggers in `jarvis_config.json` — no code changes needed
- **Modular**: each capability is its own module; extend without touching others
- **Agentic-friendly**: this SKILL.md is your full build guide — read it top to bottom before writing any code

---

## Architecture Overview

```
jarvis/
├── jarvis.py              ← Entry point. Thin orchestrator. Starts listeners, routes events.
├── jarvis_config.json     ← ALL user preferences live here. Never hardcode app paths.
├── modules/
│   ├── snap_detector.py   ← Audio: detects finger snaps via mic
│   ├── voice_listener.py  ← Speech-to-text: wake word + command recognition  
│   ├── hotkey_listener.py ← Keyboard fallback trigger
│   ├── window_manager.py  ← Launches apps, arranges windows into layout grids
│   ├── voice_reply.py     ← Text-to-speech JARVIS responses
│   └── config_loader.py   ← Reads, validates, hot-reloads jarvis_config.json
├── requirements.txt
└── README.md
```

**Process model**: `jarvis.py` spawns each listener as a **daemon thread**. Listeners emit events to a shared `queue.Queue`. The main loop pops events and dispatches to actions. This keeps the main thread responsive and memory flat.

---

## Step 1 — Read the config schema first

Before writing any module, read `references/config_schema.md` to understand the full JSON config structure. The config drives everything: which apps open, what layouts look like, which triggers are active, what JARVIS says.

→ **Read**: `references/config_schema.md`

---

## Step 2 — Build in this order

### 2a. `config_loader.py` (always first)

```python
# modules/config_loader.py
import json, os, threading
from pathlib import Path

CONFIG_PATH = Path(__file__).parent.parent / "jarvis_config.json"

_config = {}
_lock = threading.Lock()

def load():
    global _config
    with open(CONFIG_PATH) as f:
        with _lock:
            _config = json.load(f)
    return _config

def get():
    with _lock:
        return _config

def hot_reload():
    """Call this to reload config without restarting JARVIS."""
    load()
    print("[JARVIS] Config reloaded.")
```

### 2b. `snap_detector.py`

Detects finger snaps from the default microphone using peak amplitude + timing heuristics. No ML required for basic use; upgrade path to YAMNet is in `references/advanced_snap.md`.

**Algorithm**:
1. Stream audio at 44100Hz, mono, 512-sample chunks (~11ms each)
2. Compute RMS of each chunk
3. Snap = RMS crosses `snap_threshold` AND the spike resolves within `snap_duration_ms`
4. Debounce: ignore subsequent snaps within `snap_cooldown_ms`

```python
# modules/snap_detector.py
import sounddevice as sd
import numpy as np
import time
from .config_loader import get as cfg

def start(event_queue):
    """Runs forever in a daemon thread. Puts 'snap' events on queue."""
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
    with sd.InputStream(
        samplerate=44100,
        channels=1,
        blocksize=512,
        callback=callback,
        device=conf.get("device", None)   # None = system default mic
    ):
        while True:
            sd.sleep(1000)
```

**Calibrating the threshold**: If snaps aren't detected, lower `snap.threshold` in config (try 0.08). If false positives trigger, raise it (try 0.25). The user can also run `python -m jarvis --calibrate` which prints live RMS values.

### 2c. `voice_listener.py`

Wake-word + command recognition using `speech_recognition` with Google Web Speech API (free, no key needed for light use) or offline Vosk (see `references/offline_voice.md`).

```python
# modules/voice_listener.py
import speech_recognition as sr
import threading
from .config_loader import get as cfg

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
```

### 2d. `hotkey_listener.py`

Keyboard fallback. Uses `keyboard` library (works system-wide on Windows without admin for most keys).

```python
# modules/hotkey_listener.py
import keyboard
from .config_loader import get as cfg

def start(event_queue):
    def fire():
        hk = cfg()["triggers"]["hotkey"]
        profiles = cfg()["workspace_profiles"]
        default = cfg().get("default_profile", list(profiles.keys())[0])
        event_queue.put({"type": "hotkey", "profile": default})

    hk_cfg = cfg()["triggers"]["hotkey"]
    if hk_cfg.get("enabled", True):
        keyboard.add_hotkey(hk_cfg.get("key_combo", "ctrl+alt+j"), fire)
    keyboard.wait()   # blocks — run in daemon thread
```

### 2e. `window_manager.py`

The heart of the system. Reads a workspace profile from config, launches each app, waits for its window to appear, then moves/resizes it to the specified grid position.

→ **Read `references/window_manager_deep.md`** before implementing this module. It contains:
- The full `MoveWindow` + `EnumWindows` pattern
- How to handle apps that take time to spawn (retry loop with timeout)
- How to detect multi-monitor setups and use the correct screen dimensions
- How to match windows by title substring, process name, or class name
- The layout grid system (fractional coordinates like `[0, 0, 0.5, 1.0]` = left half)

### 2f. `voice_reply.py`

JARVIS speaks back. Tries ElevenLabs first (if API key in config), falls back to `pyttsx3` (offline).

```python
# modules/voice_reply.py
import pyttsx3, threading
from .config_loader import get as cfg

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
    """Non-blocking TTS. Speaks in a background thread."""
    def _speak():
        with _lock:
            e = _get_engine()
            e.say(text)
            e.runAndWait()
    threading.Thread(target=_speak, daemon=True).start()
```

### 2g. `jarvis.py` — the orchestrator

```python
# jarvis.py
import queue, threading, time, sys
from modules import config_loader, snap_detector, voice_listener, hotkey_listener
from modules import window_manager, voice_reply

def main():
    config_loader.load()
    cfg = config_loader.get()
    
    event_queue = queue.Queue()
    voice_reply.say(cfg.get("startup_message", "JARVIS online."))

    # Start all listener threads
    threads = [
        threading.Thread(target=snap_detector.start, args=(event_queue,), daemon=True),
        threading.Thread(target=voice_listener.start, args=(event_queue,), daemon=True),
        threading.Thread(target=hotkey_listener.start, args=(event_queue,), daemon=True),
    ]
    for t in threads:
        t.start()

    print("[JARVIS] All systems online. Waiting for trigger...")

    # Main event loop — lightweight, sleeps when idle
    while True:
        try:
            event = event_queue.get(timeout=1.0)
            handle_event(event)
        except queue.Empty:
            pass   # nothing happened, loop back
        except KeyboardInterrupt:
            voice_reply.say("JARVIS offline.")
            sys.exit(0)

def handle_event(event):
    cfg = config_loader.get()
    profiles = cfg.get("workspace_profiles", {})
    
    etype = event.get("type")
    
    if etype == "snap":
        # Snap cycles through profiles OR always uses default
        profile_name = cfg.get("snap_profile", cfg.get("default_profile"))
        _launch_profile(profile_name, profiles, cfg)

    elif etype == "voice":
        command = event.get("command", "").lower()
        matched = False
        for profile_name, profile in profiles.items():
            triggers = [t.lower() for t in profile.get("voice_triggers", [])]
            if any(t in command for t in triggers):
                _launch_profile(profile_name, profiles, cfg)
                matched = True
                break
        if not matched:
            voice_reply.say("I didn't recognise that workspace command.")

    elif etype == "hotkey":
        profile_name = event.get("profile", cfg.get("default_profile"))
        _launch_profile(profile_name, profiles, cfg)

    elif etype == "reload":
        config_loader.hot_reload()
        voice_reply.say("Configuration reloaded.")

def _launch_profile(name, profiles, cfg):
    if name not in profiles:
        voice_reply.say(f"No profile named {name}.")
        return
    profile = profiles[name]
    message = profile.get("launch_message", f"Launching {name} workspace.")
    voice_reply.say(message)
    window_manager.launch_profile(profile)

if __name__ == "__main__":
    main()
```

---

## Step 3 — Generate `jarvis_config.json`

After building the modules, generate a starter config for the user. Ask them:
1. What apps do they want in each workspace? (paths or just names if on PATH)
2. How many monitors? What resolution?
3. Which triggers do they want active? (snap / voice / hotkey / all)
4. Do they want JARVIS to speak? Which voice style?

Then produce a config using the schema in `references/config_schema.md`. Always generate a working default with at least two profiles (e.g., "code" and "research").

---

## Step 4 — Generate `requirements.txt` and `README.md`

→ See `references/requirements_and_readme.md` for exact content to generate.

---

## Step 5 — Calibration helper

Add a `--calibrate` CLI mode to `jarvis.py`:

```python
if "--calibrate" in sys.argv:
    print("Calibration mode: make sounds near your mic. Press Ctrl+C to stop.")
    import sounddevice as sd, numpy as np
    def cb(indata, *_):
        rms = float(np.sqrt(np.mean(indata**2)))
        bar = "█" * int(rms * 200)
        print(f"\rRMS: {rms:.4f}  {bar:<40}", end="")
    with sd.InputStream(channels=1, samplerate=44100, blocksize=512, callback=cb):
        sd.sleep(30_000)
    sys.exit(0)
```

---

## Extension Points

When the user asks to extend JARVIS, consult `references/extensions.md`. It covers:
- **Double-snap** for a second profile
- **Gesture detection** via webcam (MediaPipe)
- **System tray icon** (pystray) so JARVIS lives in the taskbar
- **ElevenLabs TTS** integration for premium voice quality
- **Offline voice** (Vosk) — no internet needed
- **Profile cycling** — each snap rotates through profiles
- **Auto-start on login** via Windows Task Scheduler command

---

## Checklist before handing off to user

- [ ] All 7 files created: `jarvis.py`, 5 modules, `jarvis_config.json`
- [ ] `requirements.txt` generated
- [ ] `README.md` with install + run instructions
- [ ] Config has at least 2 workspace profiles
- [ ] User's actual app paths are in the config (not placeholders)
- [ ] Snap threshold is set appropriately (default 0.15, note calibration command)
- [ ] Voice wake word matches user's preference
- [ ] JARVIS startup message is personalised