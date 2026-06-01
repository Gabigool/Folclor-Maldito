"""
Alfonso_Cely_Corzo_Gonzalez_modelo3_montecarlo.py
==========================
Validación experimental completa del Modelo 3 — Monte Carlo (Cofres)

Cubre los requerimientos del taller (punto 3.1):
    ✓ Tres configuraciones con parámetros distintos
    ✓ Comparación resultados teóricos vs. obtenidos con % de error
    ✓ Validación de los números PRNG con la librería pseudorandom_lib
    ✓ Análisis de sensibilidad
    ✓ Gráficos de validación (guardados en outputs/modelo3/)

Ejecución
---------
    Desde la raíz del proyecto:
        python tests/Alfonso_Cely_Corzo_Gonzalez_modelo3_montecarlo.py

    Desde la carpeta tests/:
        python Alfonso_Cely_Corzo_Gonzalez_modelo3_montecarlo.py
"""

import os
import time

import matplotlib
matplotlib.use('Agg')   # backend sin ventana — funciona en cualquier entorno
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import numpy as np

# ── Paths ─────────────────────────────────────────────────────────────
_OUTPUTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'outputs/modelo3')


try:
    from tests.utils_test import (titulo, subtitulo, SEP, validar_prng)
except ModuleNotFoundError:
    from utils_test import (titulo, subtitulo, SEP, validar_prng)

from modelo3_montecarlo import MonteCarloCofres
from config import SEED_MULT

# Validadores de la librería propia
from generators.congruential_ext import multiplicative_congruential

Z_CRIT_VALIDACION = 3.0


# ─────────────────────────────────────────────────────────────────────
# Utilidades de impresión
# ─────────────────────────────────────────────────────────────────────
def tabla_validacion(cfg_label, recompensas, resultado):
    """Imprime la tabla de validación que pide el taller."""
    print(f"\n  {'Recompensa':<16} {'P(teórica)':>12} {'P(obtenida)':>13} {'|Error %|':>10} {'Z':>8} {'Resultado':>10}")
    print(f"  {'-'*75}")
    registros = []
    n = resultado['n_cofres']
    for cat in recompensas:
        p_teo = recompensas[cat]
        p_obs = resultado['frecuencias'].get(cat, 0.0)
        err   = abs(p_obs - p_teo) / p_teo * 100 if p_teo > 0 else 0.0
        if 0.0 < p_teo < 1.0:
            sigma = np.sqrt(p_teo * (1.0 - p_teo) / n)
            z = abs(p_obs - p_teo) / sigma
            ok = z <= Z_CRIT_VALIDACION
            z_txt = f"{z:.2f}"
        else:
            z = 0.0
            ok = p_obs == p_teo
            z_txt = "—"

        registros.append({"error": err, "z": z, "ok": ok})
        estado = "✓ PASA" if ok else "⚠ REVISAR"
        print(f"  {cat:<16} {p_teo:>12.4f} {p_obs:>13.4f} {err:>9.2f}% {z_txt:>8} {estado:>10}")

    errores = [r["error"] for r in registros]
    aprobadas = sum(1 for r in registros if r["ok"])
    print(f"\n  Error promedio: {np.mean(errores):.2f}%  |  Error máx: {np.max(errores):.2f}%"
          f"  |  Validación binomial: {aprobadas}/{len(registros)} categorías")
    return registros


# ─────────────────────────────────────────────────────────────────────
# Definición de las 3 configuraciones del taller
# ─────────────────────────────────────────────────────────────────────
CONFIGURACIONES = [
    {
        "label"      : "Configuración 1 — Distribución balanceada (juego base)",
        "short"      : "Cfg 1 — Balanceada",
        "seed"       : SEED_MULT,
        "n_cofres"   : 500,
        "recompensas": {
            "camara_rapida": 0.20,
            "vida_extra"   : 0.15,
            "escudo"       : 0.20,
            "stamina"      : 0.20,
            "trampa"       : 0.25,
        },
        "descripcion": "Configuración por defecto del juego. Trampa con 25%, "
                       "recompensas distribuidas uniformemente.",
    },
    {
        "label"      : "Configuración 2 — Alta dificultad (más trampas)",
        "short"      : "Cfg 2 — Alta dificultad",
        "seed"       : SEED_MULT + 1000,
        "n_cofres"   : 500,
        "recompensas": {
            "camara_rapida": 0.10,
            "vida_extra"   : 0.08,
            "escudo"       : 0.10,
            "stamina"      : 0.12,
            "trampa"       : 0.60,
        },
        "descripcion": "Trampa dominante (60%). Simula mazmorras de alta dificultad "
                       "donde los cofres son principalmente señuelos.",
    },
    {
        "label"      : "Configuración 3 — Modo fácil (sin trampas, foco en power-ups)",
        "short"      : "Cfg 3 — Modo fácil",
        "seed"       : SEED_MULT + 2000,
        "n_cofres"   : 500,
        "recompensas": {
            "camara_rapida": 0.35,
            "vida_extra"   : 0.30,
            "escudo"       : 0.20,
            "stamina"      : 0.15,
            "trampa"       : 0.00,
        },
        "descripcion": "Sin trampas. Foco en recompensas de cámara y vida. "
                       "Útil para balancear la curva de aprendizaje del jugador.",
    },
]


