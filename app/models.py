"""Data models and default configuration for Server Launcher."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import List, Optional


class ServerType(str, Enum):
    NODE = "node"
    PYTHON = "python"
    CUSTOM = "custom"


class ServerStatus(str, Enum):
    STOPPED = "stopped"
    INSTALLING = "installing"
    STARTING = "starting"
    RUNNING = "running"
    CRASHED = "crashed"


@dataclass
class ServerConfig:
    id: str
    name: str
    server_type: str  # "node", "python", "custom"
    working_dir: str
    start_command: str
    install_command: str = ""
    port: Optional[int] = None
    url: str = ""
    auto_setup_deps: bool = True

    @classmethod
    def create(
        cls,
        name: str,
        server_type: str,
        working_dir: str,
        start_command: str,
        install_command: str = "",
        port: Optional[int] = None,
        url: str = "",
        auto_setup_deps: bool = True,
    ) -> "ServerConfig":
        return cls(
            id=str(uuid.uuid4())[:8],
            name=name,
            server_type=server_type,
            working_dir=working_dir,
            start_command=start_command,
            install_command=install_command,
            port=port,
            url=url,
            auto_setup_deps=auto_setup_deps,
        )

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "ServerConfig":
        return cls(
            id=data.get("id", str(uuid.uuid4())[:8]),
            name=data["name"],
            server_type=data.get("server_type", ServerType.CUSTOM.value),
            working_dir=data["working_dir"],
            start_command=data["start_command"],
            install_command=data.get("install_command", ""),
            port=data.get("port"),
            url=data.get("url", ""),
            auto_setup_deps=data.get("auto_setup_deps", True),
        )


@dataclass
class ServerGroup:
    id: str
    name: str
    description: str = ""
    server_ids: List[str] = field(default_factory=list)
    startup_delay_ms: int = 800

    @classmethod
    def create(
        cls,
        name: str,
        description: str = "",
        server_ids: Optional[List[str]] = None,
        startup_delay_ms: int = 800,
    ) -> "ServerGroup":
        return cls(
            id=str(uuid.uuid4())[:8],
            name=name,
            description=description,
            server_ids=server_ids or [],
            startup_delay_ms=startup_delay_ms,
        )

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "ServerGroup":
        return cls(
            id=data.get("id", str(uuid.uuid4())[:8]),
            name=data["name"],
            description=data.get("description", ""),
            server_ids=list(data.get("server_ids", [])),
            startup_delay_ms=int(data.get("startup_delay_ms", 800)),
        )


@dataclass
class AppConfig:
    servers: List[ServerConfig] = field(default_factory=list)
    groups: List[ServerGroup] = field(default_factory=list)
    minimize_to_tray: bool = True
    theme: str = "slate"

    def to_dict(self) -> dict:
        return {
            "servers": [s.to_dict() for s in self.servers],
            "groups": [g.to_dict() for g in self.groups],
            "minimize_to_tray": self.minimize_to_tray,
            "theme": self.theme,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "AppConfig":
        return cls(
            servers=[ServerConfig.from_dict(s) for s in data.get("servers", [])],
            groups=[ServerGroup.from_dict(g) for g in data.get("groups", [])],
            minimize_to_tray=bool(data.get("minimize_to_tray", True)),
            theme=str(data.get("theme", "slate")),
        )


def create_default_config() -> AppConfig:
    """Create a default empty configuration with starter groups."""
    return AppConfig(servers=[], groups=[], minimize_to_tray=True)
