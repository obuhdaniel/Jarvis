import keyboard
from modules.config_loader import get as cfg

def start(event_queue):
    def fire():
        hk = cfg()["triggers"]["hotkey"]
        profiles = cfg()["workspace_profiles"]
        default = cfg().get("default_profile", list(profiles.keys())[0])
        event_queue.put({"type": "hotkey", "profile": default})

    hk_cfg = cfg()["triggers"]["hotkey"]
    if hk_cfg.get("enabled", True):
        keyboard.add_hotkey(hk_cfg.get("key_combo", "ctrl+alt+j"), fire)
    keyboard.wait()
