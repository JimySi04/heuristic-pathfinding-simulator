"""Componentes visuales del almacén, cabecera de estado y métricas en vivo."""

from __future__ import annotations

import html
from typing import Any

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from simulation import (
    CELL_EMPTY,
    CELL_OBSTACLE,
    CELL_SHELF,
    CELL_WALL,
    RobotSimulator,
    RobotStatus,
)

PALETTE: dict[str, str] = {
    "background": "#0B1120",
    "panel": "#151F32",
    "floor": "#111827",
    "wall": "#334155",
    "shelf": "#64748B",
    "obstacle": "#EF4444",
    "robot": "#38BDF8",
    "start": "#7DD3FC",
    "goal": "#22C55E",
    "route": "#22C55E",
    "explored": "#FACC15",
    "text": "#F8FAFC",
    "text_secondary": "#94A3B8",
}

_CELL_LABELS: dict[int, str] = {
    CELL_EMPTY: "Suelo libre",
    CELL_WALL: "Pared",
    CELL_SHELF: "Estantería",
    CELL_OBSTACLE: "Obstáculo dinámico",
}

_DISCRETE_GRID_COLORSCALE: list[list[Any]] = [
    [0.00, PALETTE["floor"]],
    [0.25, PALETTE["floor"]],
    [0.25, PALETTE["wall"]],
    [0.50, PALETTE["wall"]],
    [0.50, PALETTE["shelf"]],
    [0.75, PALETTE["shelf"]],
    [0.75, PALETTE["obstacle"]],
    [1.00, PALETTE["obstacle"]],
]

_ROBOT_STATUS_COLORS: dict[RobotStatus, str] = {
    RobotStatus.IDLE: PALETTE["text_secondary"],
    RobotStatus.CALCULATING: PALETTE["explored"],
    RobotStatus.MOVING: PALETTE["robot"],
    RobotStatus.OBSTACLE_DETECTED: PALETTE["obstacle"],
    RobotStatus.RECALCULATING: PALETTE["explored"],
    RobotStatus.DELIVERED: PALETTE["goal"],
    RobotStatus.NO_PATH: PALETTE["obstacle"],
}


def _compute_marker_scale(rows: int, cols: int) -> int:
    """Calcula un tamaño de marcador proporcional a las dimensiones de la grilla."""
    max_dim = max(rows, cols, 1)
    return max(9, min(22, int(340 / max_dim)))


def _build_cell_hover_labels(grid: np.ndarray) -> list[list[str]]:
    """Genera una matriz de etiquetas en español para el tooltip de cada celda."""
    rows, cols = grid.shape
    return [
        [_CELL_LABELS.get(int(grid[r, c]), "Celda") for c in range(cols)]
        for r in range(rows)
    ]


