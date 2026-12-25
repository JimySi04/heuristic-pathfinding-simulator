"""Vistas de comparación de algoritmos y análisis de rendimiento para RobotSmart AI."""

from __future__ import annotations

from typing import Final

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from algorithms import Position, SearchResult
from simulation.simulator import RobotSimulator, SimulationRunRecord
from simulation.warehouse import CELL_OBSTACLE, CELL_SHELF, CELL_WALL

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

CELL_WALL_COLOR: Final[str] = "#334155"
CELL_SHELF_COLOR: Final[str] = "#475569"
CELL_EXPLORED_COLOR: Final[str] = "#CA8A04"
CELL_PATH_COLOR: Final[str] = "#15803D"

ALGO_COLORS: Final[dict[str, str]] = {
    "A*": COLOR_GREEN,
    "Dijkstra": COLOR_BLUE,
}

PLOTLY_CONFIG: Final[dict[str, object]] = {"displayModeBar": False}


def _apply_dark_layout(
    fig: go.Figure,
    title: str,
    xaxis_title: str = "",
    yaxis_title: str = "",
    height: int = 320,
) -> go.Figure:
    """Aplica el estilo visual oscuro consistente de RobotSmart AI a un gráfico Plotly."""
    fig.update_layout(
        title=dict(text=title, font=dict(color=TEXT_PRIMARY, size=15), x=0.02),
        paper_bgcolor=PANEL_DARK,
        plot_bgcolor=BG_DARK,
        font=dict(color=TEXT_PRIMARY, size=12),
        height=height,
        margin=dict(l=48, r=20, t=48, b=42),
        xaxis=dict(
            title=dict(text=xaxis_title, font=dict(color=TEXT_SECONDARY, size=12)),
            tickfont=dict(color=TEXT_SECONDARY),
            gridcolor=BORDER_DARK,
            zerolinecolor=BORDER_DARK,
        ),
        yaxis=dict(
            title=dict(text=yaxis_title, font=dict(color=TEXT_SECONDARY, size=12)),
            tickfont=dict(color=TEXT_SECONDARY),
            gridcolor=BORDER_DARK,
            zerolinecolor=BORDER_DARK,
        ),
        legend=dict(
            bgcolor="rgba(11, 17, 32, 0.7)",
            bordercolor=BORDER_DARK,
            borderwidth=1,
            font=dict(color=TEXT_PRIMARY, size=11),
        ),
    )
    return fig


def _build_comparison_table(results: dict[str, SearchResult]) -> pd.DataFrame:
    """Construye el DataFrame comparativo real entre A* y Dijkstra."""
    rows: list[dict[str, object]] = []
    for algo_name in ("A*", "Dijkstra"):
        res = results[algo_name]
        path_steps: int | None = max(0, len(res.path) - 1) if res.found else None
        total_cost: float | None = (
            round(float(res.cost), 2) if res.found and np.isfinite(res.cost) else None
        )
        rows.append(
            {
                "Algoritmo": algo_name,
                "Ruta encontrada": "Sí" if res.found else "No",
                "Longitud de la ruta": path_steps,
                "Coste total": total_cost,
                "Nodos explorados": int(res.nodes_processed),
                "Tiempo de ejecución (ms)": round(float(res.execution_time_ms), 4),
            }
        )
    return pd.DataFrame(rows)


