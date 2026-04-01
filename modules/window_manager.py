import subprocess
import os
import time
import threading
import win32gui
import win32con
import win32api
import win32process
import ctypes
from modules.config_loader import get as cfg

ctypes.windll.shcore.SetProcessDpiAwareness(2)


def get_screen_rect():
    disp = cfg().get("display", {})
    monitor_idx = disp.get("monitor", 0)
    taskbar_h = disp.get("taskbar_height", 48)

    monitors = win32api.EnumDisplayMonitors()
    if monitor_idx >= len(monitors):
        monitor_idx = 0
    
    hmon, _, (left, top, right, bottom) = monitors[monitor_idx]
    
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
    l, t, lw, lh = layout
    x = screen_x + int(l * screen_w)
    y = screen_y + int(t * screen_h)
    w = int(lw * screen_w)
    h = int(lh * (screen_h - taskbar_h))
    return x, y, w, h


def launch_app(app_cfg):
    exe = os.path.expandvars(app_cfg["exe"])
    args = app_cfg.get("args", [])
    cmd = [exe] + args
    
    try:
        proc = subprocess.Popen(cmd, shell=False)
        return proc
    except FileNotFoundError:
        proc = subprocess.Popen(" ".join(cmd), shell=True)
        return proc


def find_window(app_cfg, timeout_s=10):
    title_key = app_cfg.get("window_title", "").lower()
    proc_key = app_cfg.get("process_name", "").lower()
    
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        found = []
        
        def _check(hwnd, _):
            if not win32gui.IsWindowVisible(hwnd):
                return
            title = win32gui.GetWindowText(hwnd).lower()
            
            if title_key and title_key in title:
                found.append(hwnd)
                return
            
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
            return found[-1]
        
        time.sleep(0.4)
    
    print(f"[WindowManager] WARNING: Could not find window for '{app_cfg['name']}' after {timeout_s}s")
    return None


def arrange_window(hwnd, x, y, w, h):
    if hwnd is None:
        return
    
    win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
    time.sleep(0.1)
    
    placement = win32gui.GetWindowPlacement(hwnd)
    if placement[1] == win32con.SW_SHOWMAXIMIZED:
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        time.sleep(0.15)
    
    win32gui.MoveWindow(hwnd, x, y, w, h, True)
    win32gui.SetForegroundWindow(hwnd)


def launch_profile(profile):
    def _run():
        apps = profile.get("apps", [])
        screen_x, screen_y, screen_w, screen_h = get_screen_rect()
        taskbar_h = cfg().get("display", {}).get("taskbar_height", 48)
        
        procs = []
        for app in apps:
            print(f"[JARVIS] Launching {app['name']}...")
            proc = launch_app(app)
            procs.append((app, proc))
        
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
