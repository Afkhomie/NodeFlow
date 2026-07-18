"""QApplication bootstrap and styling."""

from __future__ import annotations

import sys

from PyQt6.QtWidgets import QApplication

from nodeflow.main_window import MainWindow


def run() -> int:
    app = QApplication(sys.argv)
    # Note: Stylesheet is now applied directly in MainWindow.__init__
    # using the lightweight NodeFlowStyles class for performance on low-end hardware.
    win = MainWindow()
    win.show()
    return app.exec()
