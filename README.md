# RobotSmart AI

## 1. Nombre del proyecto

**RobotSmart AI: Sistema de navegación autónoma y planificación inteligente de rutas mediante algoritmos de búsqueda heurística**

---

## 2. Descripción general

**RobotSmart AI** es una aplicación web interactiva desarrollada en Python que simula un robot autónomo desplazándose dentro de un almacén logístico representado como una cuadrícula 2D. El sistema permite observar en tiempo real cómo los algoritmos clásicos de Inteligencia Artificial planifican la ruta óptima desde un punto de inicio hasta un destino, esquivando estanterías fijas y reaccionando ante obstáculos dinámicos que bloquean el camino durante el recorrido.

Además de la simulación visual, la aplicación incluye herramientas para comparar el rendimiento entre el algoritmo **A\*** y **Dijkstra**, registrar un historial de ejecuciones, exportar métricas en formato CSV y comprender de forma didáctica el funcionamiento interno de la búsqueda heurística.

---

## 3. Objetivo general

Diseñar e implementar un simulador interactivo de navegación autónoma para un entorno de almacén 2D que permita planificar rutas óptimas, replanificar dinámicamente ante bloqueos inesperados y comparar el desempeño de los algoritmos de búsqueda **A\*** y **Dijkstra** con fines académicos y educativos.

---

## 4. Objetivos específicos

1. Modelar un almacén logístico como una cuadrícula discreta con punto de inicio, objetivo, obstáculos estáticos y obstáculos dinámicos.
2. Implementar desde cero los algoritmos de planificación de rutas **A\*** (con heurística de distancia Manhattan) y **Dijkstra** en módulos independientes de la interfaz gráfica.
3. Incorporar mecanismos de replanificación automática cuando un obstáculo bloquea la ruta en curso del robot.
4. Desarrollar una interfaz interactiva en **Streamlit** con visualización en tiempo real mediante **Plotly**, controles paso a paso y escenarios configurables.
5. Evaluar y comparar el rendimiento de **A\*** y **Dijkstra** mediante métricas cuantitativas (nodos explorados, longitud de ruta, tiempo de cómputo y replanificaciones), con soporte de historial y exportación a CSV.
6. Incluir una sección educativa orientada a estudiantes para explicar paso a paso cómo razona la IA basada en búsqueda heurística.

---

## 5. Problema que busca resolver

En almacenes inteligentes y centros de distribución automatizados, los robots móviles autónomos (AMR) deben trasladar mercancía de un punto a otro recorriendo la menor distancia posible y respondiendo rápidamente cuando aparecen obstáculos imprevistos (como montacargas, cajas fuera de lugar o pasillos bloqueados temporalmente).

Por otro lado, en la enseñanza universitaria de Inteligencia Artificial, suele resultar difícil visualizar cómo una función heurística reduce la cantidad de estados explorados frente a una búsqueda no informada. **RobotSmart AI** resuelve ambos aspectos ofreciendo un laboratorio visual, reproducible y fácil de usar para experimentar con planificación de rutas, replanificación dinámica y análisis comparativo de algoritmos.

---

## 6. Tecnologías utilizadas

El proyecto está construido sobre un stack ligero y moderno de Python:

- **Python 3.11 / 3.12**: lenguaje principal del proyecto.
- **Streamlit** (`streamlit>=1.50.0,<2.0.0`): framework web para la interfaz interactiva, utilizando `@st.fragment(run_every=...)` para actualizar la simulación paso a paso sin recargar toda la página.
- **Plotly** (`plotly>=5.22.0,<6.0.0`): visualización interactiva del mapa del almacén 2D, celdas exploradas, ruta planificada, posición del robot y gráficos comparativos.
- **NumPy** (`numpy>=1.26.0,<3.0.0`): manipulación eficiente de matrices y representaciones numéricas de la cuadrícula.
- **Pandas** (`pandas>=2.2.0,<3.0.0`): estructuración de tablas comparativas, historial de ejecuciones y exportación de resultados a CSV.
- **Pytest** (`pytest>=8.0.0,<9.0.0`): ejecución de pruebas automatizadas para validar los algoritmos y el motor de simulación.

---

## 7. Arquitectura del software

El software sigue una arquitectura modular con separación clara de responsabilidades, desacoplando la lógica de algoritmos, la simulación del almacén y la capa de presentación:

- **`algorithms/`**: contiene las implementaciones puras de planificación de rutas (`astar.py` y `dijkstra.py`), sin dependencias de la interfaz web.
- **`simulation/`**: gestiona el modelo del entorno del almacén (`warehouse.py`: escenarios, celdas libres, obstáculos estáticos y dinámicos) y el motor de simulación paso a paso (`simulator.py`: movimiento del robot, detección de bloqueos y replanificación).
- **`interface/`**: encapsula los componentes visuales de Streamlit y Plotly (`warehouse_view.py` para el mapa interactivo, `statistics.py` para métricas/comparativas/CSV y `educational.py` para la guía didáctica).
- **`app.py`**: punto de entrada principal que coordina el estado de la sesión, los controles del usuario, la ejecución reactiva con `@st.fragment(run_every=...)` y la integración entre simulación e interfaz.
- **`.streamlit/config.toml`**: configuración visual y de comportamiento de la aplicación Streamlit.
- **`tests/`**: batería de pruebas unitarias e integración (`test_astar.py`, `test_dijkstra.py`, `test_simulation.py`) para garantizar la corrección de los algoritmos y escenarios.

