# Processo Sequencial de Atuação — CR-10 SE

## 🧠 Evolução do Conhecimento sobre a CR-10 SE

### Descoberta Crítica: Tela vs API
Durante a sessão, identificamos que a **tela da CR-10 SE** é o método mais confiável
para iniciar impressões. Esta descoberta é resultado de múltiplas tentativas:

| Método | Confiabilidade | Observação |
|--------|---------------|------------|
| ✅ **Tela da impressora** | **100%** | Inicia via `SDCARD_PRINT_FILE` na API nativa do Klipper |
| ⚠️ **Klipper Native API** (socket Unix) | ~90% | Requer script remoto Python, sem `socat` |
| ❌ **WebSocket opGcodeFile** | ~50% | `cx_ai_middleware` valida/rejeita comandos SET |
| ❌ **/tmp/printer PTY** | ~30% | Buffer limitado, sem flow control |

### Por que a Tela é Melhor?
A CR-10 SE roda um middleware proprietário (`cx_ai_middleware`) que:
- Filtra comandos SET recebidos via WebSocket (porta 9999)
- Valida `opGcodeFile` contra regras desconhecidas
- **Não afeta** comandos originados da tela touchscreen
- A tela envia comandos diretamente ao Klipper via socket Unix

### Lições Aprendidas
1. Upload do GCode via `upload_big.py` → sempre funciona
2. Iniciar pela **tela** → sempre funciona (arquivo aparece na lista)
3. Iniciar via WebSocket → funciona *às vezes*, sem padrão claro
4. PTFE a 240°C degrada → temperatura fixada em 215°C
5. BED_MESH_CALIBRATE antes de cada print → essencial para adesão

## Regra de Ouro
**Nenhum arquivo será impresso sem passar pelo pipeline de qualidade.**

---

## Fluxo Completo (Obrigatório para Toda Impressão)

```
┌─────────────────────────────────────────────────────────┐
│ 1. STL → FATIAMENTO (PrusaSlicer/OrcaSlicer)           │
│    - Definir orientação ótima (evitar suportes)         │
│    - Brim 8mm para peças com pouca área de base         │
│    - Temperatura: 215°C bico / 60°C mesa                │
│    - Layer height: 0.20mm (0.35mm primeira)              │
│    - Velocidade: 60mm/s perímetros, 80mm/s preenchimento │
└────────────────────────┬────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────┐
│ 2. PIPELINE DE QUALIDADE (quality_pipeline.py)          │
│    a) ANÁLISE PRÉ-IMPRESSÃO                             │
│       - Verifica temperatura (deve ser 210-220°C)       │
│       - Verifica BED_MESH_CALIBRATE (obrigatório)       │
│       - Verifica SET_PRESSURE_ADVANCE (obrigatório)     │
│       - Verifica G28 (homing)                           │
│       - Registra camadas, tamanho, brim, suportes       │
│                                                         │
│    b) OTIMIZAÇÃO AUTOMÁTICA                             │
│       - Injeta BED_MESH_CALIBRATE se ausente            │
│       - Injeta SET_PRESSURE_ADVANCE ADVANCE=0           │
│       - Corrige default_extruder_temp para 215°C        │
│       - Ajusta qualidade (draft/high/super)             │
│                                                         │
│    c) PÓS-ANÁLISE (pré-impressão)                       │
│       - Salva relatório JSON em /analises/              │
│       - Gera recomendações de ajuste                    │
└────────────────────────┬────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────┐
│ 3. UPLOAD + INÍCIO                                      │
│    - upload_big.py → envia via SSH (base64)              │
│    - creality_ws.py print → inicia pela tela             │
│    (OU iniciar manualmente pela tela da impressora)     │
└────────────────────────┬────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────┐
│ 4. MONITORAMENTO (print_watchdog.py)                    │
│    - Captura frame da câmera a cada 15s                 │
│    - OpenCV:                                            │
│      • Stall do nozzle (optical flow)                   │
│      • Spaghetti (filamento solto)                       │
│      • Mudança na área de impressão                     │
│      • Altura da camada                                 │
│    - Se anomalia:                                       │
│      • WARN: salva frame em /falhas_detectadas/         │
│      • FAIL: para impressão automaticamente             │
│    - LLM (opcional): confirma falhas com visão computacional│
└────────────────────────┬────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────┐
│ 5. PÓS-IMPRESSÃO                                        │
│    - Remover peça da mesa                               │
│    - Inspecionar qualidade visualmente                   │
│    - Registrar resultado em PRINT_LOG.md                │
│    - Se falha: analisar causa raiz e ajustar            │
│    - Se sucesso: validar encaixe com outras peças       │
└─────────────────────────────────────────────────────────┘
```

## Checklist de Qualidade (Pós-Impressão)

| Item | Critério |
|------|----------|
| Primeira camada | ✅ Sem descolamento, boa adesão |
| Camadas superiores | ✅ Sem gaps, boa união entre camadas |
| Suportes (se houver) | ✅ Fácil remoção, sem marcas profundas |
| Precisão dimensional | ✅ Medir com paquímetro vs modelo 3D |
| Acabamento superficial | ✅ Sem blobs, zits, stringing |
| Encaixe com outras peças | ✅ Pressão justa sem folga |

## Ajustes Comuns por Problema

| Problema | Causa Provável | Ajuste |
|----------|---------------|--------|
| Descolamento 1ª camada | Bed mesh desatualizado | Rodar BED_MESH_CALIBRATE |
| Stringing | Retração baixa | Aumentar retract_length 2→3mm |
| Blobs/Zits | Pressure Advance | Ajustar SET_PRESSURE_ADVANCE |
| Sub-extrusão | Temperatura baixa | Aumentar 5°C |
| Overhang ruim | Falta ventilação | Aumentar fan speed |
| Camadas desalinhadas | Aceleração alta | Reduzir max_accel |

## Hardening de Configuração (Printer.cfg)

| Parâmetro | Valor | Motivo |
|-----------|-------|--------|
| max_velocity | 200 mm/s | Evitar ghosting |
| max_accel | 2000 mm/s² | Qualidade de superfície |
| pressure_advance | 0.030 | Reduzir blobs |
| square_corner_velocity | 5.0 mm/s | Consistência em cantos |
