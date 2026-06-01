"""
config.py
=========
Parámetros globales del backend de simulación
Juego: Folclor Maldito

Este archivo es la única fuente de verdad para todos los parámetros
de los cinco modelos. Cualquier ajuste de balance del juego se hace
aquí — ni en el código del modelo ni en Godot directamente.

Cuando tu compañero integre los modelos en GDScript, replica estas
constantes en un archivo config.gd o como constantes en el autoload
del juego. Si cambian un valor aquí, lo cambian allá también.

Uso
---
    from config import *           # importar todo
    from config import LAMBDA_CAM  # importar uno específico
"""

# ═════════════════════════════════════════════════════════════════════
# SEMILLAS PRNG
# Cada modelo usa una semilla distinta para garantizar independencia
# entre los flujos de números pseudoaleatorios.
# ═════════════════════════════════════════════════════════════════════

SEED_LCG  = 10000
SEED_MULT = 10001
SEED_ADIT = 10002


# ═════════════════════════════════════════════════════════════════════
# MODELO 1 — Caminatas Aleatorias (Criaturas menores)
# ═════════════════════════════════════════════════════════════════════

# Dimensiones del grid de navegación (en celdas)
# Debe coincidir con el tamaño real del nivel en Godot
GRID_W           = 20
GRID_H           = 12


# Número de pasos a simular en validación standalone
N_PASOS_CAMINATA = 200
N_TRAYECTORIAS   = 300   # trayectorias del ensemble para estadísticas


# ═════════════════════════════════════════════════════════════════════
# MODELO 2 — Colas M/M/1 (Sistema de Cámara Fotográfica)
# ═════════════════════════════════════════════════════════════════════

# Tasa de llegada de intentos de foto (intentos/segundo)
# Representa cuán activamente el jugador intenta disparar.
# Rango razonable: 0.20 (relajado) a 0.55 (frenético)
LAMBDA_CAM       = 0.40

# Tasa de servicio de la cámara sin power-up (fotos/segundo)
# Inverso del tiempo de recarga: mu=0.60 → recarga en ~1.67 seg en promedio
MU_CAM_NORMAL    = 0.60

# Tasa de servicio con power-up "cámara rápida"
# mu=0.85 → recarga en ~1.18 seg en promedio (30% más rápida)
MU_CAM_RAPIDA    = 0.85

# Factor de utilización por defecto: rho = LAMBDA / MU
# Con los valores base: rho = 0.40/0.60 = 0.667 (sistema estable)
# IMPORTANTE: siempre debe cumplirse LAMBDA_CAM < MU_CAM_NORMAL

# Número de disparos a simular en validación standalone
N_CLIENTES_COLAS = 10000



# ═════════════════════════════════════════════════════════════════════
# MODELO 3 — Monte Carlo (Sistema de Cofres y Recompensas)
# ═════════════════════════════════════════════════════════════════════

# Distribución de probabilidad de recompensas.
# Debe sumar exactamente 1.0.
# Para cambiar la dificultad, ajusta "trampa" y redistribuye el resto.
RECOMPENSAS = {
    "camara_rapida": 0.20,   # aumenta MU_CAM a MU_CAM_RAPIDA
    "vida_extra"   : 0.15,   # restaura 1 vida (máx 3)
    "escudo"       : 0.20,   # absorbe 1 impacto del mito
    "stamina"      : 0.20,   # aumenta velocidad de movimiento temporalmente
    "trampa"       : 0.25,   # cofre vacío — no da beneficio
}

# Configuraciones de dificultad para el sistema de cofres
RECOMPENSAS_DIFICIL = {
    "camara_rapida": 0.10,
    "vida_extra"   : 0.08,
    "escudo"       : 0.10,
    "stamina"      : 0.12,
    "trampa"       : 0.60,
}

RECOMPENSAS_FACIL = {
    "camara_rapida": 0.35,
    "vida_extra"   : 0.30,
    "escudo"       : 0.20,
    "stamina"      : 0.15,
    "trampa"       : 0.00,
}

# Número de cofres a simular en validación standalone
N_COFRES_MONTECARLO = 500
N_SIM_RACHAS        = 5000   # iteraciones para estimación de rachas


# ═════════════════════════════════════════════════════════════════════
# MODELO 4 — Basado en Agentes (Comportamiento del Mito)
# ═════════════════════════════════════════════════════════════════════

# Posiciones iniciales en el grid (deben ajustarse al diseño del nivel)
POS_MITO_INICIAL     = (18, 9)    # esquina derecha-inferior
POS_JUGADOR_INICIAL  = (10, 6)    # centro del grid
POS_CRIATURAS        = [(5, 2), (15, 1)]   # posiciones de criaturas menores

# Radio de detección del mito (en celdas Manhattan)
# Si dist(mito, jugador) <= RADIO_DETECCION y estado >= alerta → persigue
RADIO_DETECCION_MITO    = 4
RADIO_DETECCION_CRIATURA = 3

# Factores de velocidad del mito por estado
# Multiplicador sobre la velocidad base definida en Godot
VEL_FACTOR_DORMIDO      = 0.0
VEL_FACTOR_ALERTA       = 0.5
VEL_FACTOR_PERSIGUIENDO = 1.0
VEL_FACTOR_FURIOSO      = 1.8

