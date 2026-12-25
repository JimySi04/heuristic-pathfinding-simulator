# Manual de Usuario y Guía de Exposición — RobotSmart AI

> **RobotSmart AI:** *Sistema de navegación autónoma y planificación inteligente de rutas mediante algoritmos de búsqueda heurística.*

Este manual explica cómo instalar, operar y exponer **RobotSmart AI**, detallando cada sector de la interfaz, los conceptos académicos que demuestra y los archivos exactos que componen el proyecto.

---

## 1. ¿Qué es RobotSmart AI?

**RobotSmart AI** es una aplicación web local (construida con Python, Streamlit y Plotly) que simula un **robot autónomo** dentro de un almacén logístico 2D representado como una cuadrícula.

- **Tipo de Inteligencia Artificial:** el proyecto implementa **IA clásica basada en búsqueda heurística y planificación determinista** (**A\*** y **Dijkstra**).
- **Aclaración clave para la exposición:** *no* es una red neuronal ni un modelo de Machine Learning que requiera entrenamiento con datasets; el agente razona en tiempo real sobre el mapa del almacén evaluando costes reales y estimaciones heurísticas.

---

## 2. Instalación y ejecución en Windows

### Requisitos previos
- **Windows 10 u 11**.
- **Python 3.11 o 3.12** instalado y agregado al `PATH` (al instalar desde `https://www.python.org/downloads/`, marcar **"Add Python to PATH"**).
- Conexión a Internet únicamente durante la primera instalación (luego la app funciona **100% sin conexión**).

### Paso 1 — Instalar dependencias (solo la primera vez)
1. Descomprime la carpeta del proyecto en cualquier ubicación de tu PC.
2. Haz doble clic en **`instalar.bat`**.
3. El script verificará Python, creará el entorno virtual `.venv`, actualizará `pip` e instalará las librerías de `requirements.txt`.
4. Cuando muestre el mensaje de éxito, presiona cualquier tecla para cerrar.

### Paso 2 — Iniciar la aplicación
1. Haz doble clic en **`iniciar.bat`**.
2. El sistema activará `.venv`, verificará las dependencias y abrirá automáticamente el navegador en **`http://localhost:8501`**.
3. Para detener la aplicación, cierra la ventana negra de consola o presiona `Ctrl + C`.

### Solución rápida de problemas
- **"No se encontró el entorno virtual (.venv)"**: ejecuta primero `instalar.bat`.
- **"Python no está instalado"**: instala Python 3.11/3.12 marcando *"Add Python to PATH"* y vuelve a abrir `instalar.bat`.
- **El navegador no se abrió automáticamente**: abre Chrome/Edge manualmente y escribe `http://localhost:8501`.

---

## 3. Recorrido detallado por cada sector de la aplicación

La interfaz está dividida en **3 grandes áreas**: el **encabezado fijo**, el **panel lateral de controles** y **4 pestañas principales**.

### 3.1 Encabezado superior y barra de estados en vivo
En la parte superior siempre verás el título **🤖 ROBOTSMART AI** y, dentro de la pestaña *Simulación*, 4 indicadores en tiempo real:
- **Simulación:** `En espera`, `En ejecución`, `Pausada` o `Finalizada`.
- **Estado del robot:** refleja exactamente la máquina de estados interna:
  1. **En espera:** listo en la casilla de inicio antes de planificar.
  2. **Calculando ruta:** ejecutando A\* o Dijkstra para la ruta inicial.
  3. **En movimiento:** desplazándose casilla por casilla hacia el destino.
  4. **Obstáculo detectado:** detectó un bloqueo sobre su camino y frenó antes de colisionar.
  5. **Recalculando ruta:** calculando una nueva ruta alternativa desde su posición actual.
  6. **Entrega completada:** llegó al destino de manera segura.
  7. **Sin ruta disponible:** el destino quedó completamente inaccesible y el robot se detuvo de forma controlada.
- **Algoritmo:** algoritmo activo (`A*` o `Dijkstra`).
- **Escenario:** nombre del mapa y dimensiones vigentes (ej. `Almacén sencillo · 20×20`).

---

### 3.2 Panel lateral izquierdo (`⚙️ Panel de controles`)

Todos los controles permiten modificar el experimento en vivo sin tocar una línea de código:

