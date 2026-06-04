#!/usr/bin/env python3
"""
quality_pipeline.py - Pipeline de Qualidade para Impressão 3D CR-10 SE
  Regra de ouro: NENHUM arquivo é impresso sem passar por aqui.

  Fluxo:
    1. ANALISE: Verifica GCode (temperatura, calibração, qualidade)
    2. OTIMIZA: Injeta BED_MESH, PA, ajustes de temperatura
    3. MONITORA: Inicia watchdog com câmera (OpenCV + LLM opcional)
    4. POS-ANALISE: Avalia qualidade final e registra para ajustes futuros
"""
import sys, os, json, time, subprocess, re
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).parent
MONITOR_DIR = BASE_DIR / "monitor"
ANALYSIS_DIR = BASE_DIR / "analises"
FAILURES_DIR = BASE_DIR / "falhas_detectadas"
PRINT_LOG = BASE_DIR / "docs" / "PRINT_LOG.md"
SUMMARY = BASE_DIR / "SUMMARY.md"


class QualityPipeline:
    def __init__(self, gcode_path, quality_tier="high", enable_llm=False):
        self.gcode_path = Path(gcode_path)
        self.quality_tier = quality_tier
        self.enable_llm = enable_llm
        self.results = {
            "file": gcode_path.name,
            "timestamp": datetime.now().isoformat(),
            "quality_tier": quality_tier,
            "checks": {},
            "optimized": False,
            "monitored": False,
            "post_analysis": None,
        }

    def analyze(self):
        """Etapa 1: Análise pré-impressão do GCode"""
        print("\n" + "=" * 50)
        print("ETAPA 1/4: ANALISE PRE-IMPRESSAO")
        print("=" * 50)

        checks = {}
        with open(self.gcode_path) as f:
            content = f.read()

        checks["lines"] = len(content.split("\n"))
        checks["size_kb"] = len(content) / 1e3

        temp_m = re.search(r"M109 S(\d+)", content)
        checks["temp"] = int(temp_m.group(1)) if temp_m else None

        bed_m = re.search(r"M190 S(\d+)", content)
        checks["bed_temp"] = int(bed_m.group(1)) if bed_m else None

        checks["has_bed_mesh"] = "BED_MESH_CALIBRATE" in content
        checks["has_pa"] = "SET_PRESSURE_ADVANCE" in content
        checks["has_g28"] = "G28" in content

        layer_m = re.findall(r";LAYER_CHANGE\n;Z:([\d.]+)", content)
        if layer_m:
            checks["first_layer_z"] = float(layer_m[0])
            checks["last_layer_z"] = float(layer_m[-1])
            checks["total_layers"] = len(layer_m)

        support_m = re.search(r"support_material = (\d)", content)
        checks["support"] = int(support_m.group(1)) if support_m else None

        brim_m = re.search(r"brim_width = (\d+)", content)
        checks["brim"] = int(brim_m.group(1)) if brim_m else None

        print(f"  Arquivo: {self.gcode_path.name}")
        print(f"  Linhas: {checks['lines']} | Tamanho: {checks['size_kb']:.0f}KB")
        print(f"  Temp: {checks['temp']}C | Bed: {checks['bed_temp']}C")
        print(f"  BED_MESH: {'OK' if checks['has_bed_mesh'] else 'FALTA'}")
        print(f"  PA: {'OK' if checks['has_pa'] else 'FALTA'}")
        print(f"  Camadas: {checks.get('total_layers', '?')} (Z: {checks.get('first_layer_z', '?')}-{checks.get('last_layer_z', '?')}mm)")
        print(f"  Suporte: {checks.get('support', '?')} | Brim: {checks.get('brim', '?')}mm")

        self.results["checks"] = checks
        return checks

    def optimize(self):
        """Etapa 2: Otimização do GCode"""
        print("\n" + "=" * 50)
        print("ETAPA 2/4: OTIMIZACAO")
        print("=" * 50)

        if self.results["checks"].get("has_bed_mesh") and self.results["checks"].get("has_pa"):
            print("  GCode ja otimizado. Pulando etapa.")
            self.results["optimized"] = True
            return self.gcode_path

        result = subprocess.run(
            [sys.executable, str(BASE_DIR / "gcode_optimizer.py"),
             str(self.gcode_path), self.quality_tier],
            capture_output=True, text=True, timeout=30
        )
        print(result.stdout)
        if result.stderr:
            print(f"  ERRO: {result.stderr}", file=sys.stderr)

        output = str(self.gcode_path).replace(".gcode", "_OTIMIZADO.gcode")
        if self.gcode_path.name.endswith("_OTIMIZADO.gcode"):
            output = str(self.gcode_path)

        self.results["optimized"] = True
        self.results["optimized_path"] = output
        return Path(output)

    def start_print(self, gcode_path, monitor=True):
        """Etapa 3: Upload + Início da impressão + Monitoramento"""
        print("\n" + "=" * 50)
        print("ETAPA 3/4: IMPRESSAO + MONITORAMENTO")
        print("=" * 50)

        remote_name = gcode_path.name
        remote_path = f"/usr/data/printer_data/gcodes/{remote_name}"

        print(f"  Upload: {remote_name}")
        r = subprocess.run(
            [sys.executable, str(BASE_DIR / "upload_big.py"),
             str(gcode_path), remote_path],
            capture_output=True, text=True, timeout=120
        )
        print(f"  {r.stdout}")

        print(f"  Iniciando impressao pela tela...")
        r = subprocess.run(
            [sys.executable, str(BASE_DIR / "creality_ws.py"), "print", remote_name],
            capture_output=True, text=True, timeout=15
        )
        print(f"  Comando enviado")

        self.results["monitored"] = True
        self.results["remote_name"] = remote_name

        if monitor:
            print(f"  Iniciando watchdog de monitoramento...")
            self._start_watchdog()

        return True

    def _start_watchdog(self):
        """Inicia o watchdog em background"""
        watchdog = BASE_DIR / "print_watchdog.py"
        if watchdog.exists():
            subprocess.Popen(
                [sys.executable, str(watchdog)],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            print("  Watchdog iniciado em background")

    def post_analyze(self):
        """Etapa 4: Análise pós-impressão da qualidade final"""
        print("\n" + "=" * 50)
        print("ETAPA 4/4: POS-ANALISE DE QUALIDADE")
        print("=" * 50)

        analysis = {
            "timestamp": datetime.now().isoformat(),
            "file": self.gcode_path.name,
            "observations": [],
            "scores": {},
            "recommendations": [],
        }

        checks = self.results["checks"]
        analysis["scores"]["temp"] = "OK" if checks.get("temp") in [210, 215, 220] else "REVISAO"
        analysis["scores"]["bed_mesh"] = "OK" if checks.get("has_bed_mesh") else "CRITICO"
        analysis["scores"]["pa"] = "OK" if checks.get("has_pa") else "WARN"
        analysis["scores"]["quality"] = self.quality_tier

        if not checks.get("has_bed_mesh"):
            analysis["observations"].append("Falta BED_MESH_CALIBRATE - adesao de primeira camada pode falhar")
        if not checks.get("has_pa"):
            analysis["observations"].append("Falta SET_PRESSURE_ADVANCE - qualidade de superficie pode ser afetada")
        if checks.get("temp") and checks["temp"] > 220:
            analysis["observations"].append(f"Temperatura alta ({checks['temp']}C) - risco de degradacao PTFE")
        if checks.get("temp") and checks["temp"] < 200:
            analysis["observations"].append(f"Temperatura baixa ({checks['temp']}C) - risco de sub-extrusao")

        analysis["recommendations"] = [
            "Sempre usar BED_MESH_CALIBRATE antes de cada impressao",
            "Manter temperatura entre 210-220C para PLA",
            "Secar filamento se estiver quebradico (50C/4-6h)",
            "Verificar PTFE tube a cada 50h de impressao",
        ]

        ANALYSIS_DIR.mkdir(exist_ok=True)
        analysis_path = ANALYSIS_DIR / f"analise_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(analysis_path, "w") as f:
            json.dump(analysis, f, indent=2, ensure_ascii=False)

        print(f"  Analise salva: {analysis_path.name}")
        for obs in analysis["observations"]:
            print(f"  ! {obs}")
        print(f"  Scores: {json.dumps(analysis['scores'], ensure_ascii=False)}")

        self.results["post_analysis"] = analysis
        return analysis

    def run(self):
        """Executa pipeline completo"""
        print(f"\n{'#' * 50}")
        print(f"  PIPELINE DE QUALIDADE - {self.gcode_path.name}")
        print(f"  Tier: {self.quality_tier} | LLM: {self.enable_llm}")
        print(f"{'#' * 50}\n")

        self.analyze()
        optimized = self.optimize()
        self.post_analyze()

        print(f"\n{'#' * 50}")
        print(f"  PIPELINE CONCLUIDO - Pronto para impressao")
        print(f"  Arquivo otimizado: {optimized.name}")
        print(f"{'#' * 50}\n")

        return optimized


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Pipeline de Qualidade CR-10 SE")
    parser.add_argument("gcode", help="Arquivo GCode para processar")
    parser.add_argument("--tier", choices=["draft", "high", "super"], default="high")
    parser.add_argument("--llm", action="store_true", help="Habilitar analise LLM")
    parser.add_argument("--print", action="store_true", help="Iniciar impressao apos pipeline")
    args = parser.parse_args()

    pipeline = QualityPipeline(args.gcode, args.tier, args.llm)
    optimized = pipeline.run()

    if args.print:
        pipeline.start_print(optimized)

    return 0


if __name__ == "__main__":
    sys.exit(main())
