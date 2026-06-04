# Documentação - CR-10 SE (F003)
## Análise Completa e Avanços de Pesquisa

---

## 1. Informações da Impressora

| Parâmetro | Valor |
|-----------|-------|
| **Hostname** | CR10SE-3C89 |
| **Modelo** | F003 (CR-10 SE) |
| **Versão Firmware** | V1.1.0.28 |
| **Firmware Base** | Klipper (Creality OS) |
| **Display** | DWIN V1.1.0.28 |

---

## 2. Arquitetura de Comunicação

### Portas Disponíveis
| Porta | Serviço | Status |
|-------|---------|--------|
| 80 | HTTP (Web Interface) | ✅ Aberta |
| 8080 | Video Stream (MJPEG) | ✅ Aberta |
| 9999 | WebSocket (API) | ✅ Aberta |
| 22 | SSH | ❌ Fechada |
| 7125 | Moonraker API | ❌ Fechada |

### WebSocket (9999)
- **Protocolo**: JSON via WebSocket
- **Método de envio**: `{"jsonrpc": "2.0", "method": "gcode/script", "params": {"script": "GCODE"}}`
- **Retorno**: Status atual da impressora (sempre retorna full state)

### API REST (HTTP)
- **Limitada**: Não suporta execução de GCode
- **Somente leitura**: Retorna status
- **Upload**: Endpoint `/upload` disponível (para upload de arquivos GCode)

---

## 3. Parâmetros Atuais

| Parâmetro | Valor Atual | Valor Recomendado | Status |
|-----------|-------------|-------------------|--------|
| **Velocidade Máx** | 600 mm/s | 150-200 mm/s | ⚠️ ALTO |
| **Aceleração** | 8000 mm/s² | 1000-1500 mm/s² | ⚠️ ALTO |
| **Corner Velocity** | 5 mm/s | 5-10 mm/s | ✅ OK |
| **Pressure Advance** | 0.04 | 0.04-0.06 | ✅ OK |
| **Bed Mesh** | Não realizado | Obrigatório | ❌ ERRO |
| **Autohome** | X:1 Y:1 Z:1 | OK | ✅ OK |

---

## 4. Comandos Testados

### WebSocket - Comandos GET
| Comando | Resultado |
|---------|-----------|
| `reqProbedMatrix` | ✅ Retorna status completo |
| `reqPrintObjects` | ✅ Retorna objetos |
| `reqGcodeFile` | ✅ Retorna lista arquivos |
| `reqTime` | ✅ Retorna horário |
| `reqWifiList` | ✅ Retorna redes WiFi |
| `reqZOffset` | ✅ Retorna Z-Offset |
| `reqAutoLevel` | ✅ Retorna nível automático |
| `reqNetStatus` | ❌ Timeout |
| `reqConfig` | ❌ Timeout |
| `reqFans` | ❌ Timeout |
| `reqLED` | ❌ Timeout |
| `reqVersion` | ❌ Timeout |

### WebSocket - Comandos SET
| Comando | Resultado |
|---------|-----------|
| `setHome` | ⚠️ Responde mas não executa |
| `setFanSpeed` | ❌ Timeout |
| `setNozzleTemp` | ❌ Timeout |
| `setBedTemp` | ❌ Timeout |

### GCode via WebSocket
| Comando | Resultado |
|---------|-----------|
| `M105` (temps) | ⚠️ Retorna status, não executa |
| `G28` (home) | ⚠️ Retorna status, não executa |
| `G29` (bed level) | ⚠️ Retorna status, não executa |
| `M106` (fan) | ⚠️ Retorna status, não executa |
| `SET_PIN` | ⚠️ Retorna status, não executa |

---

## 5. PROBLEMA DESCOBERTO

**A API WebSocket da impressora é SOMENTE LEITURA!**

Os comandos enviados são aceitos mas **não são executados** - a impressora sempre retorna o status atual. Isso significa:
- Não é possível iniciar calibração via API
- Não é possível controlar temperatura via API
- Não é possível mover eixos via API

---

## 6. Soluções para Acesso Direto

### Opção 1: Habilitar Root via Interface (RECOMENDADO)
Según la wiki de Creality, hay un tutorial para habilitar root:
- Actualizar firmware para V1.1.0.27 o superior
- Navegar a: Configuración → Otros → Opciones avanzadas → Cuenta Root
- Aceptar disclaimer y esperar 30 segundos
- Obtener contraseña generada

**Fuente**: https://wiki.creality.com/en/cr-series/cr-10-se/quick-start-guide/firmware-open-source/tutorial-on-opening-root-permissions

