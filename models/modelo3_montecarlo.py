"""
modelo3_montecarlo.py
=====================
Modelo de Simulación Monte Carlo — Sistema de Cofres y Recompensas
Juego: Folclor Maldito

Descripción del modelo
----------------------
Cuando el jugador abre un cofre dentro de la mazmorra, se samplea una
distribución de probabilidad discreta para determinar qué recompensa
contiene. Este proceso es simulación Monte Carlo pura: se genera un
número pseudoaleatorio en [0,1) y se mapea a una categoría de recompensa
según los pesos (probabilidades) configurados.

Adicionalmente, el modelo permite estimar mediante Monte Carlo la
probabilidad de que un jugador complete una racha de k cofres sin
obtener una trampa — útil para balancear la dificultad del juego.

Generador PRNG utilizado
------------------------
Congruencial Multiplicativo — elegido porque produce valores en (0,1)
con buena uniformidad y período largo, ideal para samplear distribuciones.

Variables de entrada
--------------------
    recompensas : dict[str, float]
        Nombres de recompensas y su probabilidad asociada.
        Las probabilidades deben sumar 1.0.
    seed        : int   — semilla del generador PRNG (≠ 0)
    n_cofres    : int   — número de cofres a simular
    n_sim       : int   — iteraciones para la estimación Monte Carlo
                          de probabilidad de racha

Variables de salida
-------------------
    conteos     : dict[str, int]   — frecuencia observada por recompensa
    frecuencias : dict[str, float] — frecuencia relativa observada
    recompensa_por_cofre : list[str] — secuencia de resultados
    prob_racha_estimada  : float   — P(k cofres sin trampa) estimada

Ecuaciones fundamentales
-------------------------
    Sea R_i ~ U(0,1) generado por el PRNG congruencial multiplicativo:
        X_{i+1} = (a · X_i) mod m,   R_i = X_i / m

    Selección de recompensa (transformada inversa discreta):
        Dado R_i, se recorre la CDF acumulada F(x):
        si F(j-1) <= R_i < F(j)  →  se asigna categoría j

    Estimación de probabilidad de racha:
        P̂(racha k) = (# simulaciones donde ninguno de k cofres es trampa) / n_sim

Uso independiente
-----------------
    python modelo3_montecarlo.py
"""

import sys
import os

# ── Agregar pseudorandom_lib al path ──────────────────────────────────
_LIB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'pseudorandom_lib')
_ROOT_PATH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _LIB_PATH)
sys.path.insert(0, _ROOT_PATH)

from config import SEED_MULT
from generators.congruential_ext import multiplicative_congruential


# ─────────────────────────────────────────────────────────────────────
# Parámetros por defecto (espejo de config.py del juego)
# ─────────────────────────────────────────────────────────────────────
RECOMPENSAS_DEFAULT = {
    "camara_rapida": 0.20,
    "vida_extra":    0.15,
    "escudo":        0.20,
    "stamina":       0.20,
    "trampa":        0.25,
}

SEED_DEFAULT  = SEED_MULT   # semilla por defecto (impar, ≠ 0)
N_COFRES_DEFAULT = 1000
N_SIM_DEFAULT    = 10000


