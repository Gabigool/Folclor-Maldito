"""
modelo1_caminata.py
===================
Modelo de Simulación — Caminatas Aleatorias (Movimiento de Enemigos Menores)
Juego: Folclor Maldito

Descripción del modelo
----------------------
El movimiento de los enemigos menores se modela como una caminata
aleatoria pura (simple random walk) sobre un grid 2D discreto.

En cada paso el enemigo elige una dirección completamente al azar
entre las cuatro posibles (arriba, abajo, izquierda, derecha), con
probabilidad uniforme 1/4 para cada una. No hay ningún componente
de seguimiento al jugador — esa responsabilidad recae en el Modelo
de Agentes (enemigo principal).

Formalización matemática
------------------------
Sea P = (px, py) la posición del enemigo en el paso t.

Direcciones posibles: D = {↑, ↓, ←, →}
Cada dirección se elige con probabilidad uniforme: P(d) = 1/4 ∀ d ∈ D

Propiedades teóricas de la caminata aleatoria pura
---------------------------------------------------
    E[desplazamiento] = 0        (proceso centrado, sin sesgo)
    Var[posición en t] = t       (varianza crece linealmente con t)
    E[distancia²] = t            (desplazamiento cuadrático medio ∝ t)
    E[posición final] ≈ pos_inicial  (sin deriva)

Estas propiedades son verificables directamente con este modelo
y sirven como validación estadística del generador PRNG.

Generador PRNG utilizado
------------------------
Congruencial Lineal (LCG) — genera ri en [0,1) usados para elegir
uniformemente entre las 4 direcciones posibles en cada paso.

Variables de entrada
--------------------
    grid_w    : int   — ancho del grid en celdas
    grid_h    : int   — alto del grid en celdas
    pos_inicial: tuple — posición inicial del enemigo (x, y)
    n_pasos   : int   — número de pasos a simular
    seed      : int   — semilla LCG

Variables de salida
-------------------
    trayectoria    : list[tuple] — secuencia de posiciones del enemigo
    desplazamientos: list[tuple] — (dx, dy) por paso
    msd            : list[float] — desplazamiento cuadrático medio acumulado

Uso independiente
-----------------
    python modelo1_caminata.py
"""

import sys
import os
import math

_LIB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'pseudorandom_lib')
_ROOT_PATH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _LIB_PATH)
sys.path.insert(0, _ROOT_PATH)

from config import SEED_LCG
from generators.congruential import linear_congruential


# ─────────────────────────────────────────────────────────────────────
# Parámetros por defecto
# ─────────────────────────────────────────────────────────────────────
GRID_W_DEFAULT = 20
GRID_H_DEFAULT = 12
SEED_DEFAULT   = SEED_LCG

# Direcciones: (dx, dy) — el eje y crece hacia abajo (convención de grids)
DIRECCIONES = {
    "arriba"   : ( 0, -1),
    "abajo"    : ( 0,  1),
    "izquierda": (-1,  0),
    "derecha"  : ( 1,  0),
}
DIR_LISTA = list(DIRECCIONES.values())   # lista para indexar con PRNG

# Direcciones por eje (para caminatas 1D)
DIR_X = [(-1, 0), (1, 0)]        # izquierda, derecha
DIR_Y = [(0, -1), (0, 1)]        # arriba, abajo


