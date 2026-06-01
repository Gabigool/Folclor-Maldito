# Documento de Contexto del Proyecto
## Folclor Maldito - ExpoSimu 2026
### Simulacion por Computador - UPTC

---

## 1. Descripcion general del proyecto

Este es un proyecto academico para la materia de Simulacion por Computador de la Universidad Pedagogica y Tecnologica de Colombia (UPTC). El taller final (ExpoSimu 2026) exige desarrollar un videojuego funcional que integre cinco modelos de simulacion distintos. El juego se llama **Folclor Maldito**.

El proyecto tiene dos partes desarrolladas en paralelo:
- **Frontend:** un juego de plataformas 2D desarrollado en **Godot Engine** por un integrante del equipo.
- **Backend:** cinco modelos de simulacion en **Python** desarrollados por otro integrante, que se portaran a GDScript para integrarse al juego.

Este documento describe el estado actual del backend.

---

## 2. Concepto del juego

**Genero:** plataformas 2D con elementos de exploracion y evasion.

**Premisa:** el jugador encarna a Flash, un periodista fotografo contratado para documentar criaturas legendarias colombianas (mitos y leyendas) que habitan en cuevas. El objetivo es entrar a la mazmorra, tomar la mayor cantidad de fotos posible al mito que la habita, y salir con vida.

**Mecanica central - dilema de riesgo/recompensa:**
- Cada foto tomada aumenta el puntaje del jugador.
- Cada foto tambien incrementa la agresividad del mito.
- A mayor agresividad, mas peligrosa y rapida se vuelve la persecucion.
- El jugador decide cuando dejar de fotografiar y empezar a huir.

**Estructura del nivel:** una mazmorra con tres zonas:

| Zona | Nombre | Descripcion | Modelos activos |
|---|---|---|---|
| Zona 1 | Entrada | Plataformeo estandar, cofres dispersos | Monte Carlo (cofres), Colas (camara), Caminata (criaturas menores) |
| Zona 2 | Santuario | El mito esta inmovil, el jugador puede fotografiarlo | Colas, Dinamica de Sistemas, Agentes |
| Zona 3 | Huida | El mito persigue al jugador, plataformas hostiles | Agentes, Dinamica, Caminata (criaturas menores) |

**Condicion de victoria:** salir de la cueva con al menos 1 vida restante.
**Condicion de derrota:** perder las 3 vidas antes de llegar a la salida.

**Antagonista:** una criatura de la mitologia colombiana (La Llorona, El Hojarasquin, el Sombrereron u otra segun assets disponibles). La eleccion final depende de los recursos graficos que encuentre el equipo en sitios de assets libres (itch.io, OpenGameArt, Kenney.nl).

---

## 3. Libreria PRNG del corte anterior

El taller exige reutilizar una libreria de generadores de numeros pseudoaleatorios desarrollada en el corte anterior. Esta libreria esta en la carpeta `pseudorandom_lib/` y contiene:

**Generadores:**
- `linear_congruential(seed, n, a, c, g)` -> arreglo de ri en [0,1) - **LCG**
- `multiplicative_congruential(seed, n, a, g)` -> lista de ri en [0,1) - **Multiplicativo**
- `additive_congruential(seed, n, k, j, g)` -> lista de ri en [0,1) - **Aditivo (Fibonacci retrasado)**
- `middle_squares(seed, n, digits)` -> disponible, pero no se usa en los modelos finales

**Validadores (6 pruebas estadisticas):**
- `means_test(numbers, alpha)` -> prueba de medias
- `variance_test(numbers, alpha)` -> prueba de varianza
- `chi_square_test(numbers, k, alpha)` -> chi-cuadrado
- `ks_test(numbers, k, alpha)` -> Kolmogorov-Smirnov
- `poker_test(numbers, alpha)` -> prueba de poker
- `runs_test(numbers, alpha)` -> prueba de rachas

Cada validador retorna un dict con `passed: bool` y los estadisticos calculados.

