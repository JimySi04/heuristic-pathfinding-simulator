"""Paquete puro de algoritmos de búsqueda de rutas (A* y Dijkstra)."""

from __future__ import annotations

from dataclasses import dataclass

Position = tuple[int, int]


@dataclass(frozen=True)
class SearchResult:
    """Resultado inmutable de una búsqueda de ruta sobre una grilla 2D."""

    algorithm: str
    found: bool
    path: list[Position]
    explored: list[Position]
    cost: float
    execution_time_ms: float
    nodes_processed: int


from .astar import astar_search, manhattan_distance  # noqa: E402
from .dijkstra import dijkstra_search  # noqa: E402

__all__ = [
    "Position",
    "SearchResult",
    "manhattan_distance",
    "astar_search",
    "dijkstra_search",
]
