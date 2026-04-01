# JARVIS Config Schema Reference

This file documents every field in `jarvis_config.json`. The config is the **single source of truth** — no app paths, layouts, or preferences should ever be hardcoded in Python modules.

---

## Full annotated schema

```jsonc
{
  // ─── Identity ──────────────────────────────────────────────────────
  "jarvis_name": "JARVIS",               // Used in TTS responses
  "startup_message": "JARVIS online. All systems operational.",
  "default_profile": "code",             // Profile activated by snap or hotkey

  // ─── Triggers ──────────────────────────────────────────────────────
  "triggers": {

    "snap": {
      "enabled": true,
      "threshold": 0.15,          // RMS amplitude 0.0–1.0. Lower = more sensitive.
                                  // Run `python jarvis.py --calibrate` to tune this.
      "cooldown_ms": 800,         // Min ms between detected snaps (debounce)
      "snap_duration_ms": 150,    // Max ms a snap transient can last
      "device": null              // null = system default mic. Use device index (int)
                                  // or name substring (string) to select a specific mic.
                                  // Run `python -m sounddevice` to list devices.
    },

    "voice": {
      "enabled": true,
      "wake_word": "jarvis",      // Say this before your command
      "engine": "google",         // "google" (online, free) | "vosk" (offline)
                                  // For vosk, see references/offline_voice.md
      "vosk_model_path": null,    // Path to vosk model folder if engine = "vosk"
      "language": "en-US",        // BCP-47 language tag for Google engine
      "timeout_s": 5,             // Seconds to wait for speech after wake word
      "phrase_limit_s": 4         // Max seconds per command phrase
    },

    "hotkey": {
      "enabled": true,
      "key_combo": "ctrl+alt+j",  // Any combo keyboard library supports
      "profile": null             // null = use default_profile. Or set profile name.
    }
  },

  // ─── TTS Voice ─────────────────────────────────────────────────────
  "tts": {
    "engine": "pyttsx3",          // "pyttsx3" (offline) | "elevenlabs" (premium)
    "rate": 165,                  // Words per minute (pyttsx3 only)
    "volume": 0.95,               // 0.0–1.0 (pyttsx3 only)
    "voice_index": 0,             // Index into pyttsx3 voice list (0 = first available)
                                  // Run voices_list.py to see options
    "elevenlabs_api_key": null,   // Your ElevenLabs API key (leave null for pyttsx3)
    "elevenlabs_voice_id": null   // ElevenLabs voice ID string
  },

  // ─── Display ───────────────────────────────────────────────────────
  "display": {
    "monitor": 0,                 // Which monitor to use (0 = primary)
                                  // JARVIS auto-detects resolution from this monitor.
                                  // Override with explicit width/height below if needed.
    "width_override": null,       // null = auto-detect. Or set int e.g. 1920
    "height_override": null,      // null = auto-detect. Or set int e.g. 1080
    "taskbar_height": 48          // px to subtract from bottom so windows don't hide behind taskbar
  },

  // ─── Workspace Profiles ────────────────────────────────────────────
  // Each profile = a named set of apps + their window positions.
  // Add as many profiles as you like. Activate by voice_triggers, snap, or hotkey.

  "workspace_profiles": {

    "code": {
      "launch_message": "Initializing your coding environment.",
      "voice_triggers": ["code mode", "coding", "dev mode", "development"],

      "apps": [

        {
          "name": "Chrome",
          // Executable path. Use env vars like %LOCALAPPDATA%, %PROGRAMFILES%.
          // Or just the exe name if it's on PATH (e.g. "code" for VS Code).
          "exe": "%PROGRAMFILES%\\Google\\Chrome\\Application\\chrome.exe",
          "args": [],             // CLI arguments. e.g. ["--new-window", "https://github.com"]
          "window_title": "Chrome",       // Substring to match the window title
          "process_name": "chrome.exe",   // Process name fallback for window finding
          "wait_s": 3,            // Seconds to wait after launch before arranging
          "layout": [0.0, 0.0, 0.5, 1.0] // [left%, top%, width%, height%] — all 0.0–1.0
                                          // This puts Chrome on the left 50% of screen
        },

        {
          "name": "VS Code",
          "exe": "%LOCALAPPDATA%\\Programs\\Microsoft VS Code\\Code.exe",
          "args": [],
          "window_title": "Visual Studio Code",
          "process_name": "Code.exe",
          "wait_s": 4,
          "layout": [0.5, 0.0, 0.5, 0.5]  // Top-right quarter
        },

        {
          "name": "AntiGravity",
          "exe": "C:\\Users\\YOU\\AppData\\Local\\AntiGravity\\antigravity.exe",
          "args": [],
          "window_title": "AntiGravity",
          "process_name": "antigravity.exe",
          "wait_s": 3,
          "layout": [0.5, 0.5, 0.5, 0.5]  // Bottom-right quarter
        }
      ]
    },

    "research": {
      "launch_message": "Research mode activated.",
      "voice_triggers": ["research mode", "research", "browser mode"],

      "apps": [
        {
          "name": "Chrome - Main",
          "exe": "%PROGRAMFILES%\\Google\\Chrome\\Application\\chrome.exe",
          "args": ["--new-window"],
          "window_title": "Chrome",
          "process_name": "chrome.exe",
          "wait_s": 3,
          "layout": [0.0, 0.0, 0.65, 1.0]   // Left 65%
        },
        {
          "name": "Notepad",
          "exe": "notepad.exe",
          "args": [],
          "window_title": "Notepad",
          "process_name": "notepad.exe",
          "wait_s": 1,
          "layout": [0.65, 0.0, 0.35, 1.0]  // Right 35%
        }
      ]
    },

    "focus": {
      "launch_message": "Focus mode. Minimizing distractions.",
      "voice_triggers": ["focus mode", "focus", "zen mode"],

      "apps": [
        {
          "name": "VS Code",
          "exe": "%LOCALAPPDATA%\\Programs\\Microsoft VS Code\\Code.exe",
          "args": [],
          "window_title": "Visual Studio Code",
          "process_name": "Code.exe",
          "wait_s": 4,
          "layout": [0.0, 0.0, 1.0, 1.0]   // Full screen
        }
      ]
    }
  }
}
```

