"""Sección educativa '¿Cómo piensa la IA?' para sustentación académica de RobotSmart AI."""

from __future__ import annotations

from typing import Final

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from algorithms import Position, SearchResult, astar_search, dijkstra_search, manhattan_distance
from simulation.warehouse import CELL_EMPTY, CELL_OBSTACLE, CELL_SHELF

# Paleta industrial oscura alineada con .streamlit/config.toml
BG_DARK: Final[str] = "#0B1120"
PANEL_DARK: Final[str] = "#151F32"
BORDER_DARK: Final[str] = "#1E293B"
COLOR_GREEN: Final[str] = "#22C55E"
COLOR_BLUE: Final[str] = "#38BDF8"
COLOR_YELLOW: Final[str] = "#FACC15"
COLOR_RED: Final[str] = "#EF4444"
TEXT_PRIMARY: Final[str] = "#F8FAFC"
TEXT_SECONDARY: Final[str] = "#94A3B8"

CELL_SHELF_COLOR: Final[str] = "#475569"
CELL_EXPLORED_COLOR: Final[str] = "#CA8A04"
CELL_PATH_COLOR: Final[str] = "#15803D"

PLOTLY_CONFIG: Final[dict[str, object]] = {"displayModeBar": False}


def _build_agent_cycle_diagram() -> go.Figure:
    """Genera un diagrama compacto del ciclo Percepción -> Planificación -> Acción."""
    nodes_x = [1.0, 3.0, 5.0]
    nodes_y = [1.0, 1.0, 1.0]
    labels = [
        "1. PERCEPCIÓN<br><span style='font-size:11px;color:#94A3B8'>Lee mapa, robot,<br>destino y obstáculos</span>",
        "2. PLANIFICACIÓN<br><span style='font-size:11px;color:#94A3B8'>Ejecuta A* o Dijkstra<br>sobre la grilla</span>",
        "3. ACCIÓN<br><span style='font-size:11px;color:#94A3B8'>Avanza paso a paso<br>o replanifica</span>",
    ]
    colors = [COLOR_BLUE, COLOR_YELLOW, COLOR_GREEN]

    fig = go.Figure()

    # Flechas de flujo
    annotations = [
        dict(
            x=2.35,
            y=1.0,
            ax=1.65,
            ay=1.0,
            xref="x",
            yref="y",
            axref="x",
            ayref="y",
            showarrow=True,
            arrowhead=3,
            arrowsize=1.3,
            arrowwidth=2.5,
            arrowcolor=TEXT_SECONDARY,
        ),
        dict(
            x=4.35,
            y=1.0,
            ax=3.65,
            ay=1.0,
            xref="x",
            yref="y",
            axref="x",
            ayref="y",
            showarrow=True,
            arrowhead=3,
            arrowsize=1.3,
            arrowwidth=2.5,
            arrowcolor=TEXT_SECONDARY,
        ),
    ]

    # Retroalimentación del entorno (Acción -> Percepción)
    fig.add_trace(
        go.Scatter(
            x=[5.0, 5.0, 1.0, 1.0],
            y=[0.68, 0.35, 0.35, 0.68],
            mode="lines",
            line=dict(color=COLOR_BLUE, width=2, dash="dot"),
            hoverinfo="skip",
            showlegend=False,
        )
    )
    annotations.append(
        dict(
            x=3.0,
            y=0.22,
            text="Retroalimentación del entorno (nueva posición u obstáculo dinámico)",
            showarrow=False,
            font=dict(color=COLOR_BLUE, size=11),
        )
    )

    for x_pos, y_pos, label, border_color in zip(nodes_x, nodes_y, labels, colors):
        fig.add_shape(
            type="rect",
            x0=x_pos - 0.62,
            y0=y_pos - 0.28,
            x1=x_pos + 0.62,
            y1=y_pos + 0.28,
            fillcolor=PANEL_DARK,
            line=dict(color=border_color, width=2.2),
        )
        annotations.append(
            dict(
                x=x_pos,
                y=y_pos,
                text=label,
                showarrow=False,
                font=dict(color=TEXT_PRIMARY, size=12),
            )
        )

    fig.update_layout(
        paper_bgcolor=PANEL_DARK,
        plot_bgcolor=BG_DARK,
        height=210,
        margin=dict(l=16, r=16, t=16, b=16),
        xaxis=dict(range=[0.2, 5.8], visible=False),
        yaxis=dict(range=[0.05, 1.45], visible=False),
        annotations=annotations,
    )
    return fig


