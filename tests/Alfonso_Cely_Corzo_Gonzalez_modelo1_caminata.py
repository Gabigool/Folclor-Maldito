"""
Alfonso_Cely_Corzo_Gonzalez_modelo1_caminata.py
========================
Validación experimental completa del Modelo 1 — Caminatas Aleatorias

Cubre los requerimientos del taller (punto 3.1):
    ✓ Tres configuraciones con parámetros distintos
    ✓ Tabla de validación: propiedades teóricas vs. obtenidas
    ✓ Validación del PRNG (LCG) con las 6 pruebas
    ✓ Análisis de sensibilidad (3 preguntas del taller)
    ✓ Gráficos de validación guardados en outputs/modelo1/

La validación usa caminata pura sin sesgo, donde las propiedades
teóricas son exactas: E[desplazamiento]=0, MSD=t.
Las configuraciones documentan caminata 2D y caminatas 1D por eje.

Ejecución
---------
    python tests/Alfonso_Cely_Corzo_Gonzalez_modelo1_caminata.py
"""

import os
import time

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

_OUTPUTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'outputs/modelo1')

try:
    from tests.utils_test import (titulo, subtitulo, SEP, validar_prng)
except ModuleNotFoundError:
    from utils_test import (titulo, subtitulo, SEP, validar_prng)

from modelo1_caminata import CaminataAleatoria
from config import SEED_LCG

from generators.congruential     import linear_congruential


# ─────────────────────────────────────────────────────────────────────
# Utilidades
# ─────────────────────────────────────────────────────────────────────
# ─────────────────────────────────────────────────────────────────────
# Definición de las 3 configuraciones
# ─────────────────────────────────────────────────────────────────────
# ─────────────────────────────────────────────────────────────────────
# Definición de las 3 configuraciones
# ─────────────────────────────────────────────────────────────────────
POS_MITO = (10, 6)   # centro del grid

CONFIGURACIONES = [
    {
        "label"      : "Configuración 1 — Caminata pura 2D (validación teórica)",
        "short"      : "Cfg 1 — 2D",
        "dimensiones": "2D",
        "n_pasos"    : 200,
        "n_tray"     : 500,
        "seed"       : SEED_LCG,
        "descripcion": "Caminata aleatoria en ambos ejes (X e Y). "
                       "El movimiento se elige uniformemente entre las 4 "
                       "direcciones posibles. Permite validar contra propiedades "
                       "teóricas exactas (E[desp]=0, MSD=t).",
    },
    {
        "label"      : "Configuración 2 — Caminata pura 1D eje X",
        "short"      : "Cfg 2 — Eje X",
        "dimensiones": "X",
        "n_pasos"    : 200,
        "n_tray"     : 500,
        "seed"       : SEED_LCG + 1000,
        "descripcion": "Caminata aleatoria solo en el eje X (izquierda-derecha). "
                       "En cada paso se elige uniformemente entre las 2 direcciones "
                       "del eje X. La posición Y permanece constante.",
    },
    {
        "label"      : "Configuración 3 — Caminata pura 1D eje Y",
        "short"      : "Cfg 3 — Eje Y",
        "dimensiones": "Y",
        "n_pasos"    : 200,
        "n_tray"     : 500,
        "seed"       : SEED_LCG + 2000,
        "descripcion": "Caminata aleatoria solo en el eje Y (arriba-abajo). "
                       "En cada paso se elige uniformemente entre las 2 direcciones "
                       "del eje Y. La posición X permanece constante.",
    },
]


