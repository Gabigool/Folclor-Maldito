"""
modelo5_dinamica.py
===================
Modelo de Simulación — Dinámica de Sistemas (Agresividad del Mito)
Juego: Folclor Maldito

Descripción del modelo
----------------------
La agresividad del mito es una variable de estado continua A(t) que
evoluciona en el tiempo según una ecuación diferencial ordinaria (EDO).
Se integra numéricamente usando el método de Euler con paso de tiempo
fijo Δt (un tick de simulación equivale a un frame del juego).

La agresividad SOLO SUBE: cada fotografía tomada inyecta un pulso de
energía al sistema. Entre fotos, la agresividad se mantiene constante
salvo por el ruido estocástico. No hay decaimiento.

Ecuación diferencial
---------------------
    dA/dt = α · F(t) + η(t)

Donde:
    A(t)  — nivel de agresividad en el instante t  ∈ [0, A_max]
    α     — coeficiente de sensibilidad a las fotos (ganancia por foto)
    F(t)  — tasa de fotografías en el instante t (impulso: 1 si se tomó
             foto en este tick, 0 si no)
    η(t)  — ruido estocástico gaussiano ~ N(0, σ²), generado con el
             PRNG de la librería (perturbación del comportamiento)

Integración numérica (Euler explícito)
----------------------------------------
    A(t + Δt) = A(t) + Δt · (α · F(t) + η(t))
    A(t)      = clip(A(t), 0, A_max)       — la agresividad no es negativa
                                             ni supera el máximo

Mapeo al juego
--------------
    A ∈ [0,   25)  → Estado: DORMIDO      (velocidad base × 0.0)
    A ∈ [25,  50)  → Estado: ALERTA       (velocidad base × 0.5)
    A ∈ [50,  75)  → Estado: PERSIGUIENDO (velocidad base × 1.0)
    A ∈ [75, 100]  → Estado: FURIOSO      (velocidad base × 1.8)

    La velocidad del mito y la clasificación de estados (modelo 4)
    se derivan directamente de A(t).

Generador PRNG utilizado
------------------------
Congruencial Aditivo (Fibonacci retrasado) — produce secuencias con
baja correlación entre valores consecutivos, ideal para el término de
ruido η(t) que debe ser lo más independiente posible entre ticks.
Los ri se transforman a N(0,1) mediante la transformada inversa
(aproximación de Φ⁻¹) disponible en distributions/distributions.py.

Variables de entrada
--------------------
    alpha      : float — ganancia de agresividad por foto tomada
    sigma      : float — amplitud del ruido estocástico
    A_max      : float — agresividad máxima (techo del sistema)
    dt         : float — paso de integración (segundos/tick)
    seed       : int   — semilla para el generador aditivo
    umbral_*   : float — umbrales de transición entre estados

Variables de salida (por tick)
-------------------------------
    A(t)       : float — nivel de agresividad actual
    estado     : str   — estado actual del mito
    velocidad  : float — factor de velocidad del mito

Uso independiente
-----------------
    python modelo5_dinamica.py
"""

import sys
import os
import math

_LIB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'pseudorandom_lib')
_ROOT_PATH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _LIB_PATH)
sys.path.insert(0, _ROOT_PATH)

from config import SEED_ADIT
from generators.congruential_ext import additive_congruential


# ─────────────────────────────────────────────────────────────────────
# Parámetros por defecto
# ─────────────────────────────────────────────────────────────────────
ALPHA_DEFAULT  = 50.0    # ganancia por foto (cuánto sube A por disparo)
SIGMA_DEFAULT  = 1.5    # amplitud del ruido estocástico
A_MAX_DEFAULT  = 100.0  # agresividad máxima
DT_DEFAULT     = 0.1    # paso de integración (seg) — equivale a ~6 fps
SEED_DEFAULT   = SEED_ADIT

# Umbrales de estado (sobre escala 0-100)
UMBRAL_ALERTA       = 25.0
UMBRAL_PERSIGUIENDO = 50.0
UMBRAL_FURIOSO      = 75.0

# Factores de velocidad por estado
VEL_DORMIDO      = 0.0
VEL_ALERTA       = 0.5
VEL_PERSIGUIENDO = 1.0
VEL_FURIOSO      = 1.8


