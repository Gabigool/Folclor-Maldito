# Folclor Maldito — Backend de Simulación

**Curso:** Simulación por Computador — UPTC  
**Proyecto:** ExpoSimu 2026  
**Módulo:** Backend — Modelos de Simulación en Python

---

## Qué es este módulo

Este repositorio contiene el backend de simulación del juego **Folclor Maldito**. Incluye cinco modelos matemáticos independientes, sus pruebas de validación y los gráficos usados para justificar el comportamiento del sistema.

La separación actual del proyecto es:

- **Modelo 1:** caminatas aleatorias puras para criaturas o enemigos menores del ambiente.
- **Modelo 2:** sistema de cámara fotográfica como cola M/M/1.
- **Modelo 3:** sistema de cofres y recompensas mediante Monte Carlo.
- **Modelo 4:** sistema multi-agente: mito principal + criaturas menores.
- **Modelo 5:** dinámica de agresividad del mito.

La idea importante: **el Modelo 1 ya no mueve al mito principal**. El mito se mueve en el Modelo 4 con navegación dirigida hacia el jugador. El Modelo 1 quedó como componente de patrullaje aleatorio para criaturas menores.

---

## Estructura del proyecto

```text
flash_camara_maldita/
│
├── pseudorandom_lib/           ← librería PRNG del corte anterior
│   ├── generators/
│   │   ├── congruential.py         Congruencial Lineal (LCG)
│   │   ├── congruential_ext.py     Congruencial Multiplicativo y Aditivo
│   │   └── middle_squares.py       Cuadrados medios
│   ├── validators/
│   │   ├── means_test.py           Prueba de medias
│   │   ├── variance_test.py        Prueba de varianza
│   │   ├── chi_square_test.py      Chi-cuadrado
│   │   ├── ks_test.py              Kolmogorov-Smirnov
│   │   ├── poker_test.py           Prueba de póker
│   │   └── runs_test.py            Prueba de rachas
│   └── distributions/
│       └── distributions.py        Transformaciones de distribución
│
├── models/
│   ├── modelo1_caminata.py         Criaturas menores (caminata aleatoria)
│   ├── modelo2_colas.py            Cámara fotográfica (M/M/1)
│   ├── modelo3_montecarlo.py       Cofres y recompensas (Monte Carlo)
│   ├── modelo4_agentes.py          Mito + criaturas (agentes con estados por umbral)
│   └── modelo5_dinamica.py         Agresividad del mito (dinámica)
│
├── tests/
│   ├── Alfonso_Cely_Corzo_Gonzalez_modelo1_caminata.py
│   ├── Alfonso_Cely_Corzo_Gonzalez_modelo2_colas.py
│   ├── Alfonso_Cely_Corzo_Gonzalez_modelo3_montecarlo.py
│   ├── Alfonso_Cely_Corzo_Gonzalez_modelo4_agentes.py
│   └── Alfonso_Cely_Corzo_Gonzalez_modelo5_dinamica.py
│
├── outputs/                        Gráficos generados por los tests
├── config.py                       Parámetros globales
└── README_back.md
```

---

## Requisitos

```bash
pip install numpy scipy matplotlib
```

Python 3.8 o superior.

---

## Cómo ejecutar

Desde la raíz del proyecto:

```bash
# Ejecución rápida de modelos
python models/modelo1_caminata.py
python models/modelo2_colas.py
python models/modelo3_montecarlo.py
python models/modelo4_agentes.py
python models/modelo5_dinamica.py

# Validación completa con tablas y gráficos
python tests/Alfonso_Cely_Corzo_Gonzalez_modelo1_caminata.py
python tests/Alfonso_Cely_Corzo_Gonzalez_modelo2_colas.py
python tests/Alfonso_Cely_Corzo_Gonzalez_modelo3_montecarlo.py
python tests/Alfonso_Cely_Corzo_Gonzalez_modelo4_agentes.py
python tests/Alfonso_Cely_Corzo_Gonzalez_modelo5_dinamica.py
```

Los gráficos se guardan en `outputs/modeloX/`.

---

## Modelo 1 — Caminatas Aleatorias

**Archivo:** `models/modelo1_caminata.py`

