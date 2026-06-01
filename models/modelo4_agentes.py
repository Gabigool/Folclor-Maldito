"""
modelo4_agentes.py
==================
Modelo de Simulación — Basado en Agentes (Comportamiento del Mito)
Juego: Folclor Maldito

Descripción del modelo
----------------------
El mito y las criaturas menores son agentes autónomos con comportamientos
fundamentalmente distintos:

  Criaturas menores — caminata aleatoria pura (Modelo 1):
      Patrullan la mazmorra sin ningún objetivo. En cada tick eligen
      una dirección completamente al azar (probabilidad 1/4 por dirección).
      No detectan ni persiguen al jugador.

  Mito principal — agente dirigido:
      Integra Modelo 5 (agresividad) y máquina de estados por umbral.
      Cuando no está dormido, se mueve activamente hacia el jugador
      usando su propia lógica de navegación por grid (no usa Modelo 1).

Sistema de estados por umbral del mito
-----------------------------------------
Estados: {dormido, alerta, persiguiendo, furioso}

Las transiciones son deterministas dado A(t):

    A ∈ [0,  25) → dormido        (sin movimiento)
    A ∈ [25, 50) → alerta         (movimiento hacia jugador, lento)
    A ∈ [50, 75) → persiguiendo   (movimiento hacia jugador, normal)
    A ∈ [75,100] → furioso        (movimiento hacia jugador, rápido)

Navegación del mito
-------------------
En cada tick activo, el mito da un paso en la dirección que minimiza
la distancia Manhattan al jugador. La dirección se elige según el
eje de mayor diferencia:

    d* = argmin_{d ∈ D} dist_Manhattan(pos + d, pos_jugador)

Comportamiento emergente colectivo
-----------------------------------
Las criaturas menores generan presión indirecta: el jugador debe
esquivarlas sin guía, lo que puede empujarlo hacia el mito.
La presión total del sistema combina agresividad del mito y número
de criaturas cercanas al jugador.

Generadores PRNG utilizados
----------------------------
Congruencial Multiplicativo — movimiento estocástico del mito en estado
    alerta: con probabilidad P_DUDA el mito da un paso aleatorio en vez
    de avanzar hacia el jugador (hasta 2 ri consumidos por tick de duda).
    En persiguiendo/furioso el movimiento es siempre Manhattan puro.
    La semilla base es SEED_MULT.
Congruencial Lineal         — para el movimiento de criaturas menores
    (un ri por tick por criatura, flujo independiente).

Uso independiente
-----------------
    python modelo4_agentes.py
"""

import sys
import os
import math

_LIB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'pseudorandom_lib')
_ROOT_PATH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _LIB_PATH)
sys.path.insert(0, _ROOT_PATH)

_MODELS_PATH = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _MODELS_PATH)

from config import SEED_MULT, P_DUDA_MITO
from modelo5_dinamica import DinamicaAgresividad
from modelo1_caminata import CaminataAleatoria
from generators.congruential     import linear_congruential
from generators.congruential_ext import multiplicative_congruential


# ─────────────────────────────────────────────────────────────────────
# Parámetros por defecto
# ─────────────────────────────────────────────────────────────────────
GRID_W_DEFAULT  = 20
GRID_H_DEFAULT  = 12
SEED_DEFAULT    = SEED_MULT