---

## Layout grid quick reference

The `layout` array is `[left, top, width, height]` as **fractions of screen size** (0.0 to 1.0).

| Layout name       | Array                      | Description                    |
|-------------------|----------------------------|--------------------------------|
| Full screen       | `[0.0, 0.0, 1.0, 1.0]`    | Takes up entire monitor        |
| Left half         | `[0.0, 0.0, 0.5, 1.0]`    | Left 50%                       |
| Right half        | `[0.5, 0.0, 0.5, 1.0]`    | Right 50%                      |
| Top-left quarter  | `[0.0, 0.0, 0.5, 0.5]`    | Top-left                       |
| Top-right quarter | `[0.5, 0.0, 0.5, 0.5]`    | Top-right                      |
| Bottom-left       | `[0.0, 0.5, 0.5, 0.5]`    | Bottom-left                    |
| Bottom-right      | `[0.5, 0.5, 0.5, 0.5]`    | Bottom-right                   |
| Left 65%          | `[0.0, 0.0, 0.65, 1.0]`   | Wider main pane                |
| Right 35%         | `[0.65, 0.0, 0.35, 1.0]`  | Narrow side pane               |
| Top strip         | `[0.0, 0.0, 1.0, 0.4]`    | Top 40% full width             |
| Bottom strip      | `[0.0, 0.4, 1.0, 0.6]`    | Bottom 60% full width          |
| Centre 60%        | `[0.2, 0.1, 0.6, 0.8]`    | Centred with margins           |

---

## Finding exe paths

Common shortcuts:
- `%PROGRAMFILES%` → `C:\Program Files`
- `%LOCALAPPDATA%` → `C:\Users\YOU\AppData\Local`
- `%APPDATA%` → `C:\Users\YOU\AppData\Roaming`
- Apps on PATH (node, python, code, etc.) can just use their name: `"exe": "code"`

To find an unknown path: right-click app shortcut → Properties → Target field.

---

## Supported exe variable expansion

`window_manager.py` must call `os.path.expandvars(exe)` on every exe path before launching. This handles `%PROGRAMFILES%` etc. automatically.