Modela el movimiento de **criaturas menores o enemigos ambientales**, no del mito principal. Cada criatura patrulla sin perseguir al jugador y elige aleatoriamente una dirección en cada paso.

**Dimensionalidades soportadas:**

| Modo | Direcciones |
|---|---|
| `2D` | arriba, abajo, izquierda, derecha |
| `X` | izquierda, derecha |
| `Y` | arriba, abajo |

**Condiciones de frontera:**

| Frontera | Uso |
|---|---|
| `acotada` | Uso de juego. La posición se mantiene dentro del grid. |
| `libre` | Uso de validación. Permite comparar con teoría exacta `MSD = t`. |

**Validación actual:**

- El PRNG LCG pasa 6/6 pruebas.
- La validación teórica usa `frontera='libre'`.
- Se verifica que `E[Δx] ≈ 0`, `E[Δy] ≈ 0` y `MSD ≈ t`.
- El análisis de sensibilidad conserva el grid acotado para mostrar saturación por bordes.

**API esperada:**

```python
modelo = CaminataAleatoria(grid_w=20, grid_h=12, dimensiones="2D")
nueva_pos = modelo.siguiente_pos(pos_actual, ri)
```

Para validación matemática:

```python
modelo = CaminataAleatoria(grid_w=20, grid_h=12,
                           dimensiones="2D",
                           frontera="libre")
ens = modelo.simular_ensemble((10, 6), n_pasos=200, n_trayectorias=500)
```

---

## Modelo 2 — Colas M/M/1

**Archivo:** `models/modelo2_colas.py`

Modela el sistema de la cámara fotográfica. Los intentos de foto llegan como un proceso exponencial y la cámara los atiende uno por uno según su tiempo de recarga.

**Interpretación de juego:** si el jugador dispara más rápido de lo que la cámara puede recargar, se forma una cola de intentos pendientes. El power-up `camara_rapida` aumenta la tasa de servicio.

**PRNG usado:** congruencial lineal (`SEED_LCG = 10000`).

**Parámetros principales:**

| Parámetro | Valor | Significado |
|---|---:|
| `LAMBDA_CAM` | 0.40 | Intentos de foto por segundo |
| `MU_CAM_NORMAL` | 0.60 | Fotos procesadas por segundo |
| `MU_CAM_RAPIDA` | 0.85 | Servicio con cámara rápida |

**Fórmulas teóricas:**

```text
ρ  = λ / μ
Lq = ρ² / (1 - ρ)
Wq = Lq / λ
```

**API esperada:**

```python
modelo = ColaCamara(lam=LAMBDA_CAM, mu=MU_CAM_NORMAL)
tiempo = modelo.tiempo_recarga(ri)
```

---

## Modelo 3 — Monte Carlo

**Archivo:** `models/modelo3_montecarlo.py`

Modela el contenido de los cofres. Al abrir un cofre se genera un número pseudoaleatorio y se selecciona una recompensa mediante transformada inversa discreta sobre la CDF acumulada.

**PRNG usado:** congruencial multiplicativo (`SEED_MULT = 10001`).

**Distribución base:**

| Recompensa | Probabilidad | Efecto |
|---|---:|---|
| `camara_rapida` | 0.20 | Aumenta la tasa de servicio de la cámara |
| `vida_extra` | 0.15 | Recupera vida |
| `escudo` | 0.20 | Absorbe impacto |
| `stamina` | 0.20 | Aumenta velocidad temporalmente |
| `trampa` | 0.25 | Cofre sin beneficio |

**Configuraciones validadas:**

- Balanceada: `P(trampa)=0.25`.
- Alta dificultad: `P(trampa)=0.60`.
- Modo fácil: `P(trampa)=0.00`.

**Validación actual:**

La tabla conserva el error relativo porque es útil para el informe, pero la decisión de validación usa criterio binomial:

```text
Z = |p_observada - p_teórica| / sqrt(p(1-p)/n)
```

El modelo se acepta si cada categoría cumple `Z <= 3`. Esto evita rechazar categorías de baja probabilidad solo porque su error relativo se vea alto con `n=500`.

También se estima:

```text
P(k cofres consecutivos sin trampa) = (1 - P(trampa))^k
```

**API esperada:**