**Distribuciones:**
- `uniform_from_ri(ri_list, lower, upper)` -> transforma ri a U(a,b)
- `normal_from_ri(ri_list, mu, sigma)` -> transforma ri a N(mu,sigma)

**Importacion:** la libreria no esta empaquetada como pip package. Los modelos agregan la ruta al `sys.path`, por ejemplo:

```python
sys.path.insert(0, "ruta/a/pseudorandom_lib")
from generators.congruential import linear_congruential
```

---

## 4. Estructura real del proyecto backend

```text
Taller SC_Final/
|-- pseudorandom_lib/              <- libreria PRNG del corte anterior
|   |-- generators/
|   |   |-- congruential.py        <- LCG
|   |   |-- congruential_ext.py    <- multiplicativo y aditivo
|   |   `-- middle_squares.py
|   |-- validators/                <- 6 pruebas estadisticas
|   |-- distributions/
|   `-- utils/
|-- models/
|   |-- modelo1_caminata.py        <- caminatas aleatorias puras
|   |-- modelo2_colas.py           <- cola M/M/1 de la camara
|   |-- modelo3_montecarlo.py      <- cofres y recompensas
|   |-- modelo4_agentes.py         <- mito + criaturas (estados por umbral)
|   `-- modelo5_dinamica.py        <- agresividad del mito
|-- tests/
|   |-- utils_test.py
|   |-- Alfonso_Cely_Corzo_Gonzalez_modelo1_caminata.py
|   |-- Alfonso_Cely_Corzo_Gonzalez_modelo2_colas.py
|   |-- Alfonso_Cely_Corzo_Gonzalez_modelo3_montecarlo.py
|   |-- Alfonso_Cely_Corzo_Gonzalez_modelo4_agentes.py
|   `-- Alfonso_Cely_Corzo_Gonzalez_modelo5_dinamica.py
|-- outputs/                       <- graficos generados por los tests
|   |-- modelo1/
|   |-- modelo2/
|   |-- modelo3/
|   |-- modelo4/
|   `-- modelo5/
|-- config.py                      <- parametros globales
|-- README_back.md
|-- pseudocodigo_caminata.md
|-- pseudocodigo_colas.md
|-- pseudocodigo_montecarlo.md
|-- pseudocodigo_agentes.md
`-- contexto.md
```

---

## 5. Los cinco modelos de simulacion

### 5.1 Modelo 1 - Caminatas Aleatorias (`models/modelo1_caminata.py`)

**Que modela:** el movimiento de criaturas menores o enemigos ambientales de la mazmorra.

**Descripcion:** cada criatura realiza una caminata aleatoria pura sobre un grid discreto. No persigue al jugador, no detecta objetivos y no tiene sesgo direccional. En cada paso se genera un `ri` con el LCG y se selecciona una direccion uniforme.

**Modos soportados:**

| Modo | Direcciones |
|---|---|
| `2D` | arriba, abajo, izquierda, derecha |
| `X` | izquierda, derecha |
| `Y` | arriba, abajo |

**Fronteras soportadas:**

| Frontera | Uso |
|---|---|
| `acotada` | Uso de juego; mantiene la posicion dentro del grid |
| `libre` | Uso de validacion; permite comparar con `MSD = t` |

**PRNG:** Congruencial Lineal (LCG), con `SEED_LCG = 10000`.

**Propiedades teoricas verificables:**

```text
E[desplazamiento] ~= 0
MSD(t) ~= t
P(direccion d) uniforme
```

**API para el juego:**

```python
modelo = CaminataAleatoria(grid_w=20, grid_h=12, seed=SEED_LCG,
                           dimensiones="2D", frontera="acotada")
nueva_pos = modelo.siguiente_pos(pos_actual, ri)
```

**Validacion actual:** el test usa tres configuraciones: caminata 2D, caminata 1D en X y caminata 1D en Y. Para la comparacion teorica usa frontera `libre`; para sensibilidad analiza el efecto de los bordes en grids acotados.

---

