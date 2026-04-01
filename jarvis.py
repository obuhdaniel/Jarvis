import queue
import threading
import sys
from modules import config_loader, snap_detector, voice_listener, hotkey_listener
from modules import window_manager, voice_reply

def main():
    config_loader.load()
    cfg = config_loader.get()
    
    event_queue = queue.Queue()
    voice_reply.say(cfg.get("startup_message", "JARVIS online."))

    threads = [
        threading.Thread(target=snap_detector.start, args=(event_queue,), daemon=True),
        threading.Thread(target=voice_listener.start, args=(event_queue,), daemon=True),
        threading.Thread(target=hotkey_listener.start, args=(event_queue,), daemon=True),
    ]
    for t in threads:
        t.start()

    print("[JARVIS] All systems online. Waiting for trigger...")

    while True:
        try:
            event = event_queue.get(timeout=1.0)
            handle_event(event)
        except queue.Empty:
            pass
        except KeyboardInterrupt:
            voice_reply.say("JARVIS offline.")
            sys.exit(0)

def handle_event(event):
    cfg = config_loader.get()
    profiles = cfg.get("workspace_profiles", {})
    etype = event.get("type")
    
    if etype == "snap":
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
    if "--calibrate" in sys.argv:
        print("Calibration mode: make sounds near your mic. Press Ctrl+C to stop.")
        import sounddevice as sd
        import numpy as np
        def cb(indata, *_):
            rms = float(np.sqrt(np.mean(indata**2)))
            bar = "█" * int(rms * 200)
            print(f"\rRMS: {rms:.4f}  {bar:<40}", end="")
        with sd.InputStream(channels=1, samplerate=44100, blocksize=512, callback=cb):
            sd.sleep(30_000)
        sys.exit(0)
    main()
