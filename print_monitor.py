#!/usr/bin/env python3
"""Print Monitor Agent - Captures snapshots + status every 30s"""
import urllib.request, json, subprocess, sys, os, time
from datetime import datetime

MONITOR_DIR = r"C:\Users\rafae\Documents\Impressão 3D\monitor"
CAM_URL = "http://192.168.18.200:8080/?action=snapshot"
KLIPPER_SSH = r"C:\Users\rafae\Documents\Impressão 3D\klipper_ssh.py"

os.makedirs(MONITOR_DIR, exist_ok=True)

def get_status():
    r = subprocess.run(
        [sys.executable, KLIPPER_SSH, "shell",
         "tail -1 /usr/data/printer_data/logs/klippy.log"],
        capture_output=True, timeout=15
    )
    out = r.stdout.decode('utf-8', errors='ignore')
    # Extract key fields
    fields = {}
    for key in ['sd_pos', 'print_time', 'print_stall', 'extruder', 'heater_bed']:
        idx = out.find(key)
        if idx >= 0:
            end = out.find(' ', idx)
            fields[key] = out[idx:end] if end > idx else out[idx:idx+60]
    return fields

def get_snapshot():
    try:
        req = urllib.request.urlopen(CAM_URL, timeout=10)
        return req.read()
    except:
        return None

def log(msg):
    t = datetime.now().strftime("%H:%M:%S")
    print(f"[{t}] {msg}")

if __name__ == "__main__":
    log("Print Monitor Agent iniciado")
    log(f"Snapshots salvos em: {MONITOR_DIR}")
    
    counter = 0
    while True:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Snapshot
        img = get_snapshot()
        if img:
            path = os.path.join(MONITOR_DIR, f"frame_{ts}.jpg")
            with open(path, 'wb') as f:
                f.write(img)
            log(f"Snapshot #{counter}: {len(img)} bytes")
        else:
            log(f"Snapshot #{counter}: FAIL")
        
        # Status
        status = get_status()
        log(f"Status: sd_pos={status.get('sd_pos','?')} "
             f"print_time={status.get('print_time','?')} "
             f"extruder={status.get('extruder','?')[:30]}...")
        
        counter += 1
        time.sleep(30)