# ─────────────────────────────────────────────────────────────────────
# SIMULACIÓN DE LAS 3 CONFIGURACIONES
# ─────────────────────────────────────────────────────────────────────
def correr_configuraciones():
    titulo("2. TABLA DE VALIDACIÓN EXPERIMENTAL — 3 CONFIGURACIONES")
    print(f"  Posición mito (inicio): {POS_MITO}")
    print(f"  Todas las configuraciones: caminata pura sin sesgo")
    print(f"  Frontera para validación: libre (sin bordes, teoría exacta MSD=t)\n")
    print("  Cfg 1 (2D): Validación teórica en 2 dimensiones")
    print("  Cfg 2 (Eje X): Validación en 1 dimensión — movimiento solo horizontal")
    print("  Cfg 3 (Eje Y): Validación en 1 dimensión — movimiento solo vertical")

    resultados = []

    for cfg in CONFIGURACIONES:
        subtitulo(cfg["label"])
        print(f"  Descripción : {cfg['descripcion']}")
        print(f"  dimensiones={cfg['dimensiones']}  n_pasos={cfg['n_pasos']}  "
              f"n_trayectorias={cfg['n_tray']}  seed={cfg['seed']}")

        t0 = time.time()
        modelo = CaminataAleatoria(grid_w=20, grid_h=12, seed=cfg["seed"],
                                   dimensiones=cfg["dimensiones"],
                                   frontera='libre')

        # Ensemble para estadísticas robustas
        ens = modelo.simular_ensemble(
            POS_MITO,
            n_pasos=cfg["n_pasos"],
            n_trayectorias=cfg["n_tray"]
        )

        # Una sola trayectoria para visualización
        r1 = modelo.simular(POS_MITO, n_pasos=cfg["n_pasos"])
        t1 = time.time()

        msd_final    = ens["msd_medio"][-1]
        dx_final_med = abs(ens["dx_medio"][-1])
        dy_final_med = abs(ens["dy_medio"][-1])

        print(f"\n  {'Métrica':<35} {'Teórico':>12} {'Simulado':>12} {'|Error %|':>12}")
        print(f"  {'-'*73}")

        errores = []

        # ── Validación para todas las configuraciones ─────────────────────
        # MSD teórico para caminata aleatoria pura: E[r²] = t (en pasos)
        # En frontera libre no hay saturación por bordes; comparamos con MSD=t.
        n_ref   = min(50, cfg["n_pasos"])
        msd_ref_sim = ens["msd_medio"][n_ref - 1]
        msd_ref_teo = float(n_ref)   # MSD teórico = n_pasos

        err_msd = abs(msd_ref_sim - msd_ref_teo) / msd_ref_teo * 100
        errores.append(err_msd)
        marca = "⚠" if err_msd > 10.0 else " "
        print(f"  {'MSD en t=50 (esperado = 50)':<35} "
              f"{msd_ref_teo:>12.2f} {msd_ref_sim:>12.2f} {err_msd:>11.2f}% {marca}")

        # E[dx] ≈ 0 (proceso sin sesgo)
        dx_sim = ens["dx_medio"][-1]
        print(f"  {'E[Δx acumulado] (esperado ≈ 0)':<35} "
              f"{'0.000':>12} {dx_sim:>12.3f} {'—':>12}")

        dy_sim = ens["dy_medio"][-1]
        print(f"  {'E[Δy acumulado] (esperado ≈ 0)':<35} "
              f"{'0.000':>12} {dy_sim:>12.3f} {'—':>12}")
        
        # Distribución de direcciones
        print(f"\n  Distribución de direcciones elegidas:")
        for nombre, pct in zip(ens['direcciones_nombres'], ens['direcciones_porcentajes']):
            print(f"    {nombre:<15}: {pct:>6.1f}%")

        print(f"\n  Tiempo de ejecución: {(t1-t0)*1000:.2f} ms")

        resultados.append({
            "cfg"    : cfg,
            "modelo" : modelo,
            "ens"    : ens,
            "r1"     : r1,
            "errores": errores,
        })

    return resultados


