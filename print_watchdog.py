#!/usr/bin/env python3
"""
print_watchdog.py - Agente Híbrido de Monitoramento de Impressão 3D
  OpenCV (triagem rápida, custo zero) + LLM opcional (análise avançada)
  Detecta: entupimento, spaghetti, descolamento, parada anômala
"""
import urllib.request
import subprocess
import sys, os, time, json, re
import numpy as np
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).parent
CAM_URL = "http://192.168.18.200:8080/?action=snapshot"
KLIPPER_SSH = BASE_DIR / "klipper_ssh.py"
MONITOR_DIR = BASE_DIR / "monitor"
FAILURES_DIR = BASE_DIR / "falhas_detectadas"
INTERVAL = 15
STALL_THRESHOLD = 5
SPAGHETTI_THRESHOLD = 0.15
EXTRUDER_STALL_WARN = 3
LLM_API_URL = ""
LLM_API_KEY = ""

try:
    import cv2
except ImportError:
    print("[ERRO] OpenCV (cv2) nao instalado. pip install opencv-python")
    sys.exit(1)


def get_snapshot():
    try:
        req = urllib.request.urlopen(CAM_URL, timeout=10)
        data = req.read()
        arr = np.frombuffer(data, np.uint8)
        return cv2.imdecode(arr, cv2.IMREAD_COLOR)
    except:
        return None


def get_printer_status():
    r = subprocess.run(
        [sys.executable, str(KLIPPER_SSH), "shell",
         "tail -1 /usr/data/printer_data/logs/klippy.log"],
        capture_output=True, timeout=15
    )
    text = r.stdout.decode("utf-8", errors="ignore")
    s = {}
    for key in ["sd_pos", "print_time", "print_stall", "extruder", "heater_bed"]:
        idx = text.find(key)
        if idx >= 0:
            val_start = text.find("=", idx)
            if val_start >= 0:
                val_start += 1
                end = text.find(" ", val_start)
                s[key] = text[val_start:end] if end > val_start else text[val_start:val_start+80]
            else:
                end = text.find(" ", idx)
                s[key] = text[idx:end] if end > idx else text[idx:idx+80]
    if "extruder" in s:
        m = re.search(r"target=([\d.]+)\s+temp=([\d.]+)", s["extruder"])
        if m:
            s["extruder_target"] = float(m.group(1))
            s["extruder_temp"] = float(m.group(2))
    return s


def stop_print():
    import subprocess
    subprocess.run(
        [sys.executable, str(Path(__file__).parent / "creality_ws.py"), "stop"],
        capture_output=True, timeout=30
    )


def log(msg, level="INFO"):
    t = datetime.now().strftime("%H:%M:%S")
    print(f"[{t}] [{level}] {msg}", flush=True)