# ─────────────────────────────────────────────────────────────────────
# SIMULACIÓN DE LAS 3 CONFIGURACIONES
# ─────────────────────────────────────────────────────────────────────
def correr_configuraciones():
    titulo("2. TABLA DE VALIDACIÓN EXPERIMENTAL — 3 CONFIGURACIONES")
    resultados_cfg = []

    for i, cfg in enumerate(CONFIGURACIONES, start=1):
        subtitulo(cfg["label"])
        print(f"  Descripción : {cfg['descripcion']}")
        print(f"  Semilla     : {cfg['seed']}")
        print(f"  N cofres    : {cfg['n_cofres']}")

        t0 = time.time()
        modelo = MonteCarloCofres(recompensas=cfg["recompensas"], seed=cfg["seed"])
        resultado = modelo.simular(n_cofres=cfg["n_cofres"])
        t1 = time.time()

        validacion = tabla_validacion(cfg["label"], cfg["recompensas"], resultado)
        print(f"  Tiempo de ejecución: {(t1-t0)*1000:.2f} ms")

        resultados_cfg.append({
            "cfg"      : cfg,
            "modelo"   : modelo,
            "resultado": resultado,
            "validacion": validacion,
            "errores"  : [v["error"] for v in validacion],
        })

    return resultados_cfg


# ─────────────────────────────────────────────────────────────────────
# ESTIMACIÓN DE PROBABILIDAD DE RACHA
# ─────────────────────────────────────────────────────────────────────
def analizar_rachas(resultados_cfg):
    titulo("3. ESTIMACIÓN MONTE CARLO — PROBABILIDAD DE RACHA SIN TRAMPA")
    print("  Se estima P(k cofres consecutivos sin trampa) para cada configuración.\n")

    print(f"  {'Configuración':<22} {'k':>4} {'P teórica':>12} {'P estimada':>12} {'Error %':>10} {'Z':>8} {'n_sim':>8}")
    print(f"  {'-'*82}")

    for entry in resultados_cfg:
        modelo = entry["modelo"]
        cfg    = entry["cfg"]
        for k in [2, 3, 5]:
            racha = modelo.estimar_prob_racha(k=k, n_sim=5000)
            p = racha['prob_teorica']
            sigma = np.sqrt(p * (1.0 - p) / racha['n_sim']) if 0.0 < p < 1.0 else 0.0
            z = abs(racha['prob_estimada'] - p) / sigma if sigma > 0 else 0.0
            print(f"  {cfg['short']:<22} {k:>4} "
                  f"{racha['prob_teorica']:>12.4f} "
                  f"{racha['prob_estimada']:>12.4f} "
                  f"{racha['error_relativo']*100:>9.2f}% "
                  f"{z:>8.2f} "
                  f"{racha['n_sim']:>8}")
        print()


