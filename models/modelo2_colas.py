"""
modelo2_colas.py
================
Modelo de Simulación — Sistema de Colas M/M/1 (Cámara Fotográfica)
Juego: Folclor Maldito

Descripción del modelo
----------------------
El sistema de cámara fotográfica se modela como una cola M/M/1:

  - Los intentos de fotografía llegan según un proceso de Poisson con
    tasa λ (fotos/segundo). El tiempo entre llegadas sigue una
    distribución exponencial con media 1/λ.

  - El servidor es la cámara: procesa cada disparo en un tiempo que
    sigue una distribución exponencial con media 1/μ (tiempo de
    recarga). Un único servidor atiende la cola en orden FIFO.

  - La cola es infinita: el jugador puede intentar cuantas fotos quiera.

  - El power-up "cámara rápida" incrementa μ, reduciendo el tiempo
    promedio de recarga y por tanto el tiempo de espera en cola.

Generación de tiempos aleatorios
---------------------------------
Se usa la transformada inversa sobre los ri de la librería PRNG:
    T_llegada ~ Exp(λ)  →  T = -ln(ri) / λ
    T_servicio ~ Exp(μ) →  T = -ln(ri) / μ

Esto garantiza que los ri del LCG sean el único origen de aleatoriedad.

Generador PRNG utilizado
------------------------
Congruencial Lineal (LCG) — dos flujos independientes (semillas
distintas) para llegadas y servicio, asegurando independencia entre
ambos procesos estocásticos.

Variables de entrada
--------------------
    lam        : float — tasa de llegada λ (intentos/seg)
    mu         : float — tasa de servicio μ (fotos/seg)
    n_clientes : int   — número de disparos a simular
    seed       : int   — semilla del generador LCG

    Condición de estabilidad: ρ = λ/μ < 1

Variables de salida
-------------------
    Lq  : longitud promedio de la cola (clientes esperando)
    Wq  : tiempo promedio de espera en cola (segundos)
    L   : número promedio de clientes en el sistema
    W   : tiempo promedio en el sistema (segundos)
    rho : factor de utilización ρ = λ/μ

Ecuaciones fundamentales (M/M/1)
---------------------------------
    ρ  = λ / μ
    Lq = ρ² / (1 − ρ)
    L  = ρ  / (1 − ρ)
    Wq = Lq / λ              (Ley de Little)
    W  = L  / λ

Uso independiente
-----------------
    python modelo2_colas.py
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
LAMBDA_DEFAULT     = 0.40   # tasa de llegada (intentos/seg)
MU_DEFAULT         = 0.60   # tasa de servicio cámara normal (fotos/seg)
MU_POWERUP         = 0.85   # tasa de servicio con power-up cámara rápida
N_CLIENTES_DEFAULT = 5000   # disparos a simular
SEED_DEFAULT       = SEED_LCG


# ─────────────────────────────────────────────────────────────────────
# Clase principal
# ─────────────────────────────────────────────────────────────────────
class ColaCamara:
    """
    Simulador de cola M/M/1 para el sistema de cámara fotográfica.

    Parámetros
    ----------
    lam        : float — tasa de llegada λ (intentos/seg), debe ser < mu
    mu         : float — tasa de servicio μ (fotos/seg)
    n_clientes : int   — número de clientes a simular
    seed       : int   — semilla para el generador LCG
    """

    def __init__(self,
                 lam: float = LAMBDA_DEFAULT,
                 mu: float  = MU_DEFAULT,
                 n_clientes: int = N_CLIENTES_DEFAULT,
                 seed: int  = SEED_DEFAULT):

        if lam <= 0 or mu <= 0:
            raise ValueError("λ y μ deben ser positivos.")
        if lam >= mu:
            raise ValueError(
                f"Sistema inestable: λ={lam} ≥ μ={mu}. Se requiere λ < μ (ρ < 1)."
            )

        self.lam        = lam
        self.mu         = mu
        self.n_clientes = n_clientes
        self.seed       = seed
        self.rho        = lam / mu

    # ── Fórmulas teóricas exactas M/M/1 ─────────────────────────────
    def teorico(self) -> dict:
        """Retorna las métricas teóricas del modelo M/M/1."""
        rho = self.rho
        Lq  = rho**2 / (1 - rho)
        L   = rho    / (1 - rho)
        Wq  = Lq / self.lam
        W   = L  / self.lam
        return {'rho': rho, 'Lq': Lq, 'L': L, 'Wq': Wq, 'W': W}

    # ── Transformada inversa: ri → Exp(rate) ─────────────────────────
    @staticmethod
    def _exp_sample(rate: float, u: float) -> float:
        """Genera un tiempo exponencial a partir de un ri en (0,1).
        Método de la transformada inversa: T = -ln(U) / rate.
        """
        return -math.log(max(float(u), 1e-10)) / rate

    # ── Simulación principal por eventos ─────────────────────────────
    def simular(self) -> dict:
        """
        Simula n_clientes disparos usando la cola M/M/1 continua.

        Se generan dos flujos independientes de ri con el LCG:
          - Flujo 1 (seed)   → tiempos entre llegadas Exp(λ)
          - Flujo 2 (seed+1) → tiempos de servicio    Exp(μ)

        Retorna
        -------
        dict con métricas simuladas, teóricas y trazas temporales.
        """
        import numpy as np
        n = self.n_clientes

        ri_llegadas = linear_congruential(seed=self.seed,     n=n)
        ri_servicio = linear_congruential(seed=self.seed + 1, n=n)

        t_llegada = 0.0   # instante de llegada acumulado
        t_libre   = 0.0   # instante en que el servidor queda libre

        tiempos_espera  = []
        tiempos_sistema = []
        traza_Lq        = []   # convergencia de Lq a lo largo de la simulación

        for i in range(n):
            inter_llegada = self._exp_sample(self.lam, ri_llegadas[i])
            t_servicio    = self._exp_sample(self.mu,  ri_servicio[i])

            t_llegada      += inter_llegada
            inicio_servicio = max(t_llegada, t_libre)
            espera          = inicio_servicio - t_llegada
            fin_servicio    = inicio_servicio + t_servicio

            tiempos_espera.append(espera)
            tiempos_sistema.append(fin_servicio - t_llegada)
            t_libre = fin_servicio

            # Lq acumulada por cliente para gráfico de convergencia
            traza_Lq.append(self.lam * float(np.mean(tiempos_espera)))

        Wq_sim = float(np.mean(tiempos_espera))
        W_sim  = float(np.mean(tiempos_sistema))
        Lq_sim = self.lam * Wq_sim   # Ley de Little: Lq = λ · Wq
        L_sim  = self.lam * W_sim    # Ley de Little: L  = λ · W

        teo = self.teorico()

        return {
            # Métricas simuladas
            'Lq_sim' : Lq_sim,
            'L_sim'  : L_sim,
            'Wq_sim' : Wq_sim,
            'W_sim'  : W_sim,
            'rho_sim': self.rho,        # ρ es parámetro, no variable aleatoria
            # Métricas teóricas
            'Lq_teo' : teo['Lq'],
            'L_teo'  : teo['L'],
            'Wq_teo' : teo['Wq'],
            'W_teo'  : teo['W'],
            'rho_teo': teo['rho'],
            # Trazas para gráficos
            'tiempos_espera'  : tiempos_espera,
            'tiempos_sistema' : tiempos_sistema,
            'traza_Lq'        : traza_Lq,
            'n_clientes'      : n,
            'lam'             : self.lam,
            'mu'              : self.mu,
        }

    # ── API para el juego (Godot) ─────────────────────────────────────
    def tiempo_recarga(self, ri: float = None) -> float:
        """
        Devuelve el tiempo de recarga de la cámara para este disparo,
        en segundos de juego. Llamada por Godot en cada disparo.

        Parámetros
        ----------
        ri : float opcional — número en (0,1) del PRNG. Si None,
             se genera uno internamente.
        """
        if ri is None:
            ri_arr = linear_congruential(seed=self.seed, n=1)
            ri = float(ri_arr[0])
            self.seed = (self.seed * 1664525 + 1013904223) % (2**32) or 1
        return self._exp_sample(self.mu, ri)


# ─────────────────────────────────────────────────────────────────────
# Ejecución standalone
# ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("  MODELO 2 — Colas M/M/1: Sistema de Cámara")
    print("  Folclor Maldito")
    print("=" * 60)

    modelo = ColaCamara(lam=0.40, mu=0.60, n_clientes=5000, seed=SEED_DEFAULT)
    r = modelo.simular()

    print(f"\nλ={modelo.lam}  μ={modelo.mu}  ρ={modelo.rho:.4f}  "
          f"n_clientes={modelo.n_clientes}\n")
    print(f"{'Métrica':<8} {'Teórico':>10} {'Simulado':>10} {'Error %':>10}")
    print("-" * 42)
    for m, kt, ks in [
        ("Lq", 'Lq_teo', 'Lq_sim'),
        ("Wq", 'Wq_teo', 'Wq_sim'),
        ("L",  'L_teo',  'L_sim'),
        ("W",  'W_teo',  'W_sim'),
    ]:
        t, s = r[kt], r[ks]
        err = abs(s - t) / t * 100 if t > 0 else 0
        print(f"{m:<8} {t:>10.4f} {s:>10.4f} {err:>9.2f}%")
