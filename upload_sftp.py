#!/usr/bin/env python3
"""Upload direto via SFTP"""
import paramiko, sys, os

HOST, PORT, USER, PASS = '192.168.18.200', 22, 'root', 'Creality2023'
LOCAL = sys.argv[1]
REMOTE = sys.argv[2]

transport = paramiko.Transport((HOST, PORT))
transport.connect(username=USER, password=PASS)
sftp = paramiko.SFTPClient.from_transport(transport)
sftp.put(LOCAL, REMOTE)
sftp.close()
transport.close()
print(f"OK: {os.path.basename(LOCAL)} -> {REMOTE}")