---

## 8. Explicación de A\*

El algoritmo **A\*** (*A-Star*) es un algoritmo clásico de **Inteligencia Artificial basada en búsqueda heurística y planificación clásica**. Es importante aclarar que **no utiliza redes neuronales ni técnicas de Machine Learning** (no requiere entrenamiento con datos previos); en su lugar, razona de manera determinista sobre un grafo o cuadrícula evaluando el coste real y una estimación hacia la meta.

En cada paso, A\* selecciona el nodo con menor valor de la función de evaluación:

$$f(n) = g(n) + h(n)$$

Donde:

- **$g(n)$**: coste real acumulado desde el nodo inicial hasta el nodo actual $n$.
- **$h(n)$**: valor heurístico que estima el coste restante desde el nodo $n$ hasta el destino.
- **$f(n)$**: estimación del coste total de la ruta pasando por el nodo $n$.

En una cuadrícula 2D con movimientos ortogonales (arriba, abajo, izquierda, derecha), **RobotSmart AI** emplea la **heurística de distancia Manhattan**:

$$h(n) = |x_1 - x_2| + |y_1 - y_2|$$

Dado que esta heurística nunca sobreestima la distancia real en movimientos de 4 direcciones (es *admisible* y *consistente*), A\* garantiza encontrar siempre la **ruta más corta** mientras explora significativamente menos nodos que una búsqueda ciega, priorizando las direcciones que acercan al robot hacia su objetivo.

---

## 9. Explicación de Dijkstra

El algoritmo de **Dijkstra** es un algoritmo clásico de **búsqueda de coste mínimo no informada** (sin heurística). Calcula el camino más corto desde el nodo de inicio expandiendo los nodos en orden estricto de menor coste acumulado $g(n)$, de forma radial en todas las direcciones posibles hasta alcanzar la meta.

### Diferencia conceptual con A\*

- **Dijkstra** puede verse como un caso particular de A\* donde $h(n) = 0$, es decir, $f(n) = g(n)$.
- Ambos algoritmos garantizan encontrar una ruta de **longitud óptima** en cuadrículas con costes positivos.
- La diferencia clave está en la eficiencia: **Dijkstra** explora de manera uniforme sin saber hacia dónde queda el destino, mientras que **A\*** utiliza la heurística Manhattan $h(n)$ para enfocar la exploración hacia la meta, reduciendo notablemente la cantidad de nodos evaluados.

---

## 10. Requisitos de instalación

### Requisitos previos

