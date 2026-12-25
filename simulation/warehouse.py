"""Modelo del almacén 2D y generador de escenarios para RobotSmart AI."""

from __future__ import annotations

import random
from dataclasses import dataclass

import numpy as np

from algorithms import Position, astar_search

CELL_EMPTY = 0
CELL_WALL = 1
CELL_SHELF = 2
CELL_OBSTACLE = 3

MIN_GRID_SIZE = 8
MAX_GRID_SIZE = 40

SCENARIO_NAMES: tuple[str, ...] = (
    "Almacén sencillo",
    "Almacén complejo",
    "Almacén dinámico",
    "Aleatorio",
)


@dataclass
class Warehouse:
    """Representación 2D de un almacén industrial con paredes, estanterías y obstáculos."""

    rows: int
    cols: int
    grid: np.ndarray
    start: Position
    goal: Position
    scenario_name: str
    auto_block_steps: tuple[int, ...] = ()

    def in_bounds(self, pos: Position) -> bool:
        """Indica si la coordenada está dentro de los límites de la grilla."""
        row, col = pos
        return 0 <= row < self.rows and 0 <= col < self.cols

    def is_walkable(self, pos: Position) -> bool:
        """Indica si la celda está dentro de los límites y libre para transitar."""
        if not self.in_bounds(pos):
            return False
        row, col = pos
        return int(self.grid[row, col]) == CELL_EMPTY

    def add_obstacle(
        self, pos: Position, robot_pos: Position | None = None
    ) -> tuple[bool, str]:
        """Agrega un obstáculo dinámico validando límites y celdas protegidas."""
        if not self.in_bounds(pos):
            return False, f"La posición {pos} está fuera de los límites del almacén."
        if pos == self.start:
            return False, "No se puede colocar un obstáculo sobre el punto de inicio."
        if pos == self.goal:
            return False, "No se puede colocar un obstáculo sobre el punto de destino."
        if robot_pos is not None and pos == robot_pos:
            return False, "No se puede colocar un obstáculo sobre la posición actual del robot."

        cell_value = int(self.grid[pos])
        if cell_value == CELL_WALL:
            return False, "La celda seleccionada corresponde a una pared perimetral."
        if cell_value == CELL_SHELF:
            return False, "La celda seleccionada ya está ocupada por una estantería."
        if cell_value == CELL_OBSTACLE:
            return False, "Ya existe un obstáculo dinámico en la celda seleccionada."

        self.grid[pos] = CELL_OBSTACLE
        return True, f"Obstáculo dinámico añadido en {pos}."

    def remove_obstacle(self, pos: Position) -> tuple[bool, str]:
        """Elimina únicamente obstáculos dinámicos, preservando paredes y estanterías."""
        if not self.in_bounds(pos):
            return False, f"La posición {pos} está fuera de los límites del almacén."
        cell_value = int(self.grid[pos])
        if cell_value != CELL_OBSTACLE:
            return False, "Solo se pueden eliminar obstáculos dinámicos."
        self.grid[pos] = CELL_EMPTY
        return True, f"Obstáculo dinámico eliminado en {pos}."

    def clear_dynamic_obstacles(self) -> int:
        """Elimina todos los obstáculos dinámicos de la grilla y devuelve cuántos eliminó."""
        mask = self.grid == CELL_OBSTACLE
        removed = int(np.count_nonzero(mask))
        if removed > 0:
            self.grid[mask] = CELL_EMPTY
        return removed

    def set_goal(
        self, pos: Position, robot_pos: Position | None = None
    ) -> tuple[bool, str]:
        """Actualiza el punto de destino si la celda es transitable y distinta al robot."""
        if not self.in_bounds(pos):
            return False, f"El destino {pos} está fuera de los límites del almacén."
        if robot_pos is not None and pos == robot_pos:
            return False, "El destino no puede coincidir con la posición actual del robot."
        if not self.is_walkable(pos):
            return False, f"La celda {pos} no es transitable para fijarla como destino."
        self.goal = pos
        return True, f"Destino actualizado a {pos}."

    def count_dynamic_obstacles(self) -> int:
        """Cuenta el número actual de obstáculos dinámicos en la grilla."""
        return int(np.count_nonzero(self.grid == CELL_OBSTACLE))

    def count_shelves(self) -> int:
        """Cuenta el número actual de celdas de estantería en la grilla."""
        return int(np.count_nonzero(self.grid == CELL_SHELF))

    def count_total_obstacles(self) -> int:
        """Cuenta estanterías y obstáculos dinámicos (excluyendo paredes perimetrales)."""
        return self.count_shelves() + self.count_dynamic_obstacles()

    def clone(self) -> Warehouse:
        """Devuelve una copia profunda del almacén y sus metadatos."""
        return Warehouse(
            rows=self.rows,
            cols=self.cols,
            grid=self.grid.copy(),
            start=self.start,
            goal=self.goal,
            scenario_name=self.scenario_name,
            auto_block_steps=tuple(self.auto_block_steps),
        )


