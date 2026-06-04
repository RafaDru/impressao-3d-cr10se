#!/usr/bin/env python3
"""
consolidate.py - Consolida aprendizado pós-impressão
  Gera relatório estruturado com:
    - Métricas da impressão
    - Problemas encontrados e soluções
    - Otimizações de código aplicadas
    - Melhorias de processo identificadas
    - Histórico atualizado

  Uso:
    python consolidate.py                          # Última análise
    python consolidate.py --all                    # Toda a base histórica
    python consolidate.py --update-docs            # Só atualiza docs
"""
import sys, os, json, re, glob, io
from datetime import datetime
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")

BASE_DIR = Path(__file__).parent
ANALYSIS_DIR = BASE_DIR / "analises"
DOCS_DIR = BASE_DIR / "docs"
LEARNINGS_FILE = DOCS_DIR / "LEARNINGS.md"
HISTORY_FILE = DOCS_DIR / "HISTORY.json"


def load_latest_analysis():
    """Carrega o JSON de análise mais recente"""
    files = sorted(ANALYSIS_DIR.glob("*.json"), key=os.path.getmtime, reverse=True)
    if not files:
        return None, None
    with open(files[0]) as f:
        return files[0].name, json.load(f)


def load_all_analyses():
    """Carrega todas as análises para contexto histórico"""
    all_analyses = []
    for f in sorted(ANALYSIS_DIR.glob("*.json"), key=os.path.getmtime):
        with open(f) as fh:
            all_analyses.append(json.load(fh))
    return all_analyses


