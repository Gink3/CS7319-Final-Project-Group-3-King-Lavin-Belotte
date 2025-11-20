from __future__ import annotations

from dataclasses import dataclass

from .config import AppConfig
from ..logic_interface.interfaces import ILogicInterfaceServices


@dataclass(slots=True)
class AppContext:
    """Container for dependencies shared across the UI."""

    config: AppConfig
    services: ILogicInterfaceServices

