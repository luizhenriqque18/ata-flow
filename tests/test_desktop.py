"""Bandeja independente da interface, com MCP e dados sintéticos."""

import asyncio
import os
import socket
import subprocess
import sys
from dataclasses import replace
from unittest.mock import Mock

import httpx
import pytest

from ataflow.mcp.network import MCPHTTPService
from ataflow.mcp.settings import MCPSettings, MCPSettingsStore


def test_only_one_tray_per_data_directory(tmp_path):
    from ataflow.desktop.instance import TrayInstance

    path = tmp_path / "tray.lock"
    with TrayInstance(path) as first:
        assert first
        with TrayInstance(path) as second:
            assert not second
    with TrayInstance(path) as again:
        assert again


def test_open_interface_uses_console_python_and_preserves_data_home(tmp_path, monkeypatch, mocker):
    from ataflow.desktop import controller

    monkeypatch.setattr(controller, "PROJECT_DIR", tmp_path)
    monkeypatch.setattr(controller.sys, "executable", str(tmp_path / "pythonw.exe"))
    spawn = mocker.patch.object(controller.subprocess, "Popen")
    spawn.return_value.poll.return_value = None
    runtime = controller.TrayController(service=Mock())

    assert runtime.open_interface()
    assert not runtime.open_interface()
    assert spawn.call_args.args[0] == [
        str(tmp_path / "python.exe"),
        "-m",
        "ataflow",
        "--external-mcp",
    ]
    assert spawn.call_args.kwargs["creationflags"] == getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
    assert spawn.call_args.kwargs["env"]["ATAFLOW_HOME"] == str(tmp_path)
    assert spawn.call_args.kwargs["cwd"] == tmp_path
    spawn.assert_called_once()

    spawn.return_value.poll.return_value = 0
    assert runtime.open_interface()
    runtime.stop()
    spawn.return_value.terminate.assert_not_called()
    spawn.return_value.kill.assert_not_called()


def test_failed_interface_start_can_be_retried(mocker):
    from ataflow.desktop.controller import TrayController

    spawn = mocker.patch(
        "ataflow.desktop.controller.subprocess.Popen", side_effect=OSError("blocked")
    )
    runtime = TrayController(service=Mock())
    with pytest.raises(OSError, match="blocked"):
        runtime.open_interface()
    assert not runtime.interface_running
    spawn.side_effect = None
    spawn.return_value.poll.return_value = None
    assert runtime.open_interface()


@pytest.mark.asyncio
@pytest.mark.parametrize("menu_failure", [False, True])
async def test_tray_http_survives_interface_exit_and_applies_preferences(
    tmp_path, mocker, menu_failure
):
    from ataflow.desktop.controller import TrayController

    (tmp_path / "summaries").mkdir()
    (tmp_path / "summaries" / "sintetico-resumo.md").write_text("Ata sintética", encoding="utf-8")
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    store = MCPSettingsStore(tmp_path / "prefs.json")
    settings = MCPSettings(
        enabled=True,
        network_enabled=True,
        summaries_dir="summaries",
        http_host="127.0.0.1",
        http_public_host="127.0.0.1",
        http_port=port,
        http_token="synthetic-tray-token-not-a-real-secret-123",
    )
    store.save(settings)
    service = MCPHTTPService(store)
    runtime = TrayController(service, poll_interval=0.03)
    if menu_failure:
        runtime.on_change = Mock(side_effect=OSError("menu temporarily unavailable"))
    spawn = mocker.patch("ataflow.desktop.controller.subprocess.Popen")
    spawn.return_value.poll.return_value = None

    async def wait_until(predicate):
        for _ in range(200):
            if predicate():
                return
            await asyncio.sleep(0.03)
        pytest.fail(f"Estado esperado não chegou: {runtime.status}")

    runtime.start()
    try:
        await wait_until(lambda: service.running)
        original_thread = runtime.thread
        runtime.start()
        assert runtime.thread is original_thread
        runtime.open_interface()
        spawn.return_value.poll.return_value = 0
        assert not runtime.interface_running
        assert service.running
        async with httpx.AsyncClient(timeout=3, trust_env=False) as client:
            assert (await client.get(settings.http_url())).status_code == 401
            response = await client.post(
                settings.http_url(),
                headers={
                    "Authorization": f"Bearer {settings.http_token}",
                    "Accept": "application/json, text/event-stream",
                },
                json={
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2025-03-26",
                        "capabilities": {},
                        "clientInfo": {"name": "tray-test", "version": "1"},
                    },
                },
            )
            assert response.status_code == 200
            assert response.json()["result"]["serverInfo"]["name"] == "AtaFlow"
        store.save(replace(settings, network_enabled=False))
        await wait_until(lambda: not service.running)
        store.save(settings)
        await wait_until(lambda: service.running)
    finally:
        await asyncio.to_thread(runtime.stop)
    assert not service.running
    assert not runtime.thread.is_alive()
    spawn.return_value.terminate.assert_not_called()


def test_tray_help_has_no_hardware_or_data_side_effects(tmp_path):
    result = subprocess.run(
        [sys.executable, "-m", "ataflow.desktop.tray", "--help"],
        cwd=tmp_path,
        env={**os.environ, "ATAFLOW_HOME": str(tmp_path)},
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert result.returncode == 0, result.stderr
    assert "AtaFlow" in result.stdout
    assert not (tmp_path / "var").exists()


@pytest.mark.asyncio
async def test_tray_respects_disabled_preferences_without_enabling_access(tmp_path):
    from ataflow.desktop.controller import TrayController

    store = MCPSettingsStore(tmp_path / "prefs.json")
    service = MCPHTTPService(store)
    runtime = TrayController(service, poll_interval=0.01)
    runtime.start()
    try:
        for _ in range(100):
            if "desativado" in runtime.status:
                break
            await asyncio.sleep(0.01)
        assert runtime.status == "MCP HTTP: desativado"
        assert not service.running
        assert not store.path.exists()
    finally:
        await asyncio.to_thread(runtime.stop)


def test_tray_starts_only_mcp_and_stops_it_when_native_loop_fails(monkeypatch, mocker):
    from ataflow.desktop import controller, tray

    monkeypatch.setattr(sys, "argv", ["ataflow-tray"])
    runtime = mocker.patch.object(controller, "TrayController").return_value
    icon = mocker.patch("pystray.Icon").return_value
    mocker.patch.object(tray, "create_image")
    mocker.patch.object(tray, "create_menu")
    mocker.patch.object(tray.logging, "basicConfig")
    mocker.patch("logging.handlers.RotatingFileHandler")

    def native_loop(setup):
        setup(icon)
        raise RuntimeError("native loop stopped")

    icon.run.side_effect = native_loop
    with pytest.raises(RuntimeError, match="native loop stopped"):
        tray.run()

    runtime.start.assert_called_once()
    runtime.open_interface.assert_not_called()
    runtime.stop.assert_called_once()