# ─────────────────────────────────────────────────────────────────────
# Agente: Criatura Menor
# ─────────────────────────────────────────────────────────────────────
class CriaturaMenor:
    """
    Agente simplificado: patrulla la mazmorra con caminata aleatoria pura.
    No detecta ni persigue al jugador — su movimiento es completamente
    aleatorio en todo momento.

    Parámetros
    ----------
    pos_inicial    : tuple (x,y) — posición de inicio en el grid
    grid_w, grid_h : int         — dimensiones del grid
    seed           : int         — semilla LCG independiente por criatura
    """

    def __init__(self, pos_inicial: tuple,
                 grid_w: int = GRID_W_DEFAULT,
                 grid_h: int = GRID_H_DEFAULT,
                 seed: int   = SEED_DEFAULT):
        self.pos       = pos_inicial
        self.pos_ini   = pos_inicial
        self.grid_w    = grid_w
        self.grid_h    = grid_h
        self.seed      = seed
        self.historial = [pos_inicial]

        self._caminata = CaminataAleatoria(grid_w=grid_w, grid_h=grid_h,
                                           seed=seed)

    def tick(self, ri: float) -> dict:
        """
        Avanza un tick: elige una dirección aleatoria y se mueve.

        Parámetros
        ----------
        ri : float en [0,1) — número aleatorio del LCG para este paso

        Retorna
        -------
        dict con la nueva posición.
        """
        self.pos = self._caminata._paso(self.pos, ri)
        self.historial.append(self.pos)

        return {'pos': self.pos}