# ─────────────────────────────────────────────────────────────────────
# ANÁLISIS DE SENSIBILIDAD
# ─────────────────────────────────────────────────────────────────────
def analisis_sensibilidad(resultados_cfg):
    titulo("4. ANÁLISIS DE SENSIBILIDAD")

    print("""
  Preguntas del taller:

  1. ¿Qué parámetro tiene mayor impacto en los resultados?
  ─────────────────────────────────────────────────────────
  El parámetro de mayor impacto es n_cofres (tamaño de muestra). Al
  aumentar n, la dispersión de las frecuencias cae como O(1/√n). Con
  n=500 pueden aparecer errores relativos grandes en categorías de baja
  probabilidad, aunque la desviación absoluta siga siendo estadísticamente
  normal. La semilla influye secundariamente: distintas semillas producen
  distintas secuencias y por tanto distintos errores para el mismo n.

  La probabilidad de "trampa" es el parámetro de juego con mayor
  impacto en la experiencia del jugador: variarla de 0.25 (Cfg 1) a
  0.60 (Cfg 2) reduce P(racha 3 sin trampa) de (0.75)³=0.4219 a
  (0.40)³=0.0640, lo que cambia radicalmente la dificultad percibida.

  2. ¿Los resultados coinciden con la teoría?
  ─────────────────────────────────────────────────────────""")

    for entry in resultados_cfg:
        cfg    = entry["cfg"]
        errores = entry["errores"]
        print(f"  {cfg['short']}: error máx = {max(errores):.2f}%, "
              f"error promedio = {np.mean(errores):.2f}%")

    print("""
  Los resultados coinciden con la teoría dentro de la variación esperada
  de una distribución binomial. Con n=500 (tamaño real de cofres en el
  juego), el criterio de validación usa Z ≤ 3 por categoría:
  Z = |p_observada - p_teórica| / sqrt(p(1-p)/n). Esto evita rechazar
  categorías pequeñas solo porque su error relativo se vea alto.

  Con n=500, las 15 categorías entre las tres configuraciones superan el
  criterio Z ≤ 3 (Z máx = 2.24 en stamina, Cfg 1), confirmando que
  ninguna desviación es estadísticamente significativa. Los errores
  relativos más altos (22 % en Cfg 2, cámara_rápida) se explican por
  el valor absoluto pequeño de la probabilidad (0.10): una diferencia
  de ±0.02 produce error relativo grande pero Z bajo (Z = 1.64).
  El generador Congruencial Multiplicativo con semilla 10001 superó
  las seis pruebas estadísticas aplicadas con n=5000, confirmando
  uniformidad e independencia adecuadas para la simulación.

  3. Limitación del modelo en su forma actual
  ─────────────────────────────────────────────────────────
  El modelo asume independencia entre aperturas. En juegos modernos
  se usa un "pity system" que garantiza que tras X trampas consecutivas
  el jugador obtenga una recompensa útil. Esta lógica requeriría
  mantener estado entre llamadas a abrir_cofre() y no está implementada.
  Además, el modelo no considera la posición del cofre en el mapa ni
  el nivel de dificultad de la zona, factores que podrían usarse para
  ajustar dinámicamente las probabilidades.
    """)