def build_warehouse_figure(
    simulator: RobotSimulator,
    show_explored: bool = True,
    show_trail: bool = True,
    interactive_obstacles: bool = False,
) -> go.Figure:
    """Construye la figura interactiva 2D del almacén visto desde arriba en Plotly."""
    warehouse = simulator.warehouse
    grid = warehouse.grid
    rows, cols = warehouse.rows, warehouse.cols
    base_size = _compute_marker_scale(rows, cols)

    fig = go.Figure()

    # 1. Capa base: suelo, paredes, estanterías y obstáculos dinámicos
    fig.add_trace(
        go.Heatmap(
            z=grid.astype(int),
            colorscale=_DISCRETE_GRID_COLORSCALE,
            zmin=0,
            zmax=3,
            showscale=False,
            xgap=1.6,
            ygap=1.6,
            customdata=_build_cell_hover_labels(grid),
            hovertemplate="<b>(%{y}, %{x})</b><br>Tipo: %{customdata}<extra></extra>",
            name="Almacén",
        )
    )

    # Entradas de leyenda para elementos estructurales de la cuadrícula
    fig.add_trace(
        go.Scatter(
            x=[None],
            y=[None],
            mode="markers",
            name="Paredes",
            marker=dict(symbol="square", size=11, color=PALETTE["wall"]),
            hoverinfo="skip",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[None],
            y=[None],
            mode="markers",
            name="Estanterías",
            marker=dict(symbol="square", size=11, color=PALETTE["shelf"]),
            hoverinfo="skip",
        )
    )

    # 2. Capa de casillas exploradas (amarillo semitransparente; traza siempre presente)
    if show_explored:
        explored_points = [
            pos
            for pos in simulator.explored_cells
            if warehouse.in_bounds(pos) and int(grid[pos]) == CELL_EMPTY
        ]
        exp_x = [c for _, c in explored_points] if explored_points else [None]
        exp_y = [r for r, _ in explored_points] if explored_points else [None]
    else:
        exp_x = [None]
        exp_y = [None]
    fig.add_trace(
        go.Scatter(
            x=exp_x,
            y=exp_y,
            mode="markers",
            name="Exploradas",
            marker=dict(
                symbol="square",
                size=max(7, int(base_size * 0.82)),
                color="rgba(250, 204, 21, 0.36)",
                line=dict(color=PALETTE["explored"], width=1.1),
            ),
            hovertemplate="<b>(%{y}, %{x})</b><br>Tipo: Casilla explorada<extra></extra>",
        )
    )

    # 3. Marcador distintivo para obstáculos dinámicos (rojo con marca interior)
    obs_coords = np.argwhere(grid == CELL_OBSTACLE)
    obs_x = [int(c) for _, c in obs_coords] if len(obs_coords) > 0 else [None]
    obs_y = [int(r) for r, _ in obs_coords] if len(obs_coords) > 0 else [None]
    fig.add_trace(
        go.Scatter(
            x=obs_x,
            y=obs_y,
            mode="markers",
            name="Obstáculos",
            marker=dict(
                symbol="x",
                size=max(7, int(base_size * 0.62)),
                color=PALETTE["text"],
                line=dict(color=PALETTE["obstacle"], width=1.5),
            ),
            hovertemplate="<b>(%{y}, %{x})</b><br>Tipo: Obstáculo dinámico<extra></extra>",
        )
    )

    # 4. Rastro recorrido por el robot (celeste punteado; traza siempre presente)
    if show_trail:
        trail = simulator.visited_trail
        trail_x = [c for _, c in trail] if len(trail) > 1 else [None]
        trail_y = [r for r, _ in trail] if len(trail) > 1 else [None]
    else:
        trail_x = [None]
        trail_y = [None]
    fig.add_trace(
        go.Scatter(
            x=trail_x,
            y=trail_y,
            mode="lines+markers",
            name="Rastro recorrido",
            line=dict(color=PALETTE["start"], width=3, dash="dot"),
            marker=dict(
                size=max(4, int(base_size * 0.34)),
                color=PALETTE["start"],
                opacity=0.85,
            ),
            hovertemplate="<b>(%{y}, %{x})</b><br>Tipo: Rastro recorrido<extra></extra>",
        )
    )

    # 5. Ruta calculada activa (verde brillante)
    active_path = (
        simulator.current_path[simulator.path_index :]
        if simulator.current_path and simulator.path_index < len(simulator.current_path)
        else []
    )
    path_x = [c for _, c in active_path] if active_path else [None]
    path_y = [r for r, _ in active_path] if active_path else [None]
    fig.add_trace(
        go.Scatter(
            x=path_x,
            y=path_y,
            mode="lines+markers",
            name="Ruta activa",
            line=dict(color=PALETTE["route"], width=4),
            marker=dict(
                size=max(5, int(base_size * 0.42)),
                color=PALETTE["route"],
                line=dict(color=PALETTE["background"], width=0.8),
            ),
            hovertemplate="<b>(%{y}, %{x})</b><br>Tipo: Ruta calculada activa<extra></extra>",
        )
    )

    # 6. Punto de inicio (azul claro)
    start_r, start_c = warehouse.start
    fig.add_trace(
        go.Scatter(
            x=[start_c],
            y=[start_r],
            mode="markers",
            name="Inicio",
            marker=dict(
                symbol="diamond",
                size=max(11, int(base_size * 0.92)),
                color=PALETTE["start"],
                line=dict(color=PALETTE["text"], width=1.6),
            ),
            hovertemplate="<b>(%{y}, %{x})</b><br>Tipo: Punto de inicio<extra></extra>",
        )
    )

    # 7. Punto de destino (verde destacado)
    goal_r, goal_c = warehouse.goal
    fig.add_trace(
        go.Scatter(
            x=[goal_c],
            y=[goal_r],
            mode="markers",
            name="Destino",
            marker=dict(
                symbol="star",
                size=max(13, int(base_size * 1.12)),
                color=PALETTE["goal"],
                line=dict(color=PALETTE["text"], width=1.5),
            ),
            hovertemplate="<b>(%{y}, %{x})</b><br>Tipo: Destino de entrega<extra></extra>",
        )
    )

    # 8. Robot autónomo (azul brillante destacado en la capa superior)
    robot_r, robot_c = simulator.robot_pos
    fig.add_trace(
        go.Scatter(
            x=[robot_c],
            y=[robot_r],
            mode="markers",
            name="Robot",
            marker=dict(
                symbol="circle",
                size=max(13, int(base_size * 1.08)),
                color=PALETTE["robot"],
                line=dict(color=PALETTE["text"], width=2.4),
            ),
            hovertemplate="<b>(%{y}, %{x})</b><br>Tipo: Robot autónomo<extra></extra>",
        )
    )

    # 9. Capa fija de celdas interiores clickeables para colocar/quitar obstáculos
    if interactive_obstacles and rows > 2 and cols > 2:
        inter_x = [c for r in range(1, rows - 1) for c in range(1, cols - 1)]
        inter_y = [r for r in range(1, rows - 1) for c in range(1, cols - 1)]
        inter_labels = [
            _CELL_LABELS.get(int(grid[r, c]), "Celda")
            for r in range(1, rows - 1)
            for c in range(1, cols - 1)
        ]
    else:
        inter_x = [None]
        inter_y = [None]
        inter_labels = [""]

    fig.add_trace(
        go.Scatter(
            x=inter_x,
            y=inter_y,
            mode="markers",
            name="Celdas interactivas",
            showlegend=False,
            customdata=inter_labels,
            marker=dict(
                symbol="square",
                size=max(14, int(base_size * 1.15)),
                color="rgba(0,0,0,0)",
            ),
            hovertemplate=(
                "<b>(%{y}, %{x})</b><br>Tipo: %{customdata}<br>"
                "<i>Clic para colocar o quitar obstáculo</i><extra></extra>"
            ),
        )
    )

    layout_kwargs: dict[str, Any] = dict(
        autosize=True,
        height=610,
        margin=dict(l=42, r=18, t=22, b=96),
        paper_bgcolor=PALETTE["background"],
        plot_bgcolor=PALETTE["background"],
        font=dict(color=PALETTE["text"], size=12),
        uirevision=f"{rows}x{cols}-{warehouse.scenario_name}",
        transition=dict(duration=0),
        hoverlabel=dict(
            bgcolor=PALETTE["panel"],
            bordercolor=PALETTE["robot"],
            font=dict(color=PALETTE["text"], size=12),
        ),
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.13,
            xanchor="center",
            x=0.5,
            bgcolor=PALETTE["panel"],
            bordercolor="#1E293B",
            borderwidth=1,
            font=dict(size=11, color=PALETTE["text"]),
            itemsizing="constant",
        ),
        xaxis=dict(
            title=dict(text="Columna", font=dict(color=PALETTE["text_secondary"], size=12)),
            range=[-0.5, cols - 0.5],
            tickmode="auto",
            nticks=min(cols, 15),
            showgrid=False,
            zeroline=False,
            constrain="domain",
            color=PALETTE["text_secondary"],
        ),
        yaxis=dict(
            title=dict(text="Fila", font=dict(color=PALETTE["text_secondary"], size=12)),
            autorange="reversed",
            scaleanchor="x",
            scaleratio=1,
            tickmode="auto",
            nticks=min(rows, 15),
            showgrid=False,
            zeroline=False,
            constrain="domain",
            color=PALETTE["text_secondary"],
        ),
    )
    if interactive_obstacles:
        layout_kwargs["clickmode"] = "event+select"
        layout_kwargs["dragmode"] = False

    fig.update_layout(**layout_kwargs)
    return fig


