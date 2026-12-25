"""Pruebas unitarias para el almacén y el motor de simulación de RobotSmart AI."""

import numpy as np
import pytest

from algorithms import astar_search, dijkstra_search, manhattan_distance
from simulation import (
    CELL_EMPTY,
    CELL_OBSTACLE,
    SCENARIO_NAMES,
    RobotSimulator,
    RobotStatus,
    create_scenario,
)


def test_robot_starts_moves_and_completes_delivery_without_hitting_obstacles() -> None:
    """El robot planifica en el almacén sencillo y llega al destino sin pisar celdas bloqueadas."""
    warehouse = create_scenario("Almacén sencillo", rows=20, cols=20)
    simulator = RobotSimulator(warehouse, algorithm="A*")

    assert simulator.status == RobotStatus.IDLE
    assert simulator.robot_pos == warehouse.start

    search = simulator.start()
    assert search.found is True
    assert simulator.status == RobotStatus.MOVING

    steps = 0
    max_steps = 200
    while simulator.is_running and steps < max_steps:
        simulator.step()
        r, c = simulator.robot_pos
        assert warehouse.grid[r, c] == CELL_EMPTY
        steps += 1

    assert simulator.status == RobotStatus.DELIVERED
    assert simulator.robot_pos == warehouse.goal
    assert simulator.moves_count == len(search.path) - 1
    assert len(simulator.history) == 1
    assert simulator.history[0].final_status == RobotStatus.DELIVERED.value


def test_pause_resume_and_reset_preserve_position_and_history() -> None:
    """Pausar detiene el avance preservando métricas; reanudar continúa y reiniciar conserva el historial."""
    warehouse = create_scenario("Almacén sencillo", rows=16, cols=16)
    simulator = RobotSimulator(warehouse, algorithm="Dijkstra")

    simulator.start()
    for _ in range(3):
        simulator.step()

    pos_before_pause = simulator.robot_pos
    moves_before_pause = simulator.moves_count
    assert moves_before_pause == 3

    simulator.pause()
    assert simulator.is_paused is True
    simulator.step()
    simulator.step()
    assert simulator.robot_pos == pos_before_pause
    assert simulator.moves_count == moves_before_pause

    simulator.resume()
    assert simulator.is_paused is False
    while simulator.is_running:
        simulator.step()

    assert simulator.status == RobotStatus.DELIVERED
    assert len(simulator.history) == 1
    assert simulator.history[0].algorithm == "Dijkstra"

    simulator.reset()
    assert simulator.status == RobotStatus.IDLE
    assert simulator.is_running is False
    assert simulator.is_paused is False
    assert simulator.robot_pos == warehouse.start
    assert simulator.moves_count == 0
    assert simulator.recalculations_count == 0
    assert simulator.current_path == []
    assert len(simulator.history) == 1

    new_warehouse = create_scenario("Almacén sencillo", rows=12, cols=12)
    simulator.load_scenario(new_warehouse)
    assert simulator.warehouse.rows == 12
    assert simulator.robot_pos == new_warehouse.start
    assert len(simulator.history) == 1

    simulator.clear_history()
    assert simulator.history == []