```python
modelo = MonteCarloCofres(recompensas=RECOMPENSAS, seed=SEED_MULT)
recompensa = modelo.abrir_cofre(ri)
```

---

## Modelo 4 — Sistema Multi-Agente

**Archivo:** `models/modelo4_agentes.py`

Integra el mito principal y las criaturas menores. Es el modelo que representa el comportamiento colectivo dentro del grid.

**Diseño actual:**

- El **mito principal** usa Modelo 5 para calcular agresividad `A(t)`.
- El estado del mito se deriva de `A(t)`: `dormido`, `alerta`, `persiguiendo`, `furioso`.
- Cuando el mito no está dormido, se mueve hacia el jugador minimizando distancia Manhattan.
- El mito **no usa Modelo 2**.
- Las **criaturas menores** sí usan Modelo 2 como caminata aleatoria pura.
- La presión total combina agresividad del mito y número de criaturas cercanas al jugador.

**Transiciones del mito:**

| Rango de A(t) | Estado | Movimiento |
|---|---|---|
| `[0, 25)` | `dormido` | No se mueve |
| `[25, 50)` | `alerta` | Manhattan hacia jugador (vel. 0.5); `P_DUDA=0.25` de paso aleatorio (PRNG multiplicativo) |
| `[50, 75)` | `persiguiendo` | Siempre Manhattan puro, velocidad 1.0 |
| `[75, 100]` | `furioso` | Siempre Manhattan puro, velocidad 1.8 |

El parámetro `P_DUDA_MITO = 0.25` (configurable en `config.py`) determina la
probabilidad de que el mito se desvíe de la ruta óptima mientras está en alerta.
En los estados `persiguiendo` y `furioso` la urgencia elimina la duda y el movimiento
es siempre determinista (Manhattan). El generador multiplicativo congruencial provee
los `ri` de decisión y dirección para cada paso de duda.

**Clases:**

| Clase | Rol |
|---|---|
| `CriaturaMenor` | Criatura menor con caminata aleatoria (LCG) |
| `AgenteMito` | Mito principal con agresividad + estados + navegación estocástica en alerta |
| `SistemaAgentes` | Orquestador del sistema multi-agente |

**API esperada:**

```python
sistema = SistemaAgentes(
    pos_mito=(18, 9),
    pos_criaturas=[(5, 2), (15, 1)],
    alpha=50.0,
    sigma=1.5,
    seed=SEED_MULT,
)

estado = sistema.tick(pos_jugador=(10, 6), foto_tomada=False)
pos_mito = estado["mito"]["pos"]
criaturas = estado["criaturas"]
presion = estado["presion_total"]
```

**Validación actual:**

- PRNG multiplicativo validado con 6/6 pruebas. El generador es consumido genuinamente
  por el movimiento estocástico del mito en estado alerta (hasta 2 `ri` por tick de duda).
- Se verifican ticks de transición de estado contra los valores teóricos derivados de Modelo 5.
  El movimiento estocástico no afecta las transiciones (dependen solo de A(t)).
- Se evalúan escenarios con solo mito, mito + criaturas y alta agresividad.
- El análisis de sensibilidad muestra que `alpha` domina las transiciones, `P_DUDA`
  introduce impredecibilidad en alerta, y las criaturas aumentan presión emergente.

---

## Modelo 5 — Dinámica de Agresividad

**Archivo:** `models/modelo5_dinamica.py`

Modela la agresividad del mito como variable continua `A(t)` en escala 0-100. Cada foto tomada inyecta energía al sistema; el ruido introduce variación controlada.

**Ecuación:**

```text
dA/dt = α · F(t) + σ · η(t)
A(t + Δt) = clip(A(t) + Δt(αF + ση), 0, A_max)
```

Donde:

- `F(t)=1` si se tomó foto en ese tick.
- `η(t) ~ N(0,1)`.
- `σ` controla la amplitud del ruido.
- `A_max=100`.

**PRNG usado:** congruencial aditivo para el ruido. El ruido normal se genera con Box-Muller.

**Parámetros base:**

| Parámetro | Valor | Significado |
|---|---:|---|
| `ALPHA_AGRESIVIDAD` | 50.0 | Ganancia por foto |
| `SIGMA_RUIDO` | 1.5 | Ruido moderado |
| `DT` | 0.1 | Paso de integración |
| `A_MAX` | 100.0 | Techo de agresividad |