# ─────────────────────────────────────────────────────────────────────
# Agente principal: El Mito
# ─────────────────────────────────────────────────────────────────────
class AgenteMito:
    """
    Agente principal del juego. Integra Modelo 5 (agresividad),
    máquina de estados por umbral y navegación dirigida hacia el jugador.

    El movimiento del mito depende de su estado:
    - dormido      : no se mueve.
    - alerta       : avanza hacia el jugador; con probabilidad p_duda da
                     un paso aleatorio en su lugar (usando el generador
                     multiplicativo congruencial, SEED_MULT).
    - persiguiendo : siempre avanza hacia el jugador (Manhattan puro).
    - furioso      : siempre avanza hacia el jugador (Manhattan puro).

    No usa Modelo 1 — la caminata aleatoria pura es exclusiva de las
    criaturas menores.

    Parámetros
    ----------
    pos_inicial    : tuple (x,y) — posición de inicio
    grid_w, grid_h : int         — dimensiones del grid
    alpha          : float       — ganancia de agresividad por foto
    sigma          : float       — ruido en la dinámica de agresividad
    dt             : float       — paso temporal
    seed           : int         — semilla base (también para ri mult.)
    p_duda         : float       — prob. de paso aleatorio en estado alerta
    """

    def __init__(self,
                 pos_inicial: tuple = (18, 9),
                 grid_w:  int   = GRID_W_DEFAULT,
                 grid_h:  int   = GRID_H_DEFAULT,
                 alpha:   float = 50.0,
                 sigma:   float = 1.5,
                 dt:      float = 0.1,
                 seed:    int   = SEED_DEFAULT,
                 p_duda:  float = P_DUDA_MITO):

        self.pos      = pos_inicial
        self.pos_ini  = pos_inicial
        self.grid_w   = grid_w
        self.grid_h   = grid_h
        self.seed     = seed
        self.p_duda   = p_duda

        # Sub-modelos integrados
        self._dinamica = DinamicaAgresividad(alpha=alpha, sigma=sigma,
                                              dt=dt, seed=seed)

        # PRNG multiplicativo para el movimiento estocástico en estado alerta
        self._ri_mito       = list(multiplicative_congruential(seed=seed, n=1000))
        self._ri_mito_idx   = 0
        self._ri_mito_batch = 0

        # Estado actual
        self.estado     = "dormido"
        self.estado_ant = "dormido"

        # Historial
        self.historial_pos    = [pos_inicial]
        self.historial_estado = ["dormido"]
        self.historial_A      = [0.0]
        self.transiciones     = []   # lista de (tick, estado_anterior, estado_nuevo)
        self._tick            = 0

    # ── PRNG multiplicativo (buffer interno) ────────────────────────
    def _next_ri_mito(self) -> float:
        """Extrae el siguiente ri del buffer multiplicativo; recarga al agotarse."""
        if self._ri_mito_idx >= len(self._ri_mito):
            self._ri_mito_batch += 1
            new_seed = (self.seed + self._ri_mito_batch * 99991) % (2**32) or 1
            self._ri_mito = list(multiplicative_congruential(seed=new_seed, n=1000))
            self._ri_mito_idx = 0
        val = float(self._ri_mito[self._ri_mito_idx])
        self._ri_mito_idx += 1
        return val

    def _mover_aleatorio(self, ri: float):
        """Paso aleatorio en una de las 4 direcciones válidas del grid."""
        dirs = [(0, 1), (0, -1), (1, 0), (-1, 0)]
        dx, dy = dirs[int(ri * 4) % 4]
        nx = max(0, min(self.grid_w - 1, self.pos[0] + dx))
        ny = max(0, min(self.grid_h - 1, self.pos[1] + dy))
        self.pos = (nx, ny)

    # ── Navegación dirigida ──────────────────────────────────────────
    def _dir_hacia_jugador(self, pos_jugador: tuple) -> tuple:
        """
        Retorna el paso (dx, dy) de una celda que minimiza la distancia
        Manhattan entre el mito y el jugador.
        Si ya están en la misma celda, retorna (0, 0).
        """
        mx, my = self.pos
        jx, jy = pos_jugador
        dx = jx - mx
        dy = jy - my

        if dx == 0 and dy == 0:
            return (0, 0)
        # Priorizar el eje con mayor diferencia
        if abs(dx) >= abs(dy):
            return (1 if dx > 0 else -1, 0)
        else:
            return (0, 1 if dy > 0 else -1)

    def _mover_hacia(self, pos_jugador: tuple):
        """Aplica un paso en la dirección óptima, respetando los bordes."""
        dx, dy = self._dir_hacia_jugador(pos_jugador)
        nx = max(0, min(self.grid_w - 1, self.pos[0] + dx))
        ny = max(0, min(self.grid_h - 1, self.pos[1] + dy))
        self.pos = (nx, ny)

    @property
    def agresividad(self) -> float:
        return self._dinamica.A

    def tick(self, pos_jugador: tuple, foto_tomada: bool = False) -> dict:
        """
        Avanza el agente un tick.

        1. Actualiza agresividad (Modelo 5)
        2. Determina estado por umbral de A(t)
        3. Se mueve hacia el jugador si no está dormido

        Parámetros
        ----------
        pos_jugador : tuple (x,y) — posición actual del jugador
        foto_tomada : bool        — si el jugador tomó foto este tick

        Retorna
        -------
        dict con estado completo del agente tras el tick.
        """
        self._tick += 1

        # ── 1. Actualizar agresividad ─────────────────────────────────
        self._dinamica.tick(foto_tomada=foto_tomada)
        A_actual = self._dinamica.A

        # ── 2. Transición de estado (umbral de A(t)) ─────────────────
        self.estado_ant = self.estado
        self.estado     = DinamicaAgresividad.estado_desde_A(A_actual)

        if self.estado != self.estado_ant:
            self.transiciones.append((self._tick, self.estado_ant, self.estado))

        # ── 3. Movimiento según estado ────────────────────────────────
        if self.estado == "dormido":
            pass
        elif self.estado == "alerta":
            # P_DUDA: el mito duda y da un paso aleatorio (generador multiplicativo)
            ri_duda = self._next_ri_mito()
            if ri_duda < self.p_duda:
                ri_dir = self._next_ri_mito()
                self._mover_aleatorio(ri_dir)
            else:
                self._mover_hacia(pos_jugador)
        else:   # persiguiendo o furioso: siempre Manhattan puro
            self._mover_hacia(pos_jugador)

        dist = abs(self.pos[0] - pos_jugador[0]) + abs(self.pos[1] - pos_jugador[1])

        # Registrar historial
        self.historial_pos.append(self.pos)
        self.historial_estado.append(self.estado)
        self.historial_A.append(A_actual)

        return {
            'pos'         : self.pos,
            'estado'      : self.estado,
            'agresividad' : A_actual,
            'velocidad'   : DinamicaAgresividad.velocidad_desde_estado(self.estado),
            'dist_jugador': dist,
            'foto_tomada' : foto_tomada,
            'tick'        : self._tick,
        }

    def obtener_estado_juego(self) -> dict:
        """API para Godot: retorna todo lo que el juego necesita saber."""
        return {
            'pos'              : self.pos,
            'estado'           : self.estado,
            'agresividad'      : round(self.agresividad, 2),
            'agresividad_norm' : round(self.agresividad / 100.0, 4),
            'velocidad'        : DinamicaAgresividad.velocidad_desde_estado(self.estado),
            'fotos_recibidas'  : self._dinamica.fotos_totales,
        }