def _get_simulation_state_badge(simulator: RobotSimulator) -> tuple[str, str]:
    """Devuelve etiqueta y color semántico para el estado general de la simulación."""
    if simulator.is_running and not simulator.is_paused:
        return "En ejecución", PALETTE["goal"]
    if simulator.is_running and simulator.is_paused:
        return "En pausa", PALETTE["explored"]
    if simulator.status == RobotStatus.DELIVERED:
        return "Completada", PALETTE["goal"]
    if simulator.status == RobotStatus.NO_PATH:
        return "Sin ruta", PALETTE["obstacle"]
    return "En espera", PALETTE["text_secondary"]


def render_status_header(simulator: RobotSimulator) -> None:
    """Renderiza el encabezado principal de RobotSmart AI y los badges de estado en vivo."""
    sim_label, sim_color = _get_simulation_state_badge(simulator)
    robot_label = simulator.status.value
    robot_color = _ROBOT_STATUS_COLORS.get(simulator.status, PALETTE["text_secondary"])
    algo_color = PALETTE["robot"] if simulator.algorithm == "A*" else "#A855F7"
    scenario_text = (
        f"{simulator.warehouse.scenario_name} · "
        f"{simulator.warehouse.rows}×{simulator.warehouse.cols}"
    )

    header_html = f"""
    <div class="rs-header">
        <div class="rs-title-block">
            <div class="rs-title">🤖 ROBOTSMART AI</div>
            <div class="rs-subtitle">
                Simulación de navegación autónoma e inteligencia artificial.
            </div>
        </div>
        <div class="rs-badges">
            <div class="rs-badge">
                <span class="rs-badge-label">Simulación</span>
                <span class="rs-badge-value" style="color: {sim_color};">
                    <span class="rs-dot" style="background: {sim_color};"></span>
                    {html.escape(sim_label)}
                </span>
            </div>
            <div class="rs-badge">
                <span class="rs-badge-label">Estado del robot</span>
                <span class="rs-badge-value" style="color: {robot_color};">
                    <span class="rs-dot" style="background: {robot_color};"></span>
                    {html.escape(robot_label)}
                </span>
            </div>
            <div class="rs-badge">
                <span class="rs-badge-label">Algoritmo</span>
                <span class="rs-badge-value" style="color: {algo_color};">
                    {html.escape(simulator.algorithm)}
                </span>
            </div>
            <div class="rs-badge">
                <span class="rs-badge-label">Escenario</span>
                <span class="rs-badge-value" style="color: {PALETTE['text']};">
                    {html.escape(scenario_text)}
                </span>
            </div>
        </div>
    </div>
    """
    st.markdown(header_html, unsafe_allow_html=True)