def _build_comparison_summary(
    astar_res: SearchResult,
    dijkstra_res: SearchResult,
    origin: Position,
    goal: Position,
) -> str:
    """Redacta una interpretación dinámica basada exclusivamente en los datos medidos."""
    if not astar_res.found and not dijkstra_res.found:
        return (
            f"Ninguno de los dos algoritmos encontró una ruta transitable desde {origin} hasta {goal}. "
            f"En esta comprobación real, **A\\*** procesó **{astar_res.nodes_processed}** nodos "
            f"en **{astar_res.execution_time_ms:.4f} ms**, mientras que **Dijkstra** procesó "
            f"**{dijkstra_res.nodes_processed}** nodos en **{dijkstra_res.execution_time_ms:.4f} ms**."
        )

    if astar_res.found != dijkstra_res.found:
        winner = "A*" if astar_res.found else "Dijkstra"
        return (
            f"Resultado atípico detectado: solo **{winner}** reportó ruta entre {origin} y {goal}. "
            f"Verifique la integridad de la grilla antes de concluir."
        )

    astar_steps = max(0, len(astar_res.path) - 1)
    dijkstra_steps = max(0, len(dijkstra_res.path) - 1)

    if abs(astar_res.cost - dijkstra_res.cost) < 1e-9:
        optimality_text = (
            f"Ambos algoritmos obtuvieron exactamente la **misma solución óptima** "
            f"de **{astar_steps} pasos** (coste **{astar_res.cost:.2f}**)."
        )
    else:
        optimality_text = (
            f"**A\\*** obtuvo una ruta de **{astar_steps} pasos** (coste **{astar_res.cost:.2f}**), "
            f"mientras que **Dijkstra** obtuvo **{dijkstra_steps} pasos** (coste **{dijkstra_res.cost:.2f}**)."
        )

    a_nodes = astar_res.nodes_processed
    d_nodes = dijkstra_res.nodes_processed
    if a_nodes < d_nodes:
        diff_nodes = d_nodes - a_nodes
        pct = (diff_nodes / d_nodes) * 100.0 if d_nodes > 0 else 0.0
        nodes_text = (
            f"En expansión de búsqueda, **A\\*** exploró **{a_nodes}** nodos frente a **{d_nodes}** de Dijkstra "
            f"(**{diff_nodes} nodos menos**, una reducción real del **{pct:.1f}%**)."
        )
    elif a_nodes > d_nodes:
        diff_nodes = a_nodes - d_nodes
        nodes_text = (
            f"En esta configuración específica, **Dijkstra** exploró menos nodos (**{d_nodes}**) "
            f"que **A\\*** (**{a_nodes}**, diferencia de **{diff_nodes}** nodos)."
        )
    else:
        nodes_text = (
            f"Ambos algoritmos exploraron exactamente el mismo número de nodos (**{a_nodes}**)."
        )

    a_time = astar_res.execution_time_ms
    d_time = dijkstra_res.execution_time_ms
    if a_time < d_time:
        diff_ms = d_time - a_time
        ratio_str = f" ({d_time / a_time:.2f}× más rápido)" if a_time > 0 else ""
        time_text = (
            f"En tiempo medido, **A\\*** completó el cálculo en **{a_time:.4f} ms** frente a "
            f"**{d_time:.4f} ms** de Dijkstra (**{diff_ms:.4f} ms menos**{ratio_str})."
        )
    elif d_time < a_time:
        diff_ms = a_time - d_time
        time_text = (
            f"En tiempo medido, **Dijkstra** terminó antes (**{d_time:.4f} ms**) que **A\\*** "
            f"(**{a_time:.4f} ms**, diferencia de **{diff_ms:.4f} ms**); en cuadrículas pequeñas o "
            f"rutas directas, el coste de calcular la heurística y la variabilidad del sistema pueden "
            f"acercar o invertir los tiempos en milisegundos."
        )
    else:
        time_text = (
            f"Ambos algoritmos registraron exactamente el mismo tiempo de cálculo (**{a_time:.4f} ms**)."
        )

    return f"{optimality_text} {nodes_text} {time_text}"


def _build_metric_bar_chart(
    title: str,
    yaxis_title: str,
    astar_value: float,
    dijkstra_value: float,
    value_format: str,
) -> go.Figure:
    """Crea un gráfico de barras comparativo simple entre A* y Dijkstra."""
    fig = go.Figure(
        data=[
            go.Bar(
                x=["A*", "Dijkstra"],
                y=[astar_value, dijkstra_value],
                marker_color=[COLOR_GREEN, COLOR_BLUE],
                text=[format(astar_value, value_format), format(dijkstra_value, value_format)],
                textposition="outside",
                textfont=dict(color=TEXT_PRIMARY, size=12),
                hovertemplate="%{x}: %{y}<extra></extra>",
            )
        ]
    )
    max_val = max(astar_value, dijkstra_value, 1e-6)
    _apply_dark_layout(fig, title=title, yaxis_title=yaxis_title, height=300)
    fig.update_yaxes(range=[0, max_val * 1.22])
    return fig