def test_dynamic_obstacle_on_path_triggers_detection_recalculation_and_avoids_cell() -> None:
    """Bloquear la ruta en marcha detecta el obstáculo, recalcula, lo esquiva y entrega."""
    warehouse = create_scenario("Almacén sencillo", rows=20, cols=20)
    simulator = RobotSimulator(warehouse, algorithm="A*")

    simulator.start()
    simulator.step()
    simulator.step()

    ok, msg, blocked_pos = simulator.block_current_path(offset=1)
    assert ok is True
    assert blocked_pos is not None
    assert msg
    assert warehouse.grid[blocked_pos] == CELL_OBSTACLE
    assert simulator.status == RobotStatus.OBSTACLE_DETECTED

    # El siguiente step debe recalcular y volver a MOVING sin pisar el obstáculo
    status_after_recalc = simulator.step()
    assert status_after_recalc == RobotStatus.MOVING
    assert simulator.recalculations_count == 1
    assert blocked_pos not in simulator.current_path

    # Agregar otro obstáculo manual sobre la nueva ruta restante
    future_cell = simulator.current_path[min(2, len(simulator.current_path) - 2)]
    ok_add, _ = simulator.add_obstacle(future_cell)
    assert ok_add is True
    assert simulator.status == RobotStatus.OBSTACLE_DETECTED

    # Validaciones de rechazo de obstáculos sobre inicio, destino, robot, pared o fuera de límites
    assert simulator.add_obstacle(simulator.robot_pos)[0] is False
    assert simulator.add_obstacle(warehouse.start)[0] is False
    assert simulator.add_obstacle(warehouse.goal)[0] is False
    assert simulator.add_obstacle((0, 0))[0] is False
    assert simulator.add_obstacle((-1, 0))[0] is False

    steps = 0
    while simulator.is_running and steps < 250:
        simulator.step()
        assert simulator.robot_pos != blocked_pos
        assert simulator.robot_pos != future_cell
        assert warehouse.grid[simulator.robot_pos] == CELL_EMPTY
        steps += 1

    assert simulator.status == RobotStatus.DELIVERED
    assert simulator.robot_pos == warehouse.goal
    assert simulator.recalculations_count == 2
    assert simulator.history[-1].recalculations == 2

    # Eliminar un obstáculo dinámico y limpiar los restantes sin borrar paredes/estanterías
    assert simulator.remove_obstacle((0, 0))[0] is False
    assert simulator.remove_obstacle(blocked_pos)[0] is True
    assert warehouse.grid[blocked_pos] == CELL_EMPTY
    removed = simulator.clear_dynamic_obstacles()
    assert removed == 1
    assert warehouse.count_dynamic_obstacles() == 0
    assert warehouse.count_shelves() > 0


def test_enclosing_goal_transitions_to_no_path_and_records_history_once() -> None:
    """Al encerrar el destino durante la marcha o al inicio, pasa a NO_PATH sin pisar obstáculos."""
    warehouse = create_scenario("Almacén sencillo", rows=14, cols=14)
    simulator = RobotSimulator(warehouse, algorithm="A*")
    simulator.start()
    simulator.step()

    gr, gc = warehouse.goal
    neighbors = [(gr - 1, gc), (gr + 1, gc), (gr, gc - 1), (gr, gc + 1)]
    for cell in neighbors:
        if warehouse.is_walkable(cell):
            ok, _ = simulator.add_obstacle(cell)
            assert ok is True

    steps = 0
    while simulator.is_running and steps < 50:
        simulator.step()
        assert warehouse.grid[simulator.robot_pos] == CELL_EMPTY
        steps += 1

    assert simulator.status == RobotStatus.NO_PATH
    assert simulator.is_running is False
    assert simulator.robot_pos != warehouse.goal
    assert len(simulator.history) == 1
    assert simulator.history[0].final_status == RobotStatus.NO_PATH.value

    # Llamadas adicionales a step() en NO_PATH no duplican historial ni mueven al robot
    pos_stopped = simulator.robot_pos
    simulator.step()
    assert simulator.robot_pos == pos_stopped
    assert len(simulator.history) == 1

    # Reintentar start() con destino aún encerrado también termina en NO_PATH
    retry = simulator.start()
    assert retry.found is False
    assert simulator.status == RobotStatus.NO_PATH
    assert simulator.is_running is False
    assert len(simulator.history) == 2
    assert simulator.history[-1].final_status == RobotStatus.NO_PATH.value