def build_live_metrics_figure(simulator: RobotSimulator) -> go.Figure:
    """Construye un gráfico Plotly compacto con métricas reales de progreso y búsqueda."""
    metrics = simulator.get_metrics()
    distance_traveled = int(metrics["distance_traveled"])
    route_distance = int(metrics["route_distance"])
    explored_count = int(metrics["explored_count"])
    remaining_steps = (
        max(0, len(simulator.current_path) - 1 - simulator.path_index)
        if simulator.current_path
        else 0
    )

    categories = ["Exploradas", "Ruta activa", "Restante", "Recorrido"]
    values = [explored_count, route_distance, remaining_steps, distance_traveled]
    colors = [
        PALETTE["explored"],
        PALETTE["route"],
        PALETTE["start"],
        PALETTE["robot"],
    ]

    fig = go.Figure(
        go.Bar(
            x=values,
            y=categories,
            orientation="h",
            marker=dict(color=colors, line=dict(width=0)),
            text=[str(v) for v in values],
            textposition="auto",
            textfont=dict(color=PALETTE["text"], size=11),
            hovertemplate="<b>%{y}</b>: %{x}<extra></extra>",
        )
    )
    fig.update_layout(
        title=dict(
            text="Progreso y esfuerzo de búsqueda",
            font=dict(size=13, color=PALETTE["text"]),
            x=0.0,
            y=0.96,
        ),
        autosize=True,
        height=215,
        margin=dict(l=84, r=18, t=34, b=28),
        paper_bgcolor=PALETTE["panel"],
        plot_bgcolor=PALETTE["panel"],
        font=dict(color=PALETTE["text"], size=11),
        uirevision="live-metrics-stable",
        transition=dict(duration=0),
        xaxis=dict(
            showgrid=True,
            gridcolor="#1E293B",
            zeroline=False,
            color=PALETTE["text_secondary"],
            rangemode="tozero",
        ),
        yaxis=dict(
            showgrid=False,
            color=PALETTE["text"],
        ),
    )
    return fig


