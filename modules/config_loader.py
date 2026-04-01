import json
import os
import threading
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
    load()
    print("[JARVIS] Config reloaded.")
