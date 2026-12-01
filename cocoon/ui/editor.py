"""Éditeur WYSIWYG central (QTextEdit) : conversion live --- → — (tiret cadratin), sons de machine à écrire, compteurs,
et option « Entrée = nouveau paragraphe avec tabulation » (retrait de première ligne façon manuscrit)."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeyEvent, QTextCursor
from PySide6.QtWidgets import QTextEdit

from ..core.sound import typewriter

EM_DASH = "—"


class Editor(QTextEdit):
    """QTextEdit enrichi pour l'écriture longue : raccourci typographique, retour sonore optionnel, retrait tab à l'Entrée."""

    def __init__(self, parent=None):
        """Configure l'éditeur en rich text accepté, avec retrait-tab à l'Entrée activé par défaut."""
        super().__init__(parent)
        self.setAcceptRichText(True)
        self._enter_indent = True

    def set_enter_indent(self, enabled: bool) -> None:
        """Active/désactive l'insertion d'une tabulation en début de nouveau paragraphe à chaque Entrée."""
        self._enter_indent = bool(enabled)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        """Gère la frappe : remplace --- par — (tiret cadratin), insère une tab en début de paragraphe sur Entrée, joue un son éventuel."""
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
        is_return = event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
        super().keyPressEvent(event)
        if is_return and self._enter_indent and self.isEnabled():
            cursor = self.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
            cursor.insertText("\t")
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
