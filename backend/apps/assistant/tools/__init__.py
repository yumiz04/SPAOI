"""Herramientas autorizadas del agente (sólo lectura, sobre selectores de dominio)."""

from .registry import TOOLS, TOOLS_BY_NAME, build_tools, run_tool
from .result import ToolResult

__all__ = ["TOOLS", "TOOLS_BY_NAME", "ToolResult", "build_tools", "run_tool"]