def _build_path_cost_chart(astar_res: SearchResult, dijkstra_res: SearchResult) -> go.Figure:
    """Crea un gráfico comparativo de longitud de ruta (pasos) y coste total."""
    a_steps = max(0, len(astar_res.path) - 1) if astar_res.found else 0
    d_steps = max(0, len(dijkstra_res.path) - 1) if dijkstra_res.found else 0
    a_cost = float(astar_res.cost) if astar_res.found and np.isfinite(astar_res.cost) else 0.0
    d_cost = float(dijkstra_res.cost) if dijkstra_res.found and np.isfinite(dijkstra_res.cost) else 0.0

    fig = go.Figure(
        data=[
            go.Bar(
                name="Longitud (pasos)",
                x=["A*", "Dijkstra"],
                y=[a_steps, d_steps],
                marker_color=COLOR_YELLOW,
                text=[str(a_steps), str(d_steps)],
                textposition="outside",
                textfont=dict(color=TEXT_PRIMARY, size=11),
            ),
            go.Bar(
                name="Coste total",
                x=["A*", "Dijkstra"],
                y=[a_cost, d_cost],
                marker_color=COLOR_BLUE,
                text=[f"{a_cost:.1f}", f"{d_cost:.1f}"],
                textposition="outside",
                textfont=dict(color=TEXT_PRIMARY, size=11),
            ),
        ]
    )
    max_val = max(a_steps, d_steps, a_cost, d_cost, 1.0)
    _apply_dark_layout(
        fig,
        title="Longitud y coste de ruta",
        yaxis_title="Unidades / pasos",
        height=300,
    )
    fig.update_layout(
        barmode="group",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
    )
    fig.update_yaxes(range=[0, max_val * 1.25])
    return fig


def _build_exploration_map(
    grid: np.ndarray,
    result: SearchResult,
    origin: Position,
    goal: Position,
    title: str,
) -> go.Figure:
    """Genera un mapa Plotly 2D de la grilla con nodos explorados y ruta encontrada."""
    rows, cols = grid.shape
    display = np.zeros((rows, cols), dtype=int)
    display[grid == CELL_WALL] = 1
    display[grid == CELL_SHELF] = 2
    display[grid == CELL_OBSTACLE] = 3

    explored_set = set(result.explored)
    path_set = set(result.path)

    for r, c in explored_set:
        if 0 <= r < rows and 0 <= c < cols and display[r, c] == 0:
            display[r, c] = 4

    for r, c in path_set:
        if 0 <= r < rows and 0 <= c < cols and display[r, c] in (0, 4):
            display[r, c] = 5

    labels_map = {
        0: "Pasillo libre",
        1: "Pared perimetral",
        2: "Estantería",
        3: "Obstáculo dinámico",
        4: "Casilla explorada",
        5: "Ruta óptima",
    }

    hover_text: list[list[str]] = []
    for r in range(rows):
        row_labels: list[str] = []
        for c in range(cols):
            if (r, c) == origin:
                tag = "Origen de comparación"
            elif (r, c) == goal:
                tag = "Destino"
            else:
                tag = labels_map[int(display[r, c])]
            row_labels.append(f"Celda ({r}, {c})<br>{tag}")
        hover_text.append(row_labels)

    colorscale = [
        [0.0 / 6, PANEL_DARK],
        [1.0 / 6, PANEL_DARK],
        [1.0 / 6, CELL_WALL_COLOR],
        [2.0 / 6, CELL_WALL_COLOR],
        [2.0 / 6, CELL_SHELF_COLOR],
        [3.0 / 6, CELL_SHELF_COLOR],
        [3.0 / 6, COLOR_RED],
        [4.0 / 6, COLOR_RED],
        [4.0 / 6, CELL_EXPLORED_COLOR],
        [5.0 / 6, CELL_EXPLORED_COLOR],
        [5.0 / 6, CELL_PATH_COLOR],
        [6.0 / 6, CELL_PATH_COLOR],
    ]

    fig = go.Figure()
    fig.add_trace(
        go.Heatmap(
            z=display,
            text=hover_text,
            hovertemplate="%{text}<extra></extra>",
            colorscale=colorscale,
            zmin=-0.5,
            zmax=5.5,
            showscale=False,
            xgap=1,
            ygap=1,
        )
    )

    if result.found and len(result.path) >= 2:
        path_x = [pos[1] for pos in result.path]
        path_y = [pos[0] for pos in result.path]
        fig.add_trace(
            go.Scatter(
                x=path_x,
                y=path_y,
                mode="lines",
                name="Ruta",
                line=dict(color=COLOR_GREEN, width=3),
                hoverinfo="skip",
                showlegend=False,
            )
        )

    fig.add_trace(
        go.Scatter(
            x=[origin[1]],
            y=[origin[0]],
            mode="markers",
            name="Origen",
            marker=dict(
                symbol="circle",
                size=11,
                color=COLOR_BLUE,
                line=dict(color=TEXT_PRIMARY, width=1.5),
            ),
            hovertemplate=f"Origen {origin}<extra></extra>",
            showlegend=False,
        )
    )

    fig.add_trace(
        go.Scatter(
            x=[goal[1]],
            y=[goal[0]],
            mode="markers",
            name="Destino",
            marker=dict(
                symbol="star",
                size=13,
                color=COLOR_GREEN,
                line=dict(color=TEXT_PRIMARY, width=1.4),
            ),
            hovertemplate=f"Destino {goal}<extra></extra>",
            showlegend=False,
        )
    )

    fig.update_layout(
        title=dict(text=title, font=dict(color=TEXT_PRIMARY, size=14), x=0.02),
        paper_bgcolor=PANEL_DARK,
        plot_bgcolor=BG_DARK,
        height=400,
        margin=dict(l=24, r=24, t=44, b=24),
        xaxis=dict(
            showgrid=False,
            zeroline=False,
            tickfont=dict(color=TEXT_SECONDARY, size=10),
            constrain="domain",
        ),
        yaxis=dict(
            autorange="reversed",
            scaleanchor="x",
            scaleratio=1,
            showgrid=False,
            zeroline=False,
            tickfont=dict(color=TEXT_SECONDARY, size=10),
        ),
    )
    return fig


