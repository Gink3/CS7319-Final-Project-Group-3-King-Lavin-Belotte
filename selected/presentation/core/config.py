from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional

# Look for config.json in the implementation folder first, then root
# Path: <impl_folder>/presentation/core/config.py -> <impl_folder>/
_impl_dir = Path(__file__).parent.parent.parent
DEFAULT_CONFIG_PATH = _impl_dir / "config.json"
if not DEFAULT_CONFIG_PATH.exists():
    # Fallback to root directory (one level up from implementation folder)
    DEFAULT_CONFIG_PATH = _impl_dir.parent / "config.json"


@dataclass(slots=True)
class AppConfig:
    """Runtime configuration for the presentation layer."""

    app_name: str = "Warehouse Inventory System"
    logic_service_base_url: Optional[str] = None
    request_timeout_seconds: float = 10.0
    feature_toggles: Dict[str, bool] = field(default_factory=dict)

    @classmethod
    def load(cls, path: Optional[Path] = None) -> "AppConfig":
        if path is None:
            # Try implementation folder first, then root
            _impl_dir = Path(__file__).parent.parent.parent
            impl_config = _impl_dir / "config.json"
            root_config = _impl_dir.parent / "config.json"
            path = impl_config if impl_config.exists() else root_config
        
        if not path.exists():
            return cls()

        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid configuration file at {path}") from exc

        return cls(
            app_name=data.get("app_name", cls.app_name),
            logic_service_base_url=data.get("logic_service_base_url"),
            request_timeout_seconds=data.get("request_timeout_seconds", cls.request_timeout_seconds),
            feature_toggles=data.get("feature_toggles", {}),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "app_name": self.app_name,
            "logic_service_base_url": self.logic_service_base_url,
            "request_timeout_seconds": self.request_timeout_seconds,
            "feature_toggles": self.feature_toggles,
        }

