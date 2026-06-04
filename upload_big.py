#!/usr/bin/env python3
"""Upload large GCode via single SSH pipe (base64 on remote side)"""
import paramiko, sys, os, base64

HOST, PORT, USER, PASS = '192.168.18.200', 22, 'root', 'Creality2023'
LOCAL = sys.argv[1]
REMOTE = sys.argv[2]

size = os.path.getsize(LOCAL)
print(f"Enviando {size/1e6:.1f}MB...")

with open(LOCAL, 'rb') as f:
    raw = f.read()

# Encode as base64
b64 = base64.b64encode(raw)

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client.connect(HOST, port=PORT, username=USER, password=PASS, timeout=30)

# Use remote python to read base64 from stdin and decode
transport = client.get_transport()
channel = transport.open_session()
channel.exec_command('python3 -c "import sys,base64; sys.stdout.buffer.write(base64.b64decode(sys.stdin.read()))" > ' + REMOTE)

# Write base64 in chunks
chunk = 8192
written = 0
for i in range(0, len(b64), chunk):
    channel.send(b64[i:i+chunk])
    written += min(chunk, len(b64) - i)
    pct = written / len(b64) * 100
    print(f"\r  {pct:.0f}%", end="", flush=True)

channel.shutdown_write()
channel.close()
client.close()
print(f"\nOK: {size/1e6:.1f}MB enviado!")