# ─────────────────────────────────────────────────────────────────────
# Clase principal
# ─────────────────────────────────────────────────────────────────────
class CaminataAleatoria:
    """
    Caminata aleatoria pura de un enemigo menor sobre un grid 2D.

    El movimiento es completamente aleatorio: en cada paso se elige
    una de las cuatro direcciones con probabilidad uniforme 1/4.
    No hay seguimiento del jugador ni sesgo direccional.

    Parámetros
    ----------
    grid_w : int — ancho del grid
    grid_h : int — alto del grid
    seed   : int — semilla para el LCG
    dimensiones : str — '2D' (ambos ejes), 'X' (solo eje X), 'Y' (solo eje Y)
    frontera : str — 'acotada' respeta el grid; 'libre' permite validar MSD=t.
    """

    def __init__(self,
                 grid_w: int = GRID_W_DEFAULT,
                 grid_h: int = GRID_H_DEFAULT,
                 seed: int   = SEED_DEFAULT,
                 dimensiones: str = '2D',
                 frontera: str = 'acotada'):
        self.grid_w = grid_w
        self.grid_h = grid_h
        self.seed   = seed
        self.dimensiones = dimensiones
        self.frontera = frontera
        if dimensiones not in ['2D', 'X', 'Y']:
            raise ValueError(f"dimensiones debe ser '2D', 'X' o 'Y', recibido: {dimensiones}")
        if frontera not in ['acotada', 'libre']:
            raise ValueError(f"frontera debe ser 'acotada' o 'libre', recibido: {frontera}")

    def _aplicar_frontera(self, x: int, y: int) -> tuple:
        """
        Aplica la condicion de frontera configurada.

        - acotada: mantiene la posicion dentro del grid (uso de juego).
        - libre: permite caminar sin limites (validacion teorica MSD=t).
        """
        if self.frontera == 'libre':
            return (x, y)

        return (
            max(0, min(self.grid_w - 1, x)),
            max(0, min(self.grid_h - 1, y))
        )

    # ── Un solo paso de caminata pura ────────────────────────────────
    def _paso(self, pos_actual: tuple, ri: float) -> tuple:
        """
        Calcula la siguiente posición del enemigo dado un ri del PRNG.

        ri elige uniformemente entre las direcciones según dimensionalidad.
        El movimiento respeta los bordes del grid (rebote).

        Parámetros
        ----------
        pos_actual : tuple (x, y) — posición actual del enemigo
        ri         : float en [0, 1) — número aleatorio del LCG

        Retorna la nueva posición (x, y).
        """
        if self.dimensiones == '2D':
            # 2D: elige entre 4 direcciones
            idx = int(ri * 4) % 4
            dx, dy = DIR_LISTA[idx]
        elif self.dimensiones == 'X':
            # 1D eje X: elige entre izquierda/derecha
            idx = int(ri * 2) % 2
            dx, dy = DIR_X[idx]
        elif self.dimensiones == 'Y':
            # 1D eje Y: elige entre arriba/abajo
            idx = int(ri * 2) % 2
            dx, dy = DIR_Y[idx]

        return self._aplicar_frontera(pos_actual[0] + dx, pos_actual[1] + dy)

    # ── Simulación de n pasos ─────────────────────────────────────────
    def simular(self,
                pos_inicial: tuple,
                n_pasos: int) -> dict:
        """
        Simula n_pasos pasos de caminata aleatoria pura.

        Parámetros
        ----------
        pos_inicial : tuple (x, y) — posición inicial del enemigo
        n_pasos     : int          — número de pasos a simular

        Retorna
        -------
        dict con trayectoria, desplazamientos, MSD y métricas de validación.
        """
        import numpy as np

        ri_all = linear_congruential(seed=self.seed, n=n_pasos)

        trayectoria     = [pos_inicial]
        desplazamientos = []
        direcciones_raw = []  # rastreo de direcciones elegidas (0-3 para 2D, 0-1 para 1D)
        pos_actual      = pos_inicial

        for i in range(n_pasos):
            ri = float(ri_all[i])
            
            # Determinar índice de dirección según dimensionalidad
            if self.dimensiones == '2D':
                idx = int(ri * 4) % 4
                dx, dy = DIR_LISTA[idx]
            elif self.dimensiones == 'X':
                idx = int(ri * 2) % 2
                dx, dy = DIR_X[idx]
            elif self.dimensiones == 'Y':
                idx = int(ri * 2) % 2
                dx, dy = DIR_Y[idx]
            
            direcciones_raw.append(idx)
            
            nueva_pos = self._aplicar_frontera(pos_actual[0] + dx, pos_actual[1] + dy)
            dx_real = nueva_pos[0] - pos_actual[0]
            dy_real = nueva_pos[1] - pos_actual[1]

            trayectoria.append(nueva_pos)
            desplazamientos.append((dx_real, dy_real))
            pos_actual = nueva_pos

        # ── Métricas de validación ────────────────────────────────────
        disp_arr = np.array(desplazamientos)

        # Posición acumulada relativa al origen
        dx_acum = np.cumsum(disp_arr[:, 0])
        dy_acum = np.cumsum(disp_arr[:, 1])

        # MSD (desplazamiento cuadrático medio): debe crecer ≈ t
        msd = (dx_acum**2 + dy_acum**2).tolist()

        # Desplazamiento neto final desde la posición inicial
        dx_neto = pos_actual[0] - pos_inicial[0]
        dy_neto = pos_actual[1] - pos_inicial[1]
        
        # Contar direcciones para análisis de distribución
        dir_counts = self._contar_direcciones(direcciones_raw)

        return {
            'trayectoria'      : trayectoria,
            'desplazamientos'  : desplazamientos,
            'msd'              : msd,
            'pos_inicial'      : pos_inicial,
            'pos_final'        : pos_actual,
            'desplazamiento_neto': (dx_neto, dy_neto),
            'distancia_neta'   : abs(dx_neto) + abs(dy_neto),
            'n_pasos'          : n_pasos,
            'direcciones'      : dir_counts,
        }

    def _contar_direcciones(self, direcciones_raw: list) -> dict:
        """
        Conta y retorna los porcentajes de cada dirección.
        """
        if self.dimensiones == '2D':
            counts = [0, 0, 0, 0]
            nombres = ['arriba', 'abajo', 'izquierda', 'derecha']
        elif self.dimensiones == 'X':
            counts = [0, 0]
            nombres = ['izquierda', 'derecha']
        elif self.dimensiones == 'Y':
            counts = [0, 0]
            nombres = ['arriba', 'abajo']
        
        for d in direcciones_raw:
            counts[d] += 1
        
        total = len(direcciones_raw)
        if total == 0:
            total = 1
        
        return {
            'counts': counts,
            'nombres': nombres,
            'porcentajes': [c / total * 100 for c in counts],
        }

    # ── Múltiples trayectorias para validación estadística ───────────
    def simular_ensemble(self,
                         pos_inicial: tuple,
                         n_pasos: int,
                         n_trayectorias: int = 500) -> dict:
        """
        Simula n_trayectorias caminatas independientes y calcula
        estadísticas del ensemble para comparar con las predicciones
        teóricas de la caminata aleatoria pura.

        Propiedades esperadas:
            - MSD medio ≈ t  (crece linealmente)
            - E[dx] ≈ 0, E[dy] ≈ 0  (sin deriva)
            - E[desplazamiento neto] ≈ 0

        Retorna
        -------
        dict con promedios sobre todas las trayectorias.
        """
        import numpy as np

        msd_ensemble = np.zeros(n_pasos)
        dx_medios    = np.zeros(n_pasos)
        dy_medios    = np.zeros(n_pasos)
        dist_netas   = []
        
        # Agregador de direcciones para todo el ensemble
        if self.dimensiones == '2D':
            dir_acumulado = [0, 0, 0, 0]
        elif self.dimensiones == 'X':
            dir_acumulado = [0, 0]
        elif self.dimensiones == 'Y':
            dir_acumulado = [0, 0]

        for k in range(n_trayectorias):
            caminata = CaminataAleatoria(
                grid_w=self.grid_w,
                grid_h=self.grid_h,
                seed=self.seed + k * 1000 + 1,
                dimensiones=self.dimensiones,
                frontera=self.frontera
            )
            r = caminata.simular(pos_inicial, n_pasos)

            disp = np.array(r['desplazamientos'])
            dx_acum = np.cumsum(disp[:, 0])
            dy_acum = np.cumsum(disp[:, 1])

            msd_ensemble += dx_acum**2 + dy_acum**2
            dx_medios    += dx_acum
            dy_medios    += dy_acum
            dist_netas.append(r['distancia_neta'])
            
            # Acumular direcciones
            for i, count in enumerate(r['direcciones']['counts']):
                dir_acumulado[i] += count

        msd_medio = (msd_ensemble / n_trayectorias).tolist()
        dx_medio  = (dx_medios   / n_trayectorias).tolist()
        dy_medio  = (dy_medios   / n_trayectorias).tolist()

        # Valores teóricos para comparación
        t_teorico = list(range(1, n_pasos + 1))
        
        # Calcular porcentajes de direcciones
        total_movimientos = n_trayectorias * n_pasos
        dir_porcentajes = [d / total_movimientos * 100 for d in dir_acumulado]

        return {
            'msd_medio'         : msd_medio,
            'msd_teorico'       : t_teorico,   # E[MSD] = t para caminata pura
            'dx_medio'          : dx_medio,    # debe ≈ 0
            'dy_medio'          : dy_medio,    # debe ≈ 0
            'dist_neta_media'   : float(np.mean(dist_netas)),
            'dist_neta_std'     : float(np.std(dist_netas)),
            'n_trayectorias'    : n_trayectorias,
            'n_pasos'           : n_pasos,
            'direcciones_counts': dir_acumulado,
            'direcciones_nombres': self._get_nombres_direcciones(),
            'direcciones_porcentajes': dir_porcentajes,
        }

    def _get_nombres_direcciones(self) -> list:
        """Retorna los nombres de las direcciones según dimensionalidad."""
        if self.dimensiones == '2D':
            return ['arriba', 'abajo', 'izquierda', 'derecha']
        elif self.dimensiones == 'X':
            return ['izquierda', 'derecha']
        elif self.dimensiones == 'Y':
            return ['arriba', 'abajo']

    # ── API para el juego (Godot) ─────────────────────────────────────
    def siguiente_pos(self,
                      pos_actual: tuple,
                      ri: float = None) -> tuple:
        """
        Calcula la siguiente posición del enemigo menor.
        Llamada por Godot en cada frame de movimiento.

        Parámetros
        ----------
        pos_actual : tuple (x, y) — posición actual del enemigo en el grid
        ri         : float opcional — ri del PRNG (si None, genera internos)

        Retorna
        -------
        tuple (x, y) — nueva posición del enemigo
        """
        if ri is None:
            ri_arr = linear_congruential(seed=self.seed, n=1)
            ri = float(ri_arr[0])
            # Avanzar la semilla para la próxima llamada
            self.seed = (self.seed * 1664525 + 1013904223) % (2**32) or 1

        return self._paso(pos_actual, ri)