def _validate_dimensions(rows: int, cols: int) -> None:
    if not (MIN_GRID_SIZE <= rows <= MAX_GRID_SIZE and MIN_GRID_SIZE <= cols <= MAX_GRID_SIZE):
        raise ValueError(
            f"Las dimensiones deben estar entre {MIN_GRID_SIZE}x{MIN_GRID_SIZE} "
            f"y {MAX_GRID_SIZE}x{MAX_GRID_SIZE}; recibido {rows}x{cols}."
        )


def _create_walled_grid(rows: int, cols: int) -> np.ndarray:
    grid = np.zeros((rows, cols), dtype=int)
    grid[0, :] = CELL_WALL
    grid[-1, :] = CELL_WALL
    grid[:, 0] = CELL_WALL
    grid[:, -1] = CELL_WALL
    return grid


def _build_simple_warehouse(rows: int, cols: int) -> Warehouse:
    grid = _create_walled_grid(rows, cols)
    start: Position = (1, 1)
    goal: Position = (rows - 2, cols - 2)

    shelf_cols = [c for c in range(4, cols - 3, 5)]
    shelf_row_start = 3
    shelf_row_end = max(shelf_row_start + 1, rows - 4)
    mid_gap = rows // 2

    for col in shelf_cols:
        for row in range(shelf_row_start, shelf_row_end):
            if row in (mid_gap - 1, mid_gap):
                continue
            grid[row, col] = CELL_SHELF

    grid[start] = CELL_EMPTY
    grid[goal] = CELL_EMPTY
    return Warehouse(
        rows=rows,
        cols=cols,
        grid=grid,
        start=start,
        goal=goal,
        scenario_name="Almacén sencillo",
    )