def render_comparison_tab(simulator: RobotSimulator) -> None:
    """Renderiza la pestaña de comparación directa entre A* y Dijkstra sobre el escenario actual."""
    st.subheader("⚖️ Comparación directa: A* vs Dijkstra")
    st.caption(
        f"Escenario activo: **{simulator.warehouse.scenario_name}** "
        f"({simulator.warehouse.rows}×{simulator.warehouse.cols}) · "
        f"Obstáculos totales: **{simulator.warehouse.count_total_obstacles()}**."
    )

    col_opt, col_btn = st.columns([2, 1], vertical_alignment="bottom")
    with col_opt:
        origin_choice = st.radio(
            "Punto de partida para la comparación:",
            options=[
                "Inicio del escenario",
                "Posición actual del robot",
            ],
            horizontal=True,
            key="comparison_origin_mode",
        )
    from_current_pos = origin_choice == "Posición actual del robot"
    origin = simulator.robot_pos if from_current_pos else simulator.warehouse.start
    goal = simulator.warehouse.goal

    with col_btn:
        run_now = st.button(
            "⚖️ Comparar A* vs Dijkstra ahora",
            type="primary",
            width="stretch",
            key="btn_compare_now",
        )

    grid_signature = (
        simulator.warehouse.scenario_name,
        simulator.warehouse.rows,
        simulator.warehouse.cols,
        origin,
        goal,
        hash(simulator.warehouse.grid.tobytes()),
    )

    cache = st.session_state.get("comparison_cache")
    if run_now or cache is None or cache.get("signature") != grid_signature:
        results = simulator.compare_algorithms(from_current_pos=from_current_pos)
        st.session_state["comparison_cache"] = {
            "signature": grid_signature,
            "results": results,
            "origin": origin,
            "goal": goal,
        }
    else:
        results = cache["results"]

    astar_res: SearchResult = results["A*"]
    dijkstra_res: SearchResult = results["Dijkstra"]

    # Resumen interpretativo dinámico basado en mediciones reales
    summary_md = _build_comparison_summary(astar_res, dijkstra_res, origin, goal)
    st.info(summary_md)

    # 1. Tabla comparativa real
    st.markdown("#### 📋 Tabla comparativa de resultados reales")
    comparison_df = _build_comparison_table(results)
    st.dataframe(comparison_df, width="stretch", hide_index=True)

    # 2. Gráficos Plotly comparativos
    st.markdown("#### 📊 Gráficos comparativos de rendimiento")
    col_g1, col_g2, col_g3 = st.columns(3)
    with col_g1:
        fig_nodes = _build_metric_bar_chart(
            title="Nodos explorados",
            yaxis_title="Cantidad de nodos",
            astar_value=float(astar_res.nodes_processed),
            dijkstra_value=float(dijkstra_res.nodes_processed),
            value_format=".0f",
        )
        st.plotly_chart(fig_nodes, width="stretch", theme=None, config=PLOTLY_CONFIG)

    with col_g2:
        fig_time = _build_metric_bar_chart(
            title="Tiempo de ejecución (ms)",
            yaxis_title="Milisegundos (ms)",
            astar_value=float(astar_res.execution_time_ms),
            dijkstra_value=float(dijkstra_res.execution_time_ms),
            value_format=".4f",
        )
        st.plotly_chart(fig_time, width="stretch", theme=None, config=PLOTLY_CONFIG)

    with col_g3:
        fig_path_cost = _build_path_cost_chart(astar_res, dijkstra_res)
        st.plotly_chart(fig_path_cost, width="stretch", theme=None, config=PLOTLY_CONFIG)

    # 3. Mapas lado a lado de exploración
    st.markdown("#### 🗺️ Comparación visual de exploración sobre la cuadrícula actual")
    st.caption(
        "Leyenda: 🔵 Origen · 🟢 Destino · 🟨 Casillas exploradas · 🟩 Ruta óptima · "
        "🟥 Obstáculo dinámico · ⬛ Estantería/Pared."
    )

    col_map_a, col_map_d = st.columns(2)
    with col_map_a:
        a_steps = max(0, len(astar_res.path) - 1) if astar_res.found else 0
        a_subtitle = (
            f"A* — {astar_res.nodes_processed} nodos explorados | {a_steps} pasos"
            if astar_res.found
            else f"A* — Sin ruta ({astar_res.nodes_processed} nodos explorados)"
        )
        fig_map_a = _build_exploration_map(
            simulator.warehouse.grid, astar_res, origin, goal, title=a_subtitle
        )
        st.plotly_chart(fig_map_a, width="stretch", theme=None, config=PLOTLY_CONFIG)

    with col_map_d:
        d_steps = max(0, len(dijkstra_res.path) - 1) if dijkstra_res.found else 0
        d_subtitle = (
            f"Dijkstra — {dijkstra_res.nodes_processed} nodos explorados | {d_steps} pasos"
            if dijkstra_res.found
            else f"Dijkstra — Sin ruta ({dijkstra_res.nodes_processed} nodos explorados)"
        )
        fig_map_d = _build_exploration_map(
            simulator.warehouse.grid, dijkstra_res, origin, goal, title=d_subtitle
        )
        st.plotly_chart(fig_map_d, width="stretch", theme=None, config=PLOTLY_CONFIG)