#### 1. `🗺️ Escenario`
- **Tipo de almacén (desplegable):**
  - **Almacén sencillo:** pasillos amplios y pocas estanterías; ideal para presentar la app y explicar el flujo básico.
  - **Almacén complejo:** diseño **asimétrico** con 5 zonas distintas (bloques en L/T/U, callejones ciegos trampa, antecámara protegida en el destino y obstáculos iniciales). En 20×20 exige una ruta óptima de **64 pasos y 22 giros** (frente a 34 de distancia Manhattan directa), ideal para demostrar la inteligencia del algoritmo.
  - **Almacén dinámico:** mapa con múltiples pasillos alternativos donde aparecen **obstáculos dinámicos automáticamente** durante la marcha (en los movimientos 4 y 10) para forzar replanificaciones en vivo.
  - **Aleatorio:** genera un almacén diferente cada vez garantizando siempre que exista al menos una ruta válida entre inicio y destino.
- **Filas y Columnas (10 a 30, defecto 20×20):** permiten cambiar el tamaño de la cuadrícula.
- **Botón `🗺️ Generar nuevo escenario`:** aplica el tipo de almacén y las dimensiones elegidas (si es *Aleatorio*, crea una configuración nueva).

#### 2. `🧠 Algoritmo y velocidad`
- **Algoritmo de búsqueda:** elige entre **`A*`** (búsqueda informada con heurística Manhattan) y **`Dijkstra`** (búsqueda de coste mínimo sin heurística). *(Se bloquea mientras la simulación está en curso para garantizar registros limpios en el historial).*
- **Velocidad de simulación:**
  - `Lenta (0.8 s)` — ideal para explicar paso a paso en clase.
  - `Normal (0.4 s)` — equilibrio fluido para demostración estándar.
  - `Rápida (0.2 s)` — ideal para recorridos largos como *Almacén complejo*.

#### 3. `🎮 Control de ejecución`
- **`▶️ Iniciar`:** calcula la ruta óptima con el algoritmo seleccionado y pone al robot en marcha.
- **`⏸️ Pausar`:** congela el robot en su casilla actual sin perder métricas ni ruta.
- **`⏯️ Reanudar`:** continúa el desplazamiento desde el punto exacto donde se pausó.
- **`🔄 Reiniciar`:** devuelve el almacén y el robot a su estado inicial (conservando el historial acumulado en *Análisis de rendimiento*).
- **`🚧 Bloquear camino actual`:** botón de demostración rápida en vivo; coloca automáticamente un obstáculo dinámico 1–2 casillas delante del robot sobre su trayectoria activa para mostrar la detección y replanificación instantánea.

#### 4. `🧱 Obstáculos dinámicos`
- **Interruptor `Activar colocar obstáculos con clic`:**
  - Cuando está **apagado**, hacer clic en el mapa no altera el escenario.
  - Cuando está **encendido**, aparece un aviso sobre el mapa y puedes:
    - Hacer **clic en cualquier casilla libre** para colocar un obstáculo dinámico rojo (`❌`).
    - Hacer **clic sobre un obstáculo rojo existente** para eliminarlo.
    - Las paredes, estanterías, inicio, destino y posición actual del robot están protegidos contra bloqueos inválidos.
- **Botón `🧹 Limpiar obstáculos dinámicos`:** elimina de una vez todos los obstáculos dinámicos rojos conservando paredes y estanterías.

#### 5. `🎯 Destino de entrega`
- Permite seleccionar una nueva coordenada `(Fila destino, Columna destino)` y pulsar **`🎯 Cambiar destino`**. Si el robot ya estaba en ruta o en marcha, recalcula inmediatamente desde su posición actual.

#### 6. `👁️ Visualización`
- **`Mostrar casillas exploradas`:** activa o desactiva la capa amarilla de celdas evaluadas por el algoritmo.
- **`Mostrar rastro recorrido`:** activa o desactiva la línea celeste punteada con el camino que ya recorrió el robot.

---

### 3.3 Pestaña 1 — `🤖 Simulación`

Es el escenario protagonista de la aplicación y se divide en dos columnas:

1. **Mapa interactivo del almacén (izquierda):**
   - **Suelo libre:** gris muy oscuro (`#111827`).
   - **Paredes perimetrales:** gris pizarra (`#334155`).
   - **Estanterías fijas:** gris medio (`#64748B`).
   - **Casillas exploradas:** cuadros amarillos (`#FACC15`) que muestran hasta dónde "buscó" el algoritmo.
   - **Obstáculos dinámicos:** casillas rojas con `❌` (`#EF4444`).
   - **Inicio:** rombo celeste claro (`#7DD3FC`).
   - **Destino:** estrella verde (`#22C55E`).
   - **Ruta activa:** línea verde brillante (`#22C55E`).
   - **Rastro recorrido:** línea punteada celeste (`#38BDF8`).
   - **Robot autónomo:** círculo azul brillante con borde blanco (`#38BDF8`).
   - Al pasar el cursor sobre cualquier casilla se muestra su coordenada `(fila, columna)` y tipo.