# Probabilidad de paso aleatorio del mito cuando está en estado alerta.
# Con P_DUDA=0.25 el mito tiene un 25% de desviarse de la ruta óptima,
# lo que introduce impredecibilidad sin perder la presión general.
# En estados persiguiendo y furioso el mito siempre avanza (P_DUDA no aplica).
P_DUDA_MITO = 0.25

# Número de ticks a simular en validación standalone
N_TICKS_AGENTES = 200


# ═════════════════════════════════════════════════════════════════════
# MODELO 5 — Dinámica de Sistemas (Agresividad del Mito)
# ═════════════════════════════════════════════════════════════════════

# Ganancia de agresividad por fotografía tomada
# Con ALPHA=50 y DT=0.1: cada foto sube A en 5 unidades
# → 5 fotos por transición de estado (0→25→50→75→100)
ALPHA_AGRESIVIDAD = 50.0

# Amplitud del ruido estocástico η(t) ~ N(0, SIGMA²)
# SIGMA=0 → comportamiento completamente determinista
# SIGMA=1.5 → fluctuaciones leves y naturales
SIGMA_RUIDO       = 1.5

# Agresividad máxima (techo del sistema)
A_MAX             = 100.0

# Paso de integración en segundos
# DT=0.1 equivale a actualizar la agresividad cada 100ms (~10fps de lógica)
# Para 60fps exactos usar DT=0.01667, pero 0.1 es suficiente para el taller
DT                = 0.1

# Umbrales de transición entre estados del mito
# Estos valores deben ser coherentes con ALPHA y DT:
# n_fotos_para_alerta       = UMBRAL_ALERTA       / (ALPHA * DT) = 5 fotos
# n_fotos_para_persiguiendo = UMBRAL_PERSIGUIENDO / (ALPHA * DT) = 10 fotos
# n_fotos_para_furioso      = UMBRAL_FURIOSO      / (ALPHA * DT) = 15 fotos
UMBRAL_ALERTA        = 25.0
UMBRAL_PERSIGUIENDO  = 50.0
UMBRAL_FURIOSO       = 75.0

# Número de ticks a simular en validación standalone
N_TICKS_DINAMICA  = 400
FOTOS_VALIDACION  = list(range(10, 110, 5))   # 20 fotos, una cada 5 ticks


# ═════════════════════════════════════════════════════════════════════
# PARÁMETROS GENERALES DEL JUEGO
# (usados por el juego en Godot, replicar como constantes en GDScript)
# ═════════════════════════════════════════════════════════════════════

# Vidas iniciales del jugador
VIDAS_INICIALES  = 3

# Duración del power-up de stamina en segundos
DURACION_STAMINA = 5.0

# Factor de velocidad con power-up de stamina
FACTOR_STAMINA   = 1.5

# Número de fotos necesarias para completar el objetivo del nivel
FOTOS_OBJETIVO   = 5


# ═════════════════════════════════════════════════════════════════════
# TABLA RESUMEN — referencia rápida para el informe
# ═════════════════════════════════════════════════════════════════════
# Modelo  | PRNG usado             | Parámetro clave         | Valor
# --------|------------------------|-------------------------|-------
# Colas   | LCG                   | λ / μ (ρ)               | 0.667
# Caminata| LCG                   | dimensiones/frontera    | 2D/acotada
# Monte C.| Multiplicativo        | P(trampa)               | 0.25
# Agentes | Mult.(mito)+LCG(crit) | α / P_DUDA_MITO         | 50/0.25
# Dinámica| Aditivo               | α, σ, Δt                | 50,1.5,0.1


if __name__ == "__main__":
    print("=" * 60)
    print("  CONFIG — Folclor Maldito")
    print("  Parámetros de simulación activos")
    print("=" * 60)
    print(f"\n  [Modelo 1 — Caminata]")
    print(f"    Grid: {GRID_W}×{GRID_H}")

    print(f"\n  [Modelo 2 — Colas]")
    print(f"    λ={LAMBDA_CAM}  μ_normal={MU_CAM_NORMAL}  μ_powerup={MU_CAM_RAPIDA}"
          f"  ρ={LAMBDA_CAM/MU_CAM_NORMAL:.4f}")

    print(f"\n  [Modelo 3 — Monte Carlo]")
    for nombre, prob in RECOMPENSAS.items():
        print(f"    {nombre:<16}: {prob:.0%}")

    print(f"\n  [Modelo 4 — Agentes]")
    print(f"    Pos mito: {POS_MITO_INICIAL}  Pos jugador: {POS_JUGADOR_INICIAL}")
    print(f"    Radio detección: {RADIO_DETECCION_MITO} celdas")
    print(f"    P_DUDA_MITO: {P_DUDA_MITO}  (prob. paso aleatorio en estado alerta)")
    print(f"    Factores velocidad: {VEL_FACTOR_DORMIDO}/{VEL_FACTOR_ALERTA}/"
          f"{VEL_FACTOR_PERSIGUIENDO}/{VEL_FACTOR_FURIOSO}")

    print(f"\n  [Modelo 5 — Dinámica]")
    print(f"    α={ALPHA_AGRESIVIDAD}  σ={SIGMA_RUIDO}  Δt={DT}  A_max={A_MAX}")
    n_fotos_alerta = UMBRAL_ALERTA / (ALPHA_AGRESIVIDAD * DT)
    n_fotos_fury   = UMBRAL_FURIOSO / (ALPHA_AGRESIVIDAD * DT)
    print(f"    Fotos para alerta: {n_fotos_alerta:.0f}  "
          f"Fotos para furioso: {n_fotos_fury:.0f}")
    print()
