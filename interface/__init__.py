"""Componentes de interfaz y visualización para RobotSmart AI."""

from .warehouse_view import (
    PALETTE,
    build_live_metrics_figure,
    build_warehouse_figure,
    render_live_metrics,
    render_status_header,
)

__all__ = [
    "PALETTE",
    "build_warehouse_figure",
    "build_live_metrics_figure",
    "render_status_header",
    "render_live_metrics",
]
