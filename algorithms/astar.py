"""Implementación desde cero del algoritmo A* con heurística Manhattan."""

from __future__ import annotations

import heapq
import time
from typing import Any

from . import Position, SearchResult

CARDINAL_DIRECTIONS: tuple[Position, ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))


def manhattan_distance(a: Position, b: Position) -> int:
    """Calcula la distancia Manhattan entre dos posiciones (fila, col)."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _reconstruct_path(
    came_from: dict[Position, Position], current: Position
) -> list[Position]:
    """Reconstruye el camino desde el inicio hasta el nodo objetivo."""
    path: list[Position] = [current]
    while current in came_from:
        current = came_from[current]
        path.append(current)
    path.reverse()
    return path


def _is_walkable(grid: Any, pos: Position, rows: int) -> bool:
    """Verifica que la posición esté dentro de la grilla y sea transitable (== 0)."""
    row, col = pos
    if not (0 <= row < rows):
        return False
    row_data = grid[row]
    if not (0 <= col < len(row_data)):
        return False
    return bool(row_data[col] == 0)


def _empty_result(algorithm: str, start_time: float) -> SearchResult:
    """Construye un SearchResult vacío para entradas inválidas o bloqueadas."""
    return SearchResult(
        algorithm=algorithm,
        found=False,
        path=[],
        explored=[],
        cost=0.0,
        execution_time_ms=(time.perf_counter() - start_time) * 1000.0,
        nodes_processed=0,
    )


def astar_search(grid: Any, start: Position, goal: Position) -> SearchResult:
    """Busca la ruta óptima entre start y goal usando A* con heurística Manhattan."""
    start_time = time.perf_counter()
    if grid is None:
        return _empty_result("A*", start_time)

    ndim = getattr(grid, "ndim", None)
    if ndim is not None and ndim != 2:
        return _empty_result("A*", start_time)

    rows = len(grid)
    if rows == 0 or len(grid[0]) == 0:
        return _empty_result("A*", start_time)

    if not _is_walkable(grid, start, rows) or not _is_walkable(grid, goal, rows):
        return _empty_result("A*", start_time)

    if start == goal:
        return SearchResult(
            algorithm="A*",
            found=True,
            path=[start],
            explored=[start],
            cost=0.0,
            execution_time_ms=(time.perf_counter() - start_time) * 1000.0,
            nodes_processed=1,
        )

    open_heap: list[tuple[float, int, Position]] = []
    counter = 0
    g_score: dict[Position, float] = {start: 0.0}
    came_from: dict[Position, Position] = {}
    closed: set[Position] = set()
    explored: list[Position] = []

    heapq.heappush(open_heap, (float(manhattan_distance(start, goal)), counter, start))
    counter += 1

    while open_heap:
        _, _, current = heapq.heappop(open_heap)
        if current in closed:
            continue

        closed.add(current)
        explored.append(current)

        if current == goal:
            elapsed_ms = (time.perf_counter() - start_time) * 1000.0
            return SearchResult(
                algorithm="A*",
                found=True,
                path=_reconstruct_path(came_from, current),
                explored=explored,
                cost=g_score[current],
                execution_time_ms=elapsed_ms,
                nodes_processed=len(explored),
            )

        current_g = g_score[current]
        row, col = current
        for d_row, d_col in CARDINAL_DIRECTIONS:
            n_row = row + d_row
            n_col = col + d_col
            if not (0 <= n_row < rows and 0 <= n_col < len(grid[n_row])):
                continue
            neighbor = (n_row, n_col)
            if neighbor in closed or grid[n_row][n_col] != 0:
                continue

            tentative_g = current_g + 1.0
            if tentative_g < g_score.get(neighbor, float("inf")):
                came_from[neighbor] = current
                g_score[neighbor] = tentative_g
                f_score = tentative_g + manhattan_distance(neighbor, goal)
                heapq.heappush(open_heap, (f_score, counter, neighbor))
                counter += 1

    elapsed_ms = (time.perf_counter() - start_time) * 1000.0
    return SearchResult(
        algorithm="A*",
        found=False,
        path=[],
        explored=explored,
        cost=0.0,
        execution_time_ms=elapsed_ms,
        nodes_processed=len(explored),
    )
