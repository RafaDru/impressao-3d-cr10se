#!/usr/bin/env python3
"""
klipper_socket.py - API nativa do Klipper via Unix Socket (confiável)
  Substitui o WebSocket (opGcodeFile inconsistente).
  Usa SSH + script Python remoto para comunicação direta com /tmp/klippy_uds.
  Protocolo: JSON-RPC com prefixo 4 bytes little-endian.
"""
import sys, json, time, subprocess, base64
from pathlib import Path

BASE_DIR = Path(__file__).parent
KLIPPER_SSH = BASE_DIR / "klipper_ssh.py"
REMOTE_SCRIPT = "/tmp/_klipper_remote.py"
HOST, USER, PASS = '192.168.18.200', 'root', 'Creality2023'


class KlipperSocket:
    def __init__(self):
        self._upload_remote()

    def _upload_remote(self):
        """Garante que o script remoto existe na impressora"""
        r = subprocess.run(
            [sys.executable, str(KLIPPER_SSH), "shell",
             f"test -f {REMOTE_SCRIPT} && echo OK"],
            capture_output=True, text=True, timeout=10
        )
        if "OK" not in r.stdout:
            subprocess.run(
                [sys.executable, str(BASE_DIR / "upload_big.py"),
                 str(BASE_DIR / "_klipper_remote.py"), REMOTE_SCRIPT],
                capture_output=True, timeout=30
            )

    def _exec(self, payload_dict, timeout=30):
        """Executa JSON-RPC via socket Unix do Klipper"""
        payload = json.dumps(payload_dict, separators=(",", ":"))
        b64 = base64.b64encode(payload.encode()).decode()
        r = subprocess.run(
            [sys.executable, str(KLIPPER_SSH), "shell",
             f"python3 {REMOTE_SCRIPT} {b64}"],
            capture_output=True, text=True, timeout=timeout
        )
        for line in r.stdout.split("\n"):
            line = line.strip()
            if line.startswith("{") or line.startswith('"'):
                try:
                    return json.loads(line)
                except:
                    return {"raw": line}
        return {"error": "no JSON response"}

    def gcode(self, script):
        """Envia comando GCode"""
        return self._exec({
            "jsonrpc": "2.0", "method": "gcode/script",
            "params": {"script": script},
            "id": int(time.time() * 1000)
        })

    def query(self, *objects):
        """Consulta objetos de status (ex: 'print_stats', 'extruder')"""
        return self._exec({
            "jsonrpc": "2.0", "method": "object/query",
            "params": {"objects": {k: None for k in objects}},
            "id": int(time.time() * 1000)
        }, timeout=15)

    def start_print(self, filename):
        """Inicia impressão via SDCARD_PRINT_FILE (reliable)"""
        path = f"/usr/data/printer_data/gcodes/{filename}"
        return self.gcode(f"SDCARD_PRINT_FILE FILENAME={path}")

    def stop_print(self):
        return self.gcode("M25")

    def pause_print(self):
        return self.gcode("M25")

    def resume_print(self):
        return self.gcode("M24")

    def status(self):
        """Resumo do status atual"""
        resp = self.query("print_stats", "extruder", "heater_bed", "gcode_move")
        s = resp.get("result", {}).get("status", {})
        ps = s.get("print_stats", {})
        return {
            "state": ps.get("state", "?"),
            "filename": ps.get("filename", ""),
            "progress": ps.get("progress", 0),
            "duration": ps.get("print_duration", 0),
        }


def main():
    ks = KlipperSocket()

    if len(sys.argv) < 2:
        print("Uso: klipper_socket.py <status|start|stop|gcode> [args]")
        sys.exit(1)

    cmd = sys.argv[1]

    if cmd == "status":
        s = ks.status()
        print(json.dumps(s, indent=2))
        resp = ks.query("print_stats", "extruder", "heater_bed")
        print(json.dumps(resp, indent=2))

    elif cmd == "start":
        if len(sys.argv) < 3:
            print("ERRO: informe o arquivo")
            sys.exit(1)
        r = ks.start_print(sys.argv[2])
        print(json.dumps(r, indent=2))

    elif cmd == "stop":
        print(json.dumps(ks.stop_print(), indent=2))

    elif cmd == "gcode":
        if len(sys.argv) < 3:
            print("ERRO: informe o GCode")
            sys.exit(1)
        print(json.dumps(ks.gcode(" ".join(sys.argv[2:])), indent=2))


if __name__ == "__main__":
    main()
