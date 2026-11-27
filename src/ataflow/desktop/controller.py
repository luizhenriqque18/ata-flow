"""Ciclo de vida MCP e abertura da TUI sem carregar áudio na bandeja."""

from __future__ import annotations

import asyncio
import logging
import os
import subprocess
import sys
import threading
from collections.abc import Callable
from pathlib import Path

from ataflow.mcp.network import MCPHTTPService
from ataflow.paths import PROJECT_DIR

logger = logging.getLogger(__name__)


class TrayController:
    def __init__(
        self, service: MCPHTTPService | None = None, *, poll_interval: float = 1.0
    ) -> None:
        self.service = service if service is not None else MCPHTTPService()
        self.poll_interval = poll_interval
        self.thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._interface: subprocess.Popen | None = None
        self._interface_lock = threading.Lock()
        self.status = "MCP HTTP: iniciando"
        self.last_error: str | None = None
        self.on_change: Callable[[], None] | None = None

    @property
    def interface_running(self) -> bool:
        return self._interface is not None and self._interface.poll() is None

    def open_interface(self) -> bool:
        with self._interface_lock:
            if self.interface_running:
                return False
            python = Path(sys.executable)
            if python.name.lower() == "pythonw.exe":
                python = python.with_name("python.exe")
            env = os.environ.copy()
            env["ATAFLOW_HOME"] = str(PROJECT_DIR)
            env["PYTHONIOENCODING"] = "utf-8"
            self._interface = subprocess.Popen(
                [str(python), "-m", "ataflow", "--external-mcp"],
                cwd=PROJECT_DIR,
                env=env,
                creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0),
            )
            return True

    def start(self) -> None:
        if self.thread is not None and self.thread.is_alive():
            return
        self._stop.clear()
        self.thread = threading.Thread(target=self._run, name="ataflow-mcp-http", daemon=True)
        self.thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self.thread is not None:
            self.thread.join(timeout=10)
            if self.thread.is_alive():
                raise TimeoutError("O servidor MCP não concluiu o encerramento.")
        # A TUI é independente: nunca interromper uma gravação com terminate/kill.

    def _run(self) -> None:
        try:
            asyncio.run(self._serve())
        except Exception:
            logger.exception("O controlador MCP da bandeja encerrou com erro.")
            self._set_status("MCP HTTP: erro")

    async def _serve(self) -> None:
        try:
            while not self._stop.is_set():
                try:
                    await self.service.apply()
                except (ValueError, OSError) as exc:
                    message = str(exc)
                    if message != self.last_error:
                        logger.error("MCP HTTP indisponível: %s", message)
                    self.last_error = message
                    self._set_status("MCP HTTP: indisponível (consulte o log)")
                else:
                    self.last_error = None
                    self._set_status(
                        "MCP HTTP: ativo" if self.service.running else "MCP HTTP: desativado"
                    )
                await asyncio.sleep(self.poll_interval)
        finally:
            await self.service.stop()
            self._set_status("MCP HTTP: parado")

    def _set_status(self, status: str) -> None:
        if status != self.status:
            self.status = status
            callback = self.on_change
            if callback is not None:
                try:
                    callback()
                except Exception:
                    logger.exception("Não foi possível atualizar o menu da bandeja.")
