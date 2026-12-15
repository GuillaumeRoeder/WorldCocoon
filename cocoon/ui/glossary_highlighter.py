"""Coloration bleue des termes du glossaire dans l'éditeur (QSyntaxHighlighter piloté par les entrées du glossaire)."""

import re

from PySide6.QtGui import QColor, QSyntaxHighlighter, QTextCharFormat

GLOSSARY_COLOR = QColor("#1a5fb4")  # bleu : les termes du glossaire ressortent dans le texte
_WORD_CHARS = "A-Za-zÀ-ÿŒœÆæ0-9"


class GlossaryHighlighter(QSyntaxHighlighter):
    """Colore en bleu chaque occurrence d'un terme du glossaire (multi-mots accepté, insensible à la casse,
    frontières de mot respectées) — que le terme ait été inséré par l'autocomplétion ou tapé à la main."""

    def __init__(self, document, entries_getter):
        """Attache le highlighter au document ; `entries_getter` est un callable retournant les entrées
        du glossaire [{'term', 'description'}]."""
        super().__init__(document)
        self._entries_getter = entries_getter
        self._format = QTextCharFormat()
        self._format.setForeground(GLOSSARY_COLOR)

    def highlightBlock(self, text: str) -> None:
        """Recalcule les formats du bloc courant : chaque occurrence d'un terme du glossaire passe en bleu."""
        for entry in self._entries_getter() or []:
            term = str(entry.get("term") or "").strip()
            if not term:
                continue
            pattern = re.compile(
                r"(?<![" + _WORD_CHARS + r"])" + re.escape(term) + r"(?![" + _WORD_CHARS + r"])",
                re.IGNORECASE,
            )
            for match in pattern.finditer(text):
                self.setFormat(match.start(), match.end() - match.start(), self._format)