### 5.2 Modelo 2 - Colas M/M/1 (`models/modelo2_colas.py`)

**Que modela:** el sistema de la camara fotografica.

**Descripcion:** los intentos de foto del jugador son las llegadas de una cola M/M/1 y el tiempo de recarga de la camara es el servicio. La simulacion es por eventos continuos: los tiempos entre llegadas y los tiempos de servicio se generan con distribucion exponencial mediante transformada inversa.

**PRNG:** Congruencial Lineal (LCG), con dos flujos independientes: `seed` para llegadas y `seed + 1` para servicios.

**Formulas teoricas M/M/1:**

```text
rho = lambda / mu
Lq  = rho^2 / (1 - rho)
L   = rho / (1 - rho)
Wq  = Lq / lambda
W   = L / lambda
```

**Parametros actuales (`config.py`):**
- `LAMBDA_CAM = 0.40` - intentos/segundo
- `MU_CAM_NORMAL = 0.60` - fotos/segundo, camara normal
- `MU_CAM_RAPIDA = 0.85` - fotos/segundo, power-up de camara rapida
- `N_CLIENTES_COLAS = 10000` - disparos para validacion

**API para el juego:**

```python
modelo = ColaCamara(lam=LAMBDA_CAM, mu=MU_CAM_NORMAL, seed=SEED_LCG)
tiempo_recarga = modelo.tiempo_recarga(ri)
```

**Validacion actual:** compara `Lq`, `L`, `Wq` y `W` simulados contra las formulas teoricas. El sistema exige `lambda < mu` para mantenerse estable.

---

### 5.3 Modelo 3 - Monte Carlo (`models/modelo3_montecarlo.py`)

**Que modela:** el contenido aleatorio de los cofres dispersos en la mazmorra.

**Descripcion:** al abrir un cofre se samplea una distribucion discreta de recompensas mediante transformada inversa sobre la CDF acumulada.

**PRNG:** Congruencial Multiplicativo, con `SEED_MULT = 10001`.

**Distribucion base (`config.py`):**

```python
RECOMPENSAS = {
    "camara_rapida": 0.20,
    "vida_extra":    0.15,
    "escudo":        0.20,
    "stamina":       0.20,
    "trampa":        0.25,
}
```

Tambien existen `RECOMPENSAS_DIFICIL` con 60% de trampa y `RECOMPENSAS_FACIL` con 0% de trampa.

**Funcion adicional:** `estimar_prob_racha(k, n_sim)` estima la probabilidad de abrir `k` cofres consecutivos sin trampa.

**API para el juego:**

```python
modelo = MonteCarloCofres(recompensas=RECOMPENSAS, seed=SEED_MULT)
recompensa = modelo.abrir_cofre(ri)
```

**Validacion actual:** se mantienen errores relativos para el informe, pero la aceptacion se basa en un criterio binomial por categoria:

```text
Z = |p_observada - p_teorica| / sqrt(p(1-p)/n)
```

El modelo se acepta si las categorias cumplen `Z <= 3`.

---

### 5.4 Modelo 4 - Sistema Multi-Agente con Estados por Umbral (`models/modelo4_agentes.py`)

**Que modela:** el comportamiento colectivo del mito principal y las criaturas menores.

**Descripcion:** el sistema distingue dos tipos de agentes:

- **Mito principal:** integra el Modelo 5 para obtener agresividad `A(t)`, clasifica su estado mediante umbrales sobre `A(t)` y, cuando no esta dormido, se mueve hacia el jugador minimizando distancia Manhattan.
- **Criaturas menores:** usan el Modelo 1 como caminata aleatoria pura. No persiguen ni detectan al jugador.

**Importante:** el mito principal **no usa el Modelo 1**. La caminata aleatoria quedo reservada para criaturas menores. El tracking del mito vive en el Modelo 4.

**Sistema de estados por umbral - estados y transiciones:**

