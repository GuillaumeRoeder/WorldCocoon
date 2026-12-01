"""Soulignement ondulé rouge des mots fautifs dans l'éditeur (QSyntaxHighlighter piloté par core/spell.SpellChecker)."""

from PySide6.QtGui import QColor, QSyntaxHighlighter, QTextCharFormat

from ..core.spell import split_words


class SpellHighlighter(QSyntaxHighlighter):
    """Applique un souligné ondulé rouge à chaque mot du bloc que le SpellChecker ne connaît pas."""

    def __init__(self, document, checker_getter):
        """Attache le highlighter au document ; `checker_getter` est un callable retournant le SpellChecker courant (ou None si désactivé)."""
        super().__init__(document)
        self._checker_getter = checker_getter

    def highlightBlock(self, text: str) -> None:
        """Recalcule les formats du bloc courant : chaque mot inconnu reçoit un souligné ondulé rouge."""
        checker = self._checker_getter()
        if checker is None or not checker.active:
            return
        fmt = QTextCharFormat()
        fmt.setUnderlineColor(QColor("#d32f2f"))
        fmt.setUnderlineStyle(QTextCharFormat.UnderlineStyle.WaveUnderline)
        for word, start, length in split_words(text):
            if not checker.check(word):
                self.setFormat(start, length, fmt)
