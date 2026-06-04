#!/usr/bin/env python3
"""Tira screenshots da câmera a cada N segundos para análise posterior."""
import urllib.request, time, os, sys
from datetime import datetime

URL = 'http://192.168.18.200:8080/?action=snapshot'
INTERVAL = int(sys.argv[1]) if len(sys.argv) > 1 else 30
OUT_DIR = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), 'monitor')

os.makedirs(OUT_DIR, exist_ok=True)
print(f'Monitor: snapshot a cada {INTERVAL}s em {OUT_DIR}', flush=True)

start = time.time()
count = 0
while True:
    try:
        ts = datetime.now().strftime('%H%M%S')
        path = os.path.join(OUT_DIR, f'snap_{ts}.jpg')
        urllib.request.urlretrieve(URL, path)
        count += 1
        elapsed = time.time() - start
        print(f'  [{count}] {ts} ({elapsed:.0f}s)', flush=True)
    except Exception as e:
        print(f'  ERRO: {e}', flush=True)
    time.sleep(INTERVAL)
