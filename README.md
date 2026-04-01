# JARVIS — Windows Automation System

> "Good morning. All systems operational."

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

## Triggering JARVIS

| Method | How to use |
|--------|-----------|
| Finger snap | Snap near your mic |
| Voice | Say "JARVIS, code mode" (or any profile trigger word) |
| Hotkey | Press `Ctrl+Alt+J` |

## Workspace Profiles

Edit `jarvis_config.json` to add, remove, or modify profiles. No code changes needed.

| Profile | Voice commands | What it opens |
|---------|---------------|---------------|
| code | "code mode", "dev mode" | Chrome + VS Code + Terminal |
| research | "research mode" | Chrome wide + Notepad |
| focus | "focus mode" | VS Code full screen |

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

## Auto-start on login
```bash
python scripts/install_startup.py
```
Removes: `schtasks /Delete /TN JARVIS /F`

## Troubleshooting

- **Snaps not detected**: Run `--calibrate` and adjust `triggers.snap.threshold`
- **Wrong window arranged**: Make `window_title` more specific in the app config
- **Voice not recognised**: Check your mic is default input device
- **App not found**: Verify the `exe` path in config

## Project Structure
```
jarvis/
├── jarvis.py
├── jarvis_config.json
├── modules/
│   ├── config_loader.py
│   ├── snap_detector.py
│   ├── voice_listener.py
│   ├── hotkey_listener.py
│   ├── window_manager.py
│   └── voice_reply.py
├── scripts/
│   └── install_startup.py
├── voices_list.py
└── requirements.txt
```
