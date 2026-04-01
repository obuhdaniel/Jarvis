# Window Manager Deep Reference

This file contains the full implementation guide for `modules/window_manager.py` — the module that launches apps and arranges them on screen.

---

## Full implementation

```python
# modules/window_manager.py
import subprocess
import os
import time
import threading
import win32gui
import win32con
import win32api
import win32process
import ctypes
from .config_loader import get as cfg

# Tell Windows this process is DPI-aware so coordinates are physical pixels
ctypes.windll.shcore.SetProcessDpiAwareness(2)


# ── Screen geometry ─────────────────────────────────────────────────────────

def get_screen_rect():
    """Returns (x, y, w, h) of the usable work area on the configured monitor."""
    disp = cfg().get("display", {})
    monitor_idx = disp.get("monitor", 0)
    taskbar_h = disp.get("taskbar_height", 48)

    monitors = win32api.EnumDisplayMonitors()
    if monitor_idx >= len(monitors):
        monitor_idx = 0
    
    hmon, _, (left, top, right, bottom) = monitors[monitor_idx]
    
    # Use work area (excludes taskbar) if on primary monitor
    mi = win32api.GetMonitorInfo(hmon)
    work = mi.get("Work", (left, top, right, bottom))
    
    w_override = disp.get("width_override")
    h_override = disp.get("height_override")
    
    x = work[0]
    y = work[1]
    w = w_override if w_override else (work[2] - work[0])
    h = h_override if h_override else (work[3] - work[1])
    
    return x, y, w, h


def layout_to_pixels(layout, screen_x, screen_y, screen_w, screen_h, taskbar_h=48):
    """Convert fractional layout [l, t, w, h] to absolute pixel rect."""
    l, t, lw, lh = layout
    x = screen_x + int(l * screen_w)
    y = screen_y + int(t * screen_h)
    w = int(lw * screen_w)
    h = int(lh * (screen_h - taskbar_h))
    return x, y, w, h


# ── App launching ───────────────────────────────────────────────────────────

def launch_app(app_cfg):
    """Launch a single app. Returns the Popen process object."""
    exe = os.path.expandvars(app_cfg["exe"])
    args = app_cfg.get("args", [])
    cmd = [exe] + args
    
    try:
        proc = subprocess.Popen(cmd, shell=False)
        return proc
    except FileNotFoundError:
        # Try shell=True as fallback (handles apps on PATH)
        proc = subprocess.Popen(" ".join(cmd), shell=True)
        return proc


# ── Window finding ──────────────────────────────────────────────────────────

def find_window(app_cfg, timeout_s=10):
    """
    Find a window matching app_cfg["window_title"] substring.
    Retries for up to timeout_s seconds (app may still be loading).
    Returns hwnd or None.
    """
    title_key = app_cfg.get("window_title", "").lower()
    proc_key = app_cfg.get("process_name", "").lower()
    
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        found = []
        
        def _check(hwnd, _):
            if not win32gui.IsWindowVisible(hwnd):
                return
            title = win32gui.GetWindowText(hwnd).lower()
            
            # Match by window title substring
            if title_key and title_key in title:
                found.append(hwnd)
                return
            
            # Match by process name as fallback
            if proc_key:
                try:
                    _, pid = win32process.GetWindowThreadProcessId(hwnd)
                    import psutil
                    proc = psutil.Process(pid)
                    if proc_key in proc.name().lower():
                        found.append(hwnd)
                except Exception:
                    pass
        
        win32gui.EnumWindows(_check, None)
        
        if found:
            # Prefer the most recently created window (last in list usually)
            return found[-1]
        
        time.sleep(0.4)
    
    print(f"[WindowManager] WARNING: Could not find window for '{app_cfg['name']}' after {timeout_s}s")
    return None


# ── Window arrangement ──────────────────────────────────────────────────────

def arrange_window(hwnd, x, y, w, h):
    """Move and resize window to exact pixel rect."""
    if hwnd is None:
        return
    
    # Restore from maximized/minimized first
    win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
    time.sleep(0.1)
    
    # Remove maximized flag
    placement = win32gui.GetWindowPlacement(hwnd)
    if placement[1] == win32con.SW_SHOWMAXIMIZED:
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        time.sleep(0.15)
    
    win32gui.MoveWindow(hwnd, x, y, w, h, True)
    win32gui.SetForegroundWindow(hwnd)


# ── Profile launcher ────────────────────────────────────────────────────────

def launch_profile(profile):
    """
    Main entry point. Launch all apps in profile, wait, then arrange.
    Runs in a background thread so voice_reply can happen immediately.
    """
    def _run():
        apps = profile.get("apps", [])
        screen_x, screen_y, screen_w, screen_h = get_screen_rect()
        taskbar_h = cfg().get("display", {}).get("taskbar_height", 48)
        
        procs = []
        for app in apps:
            print(f"[JARVIS] Launching {app['name']}...")
            proc = launch_app(app)
            procs.append((app, proc))
        
        # Wait for all apps then arrange
        for app, proc in procs:
            wait = app.get("wait_s", 3)
            time.sleep(wait)
            
            hwnd = find_window(app, timeout_s=8)
            if hwnd:
                x, y, w, h = layout_to_pixels(
                    app["layout"], screen_x, screen_y, screen_w, screen_h, taskbar_h
                )
                arrange_window(hwnd, x, y, w, h)
                print(f"[JARVIS] {app['name']} arranged at ({x},{y}) {w}x{h}")
            else:
                print(f"[JARVIS] Could not arrange {app['name']} — window not found")
        
        print("[JARVIS] Workspace ready.")
    
    t = threading.Thread(target=_run, daemon=True)
    t.start()
```

---

## Multi-monitor support notes

- `win32api.EnumDisplayMonitors()` returns monitors in system order (not necessarily left-to-right)
- Monitor index 0 is usually the primary monitor
- To target a second monitor, set `"monitor": 1` in config
- Layouts are always relative to the chosen monitor's work area
- If the user has a non-standard setup, they can set `width_override` and `height_override` to bypass auto-detection

---

## Common window-finding issues

| Problem | Cause | Fix |
|---------|-------|-----|
| Window never found | App takes longer than `wait_s` | Increase `wait_s` or `timeout_s` in `find_window` call |
| Wrong window matched | Title substring too broad (e.g. "Chrome" matches VS Code extensions) | Make `window_title` more specific, e.g. "Google Chrome" |
| Window found but won't move | App is fullscreen/kiosk mode | Call `ShowWindow(SW_RESTORE)` first — already handled |
| App on PATH not found | `shell=False` needed | Fallback to `shell=True` — already handled |
| DPI scaling makes positions wrong | Process not DPI-aware | `SetProcessDpiAwareness(2)` call at top handles this |

---

## Adding `psutil` for process-name matching

`psutil` is optional — window title matching covers 95% of cases.
Only needed if apps don't have a unique window title.

```
pip install psutil
```

Import is inside the function to avoid hard dependency.

---

## Checking if app is already running (optional enhancement)

To skip re-launching apps that are already open:

```python
import psutil

def is_running(process_name):
    for proc in psutil.process_iter(['name']):
        if process_name.lower() in proc.info['name'].lower():
            return True
    return False
```

Add an `"allow_relaunch": false` flag to the app config to use this.