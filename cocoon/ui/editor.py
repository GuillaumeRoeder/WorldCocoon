"""Éditeur WYSIWYG central (QTextEdit) : conversion live --- → — (tiret cadratin), sons de machine à écrire, compteurs."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeyEvent, QTextCursor
from PySide6.QtWidgets import QTextEdit

from ..core.sound import typewriter

EM_DASH = "—"


class Editor(QTextEdit):
    """QTextEdit enrichi pour l'écriture longue : raccourci typographique et retour sonore optionnel."""

    def __init__(self, parent=None):
        """Configure l'éditeur en rich text accepté."""
        super().__init__(parent)
        self.setAcceptRichText(True)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        """Gère la frappe : remplace --- par — (tiret cadratin) et joue éventuellement un son de machine à écrire."""
        if event.text() == "-":
            cursor = self.textCursor()
            pos = cursor.positionInBlock()
            block_text = cursor.block().text()
            if pos >= 2 and block_text[pos - 2:pos] == "--":
                cursor.movePosition(QTextCursor.MoveOperation.Left, QTextCursor.MoveMode.KeepAnchor, 2)
                cursor.insertText(EM_DASH)
                self.setTextCursor(cursor)
                self._play_key(event)
                return
        super().keyPressEvent(event)
        self._play_key(event)

    def _play_key(self, event: QKeyEvent) -> None:
        """Joue le son correspondant à la touche (retour chariot / espace / touche ordinaire) si les sons sont activés."""
        text = event.text()
        if not text:
            return
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            kind = "return"
        elif text == " ":
            kind = "space"
        else:
            kind = "key"
        typewriter().play(kind)

    def word_count(self) -> int:
        """Nombre de mots du document courant."""
        return len(self.toPlainText().split())

    def char_count(self) -> int:
        """Nombre de caractères du document courant."""
        return len(self.toPlainText())