def _history_to_dataframe(history: list[SimulationRunRecord]) -> pd.DataFrame:
    """Convierte el historial de simulaciones en un DataFrame con encabezados en español."""
    records = [
        {
            "#": rec.run_id,
            "Fecha/Hora": rec.timestamp,
            "Escenario": rec.scenario,
            "Tamaño": rec.grid_size,
            "Algoritmo": rec.algorithm,
            "Longitud ruta": rec.path_length,
            "Coste": round(float(rec.total_cost), 2),
            "Tiempo (ms)": round(float(rec.calc_time_ms), 4),
            "Nodos explorados": rec.nodes_explored,
            "Obstáculos": rec.obstacles_count,
            "Recalculaciones": rec.recalculations,
            "Movimientos": rec.moves,
            "Estado final": rec.final_status,
        }
        for rec in history
    ]
    return pd.DataFrame(records)


def _build_history_comparison_chart(
    history: list[SimulationRunRecord],
    metric_attr: str,
    title: str,
    yaxis_title: str,
    value_format: str,
) -> go.Figure:
    """Construye un gráfico Plotly real comparando A* vs Dijkstra a lo largo del historial."""
    categories = [f"#{rec.run_id}" for rec in history]
    fig = go.Figure()

    for algo in ("A*", "Dijkstra"):
        algo_recs = [rec for rec in history if rec.algorithm == algo]
        if not algo_recs:
            continue
        x_vals = [f"#{rec.run_id}" for rec in algo_recs]
        y_vals = [float(getattr(rec, metric_attr)) for rec in algo_recs]
        hover_texts = [
            (
                f"Corrida #{rec.run_id} ({rec.algorithm})<br>"
                f"Escenario: {rec.scenario} ({rec.grid_size})<br>"
                f"Estado: {rec.final_status}<br>"
                f"{yaxis_title}: {format(float(getattr(rec, metric_attr)), value_format)}"
            )
            for rec in algo_recs
        ]
        fig.add_trace(
            go.Bar(
                name=algo,
                x=x_vals,
                y=y_vals,
                marker_color=ALGO_COLORS[algo],
                text=[format(val, value_format) for val in y_vals],
                textposition="outside",
                textfont=dict(color=TEXT_PRIMARY, size=11),
                hovertext=hover_texts,
                hovertemplate="%{hovertext}<extra></extra>",
            )
        )

    all_vals = [float(getattr(rec, metric_attr)) for rec in history]
    max_val = max(all_vals, default=1.0)
    max_val = max(max_val, 1e-6)

    _apply_dark_layout(
        fig,
        title=title,
        xaxis_title="Simulación registrada",
        yaxis_title=yaxis_title,
        height=340,
    )
    fig.update_layout(
        barmode="group",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
    )
    fig.update_xaxes(categoryorder="array", categoryarray=categories)
    fig.update_yaxes(range=[0, max_val * 1.22])
    return fig