class OpenCVDector:
    def __init__(self):
        self.prev_gray = None
        self.prev_roi = None
        self.prev_roi_gray = None
        self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(history=200, varThreshold=50)
        self.stall_counter = 0
        self.roi = None
        self.frame_count = 0
        self.last_nozzle_positions = []

    def set_roi(self, frame):
        h, w = frame.shape[:2]
        self.roi = (int(w * 0.05), int(h * 0.3), int(w * 0.90), int(h * 0.65))

    def detect_stall(self, frame):
        if self.roi is None:
            self.set_roi(frame)
        x, y, w, h = self.roi
        roi = frame[y:y+h, x:x+w]
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (5, 5), 0)

        if self.prev_roi_gray is not None:
            flow = cv2.calcOpticalFlowFarneback(
                self.prev_roi_gray, gray, None, 0.5, 3, 15, 3, 5, 1.2, 0
            )
            mag, _ = cv2.cartToPolar(flow[..., 0], flow[..., 1])
            avg_motion = np.mean(mag)
            if avg_motion < 0.3:
                self.stall_counter += 1
            else:
                self.stall_counter = 0
        self.prev_roi_gray = gray
        return self.stall_counter

    def detect_spaghetti(self, frame):
        if self.roi is None:
            self.set_roi(frame)
        x, y, w, h = self.roi
        roi = frame[y:y+h, x:x+w]
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        lower = np.array([0, 0, 200])
        upper = np.array([180, 30, 255])
        mask = cv2.inRange(hsv, lower, upper)
        kernel = np.ones((3, 3), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        bright_ratio = np.sum(mask > 0) / mask.size
        if bright_ratio > SPAGHETTI_THRESHOLD:
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            for cnt in contours:
                area = cv2.contourArea(cnt)
                if area > 500:
                    return True, bright_ratio, mask
        return False, bright_ratio, mask

    def detect_layer_change(self, frame):
        if self.roi is None:
            self.set_roi(frame)
        x, y, w, h = self.roi
        roi = frame[y:y+h, x:x+w]
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        roi_height = edges.shape[0]
        horizontal_profile = np.sum(edges > 0, axis=1)
        if np.max(horizontal_profile) > 0:
            weighted_sum = np.sum(horizontal_profile * np.arange(roi_height))
            total = np.sum(horizontal_profile)
            center = weighted_sum / total if total > 0 else 0
            relative_height = center / roi_height
            return relative_height
        return 0.5

    def detect_print_area_change(self, frame):
        self.frame_count += 1
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        fg_mask = self.bg_subtractor.apply(gray)
        change_pct = np.sum(fg_mask > 0) / fg_mask.size
        return change_pct


def analyze_with_llm(frame_path):
    base64_img = None
    try:
        with open(frame_path, "rb") as f:
            import base64
            base64_img = base64.b64encode(f.read()).decode("utf-8")
    except:
        return None
    prompt = (
        "You are a 3D print failure detection expert. Analyze this image from "
        "a 3D printer camera. Look for:\n"
        "1. Spaghetti/stringing (loose filament)\n"
        "2. Print detachment from bed\n"
        "3. Clog/under-extrusion (missing layers)\n"
        "4. Blobs/zits on surface\n"
        "5. General print quality\n\n"
        "Respond in JSON: {\"status\": \"ok\"|\"warning\"|\"failure\", "
        "\"issues\": [\"...\"], \"confidence\": 0.0-1.0}"
    )
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {LLM_API_KEY}"
    }
    payload = {
        "model": "gpt-4o",
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {
                "url": f"data:image/jpeg;base64,{base64_img}"}}
        ]}],
        "max_tokens": 300
    }
    try:
        import requests
        r = requests.post(LLM_API_URL, json=payload, headers=headers, timeout=30)
        return r.json()
    except:
        return None