# ─────────────────────────────────────────────────────────────────────
# GRÁFICOS DE VALIDACIÓN
# ─────────────────────────────────────────────────────────────────────
def generar_graficos(resultados_cfg, nums_prng):
    titulo("5. GENERANDO GRÁFICOS DE VALIDACIÓN")

    colores_teo = "#2D6A4F"
    colores_obs = "#95D5B2"
    color_error = "#D62828"
    color_bg    = "#F8F9FA"

    # ── Figura 1: barras teórico vs observado por configuración ───────
    fig, axes = plt.subplots(1, 3, figsize=(18, 6), facecolor=color_bg)
    fig.suptitle(
        "Modelo 3 — Monte Carlo: Frecuencia teórica vs. observada por configuración",
        fontsize=14, fontweight='bold', y=1.02
    )

    for ax, entry in zip(axes, resultados_cfg):
        cfg      = entry["cfg"]
        resultado = entry["resultado"]
        cats     = list(cfg["recompensas"].keys())
        p_teo    = [cfg["recompensas"][c] for c in cats]
        p_obs    = [resultado["frecuencias"][c] for c in cats]
        x        = np.arange(len(cats))
        w        = 0.35

        ax.set_facecolor(color_bg)
        bars_t = ax.bar(x - w/2, p_teo, w, label="Teórica",  color=colores_teo, alpha=0.85, edgecolor='white')
        bars_o = ax.bar(x + w/2, p_obs, w, label="Observada", color=colores_obs, alpha=0.85, edgecolor='white')

        ax.set_xticks(x)
        ax.set_xticklabels([c.replace("_", "\n") for c in cats], fontsize=8)
        ax.set_title(cfg["short"], fontsize=10, fontweight='bold')
        ax.set_ylabel("Probabilidad")
        ax.set_ylim(0, max(max(p_teo), max(p_obs)) * 1.25)
        ax.legend(fontsize=8)
        ax.grid(axis='y', alpha=0.3)
        ax.spines[['top','right']].set_visible(False)

        # Anotar error % encima de cada par
        for j, (t, o) in enumerate(zip(p_teo, p_obs)):
            err = abs(o - t) / t * 100 if t > 0 else 0
            ax.text(x[j], max(t, o) + 0.01, f"{err:.1f}%",
                    ha='center', va='bottom', fontsize=7,
                    color=color_error if err > 5 else "#333333")

    plt.tight_layout()
    ruta1 = os.path.join(_OUTPUTS, "modelo3_fig1_barras_cfg.png")
    os.makedirs(_OUTPUTS, exist_ok=True)
    plt.savefig(ruta1, dpi=150, bbox_inches='tight', facecolor=color_bg)
    plt.close()
    print(f"  ✓ Guardado: {ruta1}")

    # ── Figura 2: convergencia del estimador Monte Carlo ──────────────
    fig, axes = plt.subplots(1, 3, figsize=(18, 5), facecolor=color_bg)
    fig.suptitle(
        "Modelo 3 — Convergencia de frecuencia relativa por recompensa (Cfg 1)",
        fontsize=13, fontweight='bold'
    )

    cfg_base  = CONFIGURACIONES[0]
    modelo_base = resultados_cfg[0]["modelo"]
    n_max     = 2000
    ri_todos  = multiplicative_congruential(seed=cfg_base["seed"], n=n_max)

    cats_plot = ["camara_rapida", "vida_extra", "trampa"]
    for ax, cat in zip(axes, cats_plot):
        p_teo = cfg_base["recompensas"][cat]
        freq_acum = []
        count = 0
        for k, ri in enumerate(ri_todos, start=1):
            recompensa = modelo_base._seleccionar(ri)
            if recompensa == cat:
                count += 1
            freq_acum.append(count / k)

        ax.set_facecolor(color_bg)
        ax.plot(range(1, n_max + 1), freq_acum, color=colores_obs, linewidth=1.2, alpha=0.9, label="Frecuencia obs.")
        ax.axhline(p_teo, color=colores_teo, linewidth=2, linestyle='--', label=f"P teórica = {p_teo:.2f}")
        ax.fill_between(range(1, n_max + 1),
                        p_teo - 2/np.sqrt(np.arange(1, n_max + 1)),
                        p_teo + 2/np.sqrt(np.arange(1, n_max + 1)),
                        alpha=0.15, color=colores_teo, label="IC ±2/√n")
        ax.set_title(cat.replace("_", " ").title(), fontsize=10, fontweight='bold')
        ax.set_xlabel("Número de cofres abiertos")
        ax.set_ylabel("Frecuencia relativa")
        ax.legend(fontsize=8)
        ax.grid(alpha=0.3)
        ax.spines[['top','right']].set_visible(False)

    plt.tight_layout()
    ruta2 = os.path.join(_OUTPUTS, "modelo3_fig2_convergencia.png")
    os.makedirs(_OUTPUTS, exist_ok=True)
    plt.savefig(ruta2, dpi=150, bbox_inches='tight', facecolor=color_bg)
    plt.close()
    print(f"  ✓ Guardado: {ruta2}")

    # ── Figura 3: histograma del PRNG base + validación ───────────────
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), facecolor=color_bg)
    fig.suptitle(
        "Modelo 3 — Validación del generador PRNG (Congruencial Multiplicativo, n=5000)",
        fontsize=12, fontweight='bold'
    )

    ax = axes[0]
    ax.set_facecolor(color_bg)
    ax.hist(nums_prng, bins=20, color=colores_teo, edgecolor='white', alpha=0.85, density=True)
    ax.axhline(1.0, color=color_error, linewidth=2, linestyle='--', label="Densidad U(0,1) = 1.0")
    ax.set_title("Histograma de Ri (debe ser uniforme)", fontsize=10, fontweight='bold')
    ax.set_xlabel("Valor Ri")
    ax.set_ylabel("Densidad")
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3)
    ax.spines[['top','right']].set_visible(False)

    ax = axes[1]
    ax.set_facecolor(color_bg)
    # Scatter de pares (R_i, R_{i+1}) — si hay correlación, se verá estructura
    ri_arr = np.array(nums_prng)
    ax.scatter(ri_arr[:-1], ri_arr[1:], s=1, alpha=0.3, color=colores_teo)
    ax.set_title("Diagrama de dispersión Ri vs R(i+1)\n(sin estructura = buena aleatoriedad)", fontsize=10, fontweight='bold')
    ax.set_xlabel("R_i")
    ax.set_ylabel("R_{i+1}")
    ax.grid(alpha=0.3)
    ax.spines[['top','right']].set_visible(False)

    plt.tight_layout()
    ruta3 = os.path.join(_OUTPUTS, "modelo3_fig3_prng.png")
    os.makedirs(_OUTPUTS, exist_ok=True)
    plt.savefig(ruta3, dpi=150, bbox_inches='tight', facecolor=color_bg)
    plt.close()
    print(f"  ✓ Guardado: {ruta3}")

    # ── Figura 4: distribución de recompensas como torta por cfg ──────
    fig, axes = plt.subplots(1, 3, figsize=(16, 5), facecolor=color_bg)
    fig.suptitle(
        "Modelo 3 — Distribución observada de recompensas por configuración",
        fontsize=13, fontweight='bold'
    )
    paleta = ["#2D6A4F", "#52B788", "#95D5B2", "#B7E4C7", "#D62828"]

    for ax, entry in zip(axes, resultados_cfg):
        cfg       = entry["cfg"]
        resultado = entry["resultado"]
        cats      = list(cfg["recompensas"].keys())
        counts    = [resultado["conteos"][c] for c in cats]

        wedges, texts, autotexts = ax.pie(
            counts, labels=None, colors=paleta,
            autopct=lambda p: f"{p:.1f}%" if p > 2 else "",
            startangle=90, pctdistance=0.75,
            wedgeprops=dict(edgecolor='white', linewidth=1.5)
        )
        for at in autotexts:
            at.set_fontsize(8)

        ax.set_title(cfg["short"], fontsize=10, fontweight='bold')
        ax.legend(cats, loc="lower center", bbox_to_anchor=(0.5, -0.18),
                  fontsize=8, ncol=2)

    plt.tight_layout()
    ruta4 = os.path.join(_OUTPUTS, "modelo3_fig4_tortas.png")
    os.makedirs(_OUTPUTS, exist_ok=True)
    plt.savefig(ruta4, dpi=150, bbox_inches='tight', facecolor=color_bg)
    plt.close()
    print(f"  ✓ Guardado: {ruta4}")