2. **Panel `📡 Telemetría en vivo` (derecha):**
   - **Posición robot** y **Destino**: coordenadas `(fila, col)` en tiempo real.
   - **Distancia de ruta** y **Distancia recorrida**: longitud de la ruta activa vs. pasos ya caminados.
   - **Casillas exploradas** y **Movimientos**: esfuerzo real del algoritmo y pasos ejecutados.
   - **Tiempo de cálculo (ms)** y **Recalculaciones**: tiempo medido con `time.perf_counter()` y cuántas veces tuvo que replanificar ante bloqueos.
   - **Obstáculos dinámicos** y **Obstáculos totales**: conteo real de obstáculos rojos y total (estanterías + dinámicos).
   - **Tarjeta de estado y último evento:** explica en español la última acción del sistema.
   - **Gráfico de barras horizontal:** resume recorrido, pasos restantes, ruta activa y casillas exploradas.

---

### 3.4 Pestaña 2 — `⚖️ Comparación A* vs Dijkstra`

Permite evaluar ambos algoritmos **en igualdad exacta de condiciones** sobre el mapa actual (incluyendo cualquier obstáculo que hayas agregado con clic), sin alterar ni reiniciar la simulación en curso:

- **Opciones:** comparar *Desde el punto de inicio* o *Desde la posición actual del robot*, más botón **`⚖️ Comparar A* vs Dijkstra ahora`**.
- **Resultados mostrados:**
  1. **Resumen interpretativo real:** redactado dinámicamente con las mediciones obtenidas (nunca asume de antemano que A\* sea más rápido en tiempo; reporta la diferencia real en nodos explorados, coste y milisegundos).
  2. **Tabla comparativa:** algoritmo, ruta encontrada, longitud, coste total, nodos explorados y tiempo (ms).
  3. **Tres gráficos de barras:** nodos explorados, tiempo de ejecución (ms) y longitud/coste de ruta.
  4. **Dos mapas lado a lado:** muestran visualmente la diferencia de exploración amarilla (A\* enfocado hacia la meta vs. Dijkstra expandiéndose radialmente).

---

### 3.5 Pestaña 3 — `📊 Análisis de rendimiento`

Registra automáticamente cada simulación que finaliza (`Entrega completada` o `Sin ruta disponible`):

- **Tarjetas KPI:** total de simulaciones, entregas completadas (% éxito), promedio de nodos explorados y tiempo medio real.
- **Tabla de historial completo:** escenario, tamaño, algoritmo, longitud de ruta, coste, tiempo (ms), nodos explorados, obstáculos, recalculaciones, movimientos y estado final.
- **Gráficos evolutivos:** comparan corridas de A\* frente a Dijkstra en nodos explorados y tiempo de cálculo.
- **`📥 Exportar resultados a CSV`:** descarga `robotsmart_resultados.csv` en codificación `UTF-8-SIG` (abre tildes correctamente en Microsoft Excel).
- **`🗑️ Reiniciar estadísticas`:** limpia el historial para iniciar una nueva ronda de pruebas.

---

### 3.6 Pestaña 4 — `🧠 ¿Cómo piensa la IA?`

Es una guía académica integrada, pensada para apoyar la explicación teórica durante la exposición:

1. Qué es un **agente inteligente** (diagrama del ciclo *Percepción → Planificación → Acción*).
2. Qué es la **planificación de rutas** (*pathfinding*).
3. Qué es un **algoritmo de búsqueda** (lista abierta y lista cerrada).
4. Cómo funciona **A\*** paso a paso.
5. Significado de $g(n)$ (coste real acumulado).
6. Significado de $h(n)$ (heurística — distancia Manhattan $h(n)=|x_1-x_2|+|y_1-y_2|$).
7. Significado de $f(n) = g(n) + h(n)$.
8. Qué es una **heurística** y por qué Manhattan es **admisible** en movimientos ortogonales.
9. Diferencia entre **A\* y Dijkstra** con tabla comparativa y una **mini-demostración interactiva real en cuadrícula 6×6** (con 3 disposiciones seleccionables).
10. **Ciclo de replanificación ante obstáculos dinámicos** ilustrado en 5 pasos.