# ─────────────────────────────────────────────────────────────────────
# Sistema Multi-Agente
# ─────────────────────────────────────────────────────────────────────
class SistemaAgentes:
    """
    Orquesta el mito principal y las criaturas menores.
    Gestiona la interacción colectiva y el comportamiento emergente.

    Parámetros
    ----------
    pos_mito       : tuple       — posición inicial del mito
    pos_criaturas  : list[tuple] — posiciones iniciales de criaturas (puede ser [])
    grid_w, grid_h : int         — dimensiones del grid
    alpha, sigma, dt : float     — parámetros del Modelo 5
    seed           : int         — semilla base
    p_duda         : float       — prob. de paso aleatorio del mito en estado alerta
    """

    def __init__(self,
                 pos_mito:      tuple = (18, 9),
                 pos_criaturas: list  = None,
                 grid_w:  int   = GRID_W_DEFAULT,
                 grid_h:  int   = GRID_H_DEFAULT,
                 alpha:   float = 50.0,
                 sigma:   float = 1.5,
                 dt:      float = 0.1,
                 seed:    int   = SEED_DEFAULT,
                 p_duda:  float = P_DUDA_MITO):

        self.mito = AgenteMito(pos_inicial=pos_mito,
                                grid_w=grid_w, grid_h=grid_h,
                                alpha=alpha, sigma=sigma, dt=dt,
                                seed=seed, p_duda=p_duda)

        self.criaturas = []
        if pos_criaturas:
            for i, pos in enumerate(pos_criaturas):
                self.criaturas.append(
                    CriaturaMenor(pos_inicial=pos,
                                  grid_w=grid_w, grid_h=grid_h,
                                  seed=seed + (i + 2) * 1000)
                )

        # Generador de ri para criaturas (un ri por criatura por tick)
        self._ri_criaturas = list(linear_congruential(seed=seed + 9999,
                                                       n=10000))
        self._ri_idx = 0

        self.historial_sistema = []

    def _next_ri_criatura(self) -> float:
        if self._ri_idx >= len(self._ri_criaturas) - 1:
            self._ri_criaturas = list(linear_congruential(
                seed=self._ri_idx * 31 + 7, n=10000))
            self._ri_idx = 0
        val = float(self._ri_criaturas[self._ri_idx])
        self._ri_idx += 1
        return val

    def tick(self, pos_jugador: tuple, foto_tomada: bool = False) -> dict:
        """
        Avanza todo el sistema un tick.
        Retorna el estado completo de todos los agentes.
        """
        # Mito principal
        estado_mito = self.mito.tick(pos_jugador, foto_tomada)

        # Criaturas menores (un ri por criatura)
        estados_criaturas = []
        for criatura in self.criaturas:
            ri = self._next_ri_criatura()
            ec = criatura.tick(ri)
            estados_criaturas.append(ec)

        # Presión colectiva: agresividad del mito + criaturas cerca del jugador
        dists_criaturas = [
            abs(ec['pos'][0] - pos_jugador[0]) + abs(ec['pos'][1] - pos_jugador[1])
            for ec in estados_criaturas
        ]
        n_cercanas = sum(1 for d in dists_criaturas if d <= 4)
        presion    = min(estado_mito['agresividad'] / 100.0 + n_cercanas * 0.1, 1.0)

        resultado = {
            'mito'              : estado_mito,
            'criaturas'         : estados_criaturas,
            'n_criaturas_cercanas': n_cercanas,
            'presion_total'     : round(presion, 3),
            'tick'              : estado_mito['tick'],
        }

        self.historial_sistema.append(resultado)
        return resultado

    def simular_escenario(self,
                          pos_jugador:    tuple,
                          n_ticks:        int,
                          fotos_en_ticks: list = None) -> dict:
        """
        Simula n_ticks ticks con un patrón de fotos dado.

        Parámetros
        ----------
        pos_jugador    : tuple     — posición fija del jugador
        n_ticks        : int       — duración de la simulación
        fotos_en_ticks : list[int] — ticks en que se toma foto

        Retorna
        -------
        dict con historiales completos del sistema.
        """
        import numpy as np
        fotos_set = set(fotos_en_ticks or [])

        for t in range(n_ticks):
            self.tick(pos_jugador, foto_tomada=(t in fotos_set))

        # Métricas de resumen
        estados_mito = self.mito.historial_estado
        A_arr        = np.array(self.mito.historial_A)
        dist_arr     = np.array([
            abs(p[0] - pos_jugador[0]) + abs(p[1] - pos_jugador[1])
            for p in self.mito.historial_pos
        ])

        conteo_estados = {e: estados_mito.count(e)
                          for e in ["dormido", "alerta", "persiguiendo", "furioso"]}

        return {
            'historial_pos_mito' : self.mito.historial_pos,
            'historial_estado'   : estados_mito,
            'historial_A'        : self.mito.historial_A,
            'historial_dist'     : dist_arr.tolist(),
            'transiciones_estado': self.mito.transiciones,
            'conteo_estados'     : conteo_estados,
            'A_final'            : float(A_arr[-1]),
            'dist_final'         : float(dist_arr[-1]),
            'dist_minima'        : float(np.min(dist_arr)),
            'fotos_totales'      : self.mito._dinamica.fotos_totales,
            'n_ticks'            : n_ticks,
            'presion_max'        : max(
                (h['presion_total'] for h in self.historial_sistema),
                default=0.0
            ),
        }


