"""Entrada da bandeja: MCP persistente e interface aberta sob demanda."""

from __future__ import annotations

import argparse
import logging
import os
from importlib.resources import files

logger = logging.getLogger(__name__)


def create_image():
    from PIL import Image

    from ataflow.paths import SOURCE_ICON

    resource = files("ataflow.desktop").joinpath("icone.ico")
    if resource.is_file():
        with resource.open("rb") as stream, Image.open(stream) as image:
            return image.convert("RGBA")
    with Image.open(SOURCE_ICON) as image:
        return image.convert("RGBA")


def create_menu(controller):
    import pystray

    from ataflow.paths import TRAY_LOG

    def open_interface(icon, item):
        try:
            if not controller.open_interface():
                icon.notify("A interface do AtaFlow já está aberta.")
        except OSError:
            logger.exception("Não foi possível abrir a interface.")
            icon.notify("Não foi possível abrir o AtaFlow. Consulte o log da bandeja.")

    def open_logs(icon, item):
        try:
            TRAY_LOG.parent.mkdir(parents=True, exist_ok=True)
            TRAY_LOG.touch(exist_ok=True)
            os.startfile(TRAY_LOG)
        except OSError:
            logger.exception("Não foi possível abrir o log da bandeja.")
            icon.notify("Não foi possível abrir o log da bandeja.")

    def quit_tray(icon, item):
        controller.on_change = None
        icon.stop()

    return pystray.Menu(
        pystray.MenuItem("Abrir AtaFlow", open_interface, default=True),
        pystray.MenuItem(lambda item: controller.status, None, enabled=False),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Abrir log da bandeja", open_logs),
        pystray.MenuItem("Sair da bandeja (parar MCP)", quit_tray),
    )


def run() -> None:
    parser = argparse.ArgumentParser(
        description="AtaFlow - Bandeja com MCP e interface sob demanda"
    )
    parser.parse_args()
    if os.name != "nt":
        parser.error("A bandeja do AtaFlow requer Windows.")

    from logging.handlers import RotatingFileHandler

    import pystray

    from ataflow.desktop.controller import TrayController
    from ataflow.desktop.instance import TrayInstance
    from ataflow.paths import TRAY_LOCK, TRAY_LOG
    from ataflow.storage import ensure_data_layout

    ensure_data_layout()
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[
            RotatingFileHandler(TRAY_LOG, maxBytes=1_000_000, backupCount=2, encoding="utf-8")
        ],
    )
    with TrayInstance(TRAY_LOCK) as acquired:
        if not acquired:
            logger.info("Já existe uma bandeja nesta pasta de dados.")
            return
        controller = TrayController()
        icon = pystray.Icon("AtaFlow", create_image(), "AtaFlow", create_menu(controller))
        controller.on_change = icon.update_menu

        def setup(icon):
            icon.visible = True
            controller.start()

        try:
            icon.run(setup=setup)
        finally:
            controller.on_change = None
            controller.stop()


if __name__ == "__main__":
    run()
