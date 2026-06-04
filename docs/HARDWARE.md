# Hardware Issues & Diagnostics — CR-10 SE

## PTFE Tube Damage (CRÍTICO)

### Causa
O `gcode_macro.cfg` de fábrica tinha `variable_default_extruder_temp: 240`. Como a Creality sobrescreve temperaturas via middleware, as impressões rodavam a 220-240°C mesmo com GCode mandando 215°C. O calor excessivo degradou o PTFE tube interno (ponto de fusão do PTFE comum: ~250°C, mas degradação mecânica acelera acima de 230°C).

### Sintomas
- Entupimento após 10-30min de impressão
- Motor extruder pulando (clicking)
- Extrusão irregular ou nula
- Cold pull remove detritos marrons/escuros

### Correção Aplicada
1. `default_extruder_temp` corrigido no `gcode_macro.cfg`: 240 → **215**
2. PTFE tube invertido (lado menos danificado para baixo, no hotend)
3. Fio partido do fan soldado manualmente
4. Cold pull realizado para limpar resíduos

### Recomendação
- **Trocar PTFE tube** (canudo 4mm OD × 2mm ID) — disponível em lojas de impressão 3D (~R$15)
- Usar PTFE de **Capricorn** ou similar (revestimento resistente a altas temperaturas)

## Filamento Úmido

### Causa
PLA exposto à umidade ambiente por tempo prolongado.

### Sintomas
- Filamento quebradiço (parte sozinho na entrada do PTFE)
- Estalos durante extrusão
- Superfície do print rugosa/porosa
- Má adesão entre camadas

### Solução
- Secar em estufa a **50°C por 4-6 horas**
- Armazenar em saco hermético com sílica gel
- Imprimir com dry box se umidade ambiente > 50%

## ADXL345 — Erro Y

### Log
```
adxl345 Y: got ff vs e5
```

### Status
- **Impacto:** NÃO afeta impressão
- **Causa:** Sensor de aceleração Y descalibrado ou com ruído
- **Consequência:** Input Shaper no eixo Y pode não funcionar
- **Solução:** Ignorar (não crítico para qualidade atual)

## Hotend Fan

### Problema
O fan da hotend parou de funcionar durante sessão anterior (fio partido).

### Correção
- Fio soldado manualmente
- Ventoinha funciona normalmente após solda
- PTFE tube invertido durante o reparo

## Cronologia de Falhas

```
26/05 — Primeira impressão longa (~3h) com 240°C → PTFE começa a degradar
27/05 — Entupimentos recorrentes, cold pulls frequentes
29/05 — Multiple prints falham (entupimento)
03/06 — default_extruder_temp corrigido para 215°C
03/06 — PTFE invertido, fio soldado, cold pull
03/06 — BASE impressa com sucesso (~72min, 90%)
```
