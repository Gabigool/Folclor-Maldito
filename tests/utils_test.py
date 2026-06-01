import os
import sys

import numpy as np

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_MODELS = os.path.join(_ROOT, "models")
_LIB = os.path.join(_ROOT, "pseudorandom_lib")
_OUTPUTS = os.path.join(_ROOT, "outputs")
os.makedirs(_OUTPUTS, exist_ok=True)

sys.path.insert(0, _ROOT)
sys.path.insert(0, _MODELS)
sys.path.insert(0, _LIB)

from validators.chi_square_test import chi_square_test
from validators.ks_test import ks_test
from validators.means_test import means_test
from validators.variance_test import variance_test
from validators.runs_test import runs_test
from validators.poker_test import poker_test


SEP = "=" * 70


def titulo(texto):
    print(f"\n{SEP}")
    print(f"  {texto}")
    print(SEP)


def subtitulo(texto):
    print(f"\n{'─' * 60}")
    print(f"  {texto}")
    print("─" * 60)


def validar_prng(generador_fn, seed, nombre_gen):
    titulo(f"1. VALIDACIÓN DEL GENERADOR PRNG ({nombre_gen})")
    print(f"  Semilla: {seed}  |  n = 5000  |  α = 0.05\n")

    n = 5000
    nums = generador_fn(seed=seed, n=n)

    pruebas_raw = {
        "Medias": means_test(nums),
        "Varianza": variance_test(nums),
        "Chi-cuadrado": chi_square_test(nums),
        "Kolmogorov-Smirnov": ks_test(nums),
        "Póker": poker_test(nums),
        "Rachas": runs_test(nums),
    }

    detalles = {
        "Medias": {
            "estadistico": "Z calculado",
            "val_calc": abs(pruebas_raw["Medias"]["mean"] - 0.5)
            / (1 / np.sqrt(12 * n)),
            "val_crit": pruebas_raw["Medias"]["z_value"],
            "criterio": "|Z| ≤ Z_α/2",
        },
        "Varianza": {
            "estadistico": "S² muestra",
            "val_calc": pruebas_raw["Varianza"]["variance"],
            "val_crit_lo": pruebas_raw["Varianza"]["lower_bound"],
            "val_crit_hi": pruebas_raw["Varianza"]["upper_bound"],
            "criterio": "LI ≤ S² ≤ LS",
        },
        "Chi-cuadrado": {
            "estadistico": "χ² calculado",
            "val_calc": pruebas_raw["Chi-cuadrado"]["chi2_calculated"],
            "val_crit": pruebas_raw["Chi-cuadrado"]["chi2_critical"],
            "criterio": "χ²_calc ≤ χ²_crit",
        },
        "Kolmogorov-Smirnov": {
            "estadistico": "D_max",
            "val_calc": pruebas_raw["Kolmogorov-Smirnov"]["dmax"],
            "val_crit": pruebas_raw["Kolmogorov-Smirnov"]["dmax_critical"],
            "criterio": "D_max ≤ D_crit",
        },
        "Póker": {
            "estadistico": "χ² calculado",
            "val_calc": pruebas_raw["Póker"]["chi2_calculated"],
            "val_crit": pruebas_raw["Póker"]["chi2_critical"],
            "criterio": "χ²_calc ≤ χ²_crit",
        },
        "Rachas": {
            "estadistico": "Z calculado",
            "val_calc": abs(pruebas_raw["Rachas"]["z_calculated"]),
            "val_crit": pruebas_raw["Rachas"]["z_critical"],
            "criterio": "|Z| ≤ Z_α/2",
        },
    }

    print(
        f"  {'Prueba':<22} {'Estadístico':<16} {'Calculado':>11} "
        f"{'Crítico':>22} {'Criterio':<18} {'Resultado':>10}"
    )
    print(f"  {'-' * 105}")

    aprobadas = 0
    for nombre, res in pruebas_raw.items():
        d = detalles[nombre]
        calc_str = f"{d['val_calc']:.6f}"
        crit_str = (
            f"[{d['val_crit_lo']:.5f},{d['val_crit_hi']:.5f}]"
            if nombre == "Varianza"
            else f"{d['val_crit']:.6f}"
        )
        estado = "✓ PASA" if res["passed"] else "✗ FALLA"
        if res["passed"]:
            aprobadas += 1
        print(
            f"  {nombre:<22} {d['estadistico']:<16} {calc_str:>11} "
            f"{crit_str:>22} {d['criterio']:<18} {estado:>10}"
        )

    print(f"\n  Resultado: {aprobadas}/6 pruebas aprobadas  ", end="")
    print(
        "✓ PRNG válido para uso en simulación."
        if aprobadas >= 5
        else "⚠ Revisar parámetros del generador."
    )
    return list(nums), aprobadas
