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
        self._autocompleter = None

    def set_enter_indent(self, enabled: bool) -> None:
        """Active/désactive l'insertion d'une tabulation en début de nouveau paragraphe à chaque Entrée."""
        self._enter_indent = bool(enabled)

    def set_autocompleter(self, completer) -> None:
        """Attache un WordAutocompleter (popup de suggestions de mots) à l'éditeur."""
        self._autocompleter = completer

    def insertFromMimeData(self, source) -> None:
        """Colle en nettoyant le texte brut selon les réglages (retrait tab, lignes vides collapsées)."""
        if source.hasText():
            from ..core.manuscript import clean_text_for_editor
            self.insertPlainText(clean_text_for_editor(source.text(), self._enter_indent))
            return
        super().insertFromMimeData(source)

    def clean_document(self) -> None:
        """Nettoie tout le document selon les réglages de l'éditeur (tabulation de retrait, lignes vides)."""
        from ..core.manuscript import clean_text_for_editor
        self.setPlainText(clean_text_for_editor(self.toPlainText(), self._enter_indent))

    def keyPressEvent(self, event: QKeyEvent) -> None:
        """Gère la frappe : popup de complétion (↑/↓/Entrée/Échap), --- → — (tiret cadratin), tab en début de paragraphe sur Entrée, son éventuel."""
        if self._autocompleter is not None and self._autocompleter.handle_key(event):
            return
        if event.text() == "-":
            cursor = self.textCursor()
            pos = cursor.positionInBlock()
            block_text = cursor.block().text()
            if pos >= 2 and block_text[pos - 2:pos] == "--":
                cursor.movePosition(QTextCursor.MoveOperation.Left, QTextCursor.MoveMode.KeepAnchor, 2)
                cursor.insertText(EM_DASH)
                self.setTextCursor(cursor)
                if self._autocompleter is not None:
                    self._autocompleter.update()
                self._play_key(event)
                return
        is_return = event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
        dialogue_before = is_return and self.textCursor().block().text().lstrip().startswith(EM_DASH)
        super().keyPressEvent(event)
        if is_return and self.isEnabled():
            cursor = self.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
            if dialogue_before:
                if self._enter_indent:
                    cursor.insertText("\t")
                cursor.insertText(EM_DASH + " ")
            elif self._enter_indent:
                cursor.insertText("\t")
        if self._autocompleter is not None:
            # popup uniquement en cours de frappe (texte tapé) ; sinon (flèches, Échap…) on le masque
            if event.text():
                self._autocompleter.update()
            else:
                self._autocompleter.hide()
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