def _build_mini_grid_preset(preset_name: str) -> tuple[np.ndarray, Position, Position]:
    """Construye una cuadrícula 6x6 real para demostrar A* vs Dijkstra."""
    grid = np.full((6, 6), CELL_EMPTY, dtype=int)
    start: Position = (4, 1)
    goal: Position = (1, 4)

    if preset_name == "Barrera central (6×6)":
        for cell in ((1, 3), (2, 3), (3, 3), (3, 2)):
            grid[cell] = CELL_SHELF
    elif preset_name == "Pasillo en L (6×6)":
        for cell in ((2, 1), (2, 2), (2, 3), (3, 3), (4, 3)):
            grid[cell] = CELL_SHELF
    # "Cuadrícula abierta (6×6)" mantiene todas las celdas libres

    return grid, start, goal


def _build_mini_grid_figure(
    grid: np.ndarray,
    result: SearchResult,
    start: Position,
    goal: Position,
    title: str,
    show_heuristic: bool,
) -> go.Figure:
    """Dibuja una cuadrícula 6x6 con exploración real, ruta óptima y valores h(n) opcionales."""
    rows, cols = grid.shape
    display = np.zeros((rows, cols), dtype=int)
    display[grid == CELL_SHELF] = 1
    display[grid == CELL_OBSTACLE] = 2

    for r, c in result.explored:
        if display[r, c] == 0:
            display[r, c] = 3
    for r, c in result.path:
        if display[r, c] in (0, 3):
            display[r, c] = 4
    display[start] = 5
    display[goal] = 6

    colorscale = [
        [0.0 / 7, PANEL_DARK],
        [1.0 / 7, PANEL_DARK],
        [1.0 / 7, CELL_SHELF_COLOR],
        [2.0 / 7, CELL_SHELF_COLOR],
        [2.0 / 7, COLOR_RED],
        [3.0 / 7, COLOR_RED],
        [3.0 / 7, CELL_EXPLORED_COLOR],
        [4.0 / 7, CELL_EXPLORED_COLOR],
        [4.0 / 7, CELL_PATH_COLOR],
        [5.0 / 7, CELL_PATH_COLOR],
        [5.0 / 7, COLOR_BLUE],
        [6.0 / 7, COLOR_BLUE],
        [6.0 / 7, COLOR_GREEN],
        [7.0 / 7, COLOR_GREEN],
    ]

    cell_text: list[list[str]] = []
    hover_text: list[list[str]] = []
    state_names = {
        0: "No explorada",
        1: "Estantería",
        2: "Obstáculo dinámico",
        3: "Explorada",
        4: "Ruta óptima",
        5: "Inicio",
        6: "Destino",
    }

    for r in range(rows):
        row_t: list[str] = []
        row_h: list[str] = []
        for c in range(cols):
            h_val = manhattan_distance((r, c), goal)
            if (r, c) == start:
                row_t.append("<b><span style='color:#0B1120'>INICIO</span></b>")
                row_h.append(f"Celda ({r}, {c}) — Inicio<br>h(n) = {h_val}")
            elif (r, c) == goal:
                row_t.append("<b><span style='color:#0B1120'>META</span></b>")
                row_h.append(f"Celda ({r}, {c}) — Destino<br>h(n) = 0")
            elif display[r, c] in (1, 2):
                row_t.append("■")
                row_h.append(f"Celda ({r}, {c}) — {state_names[int(display[r, c])]}")
            else:
                row_t.append(f"h={h_val}" if show_heuristic else "")
                row_h.append(
                    f"Celda ({r}, {c}) — {state_names[int(display[r, c])]}<br>"
                    f"Distancia Manhattan h(n) = {h_val}"
                )
        cell_text.append(row_t)
        hover_text.append(row_h)

    fig = go.Figure()
    fig.add_trace(
        go.Heatmap(
            z=display,
            text=cell_text,
            texttemplate="%{text}",
            textfont=dict(color=TEXT_PRIMARY, size=10),
            customdata=hover_text,
            hovertemplate="%{customdata}<extra></extra>",
            colorscale=colorscale,
            zmin=-0.5,
            zmax=6.5,
            showscale=False,
            xgap=2,
            ygap=2,
        )
    )

    if result.found and len(result.path) >= 2:
        fig.add_trace(
            go.Scatter(
                x=[pos[1] for pos in result.path],
                y=[pos[0] for pos in result.path],
                mode="lines",
                line=dict(color=COLOR_GREEN, width=2.5),
                hoverinfo="skip",
                showlegend=False,
            )
        )

    fig.update_layout(
        title=dict(text=title, font=dict(color=TEXT_PRIMARY, size=14), x=0.02),
        paper_bgcolor=PANEL_DARK,
        plot_bgcolor=BG_DARK,
        height=340,
        margin=dict(l=24, r=24, t=44, b=24),
        xaxis=dict(
            tickmode="array",
            tickvals=list(range(cols)),
            tickfont=dict(color=TEXT_SECONDARY, size=11),
            showgrid=False,
            zeroline=False,
        ),
        yaxis=dict(
            tickmode="array",
            tickvals=list(range(rows)),
            autorange="reversed",
            scaleanchor="x",
            scaleratio=1,
            tickfont=dict(color=TEXT_SECONDARY, size=11),
            showgrid=False,
            zeroline=False,
        ),
    )
    return fig


