# Requirements & README Reference

When the agent reaches Step 4 of SKILL.md, generate these two files exactly as shown (substituting real user values where indicated).

---

## `requirements.txt`

```
# JARVIS — Windows Automation System
# Install with: pip install -r requirements.txt

# Core audio (snap detection + offline voice)
sounddevice>=0.4.6
numpy>=1.24.0

# Speech recognition
SpeechRecognition>=3.10.0

# Windows window management
pywin32>=306

# Keyboard hotkeys
keyboard>=0.13.5

# Offline TTS
pyttsx3>=2.90

# Optional — process name matching for window finding
psutil>=5.9.0

# Optional — system tray icon (add if using tray extension)
# pystray>=0.19.4
# pillow>=10.0.0

# Optional — offline voice (add if using Vosk)
# vosk>=0.3.45

# Optional — premium TTS (add if using ElevenLabs)
# elevenlabs>=1.0.0

# Optional — gesture detection (add if using webcam trigger)
# mediapipe>=0.10.0
# opencv-python>=4.8.0
```

---

## `README.md`

Generate this file substituting `[USER_NAME]`, `[SCREEN_RES]`, and profile details from the user's actual config.

```markdown
# JARVIS — Windows Automation System

> *"Good morning. All systems operational."*

JARVIS is a lightweight, always-on Windows assistant that launches and arranges your workspace with a finger snap, voice command, or keyboard shortcut.

## Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Calibrate your microphone (first time only)
```bash
python jarvis.py --calibrate
```
Snap near your mic and watch the RMS value. Set `triggers.snap.threshold` in `jarvis_config.json` to ~70% of your snap's peak value.

### 3. Run JARVIS
```bash
python jarvis.py
```

JARVIS will announce it's online and listen for triggers. Leave it running in the background — it uses ~0% CPU when idle.

---

## Triggering JARVIS

| Method | How to use |
|--------|-----------|
| **Finger snap** | Snap near your mic |
| **Voice** | Say *"JARVIS, code mode"* (or any profile trigger word) |
| **Hotkey** | Press `Ctrl+Alt+J` |

---

## Workspace Profiles

Edit `jarvis_config.json` to add, remove, or modify profiles. No code changes needed.

| Profile | Voice commands | What it opens |
|---------|---------------|---------------|
| `code` | "code mode", "dev mode" | Chrome (left) + VS Code (top-right) + AntiGravity (bottom-right) |
| `research` | "research mode" | Chrome wide (left 65%) + Notepad (right 35%) |
| `focus` | "focus mode" | VS Code full screen |

---

## Adding a new workspace

Open `jarvis_config.json` and add an entry to `workspace_profiles`:

```json
"my_workspace": {
  "launch_message": "Launching my custom workspace.",
  "voice_triggers": ["my workspace", "custom mode"],
  "apps": [
    {
      "name": "My App",
      "exe": "C:\\Path\\To\\MyApp.exe",
      "args": [],
      "window_title": "My App",
      "process_name": "myapp.exe",
      "wait_s": 2,
      "layout": [0.0, 0.0, 0.5, 1.0]
    }
  ]
}
```

Layout is `[left, top, width, height]` as fractions of screen size (0.0 – 1.0).

---

## Auto-start on login

```bash
python scripts/install_startup.py
```

Removes: `schtasks /Delete /TN JARVIS /F`

---

## Config reference

See inline comments in `jarvis_config.json` or the full schema in `references/config_schema.md`.

---

## Troubleshooting

**Snaps not detected**: Run `--calibrate` and adjust `triggers.snap.threshold`

**Wrong window arranged**: Make `window_title` more specific in the app config

**Voice not recognised**: Check your mic is default input device. Try `"engine": "vosk"` for offline use.

**App not found**: Verify the `exe` path in config. Expand env vars manually to check.

---

## Project structure

```
jarvis/
├── jarvis.py              # Entry point
├── jarvis_config.json     # All your settings
├── modules/
│   ├── snap_detector.py
│   ├── voice_listener.py
│   ├── hotkey_listener.py
│   ├── window_manager.py
│   ├── voice_reply.py
│   └── config_loader.py
├── scripts/
│   └── install_startup.py
└── requirements.txt
```
```

---

## voices_list.py helper script

Generate this optional helper so users can find their voice_index:

```python
# voices_list.py — run once to see available TTS voices
import pyttsx3
engine = pyttsx3.init()
voices = engine.getProperty("voices")
for i, v in enumerate(voices):
    print(f"[{i}] {v.name} — {v.id}")
    engine.setProperty("voice", v.id)
    engine.say(f"Hello. I am voice number {i}.")
    engine.runAndWait()
```