import paramiko, time, sys, re, os

HOST, PORT, USER, PASS = '192.168.18.200', 22, 'root', 'Creality2023'
LOCAL_GCODE = sys.argv[1]
DELAY = float(sys.argv[2]) if len(sys.argv) > 2 else 0.2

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
errors = 0
start = time.time()
for line in lines:
    stripped = line.strip()
    if not stripped or stripped.startswith(';'):
        continue
    escaped = stripped.replace("'", "'\"'\"'")
    ret = ssh(f"echo '{escaped}' > /tmp/printer")
    if ret != 0:
        errors += 1
    total += 1
    if total % 100 == 0:
        elapsed = time.time() - start
        pct = total / len([l for l in lines if l.strip() and not l.strip().startswith(';')]) * 100
        print(f"  {total} ({pct:.0f}%) - {errors} erros - {elapsed:.0f}s", flush=True)
    time.sleep(DELAY)

elapsed = time.time() - start
print(f"\nOK: {total} linhas em {elapsed:.0f}s, {errors} erros")
client.close()