- **Sistema operativo**: Windows 10 u 11 (para el uso directo de los scripts `.bat`; el código Python también es ejecutable manualmente en otros sistemas).
- **Python**: versión **3.11 o 3.12** instalada y añadida al `PATH` del sistema.
  - Descarga oficial: [https://www.python.org/downloads/](https://www.python.org/downloads/)
  - Durante la instalación en Windows, asegúrate de marcar la casilla **"Add Python to PATH"**.
- Conexión a Internet la primera vez para descargar las librerías listadas en `requirements.txt`.

### Instalación automática recomendada (Windows)

1. Abre la carpeta del proyecto **RobotSmart AI**.
2. Haz doble clic sobre el archivo **`instalar.bat`**.
3. El script verificará Python, creará el entorno virtual `.venv`, actualizará `pip` e instalará todas las dependencias automáticamente.
4. Cuando aparezca el mensaje de confirmación, presiona una tecla para cerrar la ventana.

### Instalación manual paso a paso

Si prefieres realizar la instalación desde la terminal (PowerShell o Símbolo del sistema), ejecuta los siguientes comandos dentro de la carpeta del proyecto:

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

---

## 11. Instrucciones de ejecución

### Ejecución rápida (Windows)

1. Asegúrate de haber completado la instalación con `instalar.bat`.
2. Haz doble clic sobre **`iniciar.bat`**.
3. La aplicación verificará el entorno virtual y las dependencias, y abrirá automáticamente tu navegador web en `http://localhost:8501`.

### Ejecución manual desde terminal

Desde la raíz del proyecto, activa el entorno virtual y lanza Streamlit:

```bash
.venv\Scripts\activate
streamlit run app.py
```

Si tu entorno no reconoce el comando `streamlit` directamente, también puedes ejecutar:

```bash
.venv\Scripts\python.exe -m streamlit run app.py
```

---

## 12. Descripción de las funcionalidades

- **Cuatro escenarios preconfigurados**:
  1. **Sencillo**: almacén despejado con pocos obstáculos, ideal para comprender el movimiento básico y la diferencia inicial entre algoritmos.
  2. **Complejo**: distribución densa de pasillos y estanterías que pone a prueba la eficiencia de búsqueda en laberintos.
  3. **Dinámico con obstáculos automáticos**: entorno donde aparecen obstáculos de forma automática durante el trayecto, obligando al robot a adaptarse.
  4. **Aleatorio**: genera un mapa distinto en cada reinicio para experimentar con configuraciones variadas.
- **Controles interactivos de simulación**: selección de algoritmo (**A\*** o **Dijkstra**), controles de iniciar, pausar, reanudar y reiniciar simulación, dimensiones configurables de cuadrícula, interruptor activable para colocar o quitar obstáculos directamente haciendo clic sobre el mapa, edición del destino por coordenadas y ajuste de velocidad (lenta, normal y rápida).
- **Botón *"Bloquear camino actual"***: permite al usuario insertar manualmente un obstáculo justo sobre la ruta planificada del robot para observar su reacción inmediata.
- **Obstáculos dinámicos y replanificación automática**: cuando un obstáculo interrumpe la trayectoria activa, el robot detecta el bloqueo desde su posición actual y recalcula una nueva ruta óptima hacia el destino (o informa claramente si el objetivo quedó completamente inaccesible).
- **Comparación directa A\* vs Dijkstra**: permite ejecutar ambos algoritmos sobre el mismo escenario y visualizar lado a lado métricas como nodos explorados, longitud de la ruta y tiempo de planificación.
- **Análisis de rendimiento con historial y exportación CSV**: registra automáticamente las ejecuciones realizadas en una tabla de historial con gráficos comparativos y un botón para descargar los resultados en formato `.csv` para informes académicos.
- **Sección educativa *"¿Cómo piensa la IA?"***: explica de forma visual y accesible los conceptos de agente inteligente, frontera de exploración, coste acumulado $g(n)$, heurística Manhattan $h(n)$, prioridad $f(n)$ y las diferencias reales entre A\* y Dijkstra en exploración y rendimiento.

---

## 13. Estructura de carpetas

```text
Robot-smart-ai/
├── app.py                     # Punto de entrada principal de la aplicación Streamlit
├── requirements.txt           # Dependencias exactas del proyecto
├── README.md                  # Documentación técnica y académica
├── .gitignore                 # Archivos y carpetas excluidos de control de versiones
├── instalar.bat               # Script portable de instalación en Windows
├── iniciar.bat                # Script portable de ejecución en Windows
├── .streamlit/
│   └── config.toml            # Configuración visual y de servidor de Streamlit
├── algorithms/
│   ├── __init__.py            # Inicialización del paquete de algoritmos
│   ├── astar.py               # Implementación del algoritmo A* (heurística Manhattan)
│   └── dijkstra.py            # Implementación del algoritmo de Dijkstra
├── simulation/
│   ├── __init__.py            # Inicialización del paquete de simulación
│   ├── warehouse.py           # Modelo del almacén 2D, escenarios y obstáculos
│   └── simulator.py           # Motor paso a paso y replanificación dinámica
├── interface/
│   ├── __init__.py            # Inicialización del paquete de interfaz
│   ├── warehouse_view.py      # Renderizado interactivo del almacén con Plotly
│   ├── statistics.py          # Panel de métricas, comparativas, historial y CSV
│   └── educational.py         # Sección didáctica "¿Cómo piensa la IA?"
└── tests/
    ├── test_astar.py          # Pruebas unitarias del algoritmo A*
    ├── test_dijkstra.py       # Pruebas unitarias del algoritmo de Dijkstra
    └── test_simulation.py     # Pruebas de escenarios, movimiento y replanificación
```

---

## 14. Cómo ejecutar las pruebas

El proyecto incluye una suite de pruebas automatizadas con **Pytest** para verificar la optimalidad de A\* y Dijkstra, la consistencia de los escenarios y la replanificación ante obstáculos dinámicos.

Para ejecutar todas las pruebas desde la carpeta raíz del proyecto, abre una terminal y corre:

```bash
.venv\Scripts\python.exe -m pytest -v
```

Al finalizar, Pytest mostrará el detalle de cada caso evaluado junto con el resumen de pruebas aprobadas.

---

## 15. Posibles mejoras futuras

- **Soporte para movimientos diagonales**: incorporar desplazamientos en 8 direcciones con heurísticas Octile o Euclidiana y costes diferenciados ($\sqrt{2}$ en diagonales).
- **Planificación multiagente (MAPF)**: coordinar múltiples robots autónomos de forma simultánea evitando colisiones entre ellos.
- **Algoritmos de replanificación incremental**: implementar **D\* Lite** o **LPA\*** para reutilizar búsquedas previas al aparecer obstáculos dinámicos sin recalcular todo el grafo desde cero.
- **Editor visual de mapas personalizados**: permitir dibujar y guardar almacenes propios (estanterías, zonas de carga y múltiples puntos de recogida) en formato JSON.
- **Costes variables por terreno y batería**: modelar zonas congestionadas con mayor coste de paso y estaciones de recarga energética para el robot.