def render_live_metrics(simulator: RobotSimulator) -> None:
    """Muestra las métricas reales de la simulación y un gráfico compacto de progreso."""
    metrics = simulator.get_metrics()
    robot_pos = metrics["robot_pos"]
    goal_pos = metrics["goal_pos"]
    route_distance = int(metrics["route_distance"])
    distance_traveled = int(metrics["distance_traveled"])
    explored_count = int(metrics["explored_count"])
    dynamic_obstacles = int(metrics["dynamic_obstacles"])
    total_obstacles = int(metrics["total_obstacles"])
    calc_time_ms = float(metrics["calc_time_ms"])
    moves_count = int(metrics["moves_count"])
    recalculations = int(metrics["recalculations_count"])
    status_text = str(metrics["status"])
    last_event = str(metrics["last_event"])

    status_color = _ROBOT_STATUS_COLORS.get(simulator.status, PALETTE["text_secondary"])

    st.markdown("#### 📡 Telemetría en vivo")

    kpi_items = [
        ("Posición robot", f"({robot_pos[0]}, {robot_pos[1]})"),
        ("Destino", f"({goal_pos[0]}, {goal_pos[1]})"),
        ("Distancia de ruta", f"{route_distance} pasos"),
        ("Distancia recorrida", f"{distance_traveled} pasos"),
        ("Casillas exploradas", f"{explored_count}"),
        ("Movimientos", f"{moves_count}"),
        ("Tiempo de cálculo", f"{calc_time_ms:.2f} ms"),
        ("Recalculaciones", f"{recalculations}"),
        ("Obstáculos dinámicos", f"{dynamic_obstacles}"),
        ("Obstáculos totales", f"{total_obstacles}"),
    ]
    kpi_cards_html = "".join(
        f'<div class="rs-kpi-card">'
        f'<div class="rs-kpi-label">{html.escape(label)}</div>'
        f'<div class="rs-kpi-value">{html.escape(value)}</div>'
        f"</div>"
        for label, value in kpi_items
    )
    st.markdown(f'<div class="rs-kpi-grid">{kpi_cards_html}</div>', unsafe_allow_html=True)

    delivery_html = f"""
    <div class="rs-info-card">
        <div class="rs-info-row">
            <span class="rs-info-label">Estado de entrega</span>
            <span class="rs-info-status" style="color: {status_color};">
                {html.escape(status_text)}
            </span>
        </div>
        <div class="rs-event-label">Último evento</div>
        <div class="rs-event-text">{html.escape(last_event)}</div>
    </div>
    """
    st.markdown(delivery_html, unsafe_allow_html=True)

    st.plotly_chart(
        build_live_metrics_figure(simulator),
        width="stretch",
        theme=None,
        key="warehouse_live_metrics_chart",
        config={"displayModeBar": False},
    )