def _build_replanning_cycle_diagram() -> go.Figure:
    """Construye un diagrama visual de los 5 pasos de replanificación ante obstáculos dinámicos."""
    steps = [
        ("1. Detección", "Verifica la ruta<br>antes de avanzar", COLOR_RED),
        ("2. Pausa segura", "Se detiene sin<br>colisionar", COLOR_YELLOW),
        ("3. Mapa actualizado", "Registra el bloqueo<br>en la grilla", COLOR_BLUE),
        ("4. Recálculo local", "Re-ejecuta A*/Dijkstra<br>desde posición actual", COLOR_BLUE),
        ("5. Reanudación", "Sigue nueva ruta o<br>informa sin salida", COLOR_GREEN),
    ]

    fig = go.Figure()
    annotations: list[dict[str, object]] = []

    for idx, (title, desc, color) in enumerate(steps):
        x_center = idx * 2.0 + 1.0
        fig.add_shape(
            type="rect",
            x0=x_center - 0.78,
            y0=0.45,
            x1=x_center + 0.78,
            y1=1.35,
            fillcolor=PANEL_DARK,
            line=dict(color=color, width=2),
        )
        annotations.append(
            dict(
                x=x_center,
                y=0.90,
                text=f"<b>{title}</b><br><span style='font-size:10px;color:#94A3B8'>{desc}</span>",
                showarrow=False,
                font=dict(color=TEXT_PRIMARY, size=11),
            )
        )
        if idx < len(steps) - 1:
            annotations.append(
                dict(
                    x=x_center + 1.20,
                    y=0.90,
                    ax=x_center + 0.80,
                    ay=0.90,
                    xref="x",
                    yref="y",
                    axref="x",
                    ayref="y",
                    showarrow=True,
                    arrowhead=3,
                    arrowsize=1.2,
                    arrowwidth=2,
                    arrowcolor=TEXT_SECONDARY,
                )
            )

    fig.update_layout(
        paper_bgcolor=PANEL_DARK,
        plot_bgcolor=BG_DARK,
        height=175,
        margin=dict(l=12, r=12, t=12, b=12),
        xaxis=dict(range=[0.0, 10.0], visible=False),
        yaxis=dict(range=[0.25, 1.55], visible=False),
        annotations=annotations,
    )
    return fig


