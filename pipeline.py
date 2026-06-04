#!/usr/bin/env python3
"""
pipeline.py - Pipeline Completo de Impressão CR-10 SE
  Regra de Ouro: NENHUM arquivo imprime sem passar por aqui.

  Fluxo completo (STL → GCode → Peça):
    slice   → Otimiza → Analisa → Sobe → Inicia → Monitora → Pós-analisa

  Modos de início:
    --screen   (recomendado) Instrui usuário a iniciar pela tela
    --api      Tenta via Klipper native API (SDCARD_PRINT_FILE)
    --ws       Fallback via WebSocket (opGcodeFile - inconsistente)

  Uso:
    python pipeline.py <arquivo.stl> [--rotate-x 180] [--screen]
    python pipeline.py <arquivo.gcode> [--tier high] [--screen]
"""
import sys, os, json, time, subprocess, re, shutil, io
from datetime import datetime
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")

BASE_DIR = Path(__file__).parent
CONFIG_DIR = BASE_DIR / ".slicer_config"
MONITOR_DIR = BASE_DIR / "monitor"
ANALYSIS_DIR = BASE_DIR / "analises"
FAILURES_DIR = BASE_DIR / "falhas_detectadas"

PRUSASLICER = "C:/Program Files/Prusa3D/PrusaSlicer/prusa-slicer-console.exe"
SLICER_CONFIG = CONFIG_DIR / "full_config.ini"

HOST = "192.168.18.200"


def log(msg, level="INFO"):
    t = datetime.now().strftime("%H:%M:%S")
    icon = {"INFO": " ", "ETAPA": "=", "OK": "✓", "ERRO": "✗", "FIM": "#"}.get(level, " ")
    print(f"  [{t}] {icon} {msg}", flush=True)


def check_slicer():
    if not Path(PRUSASLICER).exists():
        log(f"PrusaSlicer nao encontrado em {PRUSASLICER}", "ERRO")
        return False
    return True


def slice_stl(stl_path, rotate_x=None, output=None):
    """Etapa 1: Fatiamento STL → GCode via PrusaSlicer CLI"""
    log(f"Fatiando: {Path(stl_path).name}", "ETAPA")

    if output is None:
        output = str(BASE_DIR / f"{Path(stl_path).stem}.gcode")

    cmd = [PRUSASLICER, f"--load={SLICER_CONFIG}", "-g", stl_path, f"-o={output}"]
    if rotate_x:
        cmd.insert(2, f"--rotate-x={rotate_x}")

    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        log(f"Falha no fatiamento: {r.stderr[:200]}", "ERRO")
        return None

    log(f"GCode gerado: {Path(output).name} ({os.path.getsize(output)/1e3:.0f}KB)", "OK")
    return output


def optimize_gcode(gcode_path, tier="high"):
    """Etapa 2: Otimização do GCode"""
    log(f"Otimizando: {Path(gcode_path).name} (tier={tier})", "ETAPA")

    r = subprocess.run(
        [sys.executable, str(BASE_DIR / "gcode_optimizer.py"), gcode_path, tier],
        capture_output=True, text=True, timeout=30
    )
    print(r.stdout, end="")
    if r.returncode != 0:
        log(f"Falha na otimizacao: {r.stderr[:200]}", "ERRO")
        return None

    stem = Path(gcode_path).stem.replace(".gcode", "")
    optimized = str(BASE_DIR / f"{stem}_OTIMIZADO.gcode")
    return optimized


def analyze_gcode(gcode_path):
    """Etapa 3: Análise pré-impressão"""
    log(f"Analisando: {Path(gcode_path).name}", "ETAPA")

    with open(gcode_path) as f:
        content = f.read()

    info = {
        "file": Path(gcode_path).name,
        "lines": len(content.split("\n")),
        "size_kb": len(content) / 1e3,
        "has_bed_mesh": "BED_MESH_CALIBRATE" in content,
        "has_pa": "SET_PRESSURE_ADVANCE" in content,
        "has_g28": "G28" in content,
    }

    for pat, key in [(r"M109 S(\d+)", "temp"), (r"M190 S(\d+)", "bed_temp"),
                      (r"brim_width = (\d+)", "brim"), (r"layer_height = ([\d.]+)", "layer_h"),
                      (r";Z:([\d.]+)", "first_layer_z")]:
        m = re.search(pat, content)
        if m:
            info[key] = m.group(1)

    layers = re.findall(r";LAYER_CHANGE\n;Z:([\d.]+)", content)
    if layers:
        info["layers"] = len(layers)
        info["z_max"] = float(layers[-1])

    issues = []
    if not info.get("has_bed_mesh"):
        issues.append("Falta BED_MESH_CALIBRATE")
    if not info.get("has_pa"):
        issues.append("Falta SET_PRESSURE_ADVANCE")
    temp = info.get("temp")
    if temp and int(temp) > 220:
        issues.append(f"Temperatura alta ({temp}C)")
    if temp and int(temp) < 200:
        issues.append(f"Temperatura baixa ({temp}C)")

    ANALYSIS_DIR.mkdir(exist_ok=True)
    with open(ANALYSIS_DIR / f"analise_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json", "w") as f:
        json.dump(info, f, indent=2, ensure_ascii=False)

    log(f"  Linhas: {info['lines']} | Temp: {info.get('temp','?')}C", "INFO")
    log(f"  BED_MESH: {'OK' if info['has_bed_mesh'] else 'FALTA'}", "INFO")
    log(f"  Pressure Advance: {'OK' if info['has_pa'] else 'FALTA'}", "INFO")
    for issue in issues:
        log(f"  {issue}", "ERRO")

    return info


