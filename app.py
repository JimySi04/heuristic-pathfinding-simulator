"""Punto de entrada principal de la aplicación web RobotSmart AI."""

from __future__ import annotations

import streamlit as st

from interface.educational import render_educational_tab
from interface.statistics import render_comparison_tab, render_performance_tab
from interface.warehouse_view import (
    PALETTE,
    build_warehouse_figure,
    render_live_metrics,
    render_status_header,
)
from simulation import (
    CELL_OBSTACLE,
    SCENARIO_NAMES,
    RobotSimulator,
    RobotStatus,
    create_scenario,
)

st.set_page_config(
    page_title="RobotSmart AI",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

SPEED_OPTIONS: dict[str, float] = {
    "Lenta (0.8 s)": 0.8,
    "Normal (0.4 s)": 0.4,
    "Rápida (0.2 s)": 0.2,
}

ALGORITHMS: tuple[str, ...] = ("A*", "Dijkstra")


def _inject_custom_css() -> None:
    """Aplica estilos mínimos coherentes con el tema oscuro de RobotSmart AI."""
    st.markdown(
        f"""
        <style>
        .block-container {{
            padding-top: 3.4rem;
            padding-bottom: 1.5rem;
        }}
        .rs-brand-bar {{
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 0.75rem;
            background: {PALETTE["panel"]};
            border: 1px solid #1E293B;
            border-radius: 12px;
            padding: 0.75rem 1.2rem;
            margin-bottom: 0.75rem;
        }}
        .rs-header {{
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: flex-start;
            gap: 0.75rem;
            background: {PALETTE["panel"]};
            border: 1px solid #1E293B;
            border-radius: 12px;
            padding: 0.65rem 1rem;
            margin-bottom: 0.9rem;
        }}
        .rs-header .rs-title-block {{
            display: none;
        }}
        .rs-title {{
            font-size: 1.45rem;
            font-weight: 800;
            letter-spacing: 0.04em;
            color: {PALETTE["text"]};
            line-height: 1.2;
        }}
        .rs-subtitle {{
            font-size: 0.9rem;
            color: {PALETTE["text_secondary"]};
            margin-top: 0.2rem;
        }}
        .rs-badges {{
            display: flex;
            flex-wrap: wrap;
            gap: 0.65rem;
        }}
        .rs-badge {{
            background: {PALETTE["background"]};
            border: 1px solid #1E293B;
            border-radius: 10px;
            padding: 0.45rem 0.75rem;
            min-width: 128px;
        }}
        .rs-badge-label {{
            display: block;
            font-size: 0.7rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: {PALETTE["text_secondary"]};
        }}
        .rs-badge-value {{
            display: inline-flex;
            align-items: center;
            gap: 0.4rem;
            font-size: 0.88rem;
            font-weight: 700;
            margin-top: 0.12rem;
        }}
        .rs-dot {{
            width: 8px;
            height: 8px;
            border-radius: 50%;
            display: inline-block;
        }}
        .rs-info-card {{
            background: {PALETTE["panel"]};
            border: 1px solid #1E293B;
            border-radius: 10px;
            padding: 0.75rem 0.9rem;
            margin: 0.5rem 0 0.8rem 0;
        }}
        .rs-info-row {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 0.5rem;
            margin-bottom: 0.45rem;
        }}
        .rs-info-label, .rs-event-label {{
            font-size: 0.75rem;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: {PALETTE["text_secondary"]};
        }}
        .rs-info-status {{
            font-size: 0.88rem;
            font-weight: 700;
        }}
        .rs-event-text {{
            font-size: 0.86rem;
            color: {PALETTE["text"]};
            margin-top: 0.15rem;
            line-height: 1.35;
        }}
        .rs-kpi-grid {{
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 0.55rem;
            margin-bottom: 0.65rem;
        }}
        .rs-kpi-card {{
            background: {PALETTE["panel"]};
            border: 1px solid #1E293B;
            border-radius: 10px;
            padding: 0.55rem 0.7rem;
        }}
        .rs-kpi-label {{
            font-size: 0.72rem;
            color: {PALETTE["text_secondary"]};
            line-height: 1.2;
            margin-bottom: 0.2rem;
        }}
        .rs-kpi-value {{
            font-size: 1.08rem;
            font-weight: 700;
            color: {PALETTE["text"]};
            line-height: 1.25;
            word-break: break-word;
        }}
        div[data-testid="stMetric"] {{
            background: {PALETTE["panel"]};
            border: 1px solid #1E293B;
            border-radius: 10px;
            padding: 0.55rem 0.75rem;
        }}
        div[data-testid="stMetricLabel"] {{
            color: {PALETTE["text_secondary"]};
        }}
        div[data-testid="stMetricValue"] {{
            font-size: 1.35rem;
        }}
        [data-stale="true"],
        div[data-testid="stVerticalBlock"] [data-stale="true"],
        div[data-testid="element-container"][data-stale="true"],
        .stPlotlyChart {{
            opacity: 1 !important;
            transition: none !important;
        }}
        div[data-testid="stStatusWidget"] {{
            visibility: hidden !important;
        }}
        div[data-baseweb="select"],
        div[data-baseweb="select"] *,
        ul[role="listbox"],
        ul[role="listbox"] * {{
            user-select: none !important;
            -webkit-user-select: none !important;
            cursor: pointer !important;
        }}
        div[data-baseweb="select"] input {{
            caret-color: transparent !important;
            pointer-events: none !important;
        }}
        [data-testid="stHeaderActionElements"],
        .stHeading a {{
            display: none !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def _init_session_state() -> None:
    """Inicializa el simulador y las claves de estado de la sesión."""
    if "simulator" not in st.session_state:
        warehouse = create_scenario("Almacén sencillo", rows=20, cols=20)
        st.session_state["simulator"] = RobotSimulator(warehouse, algorithm="A*")
    if "skip_next_step" not in st.session_state:
        st.session_state["skip_next_step"] = False
    if "sidebar_feedback" not in st.session_state:
        st.session_state["sidebar_feedback"] = None
    st.session_state.setdefault("click_nonce", 0)


def _set_feedback(level: str, message: str) -> None:
    """Guarda un mensaje de retroalimentación para mostrar en el panel lateral."""
    st.session_state["sidebar_feedback"] = (level, message)


def _sync_coordinate_inputs(simulator: RobotSimulator) -> None:
    """Ajusta los valores de coordenadas en sesión para respetar las dimensiones vigentes."""
    max_row = simulator.warehouse.rows - 1
    max_col = simulator.warehouse.cols - 1
    goal_r, goal_c = simulator.warehouse.goal

    if "goal_row" not in st.session_state:
        st.session_state["goal_row"] = goal_r
    else:
        st.session_state["goal_row"] = min(max(0, int(st.session_state["goal_row"])), max_row)

    if "goal_col" not in st.session_state:
        st.session_state["goal_col"] = goal_c
    else:
        st.session_state["goal_col"] = min(max(0, int(st.session_state["goal_col"])), max_col)


def _render_sidebar(simulator: RobotSimulator) -> tuple[float, bool, bool, bool]:
    """Renderiza el panel lateral de controles interactivos y devuelve opciones de visualización."""
    _sync_coordinate_inputs(simulator)

    with st.sidebar:
        st.markdown("## ⚙️ Panel de controles")

        # 1. Escenario y dimensiones
        st.markdown("### 🗺️ Escenario")
        current_index = (
            SCENARIO_NAMES.index(simulator.warehouse.scenario_name)
            if simulator.warehouse.scenario_name in SCENARIO_NAMES
            else 0
        )
        selected_scenario = st.selectbox(
            "Tipo de almacén",
            options=SCENARIO_NAMES,
            index=current_index,
            key="scenario_selector",
            filter_mode=None,
        )
        dim_col1, dim_col2 = st.columns(2)
        with dim_col1:
            rows = st.slider(
                "Filas",
                min_value=10,
                max_value=30,
                value=simulator.warehouse.rows,
                key="grid_rows_slider",
            )
        with dim_col2:
            cols = st.slider(
                "Columnas",
                min_value=10,
                max_value=30,
                value=simulator.warehouse.cols,
                key="grid_cols_slider",
            )

        if st.button("🗺️ Generar nuevo escenario", width="stretch"):
            new_warehouse = create_scenario(selected_scenario, rows=rows, cols=cols)
            simulator.load_scenario(new_warehouse)
            st.session_state["goal_row"] = new_warehouse.goal[0]
            st.session_state["goal_col"] = new_warehouse.goal[1]
            st.session_state["skip_next_step"] = False
            _set_feedback(
                "success",
                f"Escenario '{selected_scenario}' ({rows}×{cols}) generado correctamente.",
            )
            st.rerun()

        st.divider()

        # 2. Algoritmo y 3. Velocidad
        st.markdown("### 🧠 Algoritmo y velocidad")
        algo_index = ALGORITHMS.index(simulator.algorithm) if simulator.algorithm in ALGORITHMS else 0
        selected_algorithm = st.selectbox(
            "Algoritmo de búsqueda",
            options=ALGORITHMS,
            index=algo_index,
            key="algorithm_selector",
            disabled=simulator.is_running,
            filter_mode=None,
            help=(
                "Reinicia o espera a que finalice la simulación para cambiar el algoritmo."
                if simulator.is_running
                else None
            ),
        )
        if not simulator.is_running and selected_algorithm != simulator.algorithm:
            simulator.set_algorithm(selected_algorithm)
            _set_feedback("success", f"Algoritmo activo actualizado a {selected_algorithm}.")

        speed_label = st.selectbox(
            "Velocidad de simulación",
            options=list(SPEED_OPTIONS.keys()),
            index=1,
            key="speed_selector",
            filter_mode=None,
        )
        speed_seconds = SPEED_OPTIONS[speed_label]

        st.divider()

        # 4. Controles de ejecución
        st.markdown("### 🎮 Control de ejecución")
        exec_row1_col1, exec_row1_col2 = st.columns(2)
        with exec_row1_col1:
            is_delivered = simulator.status == RobotStatus.DELIVERED
            if st.button(
                "▶️ Iniciar",
                width="stretch",
                type="primary",
                disabled=simulator.is_running or is_delivered,
                help=(
                    "Entrega completada. Usa 🔄 Reiniciar para iniciar una nueva simulación."
                    if is_delivered
                    else None
                ),
            ):
                result = simulator.start()
                st.session_state["skip_next_step"] = True
                if result.found:
                    _set_feedback("success", simulator.last_event)
                else:
                    _set_feedback("warning", simulator.last_event)
                st.rerun()
        with exec_row1_col2:
            if st.button(
                "⏸️ Pausar",
                width="stretch",
                disabled=not (simulator.is_running and not simulator.is_paused),
            ):
                simulator.pause()
                _set_feedback("success", simulator.last_event)
                st.rerun()

        exec_row2_col1, exec_row2_col2 = st.columns(2)
        with exec_row2_col1:
            if st.button(
                "⏯️ Reanudar",
                width="stretch",
                disabled=not (simulator.is_running and simulator.is_paused),
            ):
                simulator.resume()
                st.session_state["skip_next_step"] = True
                _set_feedback("success", simulator.last_event)
                st.rerun()
        with exec_row2_col2:
            if st.button("🔄 Reiniciar", width="stretch"):
                simulator.reset()
                st.session_state["goal_row"] = simulator.warehouse.goal[0]
                st.session_state["goal_col"] = simulator.warehouse.goal[1]
                st.session_state["skip_next_step"] = False
                _set_feedback("success", "Simulación reiniciada al estado inicial.")
                st.rerun()

        # 5. Demostración en vivo: bloquear camino actual
        if st.button("🚧 Bloquear camino actual", width="stretch"):
            ok, msg, _ = simulator.block_current_path()
            if ok:
                st.session_state["skip_next_step"] = True
                _set_feedback("success", simulator.last_event)
            else:
                _set_feedback("warning", msg)
            st.rerun()

        st.divider()

        # 6. Gestión de obstáculos dinámicos con clic sobre el mapa
        st.markdown("### 🧱 Obstáculos dinámicos")
        obstacle_click_mode = st.toggle(
            "Activar colocar obstáculos con clic",
            value=False,
            key="obstacle_click_mode",
            help=(
                "Cuando está activo, haz clic sobre cualquier casilla libre del mapa para "
                "colocar un obstáculo (o sobre un obstáculo rojo para quitarlo)."
            ),
        )
        if obstacle_click_mode:
            st.caption(
                "🖱️ Haz clic en una celda libre del mapa para colocar un obstáculo "
                "o en uno rojo para eliminarlo."
            )

        if st.button("🧹 Limpiar obstáculos dinámicos", width="stretch"):
            removed = simulator.clear_dynamic_obstacles()
            if removed > 0:
                _set_feedback("success", f"Se eliminaron {removed} obstáculos dinámicos.")
            else:
                _set_feedback("warning", "No existen obstáculos dinámicos para limpiar.")
            st.rerun()

        st.divider()

        # 7. Cambiar destino por coordenadas
        st.markdown("### 🎯 Destino de entrega")
        goal_col1, goal_col2 = st.columns(2)
        with goal_col1:
            goal_row = int(
                st.number_input(
                    "Fila destino",
                    min_value=0,
                    max_value=simulator.warehouse.rows - 1,
                    step=1,
                    key="goal_row",
                )
            )
        with goal_col2:
            goal_col = int(
                st.number_input(
                    "Columna destino",
                    min_value=0,
                    max_value=simulator.warehouse.cols - 1,
                    step=1,
                    key="goal_col",
                )
            )

        if st.button("🎯 Cambiar destino", width="stretch"):
            ok, msg = simulator.change_goal((goal_row, goal_col))
            if ok:
                st.session_state["skip_next_step"] = True
                level = "warning" if simulator.status == RobotStatus.NO_PATH else "success"
                _set_feedback(level, simulator.last_event)
            else:
                _set_feedback("warning", msg)
            st.rerun()

        st.divider()

        # 8. Opciones de visualización
        st.markdown("### 👁️ Visualización")
        show_explored = st.checkbox(
            "Mostrar casillas exploradas",
            value=True,
            key="show_explored",
        )
        show_trail = st.checkbox(
            "Mostrar rastro recorrido",
            value=True,
            key="show_trail",
        )

        feedback = st.session_state.get("sidebar_feedback")
        if feedback:
            level, message = feedback
            if level == "success":
                st.sidebar.success(message)
            else:
                st.sidebar.warning(message)

    return speed_seconds, show_explored, show_trail, obstacle_click_mode


def _render_brand_header() -> None:
    """Renderiza el encabezado compacto de identidad visible en todas las pestañas."""
    st.markdown(
        """
        <div class="rs-brand-bar">
            <div>
                <div class="rs-title">🤖 ROBOTSMART AI</div>
                <div class="rs-subtitle">
                    Simulación de navegación autónoma e inteligencia artificial.
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    """Renderiza la aplicación completa de RobotSmart AI."""
    _inject_custom_css()
    _init_session_state()

    sim: RobotSimulator = st.session_state["simulator"]
    speed_seconds, show_explored, show_trail, obstacle_click_mode = _render_sidebar(sim)

    _render_brand_header()

    tab_sim, tab_cmp, tab_perf, tab_edu = st.tabs(
        [
            "🤖 Simulación",
            "⚖️ Comparación A* vs Dijkstra",
            "📊 Análisis de rendimiento",
            "🧠 ¿Cómo piensa la IA?",
        ]
    )

    with tab_sim:
        run_every: float | None = (
            speed_seconds if (sim.is_running and not sim.is_paused) else None
        )

        @st.fragment(run_every=run_every, key="sim_live_fragment")
        def render_simulation_fragment() -> None:
            if sim.is_running and not sim.is_paused:
                if st.session_state.get("skip_next_step", False):
                    st.session_state["skip_next_step"] = False
                else:
                    next_status = sim.step()
                    if next_status in (RobotStatus.DELIVERED, RobotStatus.NO_PATH):
                        st.rerun()

            render_status_header(sim)

            map_col, metrics_col = st.columns([0.64, 0.36], gap="medium")
            with map_col:
                fig = build_warehouse_figure(
                    sim,
                    show_explored=show_explored,
                    show_trail=show_trail,
                    interactive_obstacles=obstacle_click_mode,
                )
                if obstacle_click_mode:
                    st.info(
                        "🧱 Modo colocar obstáculos activo — haz clic en una celda libre "
                        "para colocar un obstáculo rojo o en uno rojo para quitarlo."
                    )
                    event = st.plotly_chart(
                        fig,
                        width="stretch",
                        theme=None,
                        key=f"warehouse_map_click_{st.session_state['click_nonce']}",
                        on_select="rerun",
                        selection_mode="points",
                        config={"displayModeBar": False},
                    )
                    points = (
                        (event.get("selection", {}) or {}).get("points", [])
                        if isinstance(event, dict)
                        else (getattr(getattr(event, "selection", None), "points", None) or [])
                    )
                    if points:
                        pt = points[0]
                        raw_x = pt.get("x") if isinstance(pt, dict) else getattr(pt, "x", None)
                        raw_y = pt.get("y") if isinstance(pt, dict) else getattr(pt, "y", None)
                        if raw_x is not None and raw_y is not None:
                            col = int(round(float(raw_x)))
                            row = int(round(float(raw_y)))
                            if sim.warehouse.in_bounds((row, col)):
                                was_obstacle = int(sim.warehouse.grid[row, col]) == CELL_OBSTACLE
                                if was_obstacle:
                                    ok, msg = sim.remove_obstacle((row, col))
                                else:
                                    ok, msg = sim.add_obstacle((row, col))
                                if ok:
                                    st.session_state["skip_next_step"] = True
                                    _set_feedback(
                                        "success",
                                        msg if was_obstacle else sim.last_event,
                                    )
                                else:
                                    _set_feedback("warning", msg)
                            st.session_state["click_nonce"] += 1
                            st.rerun()
                else:
                    st.plotly_chart(
                        fig,
                        width="stretch",
                        theme=None,
                        key="warehouse_main_map",
                        on_select="ignore",
                        config={"displayModeBar": False},
                    )
            with metrics_col:
                render_live_metrics(sim)

        render_simulation_fragment()

    with tab_cmp:
        render_comparison_tab(sim)

    with tab_perf:
        render_performance_tab(sim)

    with tab_edu:
        render_educational_tab()


if __name__ == "__main__":
    main()
