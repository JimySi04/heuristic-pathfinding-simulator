"""Pruebas unitarias para el algoritmo Dijkstra sobre el contrato público dijkstra_search."""

import numpy as np

from algorithms import SearchResult, astar_search, dijkstra_search, manhattan_distance


def test_dijkstra_finds_shortest_path_around_obstacle() -> None:
    """Dijkstra encuentra la ruta mínima sin heurística evitando celdas bloqueadas."""
    grid = [
        [0, 0, 0, 0],
        [0, 1, 1, 0],
        [0, 0, 0, 0],
    ]
    start = (0, 0)
    goal = (2, 3)

    result = dijkstra_search(grid, start, goal)

    assert isinstance(result, SearchResult)
    assert result.algorithm == "Dijkstra"
    assert result.found is True
    assert result.path[0] == start
    assert result.path[-1] == goal
    assert result.cost == 5.0
    assert len(result.path) == 6
    assert result.nodes_processed >= 1
    assert result.execution_time_ms >= 0.0
    assert all(grid[r][c] == 0 for r, c in result.path)


def test_dijkstra_returns_not_found_when_goal_is_unreachable() -> None:
    """Dijkstra reporta found=False y ruta vacía cuando el destino está encerrado por muros."""
    grid = [
        [0, 0, 1, 0],
        [0, 0, 1, 0],
        [0, 0, 1, 0],
    ]
    start = (0, 0)
    goal = (2, 3)

    result = dijkstra_search(grid, start, goal)

    assert isinstance(result, SearchResult)
    assert result.algorithm == "Dijkstra"
    assert result.found is False
    assert result.path == []
    assert result.cost == 0.0
    assert result.nodes_processed == 6
    assert len(result.explored) == 6
    assert result.explored[0] == start
    assert goal not in result.explored
    assert result.execution_time_ms >= 0.0


def test_dijkstra_handles_start_equals_goal_on_walkable_cell() -> None:
    """Si start == goal sobre una celda libre, Dijkstra retorna coste 0 y 1 nodo procesado."""
    grid = [
        [0, 1],
        [0, 0],
    ]
    start = (1, 1)

    result = dijkstra_search(grid, start, start)

    assert result.algorithm == "Dijkstra"
    assert result.found is True
    assert result.path == [start]
    assert result.explored == [start]
    assert result.cost == 0.0
    assert result.nodes_processed == 1
    assert result.execution_time_ms >= 0.0


def test_dijkstra_handles_invalid_inputs_and_blocked_endpoints() -> None:
    """Grid vacío, extremos bloqueados o fuera de límites retornan resultado vacío."""
    normal_grid = [
        [0, 1, 0],
        [0, 2, 0],
    ]
    cases = [
        ([], (0, 0), (0, 0)),
        ([[]], (0, 0), (0, 0)),
        (normal_grid, (0, 1), (0, 2)),  # inicio bloqueado
        (normal_grid, (0, 0), (1, 1)),  # destino bloqueado (valor != 0)
        (normal_grid, (0, 1), (0, 1)),  # start == goal bloqueado
        (normal_grid, (-1, 0), (0, 0)),  # inicio fuera de límites
        (normal_grid, (0, 0), (2, 0)),  # destino fuera de límites (fila)
        (normal_grid, (0, 0), (0, 3)),  # destino fuera de límites (columna)
    ]

    for grid, start, goal in cases:
        result = dijkstra_search(grid, start, goal)
        assert result.algorithm == "Dijkstra"
        assert result.found is False
        assert result.path == []
        assert result.explored == []
        assert result.cost == 0.0
        assert result.nodes_processed == 0
        assert result.execution_time_ms >= 0.0


def test_dijkstra_on_20x20_numpy_grid_finds_optimal_contiguous_path() -> None:
    """En una grilla numpy 20x20 con obstáculos, Dijkstra halla ruta contigua óptima."""
    grid = np.zeros((20, 20), dtype=np.int32)
    grid[0:16, 4] = 1
    grid[4:20, 9] = 1
    grid[0:15, 14] = 1
    grid[17, 6:9] = 2
    grid[2, 11:14] = 1
    grid[12, 16:19] = 1

    start = (0, 0)
    goal = (19, 19)

    dijkstra_result = dijkstra_search(grid, start, goal)
    astar_result = astar_search(grid, start, goal)

    assert dijkstra_result.found is True
    assert dijkstra_result.path[0] == start
    assert dijkstra_result.path[-1] == goal
    assert dijkstra_result.cost == float(len(dijkstra_result.path) - 1)
    assert dijkstra_result.cost == astar_result.cost

    # Pasos contiguos cardinales (Manhattan == 1) sin pisar obstáculos
    for current, nxt in zip(dijkstra_result.path, dijkstra_result.path[1:]):
        assert manhattan_distance(current, nxt) == 1
    assert all(
        0 <= r < 20 and 0 <= c < 20 and grid[r, c] == 0
        for r, c in dijkstra_result.path
    )

    # Orden y unicidad coherente de nodos explorados
    assert dijkstra_result.nodes_processed == len(dijkstra_result.explored)
    assert len(dijkstra_result.explored) == len(set(dijkstra_result.explored))
    assert dijkstra_result.explored[0] == start
    assert dijkstra_result.explored[-1] == goal
    assert all(grid[r, c] == 0 for r, c in dijkstra_result.explored)
    assert set(dijkstra_result.path).issubset(set(dijkstra_result.explored))

    # Arrays numpy vacíos o 1D devuelven resultado vacío sin error
    for empty_arr in (np.empty((0, 0), dtype=np.int32), np.array([], dtype=np.int32)):
        empty_res = dijkstra_search(empty_arr, (0, 0), (0, 0))
        assert empty_res.found is False
        assert empty_res.path == []
        assert empty_res.explored == []
        assert empty_res.nodes_processed == 0


def test_dijkstra_expands_nodes_in_non_decreasing_distance_on_open_grid() -> None:
    """Sin obstáculos ni heurística, Dijkstra cierra nodos en orden no decreciente de distancia."""
    grid = np.zeros((7, 7), dtype=np.int32)
    start = (3, 3)
    goal = (0, 0)

    result = dijkstra_search(grid, start, goal)

    assert result.found is True
    assert result.cost == 6.0
    distances = [manhattan_distance(start, pos) for pos in result.explored]
    assert distances == sorted(distances)