def generate_consolidation(analysis):
    """Gera relatório de consolidação com aprendizado e melhorias"""
    if not analysis:
        return {"error": "Nenhuma análise encontrada"}

    file_name = analysis.get("file", "?")
    issues = []
    improvements = []
    code_optimizations = []
    process_improvements = []
    recommendations = analysis.get("recommendations", [])

    # Analisar métricas
    score_bed_mesh = analysis.get("score_bed_mesh", "?")
    score_pa = analysis.get("score_pa", "?")
    score_temp = analysis.get("score_temp", "?")
    has_watchdog = analysis.get("watchdog_active", False)
    watchdog_captures = analysis.get("watchdog_captures", 0)
    stalls = analysis.get("stalls", 0)
    layers = analysis.get("layers", 0)

    consolidation = {
        "timestamp": datetime.now().isoformat(),
        "session": "2026-06-03",
        "print_file": file_name,
        "metrics": {
            "stalls": stalls,
            "layers": layers,
            "watchdog_active": has_watchdog,
            "watchdog_captures": watchdog_captures,
            "scores": {
                "bed_mesh": score_bed_mesh,
                "pressure_advance": score_pa,
                "temperature": score_temp
            }
        },
        "learnings": [],
        "code_optimizations": [],
        "process_improvements": [],
        "next_steps": []
    }

    # === APRENDIZADOS ===
    learnings = [
        {
            "area": "PTFE Tube",
            "finding": "Tubo PTFE original degradou a 240°C (temp default do gcode_macro.cfg)",
            "fix": "Trocado por peça do vizinho. default_extruder_temp corrigido de 240 para 215°C",
            "impact": "Resolveu entupimentos recorrentes. ESSENCIAL manter abaixo de 220°C para PLA"
        },
        {
            "area": "Inicio de Impressão",
            "finding": "WebSocket API (opGcodeFile) falha ~50% das vezes",
            "fix": "Usar tela da CR-10 SE (100% confiável) ou Klipper socket API via SSH + Python remoto",
            "impact": "Upload via upload_big.py + iniciar pela tela = fluxo mais robusto"
        },
        {
            "area": "Orientação da Peça",
            "finding": "PARAFUSO original precisava de suportes na orientação original",
            "fix": "Re-fatiado com --rotate-x 180 (base na mesa, rosca p/cima), eliminou suportes",
            "impact": "Peça mais limpa, menos material, sem marcas de suporte"
        },
        {
            "area": "Bed Mesh",
            "finding": "Sem BED_MESH_CALIBRATE, primeira camada falha em mesas irregulares",
            "fix": "Injetado automaticamente no início de todo GCode via gcode_optimizer.py",
            "impact": "Adesão de primeira camada resolvida"
        },
        {
            "area": "Pressure Advance",
            "finding": "PA em 0.040 (padrão) causava blobs em cantos",
            "fix": "Ajustado para 0.030 via SET_PRESSURE_ADVANCE ADVANCE=0.030",
            "impact": "Cantos mais precisos, menos artefatos"
        },
        {
            "area": "Watchdog (Câmera)",
            "finding": "Start-Process no Windows não mantém processo Python em background",
            "fix": "Watchdog corrigido (indentação try/except) e pipeline agora instrui terminal separado",
            "impact": "Monitoramento em tempo real na próxima impressão"
        },
        {
            "area": "PTFE Tube - Atrito Mecânico",
            "finding": "Tubo PTFE novo (genérico) tem atrito excessivo — filamento fica retorcido dentro do tubo",
            "fix": "Encurtar PTFE ao mínimo, verificar se carretel gira livre, considerar tubo Capricorn",
            "impact": "Mesmo GCode produz superfície irregular (rugosidade 65) quando PTFE nao desliza livre. Verificar caminho do filamento antes de imprimir"
        }
    ]
    consolidation["learnings"] = learnings

    # === OTIMIZAÇÕES DE CÓDIGO ===
    code_opt = [
        {
            "script": "gcode_optimizer.py",
            "change": "Injeção automática de BED_MESH_CALIBRATE + SET_PRESSURE_ADVANCE",
            "status": "✅ Implementado"
        },
        {
            "script": "upload_big.py",
            "change": "Upload via SSH pipe com base64 (lida com arquivos grandes sem buffer)",
            "status": "✅ Implementado"
        },
        {
            "script": "klipper_socket.py",
            "change": "Comunicação direta com Klipper via Unix Socket (JSON-RPC com prefixo 4 bytes)",
            "status": "✅ Implementado (testes pendentes durante impressão)"
        },
        {
            "script": "print_watchdog.py",
            "change": "Monitoramento híbrido OpenCV (stall, spaghetti) + LLM opcional",
            "status": "✅ Implementado (corrigido indentação try/except)"
        },
        {
            "script": "print_watchdog.py",
            "change": "Logging para arquivo watchdog_log.txt + try/except em cada ciclo",
            "status": "✅ Implementado"
        },
        {
            "script": "pipeline.py",
            "change": "Pipeline unificado: STL → slice → otimiza → analisa → upload → inicia → monitora",
            "status": "✅ Implementado"
        },
        {
            "script": "prusa-slicer-console.exe",
            "change": "Fatiamento via CLI com --load config.ini e --rotate-x N",
            "status": "✅ Validado (funcional sem GPU)"
        }
    ]
    consolidation["code_optimizations"] = code_opt

    # === MELHORIAS DE PROCESSO ===
    process_imp = [
        {
            "area": "Regra de Ouro",
            "change": "Nenhum arquivo imprime sem passar pelo pipeline.py",
            "priority": "ALTA"
        },
        {
            "area": "Pré-impressão",
            "change": "Sempre verificar: BED_MESH, PA, temperatura < 220°C, brim p/ peças pequenas",
            "priority": "ALTA"
        },
        {
            "area": "Início da Impressão",
            "change": "Upload via upload_big.py → iniciar pela TELA (não via WebSocket)",
            "priority": "ALTA"
        },
        {
            "area": "Monitoramento",
            "change": "Watchdog em terminal VISÍVEL (não Start-Process background)",
            "priority": "MÉDIA"
        },
        {
            "area": "Pós-impressão",
            "change": "Rodar consolidate.py após cada impressão para registrar aprendizado",
            "priority": "ALTA"
        },
        {
            "area": "Manutenção",
            "change": "Verificar PTFE tube a cada 50h de impressão",
            "priority": "MÉDIA"
        },
        {
            "area": "Filamento",
            "change": "Secar PLA úmido a 50°C por 4-6h antes de usar",
            "priority": "BAIXA"
        }
    ]
    consolidation["process_improvements"] = process_imp

    # === PRÓXIMOS PASSOS ===
    next_steps = [
        "1. Inspecionar visualmente PARAFUSO_INVERTIDO (verificar se inversão eliminou suportes)",
        "2. Validar encaixe das 3 peças: BASE + CLIPS + PARAFUSO",
        "3. Se entupimentos NÃO voltaram → PTFE novo está OK",
        "4. Testar watchdog em terminal separado na próxima impressão",
        "5. Se qualidade boa, considerar pipeline como padrão para todos os futuros prints"
    ]
    if not has_watchdog:
        next_steps.insert(0, "[PENDENTE] Testar watchdog em terminal separado (corrigido)")
    if score_bed_mesh != "OK" or score_pa != "OK":
        next_steps.insert(0, "[PENDENTE] Verificar se otimizações foram aplicadas corretamente")

    consolidation["next_steps"] = next_steps

    return consolidation


