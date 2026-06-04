#!/usr/bin/env python3
"""Interface com a API WebSocket da Creality CR-10 SE (porta 9999)"""
import sys, json, time, threading, os
from urllib.parse import urlencode
from urllib.request import Request, urlopen

try:
    from websocket import WebSocketApp
except ImportError:
    os.system(f'"{sys.executable}" -m pip install websocket-client -q')
    from websocket import WebSocketApp

HOST = '192.168.18.200'
WS_URL = f'ws://{HOST}:9999/'

class CrealityWS:
    def __init__(self):
        self.ws = None
        self.connected = False
        self.last_status = {}
        self._stop = False

    def on_message(self, ws, msg):
        try:
            data = json.loads(msg)
            self.last_status = data
            # Heartbeat reply
            if isinstance(data, dict) and data.get('ModeCode') == 'heart_beat':
                ws.send('ok')
            # Print state changes
            if isinstance(data, dict):
                ps = data.get('print_stats') or data.get('status', {}).get('print_stats', {})
                if isinstance(ps, dict) and ps.get('state'):
                    state = ps['state']
                    if state in ('printing', 'paused', 'complete', 'error', 'standby'):
                        print(f'  [{state}] {ps.get("filename","")} '
                              f'{ps.get("print_duration",0):.0f}s', flush=True)
        except:
            pass

    def on_error(self, ws, error):
        print(f'  WS erro: {error}', flush=True)

    def on_close(self, ws, close_status_code, close_msg):
        self.connected = False

    def on_open(self, ws):
        self.connected = True
        print('  WS conectado', flush=True)
        # Request status
        self.send({'method': 'get', 'params': {'reqPrintObjects': 1}})

    def connect(self):
        self.ws = WebSocketApp(WS_URL,
                               on_open=self.on_open,
                               on_message=self.on_message,
                               on_error=self.on_error,
                               on_close=self.on_close)
        t = threading.Thread(target=self.ws.run_forever, daemon=True)
        t.start()
        for _ in range(50):
            if self.connected:
                return True
            time.sleep(0.1)
        return False

    def send(self, data):
        if self.ws and self.connected:
            self.ws.send(json.dumps(data, separators=(',',':')))

    def close(self):
        self._stop = True
        if self.ws:
            self.ws.close()

    def upload_gcode(self, local_path, remote_name=None):
        """Upload GCode via HTTP POST"""
        if remote_name is None:
            remote_name = os.path.basename(local_path)
        url = f'http://{HOST}/upload/{remote_name}'
        with open(local_path, 'rb') as f:
            content = f.read()
        boundary = b'----WebKitFormBoundary7MA4YWxkTrZu0gW'
        body = (
            b'--' + boundary + b'\r\n'
            b'Content-Disposition: form-data; name="file"; filename="' +
            remote_name.encode() + b'"\r\n'
            b'Content-Type: application/octet-stream\r\n\r\n' +
            content + b'\r\n' +
            b'--' + boundary + b'--\r\n'
        )
        req = Request(url, data=body)
        req.add_header('Content-Type', f'multipart/form-data; boundary={boundary.decode()}')
        resp = urlopen(req, timeout=60)
        result = json.loads(resp.read())
        print(f'  Upload: {result}', flush=True)
        return result.get('code') == 200

    def start_print(self, filename):
        """Inicia impressão de arquivo no SD card"""
        path = f'printprt:/usr/data/printer_data/gcodes/{filename}'
        self.send({'method': 'set', 'params': {'opGcodeFile': path}})
        print(f'  Start print: {filename}', flush=True)

    def stop_print(self):
        self.send({'method': 'set', 'params': {'stop': 1}})

    def pause_print(self):
        self.send({'method': 'set', 'params': {'pause': 1}})

    def set_temp(self, nozzle=None, bed=None):
        p = {}
        if nozzle is not None: p['nozzleTargetTemp'] = nozzle
        if bed is not None: p['bedTargetTemp'] = bed
        if p:
            self.send({'method': 'set', 'params': p})

    def wait_for_status(self, timeout=300):
        """Aguarda até a impressão terminar ou timeout"""
        start = time.time()
        while time.time() - start < timeout:
            self.send({'method': 'get', 'params': {'reqPrintObjects': 1}})
            ps = self.last_status.get('print_stats') or \
                 self.last_status.get('status', {}).get('print_stats', {})
            state = ps.get('state', '') if isinstance(ps, dict) else ''
            if state in ('complete', 'error', 'standby'):
                return state
            time.sleep(5)
        return 'timeout'


def main():
    if len(sys.argv) < 2:
        print('Uso:')
        print('  python creality_ws.py status')
        print('  python creality_ws.py upload <arquivo.gcode>')
        print('  python creality_ws.py print <arquivo.gcode>')
        print('  python creality_ws.py stop')
        print('  python creality_ws.py pause')
        sys.exit(1)

    cmd = sys.argv[1]
    cw = CrealityWS()

    if cmd == 'status':
        if not cw.connect():
            print('ERRO: não conectou')
            sys.exit(1)
        time.sleep(3)
        print(json.dumps(cw.last_status, indent=2))
        cw.close()

    elif cmd == 'upload':
        if len(sys.argv) < 3:
            print('ERRO: informe o arquivo')
            sys.exit(1)
        local = sys.argv[2]
        name = sys.argv[3] if len(sys.argv) > 3 else None
        ok = cw.upload_gcode(local, name)
        print(f'  {"OK" if ok else "FALHOU"}')

    elif cmd == 'print':
        if len(sys.argv) < 3:
            print('ERRO: informe o nome do arquivo')
            sys.exit(1)
        name = sys.argv[2]
        if not cw.connect():
            print('ERRO: não conectou WS')
            sys.exit(1)
        time.sleep(2)
        cw.start_print(name)
        time.sleep(60)
        cw.close()

    elif cmd == 'monitor':
        if not cw.connect():
            print('ERRO: não conectou WS')
            sys.exit(1)
        print('Monitorando... (Ctrl+C para parar)', flush=True)
        last_layer = 0
        try:
            while True:
                cw.send({'method': 'get', 'params': {'reqPrintObjects': 1}})
                cw.send({'method': 'get', 'params': {'ReqPrinterPara': 1}})
                time.sleep(5)
                data = cw.last_status
                ps = data.get('print_stats') or data.get('status', {}).get('print_stats', {})
                if isinstance(ps, dict):
                    state = ps.get('state', '?')
                    layer = ps.get('info', {}).get('current_layer', 0)
                    total = ps.get('info', {}).get('total_layer', 0)
                    duration = ps.get('print_duration', 0)
                    progress = f'{layer}/{total}' if total else '?'
                    if layer != last_layer and layer > 0:
                        print(f'  Layer {progress} | {duration:.0f}s | Estado: {state}', flush=True)
                        last_layer = layer
                    if state in ('complete', 'error', 'standby'):
                        print(f'  FIM: {state}', flush=True)
                        break
        except KeyboardInterrupt:
            print('\n  Monitor parado', flush=True)
        cw.close()

    elif cmd == 'stop':
        if not cw.connect():
            print('ERRO: não conectou')
            sys.exit(1)
        time.sleep(2)
        cw.stop_print()
        time.sleep(2)
        cw.close()

    elif cmd == 'pause':
        if not cw.connect():
            print('ERRO: não conectou')
            sys.exit(1)
        time.sleep(2)
        cw.pause_print()
        time.sleep(2)
        cw.close()


if __name__ == '__main__':
    main()