---

## 4. Arquitectura del código (qué contiene cada carpeta)

El proyecto está organizado con separación estricta de responsabilidades (**algoritmos puros ↔ simulación ↔ interfaz ↔ pruebas**), algo muy valorado en evaluaciones universitarias:

| Ruta | Responsabilidad |
| :--- | :--- |
| `app.py` | Punto de entrada Streamlit: configura el layout, controles del sidebar, pestañas, clic sobre el mapa y el ciclo sin parpadeo `@st.fragment(run_every=...)`. |
| `.streamlit/config.toml` | Tema oscuro nativo (`#0B1120`, `#151F32`, `#38BDF8`, `#F8FAFC`). |
| `algorithms/astar.py` | Implementación desde cero de **A\*** con cola de prioridad (`heapq`), heurística Manhattan y reconstrucción de camino. Sin dependencia de Streamlit. |
| `algorithms/dijkstra.py` | Implementación desde cero de **Dijkstra** (sin heurística, coste mínimo real). Sin dependencia de Streamlit. |
| `algorithms/__init__.py` | Define el contrato inmutable `SearchResult` y exporta ambos algoritmos. |
| `simulation/warehouse.py` | Modelo de la cuadrícula 2D, validaciones de obstáculos/destino y generadores de los 4 escenarios (*Sencillo*, *Complejo* asimétrico, *Dinámico* y *Aleatorio*). |
| `simulation/simulator.py` | Máquina de estados (`RobotStatus`), movimiento paso a paso sin colisiones, detección de bloqueos, replanificación, historial (`SimulationRunRecord`) y comparador sin mutar estado. |
| `interface/warehouse_view.py` | Construcción del mapa Plotly 2D interactivo, cabecera de estados y panel de telemetría en vivo. |
| `interface/statistics.py` | Pestañas *Comparación A\* vs Dijkstra* y *Análisis de rendimiento* (tablas, gráficos y exportación CSV). |
| `interface/educational.py` | Pestaña *¿Cómo piensa la IA?* con fórmulas KaTeX y demostración real 6×6. |
| `tests/` | Suite automatizada con `pytest` (`test_astar.py`, `test_dijkstra.py`, `test_simulation.py` — **20 pruebas** que verifican optimalidad, asimetría, sin colisiones, replanificación y casos sin ruta). |
| `instalar.bat` / `iniciar.bat` | Scripts portables para Windows (sin rutas absolutas) para instalar y arrancar con doble clic. |
| `requirements.txt` | Dependencias directas compatibles (`streamlit`, `plotly`, `numpy`, `pandas`, `pytest`). |
| `README.md` | Documentación técnica completa del proyecto (15 secciones). |

---

## 5. Guion sugerido para exponer el proyecto (5–7 minutos)

### Minuto 0:00 – 1:00 | Presentación del problema y enfoque de IA
- Abre la app en `http://localhost:8501`.
- Presenta **RobotSmart AI** como un simulador de navegación autónoma para almacenes logísticos.
- Deja claro desde el inicio: *"La inteligencia del robot está basada en búsqueda heurística y planificación clásica (A\* y Dijkstra), no en redes neuronales ni entrenamiento de datos"*.

### Minuto 1:00 – 2:15 | Demostración en vivo del recorrido y obstáculos dinámicos
1. En **Almacén sencillo**, pulsa **`▶️ Iniciar`** y señala cómo el mapa muestra la ruta óptima verde, las casillas exploradas amarillas y la telemetría real a la derecha.
2. Mientras el robot avanza, pulsa **`🚧 Bloquear camino actual`** (o activa **`Activar colocar obstáculos con clic`** y haz clic justo delante del robot).
3. Señala cómo el estado pasa por **`Obstáculo detectado` → `Recalculando ruta` → `En movimiento`**, sube el contador de *Recalculaciones* y el robot esquiva el bloqueo sin colisionar hasta completar la entrega.

### Minuto 2:15 – 3:30 | Demostración de complejidad real (*Almacén complejo* y *Almacén dinámico*)
1. Cambia a **`Almacén complejo`**, pulsa **`🗺️ Generar nuevo escenario`** y pon velocidad **`Rápida (0.2 s)`**.
2. Explica que es un entorno asimétrico con callejones trampa y pasillos estrechos; pulsa **`▶️ Iniciar`** para mostrar cómo encuentra la ruta óptima rodeando los obstáculos.
3. *(Opcional)* Muestra brevemente **`Almacén dinámico`** donde los bloqueos aparecen solos durante el recorrido, o encierra el destino con clic para mostrar que el robot detecta **`Sin ruta disponible`** sin atravesar muros.