| Rango de A(t) | Estado | Movimiento |
|---|---|---|
| `[0, 25)` | `dormido` | no se mueve |
| `[25, 50)` | `alerta` | Manhattan hacia jugador (vel. 0.5); con probabilidad `P_DUDA_MITO=0.25` da un paso aleatorio usando PRNG multiplicativo |
| `[50, 75)` | `persiguiendo` | siempre Manhattan puro, velocidad 1.0 |
| `[75, 100]` | `furioso` | siempre Manhattan puro, velocidad 1.8 |

Las transiciones son deterministas dado `A(t)`. No hay matriz de probabilidades independiente: la fuente de verdad del estado es la agresividad producida por el Modelo 5. El movimiento estocástico en alerta no afecta los ticks de transición.

**PRNG usado:**
- Multiplicativo (`SEED_MULT`) — consumido genuinamente por el movimiento estocástico
  del mito en estado alerta: cada tick de alerta extrae hasta 2 `ri` del buffer
  multiplicativo (uno para la decisión de dudar, otro para elegir dirección aleatoria).
- LCG (`SEED_LCG` offset) — para el movimiento de criaturas menores (un `ri` por tick
  por criatura, flujo independiente del buffer del mito).
- El Modelo 5 interno usa su propio flujo de ruido aditivo (`SEED_ADIT`).

**Clases reales:**
- `CriaturaMenur` - criatura menor con caminata aleatoria.
- `AgenteМito` - mito principal con agresividad, estados y navegacion dirigida.
- `SistemaAgentes` - orquestador del sistema multi-agente.

**Comportamiento emergente:** la presion total combina la agresividad normalizada del mito y la cantidad de criaturas cercanas al jugador:

```text
presion_total = min(agresividad_mito / 100 + n_criaturas_cercanas * 0.1, 1.0)
```

**API para el juego:**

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
velocidad_mito = estado["mito"]["velocidad"]
presion = estado["presion_total"]
```

**Validacion actual:** usa tres configuraciones: solo mito, mito + 2 criaturas, y mito con `alpha` alto. Verifica ticks de transicion de estado, distancia al jugador, conteo de estados y presion emergente.

---

### 5.5 Modelo 5 - Dinamica de Sistemas (`models/modelo5_dinamica.py`)

**Que modela:** la evolucion temporal de la agresividad del mito.

**Descripcion:** la agresividad `A(t)` es una variable continua en escala 0-100. Se integra con Euler explicito. Cada foto suma energia al sistema; el ruido estocastico introduce variacion. En la version actual no hay decaimiento: la agresividad solo baja si el ruido y el `clip` la llevan hacia abajo, pero no existe un termino de calma tipo `-beta A(t)`.

**Ecuacion implementada:**

```text
dA/dt = alpha * F(t) + sigma * eta(t)
A(t + dt) = clip(A(t) + dt * (alpha * F(t) + sigma * eta(t)), 0, A_max)

F(t) = 1 si se tomo foto este tick, 0 si no
eta(t) ~ N(0,1)
```

**PRNG:** Congruencial Aditivo (`SEED_ADIT = 10002`) para generar ruido. Los `ri` se transforman a normal estandar con Box-Muller.

**Parametros actuales (`config.py`):**
- `ALPHA_AGRESIVIDAD = 50.0`
- `SIGMA_RUIDO = 1.5`
- `A_MAX = 100.0`
- `DT = 0.1`
- `UMBRAL_ALERTA = 25.0`
- `UMBRAL_PERSIGUIENDO = 50.0`
- `UMBRAL_FURIOSO = 75.0`

Con `alpha=50` y `dt=0.1`, cada foto aumenta `A` aproximadamente 5 unidades. Por eso:
- 5 fotos -> `alerta`
- 10 fotos -> `persiguiendo`
- 15 fotos -> `furioso`
- 20 fotos -> agresividad maxima

**API para el juego:**

```python
dinamica = DinamicaAgresividad(alpha=50.0, sigma=1.5, dt=0.1)
dinamica.tick(foto_tomada=True)
estado = dinamica.obtener_estado_juego()
```

Retorna datos como `agresividad`, `agresividad_norm`, `estado`, `velocidad` y `fotos_totales`.

---

## 6. Flujo completo de un frame de juego

```text
Jugador presiona boton de foto
    -> Modelo 2: calcula tiempo_recarga de la camara
    -> Si la foto se procesa:
        -> Modelo 5: actualiza A(t)
        -> Modelo 4: clasifica estado del mito segun A(t)
        -> Modelo 4: mueve el mito hacia el jugador si no esta dormido
        -> Godot: actualiza sprite, velocidad y HUD del mito

