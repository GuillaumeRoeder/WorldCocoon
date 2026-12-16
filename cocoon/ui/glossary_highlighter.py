"""Coloration bleue des termes du glossaire dans l'éditeur (QSyntaxHighlighter piloté par les entrées du glossaire)."""

import re

from PySide6.QtGui import QColor, QSyntaxHighlighter, QTextCharFormat

GLOSSARY_COLOR = QColor("#1a5fb4")  # bleu : les termes du glossaire ressortent dans le texte
_WORD_CHARS = "A-Za-zÀ-ÿŒœÆæ0-9"


class GlossaryHighlighter(QSyntaxHighlighter):
    """Colore en bleu chaque occurrence d'un terme du glossaire (multi-mots accepté, insensible à la casse,
    frontières de mot respectées) — que le terme ait été inséré par l'autocomplétion ou tapé à la main.
    Les termes qui sont aussi des noms de personnages ne sont colorés que si `character_highlight` est actif
    (bouton de la barre de formatage) : désactivé, la couleur bleue est retirée de ces noms."""

    def __init__(self, document, entries_getter, character_names_getter=None):
        """Attache le highlighter au document ; `entries_getter` retourne les entrées du glossaire
        [{'term', 'description'}] et `character_names_getter` les noms de personnages du projet."""
        super().__init__(document)
        self._entries_getter = entries_getter
        self._character_names_getter = character_names_getter
        self._character_highlight = True
        self._format = QTextCharFormat()
        self._format.setForeground(GLOSSARY_COLOR)

    def set_character_highlight(self, enabled: bool) -> None:
        """Active/désactive le bleu des termes du glossaire qui sont des noms de personnages, puis recalcule."""
        if self._character_highlight != enabled:
            self._character_highlight = enabled
            self.rehighlight()

    def highlightBlock(self, text: str) -> None:
        """Recalcule les formats du bloc courant : chaque occurrence d'un terme du glossaire passe en bleu
        (sauf les noms de personnages quand le surlignage personnage est désactivé)."""
        names = set()
        if self._character_names_getter is not None and not self._character_highlight:
            names = {n.lower() for n in self._character_names_getter() or []}
        for entry in self._entries_getter() or []:
            term = str(entry.get("term") or "").strip()
            if not term:
                continue
            if term.lower() in names:
                continue
            pattern = re.compile(
                r"(?<![" + _WORD_CHARS + r"])" + re.escape(term) + r"(?![" + _WORD_CHARS + r"])",
                re.IGNORECASE,
            )
            for match in pattern.finditer(text):
                self.setFormat(match.start(), match.end() - match.start(), self._format)