# ─────────────────────────────────────────────────────────────────────
# Clase principal
# ─────────────────────────────────────────────────────────────────────
class MonteCarloCofres:
    """
    Simulador Monte Carlo para el sistema de cofres del juego.

    Parámetros
    ----------
    recompensas : dict[str, float]
        Mapa recompensa → probabilidad. Debe sumar 1.0 (se normaliza
        automáticamente si hay desviación por punto flotante).
    seed : int
        Semilla para el generador congruencial multiplicativo (≠ 0).
    """

    def __init__(self, recompensas: dict = None, seed: int = SEED_DEFAULT):
        self.recompensas = recompensas or RECOMPENSAS_DEFAULT
        self.seed = seed

        # Validar que las probabilidades sumen ~1.0
        total = sum(self.recompensas.values())
        if not (0.999 <= total <= 1.001):
            raise ValueError(
                f"Las probabilidades de recompensa deben sumar 1.0, "
                f"actualmente suman {total:.4f}"
            )

        # Normalizar por si acaso hay error de punto flotante
        self.recompensas = {k: v / total for k, v in self.recompensas.items()}

        # Construir la CDF acumulada (para la transformada inversa)
        self._categorias = list(self.recompensas.keys())
        self._cdf = []
        acumulado = 0.0
        for cat in self._categorias:
            acumulado += self.recompensas[cat]
            self._cdf.append(acumulado)

    # ── Método central: seleccionar recompensa dado un R_i ───────────
    def _seleccionar(self, ri: float) -> str:
        """
        Transformada inversa discreta: dado R_i en [0,1),
        retorna la categoría de recompensa correspondiente.
        """
        for i, umbral in enumerate(self._cdf):
            if ri < umbral:
                return self._categorias[i]
        # Por seguridad numérica, retornar el último elemento
        return self._categorias[-1]

    # ── Simulación principal: n_cofres aperturas ─────────────────────
    def simular(self, n_cofres: int = N_COFRES_DEFAULT) -> dict:
        """
        Simula la apertura de n_cofres cofres y recopila estadísticas.

        Retorna
        -------
        dict con claves:
            'recompensa_por_cofre' : list[str]
            'conteos'              : dict[str, int]
            'frecuencias'          : dict[str, float]
            'n_cofres'             : int
        """
        # Generar n_cofres números pseudoaleatorios en [0,1)
        ri_list = multiplicative_congruential(
            seed=self.seed,
            n=n_cofres
        )

        # Mapear cada R_i a una recompensa
        resultados = [self._seleccionar(ri) for ri in ri_list]

        # Conteos y frecuencias relativas
        conteos = {cat: 0 for cat in self._categorias}
        for r in resultados:
            conteos[r] += 1

        frecuencias = {cat: conteos[cat] / n_cofres for cat in self._categorias}

        return {
            'recompensa_por_cofre': resultados,
            'conteos': conteos,
            'frecuencias': frecuencias,
            'n_cofres': n_cofres,
        }

    # ── Estimación Monte Carlo: P(racha de k cofres sin trampa) ──────
    def estimar_prob_racha(self, k: int = 3, n_sim: int = N_SIM_DEFAULT) -> dict:
        """
        Estima mediante Monte Carlo la probabilidad de abrir k cofres
        consecutivos sin obtener una trampa.

        Parámetros
        ----------
        k     : int — longitud de la racha de cofres
        n_sim : int — número de simulaciones (más alto = más preciso)

        Retorna
        -------
        dict con claves:
            'k'               : int
            'n_sim'           : int
            'exitos'          : int   (rachas completadas sin trampa)
            'prob_estimada'   : float (frecuencia relativa de éxito)
            'prob_teorica'    : float (producto de P(no trampa)^k)
            'error_relativo'  : float (|estimada - teórica| / teórica)
        """
        p_no_trampa = 1.0 - self.recompensas.get("trampa", 0.0)
        prob_teorica = p_no_trampa ** k

        # Se necesitan n_sim * k números en total
        ri_list = multiplicative_congruential(
            seed=self.seed + 1,   # semilla distinta para no repetir secuencia
            n=n_sim * k
        )

        exitos = 0
        for i in range(n_sim):
            bloque = ri_list[i * k: (i + 1) * k]
            recompensas_bloque = [self._seleccionar(ri) for ri in bloque]
            if "trampa" not in recompensas_bloque:
                exitos += 1

        prob_estimada = exitos / n_sim
        error_relativo = (
            abs(prob_estimada - prob_teorica) / prob_teorica
            if prob_teorica > 0 else float('inf')
        )

        return {
            'k': k,
            'n_sim': n_sim,
            'exitos': exitos,
            'prob_estimada': prob_estimada,
            'prob_teorica': prob_teorica,
            'error_relativo': error_relativo,
        }

    # ── API para el juego (llamada por Godot vía integración) ─────────
    def abrir_cofre(self, ri: float = None) -> str:
        """
        Devuelve la recompensa de un único cofre.
        Si no se pasa ri, genera uno internamente.

        Esta es la función que llamará el juego en tiempo real.

        Parámetros
        ----------
        ri : float, opcional
            Número pseudoaleatorio en [0,1). Si es None, se genera uno.

        Retorna
        -------
        str — nombre de la recompensa obtenida
        """
        if ri is None:
            ri_list = multiplicative_congruential(seed=self.seed, n=1)
            ri = ri_list[0]
            # Avanzar semilla para la próxima llamada
            self.seed = int(ri * (2**32)) or 1
        return self._seleccionar(ri)


# ─────────────────────────────────────────────────────────────────────
# Ejecución standalone (para verificación rápida)
# ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("  MODELO 3 — Monte Carlo: Sistema de Cofres")
    print("  Folclor Maldito")
    print("=" * 60)

    modelo = MonteCarloCofres(seed=SEED_DEFAULT)
    resultado = modelo.simular(n_cofres=1000)

    print("\nFrecuencias observadas vs. teóricas (n=1000 cofres):\n")
    print(f"{'Recompensa':<16} {'P(teórica)':>12} {'P(observada)':>14} {'Error %':>10}")
    print("-" * 56)
    for cat in modelo._categorias:
        p_teo = modelo.recompensas[cat]
        p_obs = resultado['frecuencias'][cat]
        err   = abs(p_obs - p_teo) / p_teo * 100
        print(f"{cat:<16} {p_teo:>12.4f} {p_obs:>14.4f} {err:>9.2f}%")

    racha = modelo.estimar_prob_racha(k=3, n_sim=10000)
    print(f"\nP(3 cofres seguidos sin trampa):")
    print(f"  Teórica  : {racha['prob_teorica']:.4f}")
    print(f"  Estimada : {racha['prob_estimada']:.4f}")
    print(f"  Error    : {racha['error_relativo']*100:.2f}%")