Jugador abre cofre
    -> Modelo 3: recompensa = samplear_CDF(ri)
    -> Godot: activa efecto de recompensa
    -> Si recompensa == "camara_rapida": mu pasa a MU_CAM_RAPIDA en Modelo 2

Criatura menor por tick
    -> Modelo 1: nueva_pos = direccion_aleatoria(ri)
    -> Modelo 4: agrega la criatura al estado colectivo
    -> Godot: actualiza posicion del sprite
```

---

## 7. `config.py` - parametros actuales

```python
# Semillas PRNG
SEED_LCG  = 10000
SEED_MULT = 10001
SEED_ADIT = 10002

# Modelo 1 - Caminata aleatoria
GRID_W = 20
GRID_H = 12
N_PASOS_CAMINATA = 200
N_TRAYECTORIAS = 300

# Modelo 2 - Colas M/M/1
LAMBDA_CAM = 0.40
MU_CAM_NORMAL = 0.60
MU_CAM_RAPIDA = 0.85
N_CLIENTES_COLAS = 10000

# Modelo 3 - Monte Carlo
RECOMPENSAS = {
    "camara_rapida": 0.20,
    "vida_extra": 0.15,
    "escudo": 0.20,
    "stamina": 0.20,
    "trampa": 0.25,
}
N_COFRES_MONTECARLO = 500
N_SIM_RACHAS = 5000

# Modelo 4 - Agentes
POS_MITO_INICIAL = (18, 9)
POS_JUGADOR_INICIAL = (10, 6)
POS_CRIATURAS = [(5, 2), (15, 1)]
RADIO_DETECCION_MITO = 4
RADIO_DETECCION_CRIATURA = 3
VEL_FACTOR_DORMIDO = 0.0
VEL_FACTOR_ALERTA = 0.5
VEL_FACTOR_PERSIGUIENDO = 1.0
VEL_FACTOR_FURIOSO = 1.8
N_TICKS_AGENTES = 200

# Modelo 5 - Dinamica
ALPHA_AGRESIVIDAD = 50.0
SIGMA_RUIDO = 1.5
A_MAX = 100.0
DT = 0.1
UMBRAL_ALERTA = 25.0
UMBRAL_PERSIGUIENDO = 50.0
UMBRAL_FURIOSO = 75.0
N_TICKS_DINAMICA = 400
FOTOS_VALIDACION = list(range(10, 110, 5))

