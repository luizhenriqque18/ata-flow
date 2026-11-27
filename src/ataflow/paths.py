"""Localização estável dos arquivos locais, independente do diretório do terminal."""

from __future__ import annotations

import os
from pathlib import Path


def application_home() -> Path:
    if configured := os.environ.get("ATAFLOW_HOME"):
        return Path(configured).expanduser().resolve()
    checkout = Path(__file__).resolve().parents[2]
    if (checkout / "pyproject.toml").is_file() and (checkout / "src" / "ataflow").is_dir():
        return checkout
    return Path(os.environ.get("LOCALAPPDATA", Path.home() / ".local" / "share")) / "AtaFlow"


PROJECT_DIR = application_home()
DATA_DIR = PROJECT_DIR / "var"
TRANSCRIPTS_DIR = DATA_DIR / "transcricoes"
LOG_FILE = DATA_DIR / "logs" / "transcriber.log"
MODEL_PREFERENCES = DATA_DIR / "model_preferences.json"
MCP_PREFERENCES = DATA_DIR / "mcp_preferences.json"
TRAY_LOG = DATA_DIR / "logs" / "tray.log"
TRAY_LOCK = DATA_DIR / ".tray.lock"
SOURCE_ICON = Path(__file__).resolve().parents[2] / "assets" / "icone.ico"
