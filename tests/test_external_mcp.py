"""A interface aberta pela bandeja não assume o servidor HTTP."""

from argparse import Namespace

import pytest
from textual.widgets import Static

from agy_tui.mcp_manager import MCPManagerScreen
from ataflow import cli


@pytest.mark.asyncio
async def test_external_interface_does_not_start_or_stop_http(mocker):
    factory = mocker.patch.object(cli, "MCPHTTPService")
    factory.return_value.apply = mocker.AsyncMock()
    factory.return_value.stop = mocker.AsyncMock()
    app = cli.AtaFlowApp(Namespace(external_mcp=True), {})

    async with app.run_test(size=(100, 40)) as pilot:
        await pilot.pause()
        assert app.mcp_http_service is None
        app.push_screen(MCPManagerScreen())
        await pilot.pause()
        status = str(app.screen.query_one("#mcp-network-status", Static).render())
        assert "gerenciado pela bandeja" in status

    factory.assert_not_called()


def test_external_mcp_argument_is_explicit(monkeypatch):
    monkeypatch.setattr("sys.argv", ["ataflow", "--external-mcp"])
    assert cli.parse_args().external_mcp
