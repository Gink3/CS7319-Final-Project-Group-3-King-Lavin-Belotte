from __future__ import annotations

import logging
import sys
from dataclasses import dataclass, field
from typing import Optional

from PySide6 import QtWidgets

from .core.app_context import AppContext
from .core.config import AppConfig
from .logic_interface.factory import create_services
from .logic_interface.interfaces import ILogicInterfaceServices
from .widgets.main_window import MainWindow

LOG = logging.getLogger(__name__)


@dataclass(slots=True)
class App:
    """Bootstrap class responsible for wiring dependencies and launching the UI.
    
    This class uses dependency injection to wire Logic Interface services
    into the Presentation Layer via in-process procedure calls (no HTTP).
    """

    argv: Optional[list[str]] = None
    config: Optional[AppConfig] = None
    use_mock_backend: bool = False  # Set to True to use mock data instead of real BL
    qapp: QtWidgets.QApplication | None = field(init=False, default=None)
    _context: AppContext | None = field(init=False, default=None)

    def __post_init__(self) -> None:
        if self.argv is None:
            self.argv = sys.argv
        if self.config is None:
            self.config = AppConfig.load()

        self.qapp = QtWidgets.QApplication(self.argv)
        self.qapp.setApplicationName(self.config.app_name)

        # Create services - either real or mock
        services = self._create_services()

        self._context = AppContext(
            config=self.config,
            services=services,
        )

    def _create_services(self) -> ILogicInterfaceServices:
        """Create Logic Interface services using dependency injection.
        
        Returns either:
        - Real services: For in-process calls to Business Logic Layer via API calls
        - Mock services: For development/demo with mock data
        """
        if self.use_mock_backend:
            LOG.info("Using mock services for development/demo")
            # TODO: Create proper mock service implementations
            # For now, create real services with a dummy config
            from .logic_interface.config import LogicInterfaceConfig
            from .logic_interface.services import LogicInterfaceServices
            
            mock_config = LogicInterfaceConfig(
                business_logic_api_url="http://localhost:9000",
                request_timeout=10.0,
            )
            return LogicInterfaceServices(mock_config)
        else:
            LOG.info("Using real Logic Interface services (in-process calls to Business Logic Layer via API)")
            return create_services()

    def run(self) -> int:
        """Instantiate the main window and start the Qt event loop."""
        assert self._context is not None
        assert self.qapp is not None
        
        window = MainWindow(context=self._context)
        window.show()
        return self.qapp.exec()