# ─────────────────────────────────────────────────────────────────────
# Ejecución standalone
# ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("  MODELO 1 — Caminatas Aleatorias: Movimiento de Enemigos Menores")
    print("  Folclor Maldito")
    print("=" * 60)

    modelo = CaminataAleatoria(grid_w=GRID_W_DEFAULT, grid_h=GRID_H_DEFAULT,
                               seed=SEED_DEFAULT)

    pos_inicial = (10, 6)   # centro del grid
    N_PASOS     = 200

    print(f"\nGrid: {modelo.grid_w}×{modelo.grid_h}")
    print(f"Posición inicial: {pos_inicial}")
    print(f"Pasos a simular: {N_PASOS}\n")

    # ── Simulación individual ─────────────────────────────────────────
    r = modelo.simular(pos_inicial, n_pasos=N_PASOS)
    print(f"Posición final       : {r['pos_final']}")
    print(f"Desplazamiento neto  : {r['desplazamiento_neto']}")
    print(f"Distancia neta (Manhattan): {r['distancia_neta']}")
    print(f"MSD en paso {N_PASOS}        : {r['msd'][-1]:.2f}  (esperado ≈ {N_PASOS})\n")

    # ── Validación con ensemble ───────────────────────────────────────
    print("Validación estadística (ensemble de 500 trayectorias)...")
    ens = modelo.simular_ensemble(pos_inicial, n_pasos=N_PASOS, n_trayectorias=500)

    msd_final  = ens['msd_medio'][-1]
    msd_teorico = ens['msd_teorico'][-1]
    error_rel  = abs(msd_final - msd_teorico) / msd_teorico * 100

    print(f"  MSD medio final     : {msd_final:.2f}")
    print(f"  MSD teórico (= t)   : {msd_teorico}")
    print(f"  Error relativo      : {error_rel:.1f}%")
    print(f"  E[dx] medio         : {sum(ens['dx_medio']) / len(ens['dx_medio']):.4f}  (esperado ≈ 0)")
    print(f"  E[dy] medio         : {sum(ens['dy_medio']) / len(ens['dy_medio']):.4f}  (esperado ≈ 0)")
    print(f"  Dist. neta media    : {ens['dist_neta_media']:.2f} ± {ens['dist_neta_std']:.2f}")