def main():
    log_file = BASE_DIR / "watchdog_log.txt"
    import logging
    logging.basicConfig(
        filename=str(log_file), level=logging.DEBUG,
        format="%(asctime)s %(levelname)s %(message)s"
    )
    logging.info("Watchdog iniciado")

    for d in [MONITOR_DIR, FAILURES_DIR]:
        d.mkdir(exist_ok=True)

    log("=== PRINT WATCHDOG HIBRIDO INICIADO ===")
    log(f"Intervalo: {INTERVAL}s | OpenCV ativo", level="INIT")

    cv_dector = OpenCVDector()
    reference_frame = None
    consecutive_stalls = 0
    last_layer_height = 0.5
    stable_layers = 0
    llm_available = bool(LLM_API_URL and LLM_API_KEY)

    if llm_available:
        log("LLM configurado - analise avançada ativa", level="INIT")
    else:
        log("LLM nao configurado - apenas OpenCV", level="INIT")

    cycle = 0
    while True:
        try:
            cycle += 1
            ts = datetime.now().strftime("%H%M%S")
            datets = datetime.now().strftime("%Y%m%d_%H%M%S")

            frame = get_snapshot()
            if frame is None:
                log("Falha ao capturar frame", level="ERRO")
                time.sleep(INTERVAL)
                continue

            status = get_printer_status()
            status_str = (f"sd_pos={status.get('sd_pos','?')} "
                          f"print_time={status.get('print_time','?')}s "
                          f"stalls={status.get('print_stall','?')}")
            log(f"Status: {status_str}")

            sd_pos = status.get("sd_pos", "0")
            try:
                sd_val = int(sd_pos)
            except ValueError:
                sd_val = 0

            is_printing = sd_val > 10
            if not is_printing and cycle > 2:
                log("Impressao nao ativa. Aguardando...")
                time.sleep(INTERVAL)
                continue

            stall_count = cv_dector.detect_stall(frame)
            has_spaghetti, spaghetti_ratio, sp_mask = cv_dector.detect_spaghetti(frame)
            layer_height = cv_dector.detect_layer_change(frame)
            change_pct = cv_dector.detect_print_area_change(frame)

            anomalies = []
            alert_level = "OK"

            if stall_count >= STALL_THRESHOLD:
                anomalies.append(f"Parada detectada ({stall_count}x consecutivo)")
                alert_level = "WARN"

            if has_spaghetti:
                anomalies.append(f"Spaghetti detectado ({spaghetti_ratio:.1%})")
                alert_level = "FAIL"
                consecutive_stalls = STALL_THRESHOLD + 1

            if abs(layer_height - last_layer_height) < 0.01:
                stable_layers += 1
            else:
                stable_layers = 0
            last_layer_height = layer_height

            stall_metric = int(status.get("print_stall", "0"))
            if stall_metric > EXTRUDER_STALL_WARN:
                anomalies.append(f"Stall Klipper={stall_metric}")
                if alert_level == "OK":
                    alert_level = "WARN"

            extruder_target = status.get("extruder_target")
            if extruder_target is not None and extruder_target > 0:
                extruder_temp = status.get("extruder_temp", 0)
                if extruder_temp and extruder_temp < extruder_target - 30:
                    anomalies.append(f"Extrusor frio: {extruder_temp}C / alvo {extruder_target}C")
                    alert_level = "FAIL"
                    consecutive_stalls = STALL_THRESHOLD + 1

            frame_path = None
            if alert_level in ("WARN", "FAIL"):
                frame_path = str(FAILURES_DIR / f"alerta_{datets}_{alert_level}.jpg")
                cv2.imwrite(frame_path, frame)
                log(f"Frame salvo: {Path(frame_path).name}", level=alert_level)

            if alert_level == "FAIL":
                if llm_available and frame_path:
                    llm_result = analyze_with_llm(frame_path)
                    if llm_result:
                        log(f"LLM: {json.dumps(llm_result, ensure_ascii=False)[:200]}",
                            level="LLM")
                        try:
                            llm_status = llm_result.get("choices", [{}])[0].get(
                                "message", {}).get("content", "{}")
                            llm_data = json.loads(llm_status)
                            if llm_data.get("status") == "failure":
                                log(f"LLM CONFIRMA FALHA: {llm_data.get('issues')}",
                                    level="CRITICO")
                                log("PARANDO IMPRESSAO!", level="CRITICO")
                                stop_print()
                                sys.exit(1)
                        except:
                            pass
                else:
                    log(f"ALERTA CRITICO: {'; '.join(anomalies)}", level="CRITICO")
                    log("PARANDO IMPRESSAO!", level="CRITICO")
                    stop_print()
                    sys.exit(1)

            elif alert_level == "WARN":
                log(f"ATENCAO: {'; '.join(anomalies)}", level="WARN")

            log(f"OpenCV: stall={stall_count}/{STALL_THRESHOLD} "
                f"spaghetti={spaghetti_ratio:.1%} "
                f"camada={layer_height:.2f} "
                f"mudanca={change_pct:.1%} "
                f"= {alert_level}")

            if cycle == 1:
                reference_frame = frame

            time.sleep(INTERVAL)

        except Exception as e:
            logging.error(f"Erro no ciclo {cycle}: {e}", exc_info=True)
            log(f"Erro no ciclo {cycle}: {e}", level="ERRO")
            time.sleep(INTERVAL)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log("Watchdog encerrado pelo usuario", level="FIM")
    except Exception as e:
        log(f"Erro fatal: {e}", level="ERRO")
        import traceback
        traceback.print_exc()