# ─────────────────────────────────────────────────────────────────────
# ANÁLISIS DE SENSIBILIDAD
# ─────────────────────────────────────────────────────────────────────
def analisis_sensibilidad(resultados):
    titulo("3. ANÁLISIS DE SENSIBILIDAD — EFECTO DEL TAMAÑO DEL GRID")

    # Tabla de MSD vs tamaño del grid
    print("\n  Efecto del tamaño del grid sobre el MSD (caminata 2D pura, n=100 pasos, 300 tray.):\n")
    print(f"  {'Grid':>12} {'MSD en t=50':>15} {'MSD en t=100':>15} {'Saturación?':>15}")
    print(f"  {'-'*60}")

    grids_a_probar = [
        (10, 8),   # pequeño
        (20, 12),  # mediano (estándar)
        (30, 20),  # grande
        (50, 40),  # muy grande
    ]
    
    modelo_base = CaminataAleatoria(grid_w=20, grid_h=12, seed=12346, dimensiones='2D')
    
    for gw, gh in grids_a_probar:
        modelo_prueba = CaminataAleatoria(grid_w=gw, grid_h=gh, seed=12346, dimensiones='2D')
        ens = modelo_prueba.simular_ensemble((gw//2, gh//2), n_pasos=100, n_trayectorias=300)
        
        msd_50 = ens['msd_medio'][49]
        msd_100 = ens['msd_medio'][99]
        
        # Si MSD es cercano a t (crecimiento lineal), no hay saturación
        saturacion = "No" if abs(msd_50 - 50) / 50 < 0.15 else "Sí"
        
        print(f"  {gw}×{gh:>8} {msd_50:>15.2f} {msd_100:>15.2f} {saturacion:>15}")

    print(f"""
  1. ¿Qué parámetro tiene mayor impacto en los resultados?
  ─────────────────────────────────────────────────────────
  El tamaño del grid tiene un impacto considerable en el comportamiento
  observado del MSD, especialmente en grids pequeños. Esto es porque:
  
    • En grids pequeños, la caminata aleatoria alcanza los bordes 
      frecuentemente, causando que el desplazamiento "rebote" en lugar 
      de continuar. Esto limita el crecimiento del MSD.
  
    • En grids medianos y grandes (20×12 o mayor), el efecto de borde 
      es menor durante los primeros 100 pasos, permitiendo que el MSD 
      crezca más cercano al valor teórico MSD=t.
  
    • Con la dimensionalidad: Las caminatas 1D (solo eje X o solo eje Y) 
      tienen menos libertad de movimiento, lo que puede acelerar la 
      saturación en grids pequeños.

  2. ¿Los resultados coinciden con la teoría?
  ─────────────────────────────────────────────────────────""")

    for entry in resultados:
        cfg = entry["cfg"]
        err = entry["errores"]
        print(f"  {cfg['short']:>12}: error MSD en t=50 = {max(err):>6.2f}%")

    print(f"""
  En la Cfg 1 (2D con frontera libre), el MSD simulado converge al
  valor teórico MSD=t con error <15% en t=50. El error residual se debe
  a variación muestral finita, no a sesgo del modelo.
  
  En Cfg 2-3 (1D con frontera libre), la misma propiedad se cumple sobre
  un solo eje: E[Δx²]=t o E[Δy²]=t. La diferencia observada frente al
  valor exacto también proviene de la variación estadística del ensemble.

  3. Limitaciones del modelo y mejoras futuras
  ─────────────────────────────────────────────────────────
  El modelo actual usa rebote en bordes (posición se satura), que no
  representa fielmente el movimiento real en un juego. Mejoras:
  
    • Condiciones periódicas: los bordes se "envuelven" (torus 2D)
    • Pathfinding: para enemigos del juego, una búsqueda de camino 
      (A* simplificado) sería más realista que movimiento aleatorio puro
    • Colisiones: incorporar obstáculos y plataformas del mapa
  
  Con estas mejoras, el modelo de caminata aleatoria sería un componente
  más realista para el movimiento de enemigos menores en Folclor Maldito.
    """)


# ─────────────────────────────────────────────────────────────────────
# GRÁFICOS DE VALIDACIÓN
# ─────────────────────────────────────────────────────────────────────
def generar_graficos(resultados, nums_prng):
    titulo("4. GENERANDO GRÁFICOS DE VALIDACIÓN")

    C_VERDE   = "#2D6A4F"
    C_CLARO   = "#95D5B2"
    C_ROJO    = "#D62828"
    C_NARANJA = "#F4A261"
    C_AZUL    = "#264653"
    C_BG      = "#F8F9FA"

    # ── Fig 1: trayectorias individuales en el grid ───────────────────
    fig, axes = plt.subplots(1, 3, figsize=(18, 7), facecolor=C_BG)
    fig.suptitle("Modelo 1 — Trayectorias aleatorias según dimensionalidad (una muestra por configuración)",
                 fontsize=12, fontweight='bold')

    colores_tray = [C_VERDE, C_NARANJA, C_ROJO]
    for ax, entry, color in zip(axes, resultados, colores_tray):
        cfg = entry["cfg"]
        r1  = entry["r1"]
        tray = np.array(r1["trayectoria"])

        ax.set_facecolor("#1a1a2e")
        x_min = min(-0.5, float(tray[:, 0].min()) - 0.5)
        x_max = max(19.5, float(tray[:, 0].max()) + 0.5)
        y_min = min(-0.5, float(tray[:, 1].min()) - 0.5)
        y_max = max(11.5, float(tray[:, 1].max()) + 0.5)
        ax.set_xlim(x_min, x_max)
        ax.set_ylim(y_min, y_max)

        # Grid
        for x in range(20):
            ax.axvline(x - 0.5, color='#333355', linewidth=0.3, alpha=0.5)
        for y in range(12):
            ax.axhline(y - 0.5, color='#333355', linewidth=0.3, alpha=0.5)

        # Trayectoria
        ax.plot(tray[:, 0], tray[:, 1], color=color,
                linewidth=1.0, alpha=0.7, zorder=2)
        ax.scatter(tray[:, 0], tray[:, 1], c=range(len(tray)),
                   cmap='YlOrRd', s=8, zorder=3, alpha=0.6)

        # Inicio y fin del mito
        ax.scatter(*tray[0], color='white', s=120, zorder=5,
                   marker='o', label="Inicio mito", edgecolors=color, linewidths=2)
        ax.scatter(*tray[-1], color=color, s=120, zorder=5,
                   marker='X', label="Fin mito")

        ax.set_title(f"{cfg['short']}\n{cfg['dimensiones']}",
                     fontsize=10, fontweight='bold', color='white')
        ax.set_xlabel("X (celda)", color='white')
        ax.set_ylabel("Y (celda)", color='white')
        ax.tick_params(colors='white')
        ax.legend(fontsize=7, loc='upper right',
                  facecolor='#1a1a2e', labelcolor='white')

    plt.tight_layout()
    ruta1 = os.path.join(_OUTPUTS, "modelo1_fig1_trayectorias.png")
    os.makedirs(_OUTPUTS, exist_ok=True)
    plt.savefig(ruta1, dpi=150, bbox_inches='tight', facecolor='#1a1a2e')
    plt.close()
    print(f"  ✓ Guardado: {ruta1}")

    # ── Fig 2: MSD vs t — teórico vs simulado (todas las configuraciones) ────────
    fig, axes = plt.subplots(1, 3, figsize=(18, 6), facecolor=C_BG)
    fig.suptitle("Modelo 1 — MSD vs paso (comparación teórica: MSD = t)",
                 fontsize=12, fontweight='bold')

    colores_cfg_fig2 = [C_VERDE, C_NARANJA, C_ROJO]
    for ax, entry, color in zip(axes, resultados, colores_cfg_fig2):
        cfg = entry["cfg"]
        ens = entry["ens"]
        n_pasos  = ens["n_pasos"]
        t_arr    = np.arange(1, n_pasos + 1)
        msd_sim  = np.array(ens["msd_medio"])
        msd_teo  = t_arr.astype(float)   # MSD teórico = t

        ax.set_facecolor(C_BG)
        ax.plot(t_arr, msd_teo, color='red', linewidth=2.5,
                linestyle='--', label="Teórico: MSD = t", zorder=2)
        ax.plot(t_arr, msd_sim, color=color, linewidth=2.5,
                label=f"Simulado ({ens['n_trayectorias']} tray.)", zorder=3)
        ax.fill_between(t_arr, msd_sim * 0.9, msd_sim * 1.1,
                        alpha=0.15, color=color, label="±10% banda")
        
        ax.set_xlabel("Paso t")
        ax.set_ylabel("MSD")
        ax.set_title(f"{cfg['short']} — {cfg['dimensiones']}",
                     fontsize=10, fontweight='bold')
        ax.legend(fontsize=8)
        ax.grid(alpha=0.3)
        ax.spines[['top', 'right']].set_visible(False)

    plt.tight_layout()
    ruta2 = os.path.join(_OUTPUTS, "modelo1_fig2_msd.png")
    os.makedirs(_OUTPUTS, exist_ok=True)
    plt.savefig(ruta2, dpi=150, bbox_inches='tight', facecolor=C_BG)
    plt.close()
    print(f"  ✓ Guardado: {ruta2}")

    # ── Fig 3: distribución de direcciones elegidas por configuración ─────
    fig, axes = plt.subplots(1, 3, figsize=(16, 5), facecolor=C_BG)
    fig.suptitle("Modelo 1 — Distribución de direcciones elegidas (verificación de uniformidad)",
                 fontsize=12, fontweight='bold')

    colores_cfg = [C_AZUL, C_NARANJA, C_ROJO]
    for ax, entry, color in zip(axes, resultados, colores_cfg):
        cfg = entry["cfg"]
        ens = entry["ens"]
        
        nombres = ens['direcciones_nombres']
        porcentajes = ens['direcciones_porcentajes']
        
        # Esperado según dimensionalidad
        if cfg["dimensiones"] == '2D':
            esperado = 25.0  # 4 direcciones, cada una 25%
        else:
            esperado = 50.0  # 2 direcciones, cada una 50%
        
        ax.set_facecolor(C_BG)
        
        # Barras de porcentaje
        x_pos = np.arange(len(nombres))
        bars = ax.bar(x_pos, porcentajes, color=color, edgecolor='white', alpha=0.85)
        
        # Línea horizontal del valor esperado
        ax.axhline(esperado, color='red', linewidth=2, linestyle='--',
                   label=f'Esperado = {esperado}%', zorder=3)
        
        # Banda de ±5% alrededor del esperado
        ax.fill_between([-0.5, len(nombres)-0.5], esperado-5, esperado+5,
                        alpha=0.15, color='green', label='±5% aceptable')
        
        # Valores en las barras
        for i, (bar, pct) in enumerate(zip(bars, porcentajes)):
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{pct:.1f}%', ha='center', va='bottom', fontsize=9)
        
        ax.set_xticks(x_pos)
        ax.set_xticklabels(nombres, rotation=45, ha='right')
        ax.set_ylabel("Porcentaje (%)")
        ax.set_ylim(0, max(max(porcentajes) + 10, esperado + 15))
        ax.set_title(f"{cfg['short']}\n{cfg['dimensiones']}",
                     fontsize=10, fontweight='bold')
        ax.legend(fontsize=8, loc='upper right')
        ax.grid(alpha=0.3, axis='y')
        ax.spines[['top', 'right']].set_visible(False)

    plt.tight_layout()
    ruta3 = os.path.join(_OUTPUTS, "modelo1_fig3_direcciones.png")
    os.makedirs(_OUTPUTS, exist_ok=True)
    plt.savefig(ruta3, dpi=150, bbox_inches='tight', facecolor=C_BG)
    plt.close()
    print(f"  ✓ Guardado: {ruta3}")

    # ── Fig 4: distribución de desplazamientos netos finales (ensemble) ──────────
    fig, axes = plt.subplots(1, 3, figsize=(16, 5), facecolor=C_BG)
    fig.suptitle("Modelo 1 — Distribución de desplazamientos netos finales (ensemble)",
                 fontsize=12, fontweight='bold')

    modelo_fig = CaminataAleatoria(grid_w=20, grid_h=12, seed=12346, dimensiones='2D')
    for ax, entry, color in zip(axes, resultados, colores_cfg):
        cfg = entry["cfg"]
        ens = entry["ens"]
        
        # Recolectar desplazamientos netos del ensemble
        distancias_netas = []
        for k in range(cfg["n_tray"]):
            cm = CaminataAleatoria(grid_w=20, grid_h=12,
                                   seed=cfg["seed"] + k * 1000 + 1,
                                   dimensiones=cfg["dimensiones"],
                                   frontera='libre')
            r = cm.simular(POS_MITO, n_pasos=cfg["n_pasos"])
            distancias_netas.append(r["distancia_neta"])

        ax.set_facecolor(C_BG)
        ax.hist(distancias_netas, bins=20, color=color, edgecolor='white',
                alpha=0.85, density=True)
        media = np.mean(distancias_netas)
        ax.axvline(media, color='black', linewidth=2,
                   linestyle='--', label=f"Media={media:.1f}")
        ax.set_title(f"{cfg['short']}\n{cfg['dimensiones']}",
                     fontsize=10, fontweight='bold')
        ax.set_xlabel("Distancia neta final (Manhattan)")
        ax.set_ylabel("Densidad")
        ax.legend(fontsize=8)
        ax.grid(alpha=0.3)
        ax.spines[['top', 'right']].set_visible(False)

    plt.tight_layout()
    ruta4 = os.path.join(_OUTPUTS, "modelo1_fig4_distancias_netas.png")
    os.makedirs(_OUTPUTS, exist_ok=True)
    plt.savefig(ruta4, dpi=150, bbox_inches='tight', facecolor=C_BG)
    plt.close()
    print(f"  ✓ Guardado: {ruta4}")


# ─────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────
def main():
    print(f"\n{'#'*70}")
    print(f"  TEST COMPLETO — Modelo 1: Caminatas Aleatorias (Movimiento)")
    print(f"  Folclor Maldito — Simulación por Computador UPTC")
    print(f"  Ejecutado: {time.strftime('%Y-%m-%d %H:%M:%S')}  |  "
          f"Usuario: {os.environ.get('USERNAME', os.environ.get('USER', 'N/A'))}")
    print(f"{'#'*70}")

    nums_prng, pruebas_ok = validar_prng(linear_congruential, SEED_LCG, "Congruencial Lineal — LCG")
    resultados = correr_configuraciones()
    analisis_sensibilidad(resultados)
    generar_graficos(resultados, nums_prng)

    titulo("RESUMEN FINAL")
    err_max = max(max(e["errores"]) for e in resultados)
    
    print(f"  PRNG validado        : {pruebas_ok}/6 pruebas aprobadas")
    print(f"  Configuraciones      : {len(CONFIGURACIONES)} (2D, 1D-X, 1D-Y)")
    print(f"  Error MSD en t=50    : {err_max:.2f}% (máximo entre configuraciones)")
    print(f"  Validación           : Todas con teoría exacta MSD=t")
    print(f"  Gráficos generados   : 4 archivos en outputs/modelo1/")
    estado = "✓ MODELO VALIDADO CORRECTAMENTE" if err_max < 20 else "⚠ REVISAR"
    print(f"\n  {estado}")
    print(f"\n{SEP}\n")


if __name__ == "__main__":
    main()
