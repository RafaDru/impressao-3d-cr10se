import base64, subprocess, sys

KLIPPER = r'C:\Users\rafae\Documents\Impressão 3D\klipper_ssh.py'
REMOTE = sys.argv[2] if len(sys.argv) > 2 else '/usr/data/printer_data/gcodes/pa_calibration.gcode'
LOCAL = sys.argv[1] if len(sys.argv) > 1 else r'C:\Users\rafae\Documents\Impressão 3D\pa_calibration.gcode'

with open(LOCAL, 'rb') as f:
    b64 = base64.b64encode(f.read()).decode()

cmds = [f": > {REMOTE}"]
for i in range(0, len(b64), 800):
    chunk = b64[i:i+800]
    cmds.append(f"echo -n '{chunk}' >> {REMOTE}")
cmds.append(f"base64 -d {REMOTE} > {REMOTE}.tmp && mv {REMOTE}.tmp {REMOTE}")

for cmd in cmds:
    r = subprocess.run([sys.executable, KLIPPER, 'shell', cmd], capture_output=True, timeout=30)
    print(f"[{r.returncode}] {cmd[:50]}...")
print("Upload concluido")