def render_educational_tab() -> None:
    """Renderiza la pestaña educativa '¿Cómo piensa la IA?' 100% en español."""
    st.subheader("🧠 ¿Cómo piensa la IA?")
    st.caption(
        "Fundamentos de Inteligencia Artificial simbólica y planificación clásica "
        "aplicados al robot autónomo de almacén RobotSmart AI."
    )

    # Aclaración académica obligatoria
    st.warning(
        "**Aclaración fundamental sobre el enfoque de IA:** RobotSmart AI se basa en "
        "**búsqueda heurística, planificación clásica sobre grafos y toma de decisiones algorítmica**. "
        "**NO** utiliza redes neuronales entrenadas, *Deep Learning* ni aprendizaje automático "
        "(*Machine Learning*). Todas las decisiones del robot son deterministas, transparentes "
        "y matemáticamente verificables."
    )

    # 1. Qué es un agente inteligente
    st.markdown("### 1. ¿Qué es un agente inteligente?")
    st.markdown(
        "En Inteligencia Artificial, un **agente inteligente** es una entidad autónoma que "
        "observa su entorno, razona sobre el estado actual y ejecuta acciones dirigidas a cumplir "
        "un objetivo. En **RobotSmart AI**, el robot opera bajo un ciclo continuo de tres fases:"
    )
    st.markdown(
        "- **Percepción:** consulta el estado actual del almacén (paredes, estanterías, "
        "obstáculos dinámicos, su posición actual y el destino).\n"
        "- **Planificación:** ejecuta un algoritmo de búsqueda (**A\\*** o **Dijkstra**) "
        "para calcular una trayectoria óptima libre de colisiones.\n"
        "- **Acción:** ejecuta el siguiente desplazamiento paso a paso y valida el camino "
        "en tiempo real."
    )
    st.plotly_chart(_build_agent_cycle_diagram(), width="stretch", theme=None, config=PLOTLY_CONFIG)

    # 2 y 3. Planificación de rutas y algoritmo de búsqueda
    col_p2, col_p3 = st.columns(2)
    with col_p2:
        st.markdown("### 2. ¿Qué es la planificación de rutas?")
        st.markdown(
            "La **planificación de rutas** (*path planning*) consiste en determinar una secuencia "
            "válida y óptima de movimientos desde una posición inicial hasta un destino, "
            "evitando obstáculos estáticos y dinámicos mientras se minimiza el coste total del recorrido "
            "(en nuestro almacén, el número de pasos)."
        )
        st.markdown(
            "En entornos logísticos reales —como centros de distribución automatizados— una buena "
            "planificación reduce tiempos de entrega, consumo energético y congestión en pasillos."
        )

    with col_p3:
        st.markdown("### 3. ¿Qué es un algoritmo de búsqueda?")
        st.markdown(
            "Un **algoritmo de búsqueda** modela el almacén como un **grafo** sobre una cuadrícula 2D:\n"
            "- Cada celda libre es un **nodo** $(fila, columna)$.\n"
            "- Cada movimiento válido en 4 direcciones (arriba, abajo, izquierda, derecha) es una "
            "**arista** con coste uniforme igual a $1$.\n\n"
            "Durante la búsqueda se mantienen dos conjuntos clave:\n"
            "- **Conjunto abierto (*open set*):** nodos descubiertos pendientes de explorar, "
            "ordenados en una cola de prioridad.\n"
            "- **Conjunto cerrado (*closed set*):** nodos ya evaluados con su mejor coste conocido."
        )

    # 4. Cómo funciona A* paso a paso
    st.markdown("### 4. ¿Cómo funciona el algoritmo A* paso a paso?")
    st.markdown(
        "El algoritmo **A\\*** (*A-Star*) combina el coste real recorrido con una estimación "
        "inteligente hacia la meta para explorar primero las rutas más prometedoras:"
    )
    st.markdown(
        "1. **Inicialización:** inserta el nodo inicial en el conjunto abierto con $g(\\text{inicio}) = 0$ "
        "y calcula $f(\\text{inicio}) = h(\\text{inicio})$.\n"
        "2. **Selección:** extrae del conjunto abierto el nodo $n$ con el **menor valor de $f(n)$**.\n"
        "3. **Verificación de meta:** si $n$ es el destino, la búsqueda finaliza con éxito y se "
        "reconstruye la ruta óptima siguiendo los nodos padres.\n"
        "4. **Cierre del nodo:** marca $n$ como evaluado (conjunto cerrado).\n"
        "5. **Expansión de vecinos:** para cada celda adyacente transitable $v$, calcula el coste "
        "tentativo $g_{\\text{nuevo}}(v) = g(n) + 1$. Si mejora el coste previo conocido de $v$, "
        "actualiza su padre, guarda $g(v)$ y añade $v$ al conjunto abierto con $f(v) = g(v) + h(v)$.\n"
        "6. **Repetición:** repite desde el paso 2 hasta llegar al destino o hasta que el conjunto "
        "abierto quede vacío (lo que demuestra que no existe ruta)."
    )

    # 5, 6 y 7. Fórmulas g(n), h(n), f(n)
    st.markdown("### 5, 6 y 7. Significado matemático de $g(n)$, $h(n)$ y $f(n)$")
    col_g, col_h, col_f = st.columns(3)

    with col_g:
        st.markdown("#### 5. Coste real $g(n)$")
        st.latex(r"g(n) = \text{coste acumulado desde el inicio hasta } n")
        st.markdown(
            "Representa el esfuerzo **exacto** que ya le costó al robot llegar desde la celda "
            "de partida hasta el nodo actual $n$. En una cuadrícula de coste uniforme equivale "
            "al número de pasos dados."
        )

    with col_h:
        st.markdown("#### 6. Heurística $h(n)$")
        st.latex(r"h(n) = |x_1 - x_2| + |y_1 - y_2|")
        st.markdown(
            "Es una **estimación** del coste restante desde el nodo $n = (x_1, y_1)$ hasta el "
            "destino $(x_2, y_2)$. RobotSmart AI emplea la **distancia Manhattan**, ideal para "
            "desplazamientos ortogonales sin diagonales."
        )

    with col_f:
        st.markdown("#### 7. Coste total estimado $f(n)$")
        st.latex(r"f(n) = g(n) + h(n)")
        st.markdown(
            "Combina el pasado conocido ($g$) y el futuro estimado ($h$). A\\* siempre expande "
            "el nodo con menor $f(n)$, equilibrando calidad del camino y rapidez de exploración."
        )

    st.info(
        "**Ejemplo numérico concreto:** si el robot lleva **3 pasos** desde el inicio ($g(n) = 3$) "
        "y se encuentra en la celda $(2, 1)$ rumbo al destino $(4, 4)$, entonces "
        "$h(n) = |2 - 4| + |1 - 4| = 2 + 3 = 5$, por lo que su prioridad es "
        "$f(n) = 3 + 5 = 8$."
    )

    # 8. Qué es una heurística y por qué Manhattan es admisible
    st.markdown("### 8. ¿Qué es una heurística y por qué Manhattan es admisible?")
    st.markdown(
        "Una **heurística** es una regla matemática informada que estima cuán cerca está un estado "
        "de la meta para orientar la búsqueda. Para que A\\* garantice siempre encontrar una **ruta "
        "óptima**, la heurística debe ser **admisible**, es decir, nunca debe sobreestimar el coste "
        "real mínimo restante $h^*(n)$:"
    )
    st.latex(r"0 \le h(n) \le h^*(n)")
    st.markdown(
        "En una cuadrícula donde solo se permiten movimientos en **4 direcciones** (arriba, abajo, "
        "izquierda y derecha) de coste $1$, la distancia Manhattan $|x_1 - x_2| + |y_1 - y_2|$ "
        "representa el **mínimo absoluto de pasos posibles** incluso si no existiera ningún obstáculo. "
        "Si hay estanterías u obstáculos, el camino real solo puede ser igual o más largo; por tanto, "
        "Manhattan **nunca sobreestima** y garantiza la optimalidad de A\\*."
    )

    # 9. Diferencia entre A* y Dijkstra + ejemplo visual interactivo 6x6 real
    st.markdown("### 9. Diferencia entre A* y Dijkstra")
    comparison_concepts = pd.DataFrame(
        [
            {
                "Criterio": "Tipo de búsqueda",
                "A* (A-Star)": "Búsqueda informada (guiada por heurística)",
                "Dijkstra": "Búsqueda no informada (expansión uniforme)",
            },
            {
                "Criterio": "Función de prioridad",
                "A* (A-Star)": "f(n) = g(n) + h(n)",
                "Dijkstra": "f(n) = g(n)  (equivale a h(n) = 0)",
            },
            {
                "Criterio": "Patrón de exploración",
                "A* (A-Star)": "Dirigido hacia el objetivo",
                "Dijkstra": "Radial en todas las direcciones",
            },
            {
                "Criterio": "Optimalidad",
                "A* (A-Star)": "Garantizada con heurística admisible",
                "Dijkstra": "Garantizada con costes no negativos",
            },
            {
                "Criterio": "Nodos explorados",
                "A* (A-Star)": "Generalmente menor en mapas abiertos o grandes",
                "Dijkstra": "Mayor al expandir áreas alejadas del objetivo",
            },
        ]
    )
    st.dataframe(comparison_concepts, width="stretch", hide_index=True)

    st.markdown("#### 🔬 Demostración interactiva real en cuadrícula 6×6")
    st.caption(
        "Este ejemplo ejecuta en vivo las funciones reales `astar_search` y `dijkstra_search` "
        "del sistema sobre una cuadrícula 6×6 para visualizar la diferencia de exploración."
    )

    preset = st.radio(
        "Selecciona un mini escenario 6×6:",
        options=[
            "Barrera central (6×6)",
            "Pasillo en L (6×6)",
            "Cuadrícula abierta (6×6)",
        ],
        horizontal=True,
        key="edu_mini_preset",
    )

    mini_grid, mini_start, mini_goal = _build_mini_grid_preset(preset)
    mini_astar = astar_search(mini_grid, mini_start, mini_goal)
    mini_dijkstra = dijkstra_search(mini_grid, mini_start, mini_goal)

    a_steps = max(0, len(mini_astar.path) - 1) if mini_astar.found else 0
    d_steps = max(0, len(mini_dijkstra.path) - 1) if mini_dijkstra.found else 0

    col_m1, col_m2 = st.columns(2)
    with col_m1:
        fig_mini_a = _build_mini_grid_figure(
            mini_grid,
            mini_astar,
            mini_start,
            mini_goal,
            title=f"A* real — {mini_astar.nodes_processed} nodos explorados | {a_steps} pasos",
            show_heuristic=True,
        )
        st.plotly_chart(fig_mini_a, width="stretch", theme=None, config=PLOTLY_CONFIG)

    with col_m2:
        fig_mini_d = _build_mini_grid_figure(
            mini_grid,
            mini_dijkstra,
            mini_start,
            mini_goal,
            title=f"Dijkstra real — {mini_dijkstra.nodes_processed} nodos explorados | {d_steps} pasos",
            show_heuristic=False,
        )
        st.plotly_chart(fig_mini_d, width="stretch", theme=None, config=PLOTLY_CONFIG)

    st.caption(
        f"Resultado medido en **{preset}**: ambos encuentran una ruta óptima de **{a_steps} pasos** "
        f"(coste {mini_astar.cost:.0f}). **A\\*** exploró **{mini_astar.nodes_processed}** nodos "
        f"({mini_astar.execution_time_ms:.4f} ms) guiado por los valores $h(n)$ visibles en cada celda, "
        f"mientras que **Dijkstra** exploró **{mini_dijkstra.nodes_processed}** nodos "
        f"({mini_dijkstra.execution_time_ms:.4f} ms) expandiéndose sin orientación hacia la meta."
    )

    # 10. Replanificación ante obstáculos dinámicos
    st.markdown("### 10. ¿Cómo funciona la replanificación cuando aparece un obstáculo dinámico?")
    st.markdown(
        "En un almacén real pueden surgir bloqueos inesperados (cajas caídas, montacargas o "
        "pasillos cerrados). RobotSmart AI implementa un **ciclo de replanificación reactiva en 5 pasos**:"
    )
    st.plotly_chart(
        _build_replanning_cycle_diagram(),
        width="stretch",
        theme=None,
        config=PLOTLY_CONFIG,
    )

    st.markdown(
        "1. **Detección del bloqueo:** antes de ejecutar cada movimiento, el robot inspecciona si "
        "alguna celda pendiente de su ruta activa fue ocupada por un obstáculo dinámico.\n"
        "2. **Interrupción segura:** el estado cambia inmediatamente a **`Obstáculo detectado`** "
        "y el robot se detiene en su posición actual para evitar cualquier colisión.\n"
        "3. **Actualización del modelo interno:** la cuadrícula del almacén marca la nueva celda "
        "como no transitable conservando todo el recorrido previo.\n"
        "4. **Recálculo local desde la posición actual:** el controlador entra en estado "
        "**`Recalculando ruta`** y vuelve a ejecutar **A\\*** o **Dijkstra** tomando la posición "
        "actual del robot como nuevo origen hacia el destino (incrementando el contador de recalculaciones).\n"
        "5. **Reanudación o parada controlada:** si existe un desvío válido, el robot reanuda la "
        "marcha (`En movimiento`); si todas las salidas quedaron bloqueadas, notifica "
        "**`Sin ruta disponible`** de manera segura."
    )