def test_all_scenarios_including_dynamic_auto_blocking_and_random_sizes() -> None:
    """Todos los escenarios son navegables; el dinámico bloquea automáticamente y el aleatorio garantiza ruta."""
    assert SCENARIO_NAMES == (
        "Almacén sencillo",
        "Almacén complejo",
        "Almacén dinámico",
        "Aleatorio",
    )

    with pytest.raises(ValueError):
        create_scenario("Almacén sencillo", rows=7, cols=10)
    with pytest.raises(ValueError):
        create_scenario("Almacén sencillo", rows=41, cols=20)

    # Escenario complejo
    complex_wh = create_scenario("Almacén complejo", rows=20, cols=20)
    complex_sim = RobotSimulator(complex_wh, algorithm="A*")
    assert complex_sim.start().found is True
    assert complex_wh.count_shelves() > 0
    assert complex_wh.count_dynamic_obstacles() > 0

    steps = 0
    while complex_sim.is_running and steps < 300:
        complex_sim.step()
        assert complex_wh.grid[complex_sim.robot_pos] == CELL_EMPTY
        steps += 1
    assert complex_sim.status == RobotStatus.DELIVERED

    # Escenario dinámico con bloqueo automático en auto_block_steps = (4, 10)
    dynamic_wh = create_scenario("Almacén dinámico", rows=20, cols=20)
    assert dynamic_wh.auto_block_steps == (4, 10)
    dynamic_sim = RobotSimulator(dynamic_wh, algorithm="A*")
    assert dynamic_sim.start().found is True

    saw_obstacle_detected = False
    steps = 0
    while dynamic_sim.is_running and steps < 300:
        status = dynamic_sim.step()
        if status == RobotStatus.OBSTACLE_DETECTED:
            saw_obstacle_detected = True
        assert dynamic_wh.grid[dynamic_sim.robot_pos] == CELL_EMPTY
        steps += 1

    assert saw_obstacle_detected is True
    assert dynamic_sim.recalculations_count >= 1
    assert dynamic_wh.count_dynamic_obstacles() >= 1
    assert dynamic_sim.status == RobotStatus.DELIVERED

    # Escenario aleatorio en múltiples tamaños y semillas garantiza ruta válida
    for rows, cols in ((12, 12), (20, 20), (8, 8)):
        for seed in (7, 42, 99):
            rand_wh = create_scenario("Aleatorio", rows=rows, cols=cols, seed=seed)
            rand_sim = RobotSimulator(rand_wh, algorithm="A*")
            res = rand_sim.start()
            assert res.found is True
            assert rand_wh.rows == rows and rand_wh.cols == cols


def test_change_goal_compare_algorithms_and_metrics_without_mutating_state() -> None:
    """change_goal replanifica desde la posición actual, compare_algorithms no muta estado y get_metrics expone claves reales."""
    warehouse = create_scenario("Almacén sencillo", rows=16, cols=16)
    simulator = RobotSimulator(warehouse, algorithm="A*")
    simulator.start()
    simulator.step()
    simulator.step()

    # Rechaza nuevo destino sobre robot o pared
    assert simulator.change_goal(simulator.robot_pos)[0] is False
    assert simulator.change_goal((0, 0))[0] is False

    # Cambia destino a celda libre válida
    new_goal = (2, warehouse.cols - 2)
    assert warehouse.is_walkable(new_goal)
    ok, _ = simulator.change_goal(new_goal)
    assert ok is True
    assert warehouse.goal == new_goal
    assert simulator.current_path[0] == simulator.robot_pos
    assert simulator.current_path[-1] == new_goal

    # compare_algorithms no debe mutar el estado del simulador
    snapshot = (
        simulator.robot_pos,
        simulator.status,
        simulator.moves_count,
        simulator.recalculations_count,
        simulator.total_explored,
        simulator.total_calc_time_ms,
        list(simulator.current_path),
        len(simulator.history),
    )
    comparison = simulator.compare_algorithms(from_current_pos=True)
    assert set(comparison.keys()) == {"A*", "Dijkstra"}
    assert comparison["A*"].found is True
    assert comparison["Dijkstra"].found is True
    assert comparison["A*"].cost == comparison["Dijkstra"].cost
    assert comparison["A*"].path[0] == simulator.robot_pos
    assert (
        simulator.robot_pos,
        simulator.status,
        simulator.moves_count,
        simulator.recalculations_count,
        simulator.total_explored,
        simulator.total_calc_time_ms,
        list(simulator.current_path),
        len(simulator.history),
    ) == snapshot

    comparison_from_start = simulator.compare_algorithms(from_current_pos=False)
    assert comparison_from_start["A*"].path[0] == warehouse.start

    metrics = simulator.get_metrics()
    expected_keys = {
        "robot_pos",
        "goal_pos",
        "route_distance",
        "distance_traveled",
        "explored_count",
        "dynamic_obstacles",
        "total_obstacles",
        "calc_time_ms",
        "moves_count",
        "recalculations_count",
        "status",
        "algorithm",
        "last_event",
    }
    assert expected_keys.issubset(metrics.keys())
    assert metrics["robot_pos"] == simulator.robot_pos
    assert metrics["goal_pos"] == new_goal
    assert metrics["moves_count"] == 2
    assert metrics["distance_traveled"] == 2
    assert metrics["algorithm"] == "A*"