def _build_complex_warehouse(rows: int, cols: int) -> Warehouse:
    grid = _create_walled_grid(rows, cols)
    start: Position = (1, 1)
    goal: Position = (rows - 2, cols - 2)
    protected = {start, goal}

    def row_at(frac: float) -> int:
        return max(1, min(rows - 2, 1 + round(frac * (rows - 3))))

    def col_at(frac: float) -> int:
        return max(1, min(cols - 2, 1 + round(frac * (cols - 3))))

    def hline(row: int, c_start: int, c_end: int) -> list[Position]:
        lo, hi = sorted((c_start, c_end))
        return [(row, c) for c in range(lo, hi + 1)]

    def vline(col: int, r_start: int, r_end: int) -> list[Position]:
        lo, hi = sorted((r_start, r_end))
        return [(r, col) for r in range(lo, hi + 1)]

    def place_shelf_group(cells: list[Position]) -> None:
        placed_cells: list[Position] = []
        for pos in cells:
            r, c = pos
            if (
                1 <= r < rows - 1
                and 1 <= c < cols - 1
                and pos not in protected
                and grid[r, c] == CELL_EMPTY
            ):
                grid[r, c] = CELL_SHELF
                placed_cells.append(pos)
        if placed_cells and not astar_search(grid, start, goal).found:
            for pos in placed_cells:
                grid[pos] = CELL_EMPTY

    # 1. Zona Noroeste: muro horizontal largo con paso desplazado + callejón ciego hacia el sur
    nw_row = row_at(0.12)
    nw_trap_left = col_at(0.12)
    nw_trap_right = col_at(0.30)
    nw_trap_bottom = row_at(0.36)
    place_shelf_group(hline(nw_row, 1, nw_trap_left))
    place_shelf_group(hline(nw_row, col_at(0.24), col_at(0.60)))
    place_shelf_group(
        vline(nw_trap_left, nw_row, nw_trap_bottom)
        + vline(nw_trap_right, nw_row, nw_trap_bottom)
        + hline(nw_trap_bottom, nw_trap_left, nw_trap_right)
    )

    # 2. Zona Noreste: estanterías horizontales ancladas al borde derecho y bolsillo engañoso
    ne_upper_row = row_at(0.12)
    ne_lower_row = row_at(0.30)
    place_shelf_group(hline(ne_upper_row, col_at(0.76), cols - 2))
    place_shelf_group(hline(ne_lower_row, col_at(0.53), cols - 2))

    # 3. Zona Central asimétrica: bloques en T y L de distintas longitudes con recodo trampa
    center_row = row_at(0.47)
    center_stem_col = col_at(0.53)
    center_right_cap = col_at(0.88)
    place_shelf_group(
        hline(center_row, col_at(0.36), center_right_cap)
        + vline(center_stem_col, center_row, row_at(0.71))
        + vline(center_right_cap, ne_lower_row, center_row)
    )
    center_l_col = col_at(0.71)
    center_l_row = row_at(0.65)
    place_shelf_group(
        hline(center_l_row, center_l_col, col_at(0.82))
        + vline(center_l_col, row_at(0.59), center_l_row)
    )

    # 4. Zona Suroeste: pasillos escalonados asimétricos con aberturas desplazadas
    place_shelf_group(hline(row_at(0.53), col_at(0.12), col_at(0.41)))
    place_shelf_group(hline(row_at(0.71), 1, col_at(0.30)))
    place_shelf_group(hline(row_at(0.88), col_at(0.18), col_at(0.53)))
    place_shelf_group([(row_at(0.59), col_at(0.18))])

    # 5. Zona Sureste: antecámara/barrera asimétrica que obliga a rodear por el corredor lateral
    se_wall_col = col_at(0.65)
    se_top_row = row_at(0.76)
    se_baffle_row = row_at(0.88)
    place_shelf_group(
        vline(se_wall_col, se_top_row, rows - 2)
        + hline(se_top_row, se_wall_col, col_at(0.88))
    )
    place_shelf_group(hline(se_baffle_row, col_at(0.76), cols - 2))

    grid[start] = CELL_EMPTY
    grid[goal] = CELL_EMPTY

    # Obstáculos dinámicos iniciales en cruces asimétricos seleccionados sin cerrar la ruta
    candidate_obstacles: list[Position] = [
        (row_at(0.06), col_at(0.41)),
        (row_at(0.24), col_at(0.65)),
        (row_at(0.41), col_at(0.47)),
        (row_at(0.76), col_at(0.24)),
        (row_at(0.82), col_at(0.53)),
        (row_at(0.59), col_at(0.88)),
        (row_at(0.94), col_at(0.82)),
        (row_at(0.24), col_at(0.88)),
        (row_at(0.41), col_at(0.12)),
        (row_at(0.94), col_at(0.24)),
        (row_at(0.53), col_at(0.94)),
        (row_at(0.06), col_at(0.88)),
    ]

    placed = 0
    max_initial_obstacles = max(2, (rows * cols) // 55)
    seen_candidates: set[Position] = set()
    for pos in candidate_obstacles:
        if placed >= max_initial_obstacles:
            break
        if pos in seen_candidates or pos in protected or grid[pos] != CELL_EMPTY:
            continue
        seen_candidates.add(pos)
        grid[pos] = CELL_OBSTACLE
        if astar_search(grid, start, goal).found:
            placed += 1
        else:
            grid[pos] = CELL_EMPTY

    return Warehouse(
        rows=rows,
        cols=cols,
        grid=grid,
        start=start,
        goal=goal,
        scenario_name="Almacén complejo",
    )


def _build_dynamic_warehouse(rows: int, cols: int) -> Warehouse:
    grid = _create_walled_grid(rows, cols)
    start: Position = (1, 1)
    goal: Position = (rows - 2, cols - 2)

    # Bloques modulares de estanterías rodeados de múltiples pasillos alternativos
    for row in range(3, rows - 2, 4):
        for col in range(3, cols - 2, 4):
            for dr in (0, 1):
                for dc in (0, 1):
                    r, c = row + dr, col + dc
                    if 1 <= r < rows - 1 and 1 <= c < cols - 1:
                        grid[r, c] = CELL_SHELF

    grid[start] = CELL_EMPTY
    grid[goal] = CELL_EMPTY
    return Warehouse(
        rows=rows,
        cols=cols,
        grid=grid,
        start=start,
        goal=goal,
        scenario_name="Almacén dinámico",
        auto_block_steps=(4, 10),
    )


def _build_random_warehouse(
    rows: int, cols: int, seed: int | None = None
) -> Warehouse:
    rng = random.Random(seed)
    start: Position = (1, 1)
    goal: Position = (rows - 2, cols - 2)
    protected = {start, goal}

    interior_cells = [
        (r, c)
        for r in range(1, rows - 1)
        for c in range(1, cols - 1)
        if (r, c) not in protected
    ]

    for _ in range(40):
        grid = _create_walled_grid(rows, cols)
        for r, c in interior_cells:
            roll = rng.random()
            if roll < 0.20:
                grid[r, c] = CELL_SHELF
            elif roll < 0.26:
                grid[r, c] = CELL_OBSTACLE
        if astar_search(grid, start, goal).found:
            return Warehouse(
                rows=rows,
                cols=cols,
                grid=grid,
                start=start,
                goal=goal,
                scenario_name="Aleatorio",
            )

    # Respaldo determinista si las muestras aleatorias bloquearon el paso:
    # despejar un corredor L garantizado y añadir obstáculos que preserven la ruta
    grid = _create_walled_grid(rows, cols)
    shuffled = list(interior_cells)
    rng.shuffle(shuffled)
    target_blocked = max(2, len(interior_cells) // 5)
    placed = 0
    for pos in shuffled:
        if placed >= target_blocked:
            break
        cell_type = CELL_SHELF if rng.random() < 0.75 else CELL_OBSTACLE
        grid[pos] = cell_type
        if astar_search(grid, start, goal).found:
            placed += 1
        else:
            grid[pos] = CELL_EMPTY

    return Warehouse(
        rows=rows,
        cols=cols,
        grid=grid,
        start=start,
        goal=goal,
        scenario_name="Aleatorio",
    )


def create_scenario(
    name: str,
    rows: int = 20,
    cols: int = 20,
    seed: int | None = None,
) -> Warehouse:
    """Crea un almacén predefinido o aleatorio con dimensiones configurables."""
    _validate_dimensions(rows, cols)
    if name == "Almacén sencillo":
        return _build_simple_warehouse(rows, cols)
    if name == "Almacén complejo":
        return _build_complex_warehouse(rows, cols)
    if name == "Almacén dinámico":
        return _build_dynamic_warehouse(rows, cols)
    if name == "Aleatorio":
        return _build_random_warehouse(rows, cols, seed=seed)
    raise ValueError(f"Escenario no soportado: {name!r}. Opciones válidas: {SCENARIO_NAMES}")