def upload_to_printer(gcode_path):
    """Etapa 4: Upload do GCode para a impressora"""
    log(f"Enviando: {Path(gcode_path).name} para {HOST}", "ETAPA")

    r = subprocess.run(
        [sys.executable, str(BASE_DIR / "upload_big.py"),
         str(gcode_path), f"/usr/data/printer_data/gcodes/{Path(gcode_path).name}"],
        capture_output=True, text=True, timeout=180
    )
    if "OK" in r.stdout:
        log(f"Upload concluido", "OK")
        return True
    log(f"Falha no upload: {r.stdout[:100]}", "ERRO")
    return False


def start_print_screen(filename):
    """Etapa 5a: Iniciar pela TELA (MÉTODO MAIS CONFIÁVEL)
       O usuário deve confirmar na tela da CR-10 SE.
       O arquivo já está em /usr/data/printer_data/gcodes/"""
    log("=" * 45, "FIM")
    log("INICIAR PELA TELA DA IMPRESSORA:", "FIM")
    log(f"  1. Na tela da CR-10 SE, va em 'Print'", "FIM")
    log(f"  2. Selecione: {filename}", "FIM")
    log(f"  3. Confirme a impressao", "FIM")
    log(f"  ", "FIM")
    log(f"  Alternativa: pressionar o botao de repetir", "FIM")
    log(f"  do ultimo arquivo na tela inicial", "FIM")
    log("=" * 45, "FIM")


def start_print_api(filename):
    """Etapa 5b: Iniciar via Klipper Native API (SDCARD_PRINT_FILE)
       MAIS CONFIÁVEL QUE WEBSOCKET. Usa socket Unix."""
    log(f"Iniciando via Klipper API: {filename}", "ETAPA")
    r = subprocess.run(
        [sys.executable, str(BASE_DIR / "klipper_socket.py"), "start", filename],
        capture_output=True, text=True, timeout=30
    )
    log(f"Resposta: {r.stdout[:100]}", "INFO")
    return "error" not in r.stdout.lower()


def start_print_ws(filename):
    """Etapa 5c: Fallback via WebSocket (menos confiável)"""
    log(f"Iniciando via WebSocket: {filename}", "ETAPA")
    r = subprocess.run(
        [sys.executable, str(BASE_DIR / "creality_ws.py"), "print", filename],
        capture_output=True, text=True, timeout=20
    )


def start_watchdog():
    """Etapa 6: Watchdog de monitoramento"""
    log(f"Iniciando watchdog de camera...", "ETAPA")
    log(f"  Abra um NOVO TERMINAL e execute:", "INFO")
    log(f"    python {BASE_DIR / 'print_watchdog.py'}", "INFO")
    log(f"  Nao usar Start-Process ou background (instavel no Windows)", "INFO")


def run_full_pipeline(stl_path, rotate_x=None, start_mode="screen", tier="high"):
    """Executa pipeline completo de STL até impressão"""
    log("#" * 50, "FIM")
    log(f"  PIPELINE COMPLETO: {Path(stl_path).name}", "FIM")
    log(f"  Modo inicio: {start_mode} | Tier: {tier}", "FIM")
    log("#" * 50, "FIM")

    is_stl = Path(stl_path).suffix.lower() in (".stl", ".obj", ".3mf")

    gcode = stl_path
    if is_stl:
        if not check_slicer():
            return False
        gcode = slice_stl(stl_path, rotate_x)
        if not gcode:
            return False

    optimized = optimize_gcode(gcode, tier)
    if not optimized:
        return False

    analyze_gcode(optimized)
    upload_to_printer(optimized)

    filename = Path(optimized).name

    if start_mode == "screen":
        start_print_screen(filename)
    elif start_mode == "api":
        start_print_api(filename)
    elif start_mode == "ws":
        start_print_ws(filename)

    start_watchdog()

    log(f"  ", "INFO")
    log(f"  APOS A IMPRESSAO FINALIZAR, execute a consolidacao:", "FIM")
    log(f"    python {BASE_DIR / 'consolidate.py'}", "FIM")
    log(f"  Isso ira gerar relatorio de aprendizado e atualizar historico.", "FIM")

    log("#" * 50, "FIM")
    log(f"  PIPELINE CONCLUIDO", "FIM")
    log(f"  Arquivo: {filename}", "FIM")
    log(f"  Modo inicio: {start_mode}", "FIM")
    log(f"  Watchdog: instrucao acima", "FIM")
    log(f"  Pos-print: python consolidate.py", "FIM")
    log("#" * 50, "FIM")

    return True


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Pipeline CR-10 SE")
    parser.add_argument("input", help="Arquivo STL ou GCode")
    parser.add_argument("--rotate-x", type=int, help="Rotacao X em graus")
    parser.add_argument("--tier", choices=["draft", "high", "super"], default="high")
    parser.add_argument("--mode", choices=["screen", "api", "ws"], default="screen",
                        help="screen=recomendado, api=via Klipper, ws=via WebSocket")
    parser.add_argument("--slice-only", action="store_true", help="So fatiar")
    args = parser.parse_args()

    if args.slice_only:
        if Path(args.input).suffix.lower() in (".stl", ".obj", ".3mf"):
            gcode = slice_stl(args.input, args.rotate_x)
            if gcode:
                log(f"Fatiamento concluido: {gcode}", "OK")
        else:
            log("Slice-only requer arquivo STL/OBJ/3MF", "ERRO")
        return

    run_full_pipeline(args.input, args.rotate_x, args.mode, args.tier)


if __name__ == "__main__":
    main()
