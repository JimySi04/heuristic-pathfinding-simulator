"""Motor de simulación paso a paso para RobotSmart AI."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from algorithms import Position, SearchResult, astar_search, dijkstra_search

from .warehouse import Warehouse

VALID_ALGORITHMS = ("A*", "Dijkstra")


class RobotStatus(str, Enum):
    """Estados operativos del robot autónomo durante la simulación."""

    IDLE = "En espera"
    CALCULATING = "Calculando ruta"
    MOVING = "En movimiento"
    OBSTACLE_DETECTED = "Obstáculo detectado"
    RECALCULATING = "Recalculando ruta"
    DELIVERED = "Entrega completada"
    NO_PATH = "Sin ruta disponible"


@dataclass
class SimulationRunRecord:
    """Registro histórico de una ejecución finalizada de la simulación."""

    run_id: int
    timestamp: str
    scenario: str
    grid_size: str
    algorithm: str
    path_length: int
    total_cost: float
    calc_time_ms: float
    nodes_explored: int
    obstacles_count: int
    recalculations: int
    moves: int
    final_status: str


class RobotSimulator:
    """Controlador de simulación paso a paso sin dependencias de interfaz."""

    def __init__(self, warehouse: Warehouse, algorithm: str = "A*") -> None:
        self.algorithm: str = "A*"
        self.set_algorithm(algorithm)
        self.initial_warehouse: Warehouse = warehouse.clone()
        self.warehouse: Warehouse = warehouse
        self.history: list[SimulationRunRecord] = []
        self._init_run_state()

    def _init_run_state(self) -> None:
        self.robot_pos: Position = self.warehouse.start
        self.status: RobotStatus = RobotStatus.IDLE
        self.is_running: bool = False
        self.is_paused: bool = False
        self.current_path: list[Position] = []
        self.path_index: int = 0
        self.explored_cells: list[Position] = []
        self.visited_trail: list[Position] = [self.warehouse.start]
        self.last_search: SearchResult | None = None
        self.total_calc_time_ms: float = 0.0
        self.total_explored: int = 0
        self.moves_count: int = 0
        self.recalculations_count: int = 0
        self.last_event: str = "Simulación lista en espera."
        self._run_recorded: bool = False
        self._triggered_auto_blocks: set[int] = set()

    def set_algorithm(self, algorithm: str) -> None:
        """Establece el algoritmo de búsqueda activo ('A*' o 'Dijkstra')."""
        if algorithm not in VALID_ALGORITHMS:
            raise ValueError(
                f"Algoritmo no válido: {algorithm!r}. Debe ser uno de {VALID_ALGORITHMS}."
            )
        self.algorithm = algorithm

    def _run_search(self, start: Position, goal: Position) -> SearchResult:
        if self.algorithm == "A*":
            return astar_search(self.warehouse.grid, start, goal)
        return dijkstra_search(self.warehouse.grid, start, goal)

    def plan_route(self, is_replan: bool = False) -> SearchResult:
        """Calcula la ruta óptima desde la posición actual del robot hasta el destino."""
        self.status = RobotStatus.RECALCULATING if is_replan else RobotStatus.CALCULATING
        result = self._run_search(self.robot_pos, self.warehouse.goal)
        self.last_search = result
        self.current_path = list(result.path)
        self.path_index = 0
        self.explored_cells = list(result.explored)
        self.total_calc_time_ms += result.execution_time_ms
        self.total_explored += result.nodes_processed
        if is_replan:
            self.recalculations_count += 1
        return result

    def _record_run(self, final_status: RobotStatus) -> None:
        if self._run_recorded:
            return
        self._run_recorded = True
        path_length = (
            self.moves_count
            if final_status == RobotStatus.DELIVERED
            else (max(0, len(self.current_path) - 1) if self.current_path else 0)
        )
        total_cost = (
            float(self.moves_count)
            if final_status == RobotStatus.DELIVERED
            else (self.last_search.cost if self.last_search else 0.0)
        )
        record = SimulationRunRecord(
            run_id=len(self.history) + 1,
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            scenario=self.warehouse.scenario_name,
            grid_size=f"{self.warehouse.rows}x{self.warehouse.cols}",
            algorithm=self.algorithm,
            path_length=path_length,
            total_cost=total_cost,
            calc_time_ms=round(self.total_calc_time_ms, 4),
            nodes_explored=self.total_explored,
            obstacles_count=self.warehouse.count_total_obstacles(),
            recalculations=self.recalculations_count,
            moves=self.moves_count,
            final_status=final_status.value,
        )
        self.history.append(record)

    def start(self) -> SearchResult:
        """Inicia la simulación planificando la ruta si es necesario."""
        if self.status == RobotStatus.DELIVERED:
            self.is_running = False
            self.is_paused = False
            self.last_event = (
                "Entrega ya completada. Reinicia para ejecutar una nueva simulación."
            )
            if self.last_search is not None:
                return self.last_search
            return SearchResult(
                algorithm=self.algorithm,
                found=True,
                path=[self.robot_pos],
                explored=[],
                cost=0.0,
                execution_time_ms=0.0,
                nodes_processed=0,
            )

        if self.robot_pos == self.warehouse.goal:
            result = self.plan_route(is_replan=False)
            self.status = RobotStatus.DELIVERED
            self.is_running = False
            self.is_paused = False
            self.last_event = "El robot ya se encuentra en el destino."
            self._record_run(RobotStatus.DELIVERED)
            return result

        need_plan = (
            not self.current_path
            or self.status in (RobotStatus.IDLE, RobotStatus.NO_PATH)
        )
        if need_plan:
            self._run_recorded = False
            result = self.plan_route(is_replan=False)
        else:
            result = self.last_search or self.plan_route(is_replan=False)

        if result.found:
            self.is_running = True
            self.is_paused = False
            self.status = RobotStatus.MOVING
            self.last_event = (
                f"Ruta planificada con {self.algorithm} ({len(result.path) - 1} pasos)."
            )
        else:
            self.is_running = False
            self.is_paused = False
            self.status = RobotStatus.NO_PATH
            self.last_event = "No existe una ruta disponible hacia el destino."
            self._record_run(RobotStatus.NO_PATH)
        return result

    def pause(self) -> None:
        """Pausa la simulación preservando la posición y métricas actuales."""
        if self.is_running and not self.is_paused:
            self.is_paused = True
            self.last_event = f"Simulación en pausa en {self.robot_pos}."

    def resume(self) -> None:
        """Reanuda la simulación pausada desde la posición actual."""
        if self.is_running and self.is_paused:
            self.is_paused = False
            self.last_event = f"Simulación reanudada desde {self.robot_pos}."

    def reset(self) -> None:
        """Restaura el almacén inicial y reinicia robot y métricas conservando el historial."""
        self.warehouse = self.initial_warehouse.clone()
        self._init_run_state()

    def load_scenario(self, warehouse: Warehouse) -> None:
        """Carga un nuevo escenario, actualiza el estado inicial y conserva el historial."""
        self.initial_warehouse = warehouse.clone()
        self.warehouse = warehouse
        self._init_run_state()
        self.last_event = f"Escenario '{warehouse.scenario_name}' cargado."

    def clear_history(self) -> None:
        """Elimina todos los registros históricos de simulaciones previas."""
        self.history.clear()

    def _remaining_path(self) -> list[Position]:
        if not self.current_path or self.path_index + 1 >= len(self.current_path):
            return []
        return self.current_path[self.path_index + 1 :]

    def step(self) -> RobotStatus:
        """Ejecuta un paso discreto de la simulación."""
        if not self.is_running or self.is_paused:
            return self.status

        if self.status == RobotStatus.OBSTACLE_DETECTED:
            result = self.plan_route(is_replan=True)
            if result.found:
                self.status = RobotStatus.MOVING
                self.last_event = (
                    f"Ruta recalculada con {self.algorithm} ({len(result.path) - 1} pasos)."
                )
            else:
                self.status = RobotStatus.NO_PATH
                self.is_running = False
                self.last_event = "No existe ruta alternativa tras el obstáculo."
                self._record_run(RobotStatus.NO_PATH)
            return self.status

        if self.robot_pos == self.warehouse.goal:
            self.status = RobotStatus.DELIVERED
            self.is_running = False
            self.last_event = "Entrega completada en el destino."
            self._record_run(RobotStatus.DELIVERED)
            return self.status

        if self.path_index + 1 >= len(self.current_path):
            self.status = RobotStatus.NO_PATH
            self.is_running = False
            self.last_event = "Ruta incompleta o sin pasos pendientes."
            self._record_run(RobotStatus.NO_PATH)
            return self.status

        remaining = self._remaining_path()
        if (
            self.warehouse.auto_block_steps
            and self.moves_count in self.warehouse.auto_block_steps
            and self.moves_count not in self._triggered_auto_blocks
            and len(remaining) >= 3
        ):
            self._triggered_auto_blocks.add(self.moves_count)
            blocked, _, blocked_pos = self.block_current_path(offset=1)
            if blocked:
                self.last_event = (
                    f"Obstáculo automático detectado en {blocked_pos} "
                    f"(movimiento {self.moves_count})."
                )
                return self.status

        next_pos = remaining[0]
        if not self.warehouse.is_walkable(next_pos) or any(
            not self.warehouse.is_walkable(cell) for cell in remaining
        ):
            self.status = RobotStatus.OBSTACLE_DETECTED
            self.last_event = f"Obstáculo detectado sobre la ruta en dirección a {next_pos}."
            return self.status

        self.robot_pos = next_pos
        self.path_index += 1
        self.moves_count += 1
        self.visited_trail.append(next_pos)

        if self.robot_pos == self.warehouse.goal:
            self.status = RobotStatus.DELIVERED
            self.is_running = False
            self.last_event = f"Entrega completada en {self.moves_count} movimientos."
            self._record_run(RobotStatus.DELIVERED)
        else:
            self.status = RobotStatus.MOVING
            self.last_event = f"Robot avanzó a {next_pos}."
        return self.status

    def add_obstacle(self, pos: Position) -> tuple[bool, str]:
        """Añade un obstáculo dinámico y reacciona si afecta la ruta activa."""
        ok, msg = self.warehouse.add_obstacle(pos, robot_pos=self.robot_pos)
        if not ok:
            self.last_event = msg
            return False, msg

        if pos in self._remaining_path():
            if self.is_running:
                self.status = RobotStatus.OBSTACLE_DETECTED
                self.last_event = f"Obstáculo detectado en la ruta activa en {pos}."
            else:
                self.current_path = []
                self.path_index = 0
                self.last_event = f"Obstáculo añadido en {pos}; ruta previa invalidada."
        else:
            self.last_event = msg
        return True, msg

    def remove_obstacle(self, pos: Position) -> tuple[bool, str]:
        """Elimina un obstáculo dinámico de la grilla."""
        ok, msg = self.warehouse.remove_obstacle(pos)
        self.last_event = msg
        return ok, msg

    def clear_dynamic_obstacles(self) -> int:
        """Elimina todos los obstáculos dinámicos del almacén."""
        removed = self.warehouse.clear_dynamic_obstacles()
        self.last_event = f"Se eliminaron {removed} obstáculos dinámicos."
        return removed

    def block_current_path(self, offset: int = 1) -> tuple[bool, str, Position | None]:
        """Coloca un obstáculo dinámico 1 o 2 pasos delante del robot sobre la ruta actual."""
        remaining = self._remaining_path()
        if not remaining:
            msg = "No hay una ruta activa por delante del robot para bloquear."
            self.last_event = msg
            return False, msg, None

        preferred_indices = [max(0, offset - 1), max(0, offset)]
        candidate_indices: list[int] = []
        for idx in preferred_indices:
            if 0 <= idx < len(remaining) and idx not in candidate_indices:
                candidate_indices.append(idx)
        for idx in range(len(remaining)):
            if idx not in candidate_indices:
                candidate_indices.append(idx)

        for idx in candidate_indices:
            candidate = remaining[idx]
            if candidate in (self.robot_pos, self.warehouse.start, self.warehouse.goal):
                continue
            ok, msg = self.add_obstacle(candidate)
            if ok:
                return True, msg, candidate

        msg = "No se encontró una celda libre en la ruta actual para colocar un obstáculo."
        self.last_event = msg
        return False, msg, None

    def change_goal(self, new_goal: Position) -> tuple[bool, str]:
        """Actualiza el destino y replanifica desde la posición actual si hay ruta o simulación activa."""
        ok, msg = self.warehouse.set_goal(new_goal, robot_pos=self.robot_pos)
        if not ok:
            self.last_event = msg
            return False, msg

        should_replan = bool(self.current_path) or self.is_running or self.status in (
            RobotStatus.MOVING,
            RobotStatus.OBSTACLE_DETECTED,
            RobotStatus.NO_PATH,
            RobotStatus.DELIVERED,
        )
        if should_replan:
            is_replan = bool(self.current_path) or self.is_running
            self._run_recorded = False
            result = self.plan_route(is_replan=is_replan)
            if result.found:
                self.status = RobotStatus.MOVING if self.is_running else RobotStatus.IDLE
                self.last_event = (
                    f"Destino actualizado a {new_goal}; nueva ruta de "
                    f"{len(result.path) - 1} pasos."
                )
            else:
                self.status = RobotStatus.NO_PATH
                self.is_running = False
                self.last_event = (
                    f"Destino actualizado a {new_goal}, pero no existe ruta disponible."
                )
                self._record_run(RobotStatus.NO_PATH)
        else:
            self.last_event = msg
        return True, msg

    def compare_algorithms(
        self, from_current_pos: bool = False
    ) -> dict[str, SearchResult]:
        """Ejecuta A* y Dijkstra sobre la grilla actual sin mutar el estado de la simulación."""
        origin = self.robot_pos if from_current_pos else self.warehouse.start
        goal = self.warehouse.goal
        grid = self.warehouse.grid
        return {
            "A*": astar_search(grid, origin, goal),
            "Dijkstra": dijkstra_search(grid, origin, goal),
        }

    def get_metrics(self) -> dict[str, object]:
        """Devuelve un diccionario con todas las métricas actuales para el panel de monitoreo."""
        route_distance = max(0, len(self.current_path) - 1) if self.current_path else 0
        return {
            "robot_pos": self.robot_pos,
            "goal_pos": self.warehouse.goal,
            "route_distance": route_distance,
            "distance_traveled": self.moves_count,
            "explored_count": self.total_explored,
            "dynamic_obstacles": self.warehouse.count_dynamic_obstacles(),
            "total_obstacles": self.warehouse.count_total_obstacles(),
            "calc_time_ms": round(self.total_calc_time_ms, 4),
            "moves_count": self.moves_count,
            "recalculations_count": self.recalculations_count,
            "status": self.status.value,
            "algorithm": self.algorithm,
            "last_event": self.last_event,
        }