### Opção 2: SSH via Creality Helper Script
Una vez con acceso root:
1. Conectar via SSH: `ssh root@192.168.18.200`
2. Ejecutar `./installer.sh`
3. Instalar: Moonraker, Mainsail/Fluidd, Klipper

### Opção 3: Firmware Personalizado
- Descargar de: https://github.com/CrealityOfficial/CR-10SE_Klipper
- Modificar `printer.cfg` para parâmetros desejados
- Recompilar y actualizar

---

## 7. Ventoinha da Placa (MainBoardFan)

### Análise
```
[output_pin MainBoardFan]
pin: !PB1
```

### Conclusão
- **Comportamento**: Liga automaticamente com energia (hardwired)
- **Função**: Resfriar a placa-mãe (segurança)
- **Controlável**: ❌ Não via software
- **Solução**: Substituir por ventoinha mais silenciosa (ex: Noctua 40mm 12V)

### Temperatura MCU
```
[temperature_sensor mcu_temp]
sensor_type: temperature_mcu
min_temp: 0
max_temp: 100
```
A ventoinha provavelmente Liga quando MCU > 50-60°C

---

## 8. Firmware - Estrutura de Arquivos

### Repositório Oficial
- **URL**: https://github.com/CrealityOfficial/CR-10SE_Klipper
- **Licença**: GPL-3.0
- **Versão**: V1.1.0.27

### Arquivos de Configuração
```
config/F003/
├── printer.cfg          # Config principal (Klipper)
├── printer_params.cfg   # Parâmetros (temps padrão)
├── gcode_macro.cfg      # Macros GCode
├── factory_printer.cfg # Configuração de fábrica
└── sensorless.cfg       # Configuração sensorless
```

### Configurações Importantes (printer.cfg)
```ini
[printer]
max_velocity: 600
max_accel: 8000
max_accel_to_decel: 5000
square_corner_velocity: 5.0

[extruder]
pressure_advance: 0.04
nozzle_diameter: 0.400
filament_diameter: 1.750

[tmc2209 stepper_x]
run_current: 0.65

[tmc2209 stepper_y]
run_current: 0.6

[tmc2209 stepper_z]
run_current: 0.8

[tmc2209 extruder]
run_current: 0.7

[bed_mesh]
mesh_min: 5,5
mesh_max: 215,215
probe_count: 7,7
algorithm: bicubic
```

---

## 9. Arquivos Criados

### Scripts Python
| Arquivo | Função |
|---------|--------|
| `creality_printer.py` | Cliente principal |
| `client_final.py` | Cliente finais comandos |
| `test_printer.py` | Scripts de teste |
| `run_calibration.py` | Rotina de calibração |
| `printer_tcp.py` | Testes de rede |
| `send_gcode.py` | Envio de GCode |
| `test_api.py` | Testes de API |
| `test_http.py` | Testes HTTP |

### Documentação
| Arquivo | Função |
|---------|--------|
| `calibration.gcode` | GCode de calibração |
| `requirements.txt` | Dependências Python |
| `relatorio_diagnostico.md` | Relatório inicial |

---

## 10. Próximos Passos Recomendados

### Para Controlar a Impressora:

1. **Habilitar Root** (Recomendado)
   - Atualizar firmware para V1.1.0.27+
   - Seguir tutorial Creality Wiki
   - Acessar via SSH

2. **Via Interface Web**
   - Usar botões de calibração manualmente
   - Fazer upload de arquivos GCode

3. **ViaUSB Serial**
   - Conectar cabo USB diretamente
   - Usar software como Pronterface

### Para Calibração:
1. Executar Bed Leveling manualmente na interface
2. Ajustar parâmetros no `printer.cfg`
3. Atualizar firmware com configurações otimizadas

---

## 11. Referências

- [Creality CR-10 SE Klipper (GitHub)](https://github.com/CrealityOfficial/CR-10SE_Klipper)
- [Creality Wiki - Root Permissions](https://wiki.creality.com/en/cr-series/cr-10-se/quick-start-guide/firmware-open-source/tutorial-on-opening-root-permissions)
- [Klipper Documentation](https://www.klipper3d.org/)
- [SimplyPrint CR-10 SE Guide](https://simplyprint.io/setup-guide/creality/cr-10-se/klipper-powered)
- [Klipper Pressure Advance](https://www.klipper3d.org/Pressure_Advance.html)

---

*Documento criado em: 2026-05-05*
*Impressora: CR10SE-3C89 (F003)*