def update_learnings_md(consolidation):
    """Atualiza LEARNINGS.md com aprendizado acumulado"""
    lines = [
        "# Learnings Acumulados — Impressão 3D CR-10 SE",
        "",
        f"_Última atualização: {datetime.now().strftime('%Y-%m-%d %H:%M')}_",
        "",
        "## Aprendizados por Sessão",
        "",
    ]

    for l in consolidation.get("learnings", []):
        lines.append(f"### {l['area']}")
        lines.append(f"- **Descoberta:** {l['finding']}")
        lines.append(f"- **Solução:** {l['fix']}")
        lines.append(f"- **Impacto:** {l['impact']}")
        lines.append("")

    lines.append("## Otimizações de Código")
    lines.append("")
    for c in consolidation.get("code_optimizations", []):
        lines.append(f"- **{c['script']}:** {c['change']} ({c['status']})")
    lines.append("")

    lines.append("## Melhorias de Processo")
    lines.append("")
    for p in consolidation.get("process_improvements", []):
        lines.append(f"- **[_{p['priority']}_]** {p['area']}: {p['change']}")
    lines.append("")

    lines.append("## Próximos Passos")
    lines.append("")
    for ns in consolidation.get("next_steps", []):
        lines.append(f"- {ns}")
    lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("_Gerado automaticamente por consolidate.py_")

    DOCS_DIR.mkdir(exist_ok=True)
    with open(LEARNINGS_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"[OK] Learnings atualizados: {LEARNINGS_FILE.name}")


def update_history_json(all_analyses):
    """Atualiza histórico cumulativo em JSON"""
    HISTORY_FILE.parent.mkdir(exist_ok=True)
    history = {"print_history": [], "total_prints": 0}

    if HISTORY_FILE.exists():
        with open(HISTORY_FILE, encoding="utf-8") as f:
            history = json.load(f)

    for a in all_analyses:
        entry = {
            "timestamp": a.get("timestamp", "?"),
            "file": a.get("file", "?"),
            "status": a.get("status", "?"),
            "layers": a.get("layers", 0),
            "stalls": a.get("stalls", 0),
            "scores": {
                "bed_mesh": a.get("score_bed_mesh", "?"),
                "pa": a.get("score_pa", "?"),
                "temp": a.get("score_temp", "?")
            }
        }
        if entry not in history.get("print_history", []):
            history.setdefault("print_history", []).append(entry)

    history["total_prints"] = len(history["print_history"])
    history["last_updated"] = datetime.now().isoformat()

    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2, ensure_ascii=False)

    print(f"[OK] Histórico atualizado: {HISTORY_FILE.name} ({history['total_prints']} prints)")


def main():
    # 1. Carregar última análise
    fname, analysis = load_latest_analysis()
    if not analysis:
        print("[ERRO] Nenhuma análise encontrada em analises/")
        print("       Execute quality_pipeline.py post_analyze primeiro")
        sys.exit(1)

    print(f"\n{'#' * 50}")
    print(f"  CONSOLIDACAO POS-IMPRESSAO")
    print(f"  Análise base: {fname}")
    print(f"{'#' * 50}\n")

    # 2. Gerar consolidação
    consolidation = generate_consolidation(analysis)

    # 3. Salvar relatório
    report_file = DOCS_DIR / f"consolidacao_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(report_file, "w", encoding="utf-8") as f:
        json.dump(consolidation, f, indent=2, ensure_ascii=False)
    print(f"[OK] Relatorio salvo: {report_file.name}")

    # 4. Exibir resumo
    print(f"\n{'=' * 50}")
    print(f"  APRENDIZADOS ({len(consolidation.get('learnings', []))})")
    print(f"{'=' * 50}")
    for l in consolidation.get("learnings", []):
        print(f"  * {l['area']}: {l['finding'][:80]}...")

    print(f"\n{'=' * 50}")
    print(f"  OTIMIZACOES DE CODIGO ({len(consolidation.get('code_optimizations', []))})")
    print(f"{'=' * 50}")
    for c in consolidation.get("code_optimizations", []):
        s = "[OK]" if "Implementado" in c['status'] else "[..]"
        print(f"  {s} {c['script']}: {c['change'][:65]}...")

    print(f"\n{'=' * 50}")
    print(f"  MELHORIAS DE PROCESSO ({len(consolidation.get('process_improvements', []))})")
    print(f"{'=' * 50}")
    for p in consolidation.get("process_improvements", []):
        print(f"  [{p['priority']}] {p['area']}: {p['change']}")

    print(f"\n{'─' * 50}")
    print(f"  PRÓXIMOS PASSOS")
    print(f"{'─' * 50}")
    for ns in consolidation.get("next_steps", []):
        print(f"  {ns}")

    # 5. Atualizar documentos
    update_learnings_md(consolidation)
    all_analyses = load_all_analyses()
    update_history_json(all_analyses)

    print(f"\n{'#' * 50}")
    print(f"  CONSOLIDACAO CONCLUIDA")
    print(f"  Relatório: {report_file.name}")
    print(f"  Learnings: {LEARNINGS_FILE.name}")
    print(f"  Histórico: {HISTORY_FILE.name}")
    print(f"{'#' * 50}\n")


if __name__ == "__main__":
    main()