def test_start_after_delivered_is_noop_and_replan_records_full_path_length() -> None:
    """Tras replanificar, path_length coincide con moves_count y start() en DELIVERED no infla métricas."""
    warehouse = create_scenario("Almacén sencillo", rows=18, cols=18)
    simulator = RobotSimulator(warehouse, algorithm="A*")

    simulator.start()
    for _ in range(3):
        simulator.step()

    ok, _, blocked_pos = simulator.block_current_path(offset=1)
    assert ok is True
    assert blocked_pos is not None

    steps = 0
    while simulator.is_running and steps < 250:
        simulator.step()
        steps += 1

    assert simulator.status == RobotStatus.DELIVERED
    assert simulator.recalculations_count >= 1
    assert len(simulator.history) == 1
    assert simulator.history[-1].path_length == simulator.moves_count
    assert simulator.history[-1].path_length > max(0, len(simulator.current_path) - 1)

    explored_before = simulator.total_explored
    calc_time_before = simulator.total_calc_time_ms
    history_len_before = len(simulator.history)
    last_search_before = simulator.last_search

    repeated = simulator.start()

    assert repeated is last_search_before
    assert simulator.status == RobotStatus.DELIVERED
    assert simulator.is_running is False
    assert simulator.total_explored == explored_before
    assert simulator.total_calc_time_ms == calc_time_before
    assert len(simulator.history) == history_len_before


def test_complex_warehouse_is_asymmetric_and_requires_real_detour() -> None:
    """El almacén complejo es estrictamente asimétrico, con desvío sustancial, giros y navegable en todos los tamaños."""
    warehouse = create_scenario("Almacén complejo", rows=20, cols=20)
    grid = warehouse.grid

    assert not np.array_equal(grid, np.fliplr(grid))
    assert not np.array_equal(grid, np.flipud(grid))
    assert not np.array_equal(grid, grid.T)
    assert not np.array_equal(grid, np.rot90(grid, 2))
    assert warehouse.count_dynamic_obstacles() >= 4

    astar_res = astar_search(grid, warehouse.start, warehouse.goal)
    dijkstra_res = dijkstra_search(grid, warehouse.start, warehouse.goal)

    assert astar_res.found is True
    assert dijkstra_res.found is True
    assert astar_res.cost == dijkstra_res.cost

    direct_distance = manhattan_distance(warehouse.start, warehouse.goal)
    assert astar_res.cost >= direct_distance + 8

    directions = [
        (astar_res.path[i + 1][0] - astar_res.path[i][0], astar_res.path[i + 1][1] - astar_res.path[i][1])
        for i in range(len(astar_res.path) - 1)
    ]
    turns = sum(1 for i in range(1, len(directions)) if directions[i] != directions[i - 1])
    assert turns >= 6

    for rows, cols in ((8, 8), (10, 10), (12, 12), (20, 20), (30, 30), (40, 40)):
        scaled = create_scenario("Almacén complejo", rows=rows, cols=cols)
        assert scaled.grid[scaled.start] == CELL_EMPTY
        assert scaled.grid[scaled.goal] == CELL_EMPTY
        assert astar_search(scaled.grid, scaled.start, scaled.goal).found is True


