; ===== INÍCIO - BLOCO OTIMIZADO PELO AGENTE 3D =====
; Otimizado em: 2026-05-29 10:40:45
; Material detectado: PLA
M117 AGENTE_3D - OTIMIZANDO...
G28 ; Home todos os eixos
BED_MESH_CALIBRATE ; Calibração automática da mesa
M117 NIVELAMENTO OK - AQUECENDO...
M140 S65 ; Aquecimento prévio da mesa
M104 S215 ; Aquecimento prévio do bico
M190 S65 ; Aguarda mesa estabilizar
M109 S215 ; Aguarda bico estabilizar
M117 INICIANDO IMPRESSÃO...
; ===== FIM BLOCO AGENTE 3D =====

8����-i���b����&�Hq1y˭jwhm���jֿ������jֿ��z�� 4�����6�Z�(u��u����e; PID_TUNE_HOTEND_NO_FAN.gcode
; Recalibra o PID do hotend SEM ventoinha (para evitar verify_heater error)
; Duração estimada: ~8 minutos

G90 ; Absolute positioning
G1 X110 Y110 Z50 F3000 ; Move to center, raise Z

; Make sure fan is OFF
M107

; Start PID calibration at 220C without fan
PID_CALIBRATE HEATER=extruder TARGET=220

; After PID tune completes, Klipper will auto-save

------WebKitFormBoundaryylSE7Hh8p8BpzfhB--