Con `alpha=50` y `dt=0.1`, cada foto aumenta `A` aproximadamente 5 unidades. Por eso:

- 5 fotos → `alerta`.
- 10 fotos → `persiguiendo`.
- 15 fotos → `furioso`.
- 20 fotos → agresividad máxima.

**API esperada:**

```python
dinamica = DinamicaAgresividad(alpha=50.0, sigma=1.5, dt=0.1)
dinamica.tick(foto_tomada=True)
estado = dinamica.obtener_estado_juego()
```

---

## Validación general

Cada test valida primero el generador PRNG correspondiente con seis pruebas:

- Medias.
- Varianza.
- Chi-cuadrado.
- Kolmogorov-Smirnov.
- Póker.
- Rachas.

Resumen conceptual:

| Modelo | PRNG | Semilla | Validación del modelo |
|---|---|---:|---|
| 1 — Caminatas | LCG | 10000 | `MSD≈t` con frontera libre; sensibilidad de bordes con grid acotado |
| 2 — Colas | LCG | 10000 | Comparación M/M/1: `Lq`, `Wq`, estabilidad `ρ<1` |
| 3 — Monte Carlo | Multiplicativo | 10001 | Frecuencias por criterio binomial `Z<=3`; rachas sin trampa |
| 4 — Agentes | Mult. (mito en alerta) + LCG (criaturas) | 10001 | Transiciones de estado (por umbral de A(t)), movimiento estocástico en alerta, distancia al jugador, presión colectiva |
| 5 — Dinámica | Aditivo | 10002 | `A(t)` contra solución sin ruido y análisis de sensibilidad |

---

## `config.py`

`config.py` contiene las constantes globales del proyecto. Las semillas actuales son:

```python
SEED_LCG  = 10000
SEED_MULT = 10001
SEED_ADIT = 10002
```

Uso principal por modelo:

| Semilla | Modelos |
|---|---|
| `SEED_LCG` | Modelo 1 y Modelo 2; criaturas menores dentro de Modelo 4 |
| `SEED_MULT` | Modelo 3; Modelo 4 (movimiento estocástico del mito en alerta) |
| `SEED_ADIT` | Modelo 5 |

Nota: si se porta a Godot, se debe replicar la lógica matemática y los parámetros de `config.py`. Para reproducibilidad exacta, también habría que portar los congruenciales; para gameplay basta usar `randf()`/`randfn()` de Godot con semillas controladas.

---

## Orden recomendado de integración en Godot

```text
Modelo 5 (agresividad)
        ↓
Modelo 4 (mito principal)
        ↓
Modelo 1 (criaturas menores)

Modelo 2 (cámara) y Modelo 3 (cofres) pueden integrarse en paralelo.
```

Razón:

- El mito depende directamente de la agresividad del Modelo 5.
- Las criaturas menores son independientes y se pueden añadir después como presión ambiental.
- Cámara y cofres no dependen del sistema multi-agente.

---

## Notas importantes

**Modelo 1:** el efecto de bordes no es un error. Con frontera acotada, el MSD se satura porque la criatura no puede salir del mapa. Por eso la validación teórica usa frontera libre y el análisis de sensibilidad usa grid acotado.

**Modelo 3:** un error relativo alto en una categoría pequeña no implica fallo. La validación correcta es binomial porque cada recompensa es un conteo discreto con varianza `p(1-p)/n`.

**Modelo 4:** el mito y las criaturas tienen comportamientos distintos. El mito es dirigido y sensible a fotos; las criaturas son patrullas aleatorias. Esa separación hace que el sistema tenga presión directa (mito) e indirecta (criaturas).

**Modelo 5:** no hay decaimiento de agresividad. Una mejora futura sería agregar un término `-βA(t)` para que el mito se calme si el jugador deja de tomar fotos.

---

## Estado actual

Los modelos están implementados y validados individualmente. Los cambios recientes dejan el backend consistente con la arquitectura final:

- Caminata aleatoria pura para criaturas menores.
- Mito principal controlado por agresividad + estados + navegación Manhattan.
- Monte Carlo validado con criterio estadístico binomial.
- Gráficos generados por los tests en `outputs/modeloX/`.