### Minuto 3:30 – 4:45 | Comparación justa A\* vs Dijkstra y Análisis de rendimiento
1. Abre la pestaña **`⚖️ Comparación A* vs Dijkstra`** sobre el escenario actual (especialmente impactante en *Almacén complejo*):
   - Muestra los **dos mapas lado a lado**: ambos encuentran exactamente el mismo **coste óptimo**, pero observa cómo **A\*** enfoca su exploración amarilla hacia el destino mientras **Dijkstra** expande uniformemente.
2. Abre **`📊 Análisis de rendimiento`**:
   - Muestra el historial real de las corridas que acabas de hacer, los gráficos comparativos y el botón **`📥 Exportar resultados a CSV`**.

### Minuto 4:45 – 5:45 | Base teórica y calidad de ingeniería
1. Abre **`🧠 ¿Cómo piensa la IA?`** y apóyate en la fórmula $f(n) = g(n) + h(n)$ y la mini-cuadrícula 6×6.
2. Cierra mencionando la arquitectura modular (`algorithms/`, `simulation/`, `interface/`) y que toda la lógica pura está validada con **20 pruebas automatizadas en `pytest`** (`.venv\Scripts\python.exe -m pytest -v`).

### Preguntas frecuentes de jurados (y cómo responderlas)
- **¿Por qué usaron distancia Manhattan y no Euclidiana?** Porque el robot se mueve en 4 direcciones ortogonales (arriba, abajo, izquierda, derecha); Manhattan es exacta para movimientos en cuadrícula sin diagonales y es **admisible** (nunca sobreestima el coste real), garantizando que A\* siempre encuentre el camino más corto.
- **¿Por qué A\* y Dijkstra encontraron la misma longitud de ruta?** Porque ambos son algoritmos **óptimos** cuando los costes son positivos y la heurística de A\* es admisible. La diferencia no está en la longitud del camino, sino en cuántos nodos necesita explorar cada uno para hallarlo.
- **¿A\* siempre es más rápido en milisegundos que Dijkstra?** No necesariamente en escenarios diminutos o con trampas donde el cálculo de $h(n)$ introduce un pequeño sobrecoste; por eso la app muestra mediciones reales con `time.perf_counter()` sin asumir ganadores fijos.
- **¿Qué sucede si un obstáculo bloquea completamente el destino?** El algoritmo agota los nodos alcanzables, devuelve `found=False`, el simulador cambia a **`Sin ruta disponible`** y detiene al robot sin atravesar paredes ni obstáculos.
- **¿Por qué separaron `algorithms/` y `simulation/` de Streamlit?** Para desacoplar el motor de IA de la interfaz web: así los algoritmos son reutilizables y se prueban de forma automatizada con `pytest` en milisegundos.

---

## 6. Archivos necesarios para comprimir el proyecto (`.zip`)

Para entregar un `.zip` limpio, liviano y 100% funcional en cualquier computador Windows:

### ✅ SÍ incluir en el `.zip`
**Archivos en la raíz (`Robot-smart-ai/`):**
- `app.py`
- `requirements.txt`
- `README.md`
- `MANUAL_DE_USUARIO.md` *(opcional, muy recomendable incluirlo)*
- `instalar.bat`
- `iniciar.bat`
- `.gitignore`

**Carpetas completas (sin subcarpetas `__pycache__/`):**
- `.streamlit/` (`config.toml`)
- `algorithms/` (`__init__.py`, `astar.py`, `dijkstra.py`)
- `simulation/` (`__init__.py`, `warehouse.py`, `simulator.py`)
- `interface/` (`__init__.py`, `warehouse_view.py`, `statistics.py`, `educational.py`)
- `tests/` (`test_astar.py`, `test_dijkstra.py`, `test_simulation.py`)

### ❌ NO incluir en el `.zip`
- `.venv/` *(entorno virtual local: pesa cientos de MB y no es portable; el evaluador lo crea con `instalar.bat`)*
- `.scratch/` *(notas internas de desarrollo)*
- `.pytest_cache/` y todas las carpetas `__pycache__/` *(cachés temporales de Python)*
- `.git/` *(si en algún momento inicializas Git)*
- `PROYECTO ROBOT SMART AI.txt` *(archivo original de requisitos/prompt)*