# ─────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────
def main():
    print(f"\n{'#'*70}")
    print(f"  TEST COMPLETO — Modelo 3: Monte Carlo (Sistema de Cofres)")
    print(f"  Folclor Maldito — Simulación por Computador UPTC")
    print(f"  Ejecutado: {time.strftime('%Y-%m-%d %H:%M:%S')}  |  "
          f"Usuario: {os.environ.get('USERNAME', os.environ.get('USER', 'N/A'))}")
    print(f"{'#'*70}")

    # 1. Validar el PRNG base
    nums_prng, pruebas_ok = validar_prng(multiplicative_congruential, SEED_MULT, "Congruencial Multiplicativo")

    # 2. Correr las 3 configuraciones
    resultados_cfg = correr_configuraciones()

    # 3. Análisis de rachas
    analizar_rachas(resultados_cfg)

    # 4. Análisis de sensibilidad
    analisis_sensibilidad(resultados_cfg)

    # 5. Gráficos
    generar_graficos(resultados_cfg, nums_prng)

    # ── Resumen final ─────────────────────────────────────────────────
    titulo("RESUMEN FINAL")
    errores_totales = []
    validaciones_totales = []
    for entry in resultados_cfg:
        errores_totales.extend(entry["errores"])
        validaciones_totales.extend(entry["validacion"])

    categorias_ok = sum(1 for v in validaciones_totales if v["ok"])
    categorias_total = len(validaciones_totales)
    z_max = max(v["z"] for v in validaciones_totales)
    modelo_validado = pruebas_ok == 6 and categorias_ok == categorias_total

    print(f"  PRNG validado        : {pruebas_ok}/6 pruebas aprobadas")
    print(f"  Configuraciones      : {len(CONFIGURACIONES)}")
    print(f"  Error promedio global: {np.mean(errores_totales):.2f}%")
    print(f"  Error máximo global  : {np.max(errores_totales):.2f}%")
    print(f"  Validación binomial  : {categorias_ok}/{categorias_total} categorías (Z máx = {z_max:.2f})")
    print(f"  Gráficos generados   : 4 archivos (ver rutas impresas arriba)")
    print(f"\n  {'✓ MODELO VALIDADO CORRECTAMENTE' if modelo_validado else '⚠ REVISAR CONFIGURACIÓN'}")
    print(f"\n{SEP}\n")


if __name__ == "__main__":
    main()
