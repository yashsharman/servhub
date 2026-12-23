"""JSON configuration persistence and import/export helpers."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Optional

from app.models import AppConfig, create_default_config


class ConfigManager:
    def __init__(self, config_path: Optional[Path] = None) -> None:
        if config_path is None:
            if getattr(sys, "frozen", False):
                base_dir = Path(sys.executable).resolve().parent
            else:
                base_dir = Path(__file__).resolve().parent.parent
            config_path = base_dir / "servers_config.json"
        self.config_path = config_path
        self.config: AppConfig = self.load()

    def load(self) -> AppConfig:
        if not self.config_path.exists():
            cfg = create_default_config()
            self.save(cfg)
            return cfg
        try:
            raw = json.loads(self.config_path.read_text(encoding="utf-8"))
            return AppConfig.from_dict(raw)
        except Exception:
            cfg = create_default_config()
            self.save(cfg)
            return cfg

    def save(self, config: Optional[AppConfig] = None) -> None:
        if config is not None:
            self.config = config
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self.config_path.write_text(
            json.dumps(self.config.to_dict(), indent=2),
            encoding="utf-8",
        )

    def export_to(self, target_path: Path) -> None:
        target_path.write_text(
            json.dumps(self.config.to_dict(), indent=2),
            encoding="utf-8",
        )

    def import_from(self, source_path: Path) -> AppConfig:
        raw = json.loads(source_path.read_text(encoding="utf-8"))
        cfg = AppConfig.from_dict(raw)
        self.save(cfg)
        return cfg