def render_performance_tab(simulator: RobotSimulator) -> None:
    """Renderiza la pestaña de Análisis de rendimiento con historial real y exportación CSV."""
    st.subheader("📈 Análisis de rendimiento")

    history = simulator.history
    if not history:
        st.info(
            "Aún no hay simulaciones completadas en el historial. "
            "Ejecuta al menos una simulación hasta finalizar la entrega (o hasta detectar "
            "que no existe ruta) en la pestaña de simulación para registrar métricas reales aquí."
        )
        return

    # 1. Tarjetas resumen calculadas únicamente sobre corridas reales
    total_runs = len(history)
    delivered_runs = sum(1 for rec in history if rec.final_status == "Entrega completada")
    success_rate = (delivered_runs / total_runs) * 100.0
    avg_nodes = sum(rec.nodes_explored for rec in history) / total_runs
    avg_time_ms = sum(rec.calc_time_ms for rec in history) / total_runs

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total de simulaciones", f"{total_runs}")
    m2.metric("Entregas completadas", f"{delivered_runs}", f"{success_rate:.1f}% éxito")
    m3.metric("Promedio nodos explorados", f"{avg_nodes:.1f}")
    m4.metric("Tiempo medio real", f"{avg_time_ms:.4f} ms")

    # 2. Tabla completa del historial
    st.markdown("#### 🧾 Historial completo de simulaciones")
    df_history = _history_to_dataframe(history)
    st.dataframe(df_history, width="stretch", hide_index=True)

    # 3. Gráficos Plotly reales comparando A* vs Dijkstra en el historial
    st.markdown("#### 📊 Evolución comparativa en el historial (A* vs Dijkstra)")
    col_c1, col_c2 = st.columns(2)
    with col_c1:
        fig_hist_nodes = _build_history_comparison_chart(
            history=history,
            metric_attr="nodes_explored",
            title="Nodos explorados por simulación",
            yaxis_title="Nodos explorados",
            value_format=".0f",
        )
        st.plotly_chart(fig_hist_nodes, width="stretch", theme=None, config=PLOTLY_CONFIG)

    with col_c2:
        fig_hist_time = _build_history_comparison_chart(
            history=history,
            metric_attr="calc_time_ms",
            title="Tiempo de cálculo por simulación (ms)",
            yaxis_title="Tiempo (ms)",
            value_format=".4f",
        )
        st.plotly_chart(fig_hist_time, width="stretch", theme=None, config=PLOTLY_CONFIG)

    # 4 y 5. Exportación CSV (utf-8-sig para Excel) y reinicio del historial
    st.markdown("---")
    col_export, col_reset = st.columns([2, 1])
    csv_bytes = df_history.to_csv(index=False).encode("utf-8-sig")

    with col_export:
        st.download_button(
            label="📥 Exportar resultados a CSV",
            data=csv_bytes,
            file_name="robotsmart_resultados.csv",
            mime="text/csv",
            width="stretch",
            key="btn_export_csv",
        )

    with col_reset:
        if st.button(
            "🗑️ Reiniciar estadísticas",
            width="stretch",
            key="btn_reset_statistics",
        ):
            simulator.clear_history()
            st.rerun()