# ─────────────────────────────────────────────────────────────────────
# Ejecución standalone
# ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("  MODELO 4 — Basado en Agentes: Comportamiento del Mito")
    print("  Folclor Maldito")
    print("=" * 60)

    # Escenario: jugador en el centro, mito en esquina derecha
    # 15 fotos rápidas seguidas → el mito escala de dormido a furioso
    # En estado alerta tiene P_DUDA=0.25 de dar un paso aleatorio (mult. PRNG)
    sistema = SistemaAgentes(
        pos_mito      = (18, 9),
        pos_criaturas = [(5, 2), (15, 1)],   # dos criaturas menores
        seed          = SEED_DEFAULT,
        p_duda        = P_DUDA_MITO,
    )

    fotos = list(range(20, 35))   # 15 fotos en ticks 20-34
    r = sistema.simular_escenario(
        pos_jugador=(10, 6),
        n_ticks=200,
        fotos_en_ticks=fotos
    )

    print(f"\nFotos tomadas   : {r['fotos_totales']}")
    print(f"A final         : {r['A_final']:.2f} / 100")
    print(f"Dist. final mito: {r['dist_final']:.1f} celdas")
    print(f"Dist. mínima    : {r['dist_minima']:.1f} celdas")
    print(f"\nTransiciones de estado (por umbral de A(t)):")
    for tick, ant, nuevo in r['transiciones_estado']:
        print(f"  Tick {tick:>4}: {ant} → {nuevo}")
    print(f"\nTicks por estado:")
    for estado, ticks in r['conteo_estados'].items():
        pct = ticks / r['n_ticks'] * 100
        print(f"  {estado:<14}: {ticks:>4} ticks ({pct:.1f}%)")
