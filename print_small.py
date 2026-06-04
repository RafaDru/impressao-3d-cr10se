import paramiko, time, sys, re

HOST, PORT, USER, PASS = '192.168.18.200', 22, 'root', 'Creality2023'
LOCAL_GCODE = sys.argv[1]
DELAY = float(sys.argv[2]) if len(sys.argv) > 2 else 0.1

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client.connect(HOST, port=PORT, username=USER, password=PASS, timeout=30)

transport = client.get_transport()

def ssh(cmd):
    ch = transport.open_session()
    ch.set_combine_stderr(True)
    ch.exec_command(cmd)
    ch.settimeout(15)
    try:
        return ch.recv_exit_status()
    except:
        return -1
    finally:
        ch.close()

with open(LOCAL_GCODE, 'r') as f:
    lines = f.readlines()

total = 0
for line in lines:
    stripped = line.strip()
    if not stripped or stripped.startswith(';'):
        continue
    escaped = stripped.replace("'", "'\"'\"'")
    ssh(f"echo '{escaped}' > /tmp/printer")
    total += 1
    if total % 50 == 0:
        print(f"  {total} linhas...", end='', flush=True)
    time.sleep(DELAY)

print(f"\nOK: {total} linhas enviadas em {total * DELAY:.1f}s")
client.close()
