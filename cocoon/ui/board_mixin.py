"""Mixin board de la fenêtre principale (v1.7) : ouverture du board visuel du projet (bouton coin droit)."""

from .board_dialog import BoardDialog


class BoardMixin:
    """Méthode d'ouverture du board de MainWindow."""

    def _open_board(self) -> None:
        """Ouvre le board visuel du projet (bouton 🗺 en haut à droite) dans une fenêtre dédiée non modale."""
        if self.project is None:
            return
        if self._board_dialog is not None and self._board_dialog.isVisible():
            self._board_dialog.raise_()
            self._board_dialog.activateWindow()
            return
        dialog = BoardDialog(self.project, self)
        dialog.changed.connect(self._touch)
        dialog.destroyed.connect(lambda: setattr(self, "_board_dialog", None))
        self._board_dialog = dialog
        dialog.show()