# Juego general
VIDAS_INICIALES = 3
DURACION_STAMINA = 5.0
FACTOR_STAMINA = 1.5
FOTOS_OBJETIVO = 5
```

Nota: algunos comentarios historicos dentro de `config.py` todavia conservan texto de versiones anteriores, pero las constantes activas y los archivos reales siguen el orden actual: Modelo 1 caminata, Modelo 2 colas, Modelo 3 Monte Carlo, Modelo 4 agentes, Modelo 5 dinamica.

---

## 8. Estado de validacion de cada modelo

| Modelo | Archivo | PRNG usado | Validacion principal | Salidas |
|---|---|---|---|---|
| 1 - Caminatas | `modelo1_caminata.py` | LCG `10000` | `MSD ~= t`, deriva cercana a 0, direcciones uniformes | `outputs/modelo1/` |
| 2 - Colas M/M/1 | `modelo2_colas.py` | LCG `10000` | comparacion contra formulas M/M/1 (`Lq`, `L`, `Wq`, `W`) | `outputs/modelo2/` |
| 3 - Monte Carlo | `modelo3_montecarlo.py` | Multiplicativo `10001` | frecuencias por criterio binomial `Z <= 3` y rachas sin trampa | `outputs/modelo3/` |
| 4 - Agentes | `modelo4_agentes.py` | Mult. (mito/alerta) + LCG (criaturas) | transiciones de estado (por umbral), movimiento estocástico en alerta, distancia al jugador, presion colectiva | `outputs/modelo4/` |
| 5 - Dinamica | `modelo5_dinamica.py` | Aditivo `10002` | `A(t)` contra comportamiento esperado sin ruido y sensibilidad | `outputs/modelo5/` |

Cada modelo tiene un test completo en `tests/`, con validacion del PRNG, tres configuraciones, tabla teorico vs. simulado, analisis de sensibilidad y cuatro graficos de validacion.

---

## 9. Requerimientos del taller que ya estan cubiertos

Del punto 3.1 del taller (Arte y Modelos de Simulacion):
- Especificacion tecnica de cada modelo (tipologia, variables, ecuaciones).
- Pseudocodigo formal de los modelos documentados en archivos `.md`.
- Modulo independiente ejecutable standalone con datos de prueba.
- Tabla de validacion con tres configuraciones por modelo.
- Analisis de sensibilidad con preguntas por modelo.
- Graficos de validacion en `outputs/modeloX/`.
- Generadores PRNG del corte anterior integrados en cada modelo.

Pendiente o externo al backend:
- Punto 3.2 - Arte y assets (frontend).
- Punto 4 - Integracion y producto final en Godot.
- Punto 1 - Informe IEEE.

---

## 10. Decisiones de diseno importantes a recordar

**Sobre el orden de modelos:** la arquitectura actual es:
1. Caminatas aleatorias.
2. Colas M/M/1.
3. Monte Carlo.
4. Agentes (máquina de estados por umbral).
5. Dinamica de sistemas.

**Sobre el Modelo 1:** el profesor senalo que el movimiento sesgado hacia el jugador no era una caminata aleatoria pura. Por eso el Modelo 1 quedo como caminata pura para criaturas menores. El tracking del mito se maneja en el Modelo 4.

**Sobre el Modelo 2:** se corrigio a una cola M/M/1 genuina con tiempos exponenciales y simulacion por eventos. Las formulas teoricas usadas en validacion aplican a esta version.

**Sobre el Modelo 3:** no se valida solo por error relativo, porque categorias con probabilidad pequena pueden verse mal con muestras finitas. La validacion correcta usa criterio binomial por categoria.

**Sobre el Modelo 4:** el mito y las criaturas tienen comportamientos distintos. El mito es dirigido y depende de la agresividad; las criaturas son patrullas aleatorias. La clasificacion de estados no es un archivo separado sino un subcomponente del agente del mito: cada tick se compara A(t) contra umbrales fijos (25/50/75) para asignar el estado. En estado alerta, el mito tiene una probabilidad `P_DUDA_MITO=0.25` de dar un paso aleatorio (PRNG multiplicativo) en lugar de avanzar hacia el jugador; en persiguiendo y furioso el movimiento es siempre Manhattan puro.

**Sobre el Modelo 5:** no hay decaimiento explicito de agresividad. Una mejora futura seria agregar un termino `-beta A(t)` para permitir que el mito se calme si el jugador deja de tomar fotos.

**Sobre las semillas:** se usan semillas base por generador que pasan las pruebas estadisticas:
- `SEED_LCG = 10000`
- `SEED_MULT = 10001`
- `SEED_ADIT = 10002`

Las configuraciones alternativas de tests usan offsets como `+1000` y `+2000`.

**Sobre la integracion con Godot:** los modelos Python son la referencia matematica y el entregable del backend. Para el juego, la logica se porta a GDScript. Para reproducibilidad exacta habria que portar tambien los congruenciales; para gameplay puede bastar con `randf()` y `randfn()` de Godot usando semillas controladas.