# ─────────────────────────────────────────────────────────────────────
# Función auxiliar: ri → N(0,1) por transformada inversa (Box-Muller)
# ─────────────────────────────────────────────────────────────────────
def _normal_from_ri_pair(u1: float, u2: float) -> float:
    """
    Genera una muestra N(0,1) a partir de dos ri en (0,1).
    Método Box-Muller: garantiza distribución normal exacta.
    Z = sqrt(-2·ln(u1)) · cos(2π·u2)
    """
    u1 = max(u1, 1e-10)
    return math.sqrt(-2.0 * math.log(u1)) * math.cos(2.0 * math.pi * u2)


# ─────────────────────────────────────────────────────────────────────
# Clase principal
# ─────────────────────────────────────────────────────────────────────
class DinamicaAgresividad:
    """
    Modelo de dinámica de sistemas para la agresividad del mito.

    Parámetros
    ----------
    alpha  : float — ganancia de agresividad por foto tomada
    sigma  : float — amplitud del ruido estocástico
    A_max  : float — agresividad máxima (techo)
    dt     : float — paso de integración en segundos
    seed   : int   — semilla para el generador congruencial aditivo
    """

    def __init__(self,
                 alpha: float = ALPHA_DEFAULT,
                 sigma: float = SIGMA_DEFAULT,
                 A_max: float = A_MAX_DEFAULT,
                 dt:    float = DT_DEFAULT,
                 seed:  int   = SEED_DEFAULT):

        self.alpha = alpha
        self.sigma = sigma
        self.A_max = A_max
        self.dt    = dt
        self.seed  = seed

        # Estado inicial
        self.A     = 0.0
        self.t     = 0.0
        self._tick = 0

        # Historial (para gráficos y análisis)
        self.historial_A      = [0.0]
        self.historial_t      = [0.0]
        self.historial_estado = ["dormido"]
        self.historial_fotos  = [0]
        self.fotos_totales    = 0

        # Pre-generar ruido: el generador aditivo necesita k=55 valores
        # iniciales, generamos un bloque grande y lo recargamos si hace falta
        self._bloque_ruido = []
        self._idx_ruido    = 0
        self._generar_bloque_ruido(2000)

    # ── Generación de ruido estocástico ──────────────────────────────
    def _generar_bloque_ruido(self, n: int):
        """Genera n valores N(0,1) usando el congruencial aditivo + Box-Muller."""
        # Necesitamos n pares de ri → n/2 muestras normales, generamos n*2 ri
        ri = additive_congruential(seed=self.seed, n=n * 2, k=55, j=24)
        ruido = []
        for i in range(0, len(ri) - 1, 2):
            z = _normal_from_ri_pair(float(ri[i]), float(ri[i + 1]))
            ruido.append(z)
        self._bloque_ruido.extend(ruido)
        # Avanzar semilla para el próximo bloque
        self.seed = (self.seed * 1664525 + 1013904223) % (2**32) or 1

    def _siguiente_ruido(self) -> float:
        """Devuelve el próximo valor de ruido N(0,1)."""
        if self._idx_ruido >= len(self._bloque_ruido) - 1:
            self._generar_bloque_ruido(2000)
            self._idx_ruido = 0
        val = self._bloque_ruido[self._idx_ruido]
        self._idx_ruido += 1
        return val

    # ── Estado del mito según A ───────────────────────────────────────
    @staticmethod
    def estado_desde_A(A: float) -> str:
        """Retorna el estado del mito dado el nivel de agresividad."""
        if A < UMBRAL_ALERTA:
            return "dormido"
        elif A < UMBRAL_PERSIGUIENDO:
            return "alerta"
        elif A < UMBRAL_FURIOSO:
            return "persiguiendo"
        else:
            return "furioso"

    @staticmethod
    def velocidad_desde_estado(estado: str) -> float:
        """Retorna el factor de velocidad del mito dado su estado."""
        return {
            "dormido"     : VEL_DORMIDO,
            "alerta"      : VEL_ALERTA,
            "persiguiendo": VEL_PERSIGUIENDO,
            "furioso"     : VEL_FURIOSO,
        }.get(estado, VEL_DORMIDO)

    # ── Avance de un tick ─────────────────────────────────────────────
    def tick(self, foto_tomada: bool = False) -> dict:
        """
        Avanza la simulación un paso Δt.

        Parámetros
        ----------
        foto_tomada : bool — True si el jugador tomó una foto en este tick

        Retorna
        -------
        dict con el estado del sistema tras el tick:
            'A'          : float — agresividad actual
            'estado'     : str   — estado del mito
            'velocidad'  : float — factor de velocidad
            't'          : float — tiempo de simulación
            'foto'       : bool  — si se tomó foto en este tick
        """
        F = 1.0 if foto_tomada else 0.0
        eta = self._siguiente_ruido()

        # Euler explícito: A(t+dt) = A(t) + dt*(alpha*F + sigma*eta)
        dA = self.dt * (self.alpha * F + self.sigma * eta)
        self.A = max(0.0, min(self.A + dA, self.A_max))
        self.t += self.dt
        self._tick += 1

        if foto_tomada:
            self.fotos_totales += 1

        estado    = self.estado_desde_A(self.A)
        velocidad = self.velocidad_desde_estado(estado)

        # Registrar historial
        self.historial_A.append(self.A)
        self.historial_t.append(self.t)
        self.historial_estado.append(estado)
        self.historial_fotos.append(self.fotos_totales)

        return {
            'A'        : self.A,
            'estado'   : estado,
            'velocidad': velocidad,
            't'        : self.t,
            'foto'     : foto_tomada,
        }

    # ── Simulación completa de un escenario ───────────────────────────
    def simular_escenario(self, eventos_foto: list, n_ticks: int) -> dict:
        """
        Simula n_ticks ticks con un patrón de fotos dado.

        Parámetros
        ----------
        eventos_foto : list[int] — ticks en los que se toma una foto
                       (ej: [10, 20, 21, 22, 50] → 5 fotos en esos ticks)
        n_ticks      : int       — duración total de la simulación

        Retorna
        -------
        dict con historiales completos y métricas de resumen.
        """
        # Resetear estado
        self.A = 0.0
        self.t = 0.0
        self._tick = 0
        self.fotos_totales = 0
        self.historial_A      = [0.0]
        self.historial_t      = [0.0]
        self.historial_estado = ["dormido"]
        self.historial_fotos  = [0]

        foto_set = set(eventos_foto)

        for tick_i in range(n_ticks):
            self.tick(foto_tomada=(tick_i in foto_set))

        # Métricas de resumen
        import numpy as np
        A_arr = np.array(self.historial_A)
        estados_count = {e: self.historial_estado.count(e)
                         for e in ["dormido", "alerta", "persiguiendo", "furioso"]}

        return {
            'historial_A'      : self.historial_A,
            'historial_t'      : self.historial_t,
            'historial_estado' : self.historial_estado,
            'historial_fotos'  : self.historial_fotos,
            'A_final'          : self.A,
            'A_max_alcanzado'  : float(np.max(A_arr)),
            'A_media'          : float(np.mean(A_arr)),
            'fotos_totales'    : self.fotos_totales,
            'ticks_por_estado' : estados_count,
            'estado_final'     : self.estado_desde_A(self.A),
            'n_ticks'          : n_ticks,
        }

    # ── API para el juego (Godot) ─────────────────────────────────────
    def obtener_estado_juego(self) -> dict:
        """
        Retorna el estado actual para que Godot actualice el mito.
        Llamada por Godot en cada frame después de tick().
        """
        estado    = self.estado_desde_A(self.A)
        velocidad = self.velocidad_desde_estado(estado)
        return {
            'agresividad'      : round(self.A, 2),
            'agresividad_norm' : round(self.A / self.A_max, 4),  # 0.0-1.0 para la barra HUD
            'estado'           : estado,
            'velocidad'        : velocidad,
            'fotos_totales'    : self.fotos_totales,
        }


# ─────────────────────────────────────────────────────────────────────
# Ejecución standalone
# ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("  MODELO 5 — Dinámica de Sistemas: Agresividad del Mito")
    print("  Folclor Maldito")
    print("=" * 60)

    # Escenario: jugador toma fotos en ráfaga entre ticks 100-120
    modelo = DinamicaAgresividad(alpha=ALPHA_DEFAULT, sigma=SIGMA_DEFAULT, seed=SEED_DEFAULT)
    fotos  = list(range(100, 120, 3)) + list(range(200, 215, 2))
    r = modelo.simular_escenario(fotos, n_ticks=400)

    print(f"\nFotos tomadas   : {r['fotos_totales']}")
    print(f"A final         : {r['A_final']:.2f} / {modelo.A_max}")
    print(f"Estado final    : {r['estado_final']}")
    print(f"A máx alcanzado : {r['A_max_alcanzado']:.2f}")
    print(f"\nTicks por estado:")
    for estado, ticks in r['ticks_por_estado'].items():
        pct = ticks / r['n_ticks'] * 100
        print(f"  {estado:<14}: {ticks:>5} ticks ({pct:.1f}%)")
