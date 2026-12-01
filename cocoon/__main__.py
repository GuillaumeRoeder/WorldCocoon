"""Point d'entrée : python -m cocoon (crée la QApplication et affiche la fenêtre principale)."""

import sys

from PySide6.QtWidgets import QApplication

from .ui.main_window import MainWindow


def main() -> None:
    """Lance l'application Cocoon (fenêtre principale plein écran gérée par MainWindow)."""
    app = QApplication(sys.argv)
    app.setApplicationName("Cocoon")
    app.setOrganizationName("WorldCocoon")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
