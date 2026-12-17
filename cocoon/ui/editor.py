"""Éditeur WYSIWYG central (QTextEdit) : conversion live --- → — (tiret cadratin), sons de machine à écrire, compteurs,
et option « Entrée = nouveau paragraphe avec tabulation » (retrait de première ligne façon manuscrit)."""

from html import escape

from PySide6.QtCore import QEvent, QPoint, Qt, QTimer
from PySide6.QtGui import QColor, QKeyEvent, QTextCharFormat, QTextCursor
from PySide6.QtWidgets import QLabel, QTextEdit

from ..core.project import COMMENT_COLORS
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
        self._comments: list = []  # commentaires du document courant [{id, start, end, text, color}]
        self._comment_selections: list = []  # extra-selections des commentaires
        self._find_selections: list = []  # extra-selections de la barre de recherche (fusionnées, pas écrasées)
        self._comment_tip: QLabel | None = None  # tooltip personnalisé unique (commentaire OU glossaire)
        self._glossary_getter = None  # callable -> entrées « termes » [{'term', 'description'}] (glossaire + personnages)
        self._tip_timer = QTimer(self)  # délai anti-clignotement du tooltip glossaire
        self._tip_timer.setSingleShot(True)
        self._tip_timer.timeout.connect(self._show_pending_glossary_tip)
        self._pending_tip: tuple | None = None  # (entry, QPoint global) en attente d'affichage
        self.viewport().installEventFilter(self)

    def set_enter_indent(self, enabled: bool) -> None:
        """Active/désactive l'insertion d'une tabulation en début de nouveau paragraphe à chaque Entrée."""
        self._enter_indent = bool(enabled)

    def set_autocompleter(self, completer) -> None:
        """Attache un WordAutocompleter (popup de suggestions de mots) à l'éditeur."""
        self._autocompleter = completer

    def set_glossary_terms(self, getter) -> None:
        """Attache un callable retournant les entrées « termes » [{'term', 'description'}] pour le tooltip de survol
        et le surlignage bleu : glossaire + noms de personnages (déjà connus du glossaire fonctionnel)."""
        self._glossary_getter = getter

    def _entry_at(self, pos: int, getter) -> dict | None:
        """Retourne l'entrée dont le terme (insensible à la casse, multi-mots accepté) couvre la position pos —
        le plus long match gagne — avec un texte non vide ; None sinon."""
        if getter is None:
            return None
        doc = self.document()
        cursor = QTextCursor(doc)
        cursor.setPosition(max(0, min(pos, doc.characterCount() - 1)))
        block = cursor.block()
        text = block.text()
        rel = max(0, min(pos - block.position(), len(text)))
        low = text.lower()
        best = None
        for entry in getter() or []:
            term = str(entry.get("term") or "").strip()
            if not term or not str(entry.get("description") or "").strip():
                continue
            start = 0
            while True:
                idx = low.find(term.lower(), start)
                if idx == -1:
                    break
                if idx <= rel < idx + len(term):
                    if best is None or len(term) > len(best["term"]):
                        best = entry
                start = idx + 1
        return best

    def glossary_entry_at(self, pos: int) -> dict | None:
        """Entrée « terme » (glossaire + personnages) à la position pos (voir _entry_at)."""
        return self._entry_at(pos, self._glossary_getter)

    def insertFromMimeData(self, source) -> None:
        """Colle en nettoyant le texte brut selon les réglages (retrait tab, lignes vides collapsées)."""
        if source.hasText():
            from ..core.manuscript import clean_text_for_editor
            self.insertPlainText(clean_text_for_editor(source.text(), self._enter_indent))
            return
        super().insertFromMimeData(source)

    def clean_document(self) -> None:
        """Nettoie tout le document (action « nettoyer » du clic droit) : tabulation de retrait et lignes vides supprimées."""
        from ..core.manuscript import clean_text_for_editor
        self.setPlainText(clean_text_for_editor(self.toPlainText(), self._enter_indent, remove_blank_lines=True))

    def keyPressEvent(self, event: QKeyEvent) -> None:
        """Gère la frappe : popup de complétion (↑/↓/Entrée/Échap), --- → — (tiret cadratin), tab en début de paragraphe sur Entrée, son éventuel."""
        self._cancel_pending_tip()  # tout tooltip de survol disparaît dès qu'on tape
        # Ctrl++/Ctrl+-/Ctrl+0 = zoom de l'UI : on ignore la touche ici pour laisser le raccourci fenêtre agir
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier and event.key() in (
            Qt.Key.Key_Plus, Qt.Key.Key_Equal, Qt.Key.Key_Minus, Qt.Key.Key_0,
        ):
            event.ignore()
            return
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
        if event.text() and event.text().isalpha():
            self._auto_capitalize(event.text())
        if self._autocompleter is not None:
            # popup uniquement en cours de frappe (texte tapé) ; sinon (flèches, Échap…) on le masque
            if event.text():
                self._autocompleter.update()
            else:
                self._autocompleter.hide()
        self._play_key(event)

    def _auto_capitalize(self, typed: str) -> None:
        """Passe en majuscule la lettre qui vient d'être tapée si elle ouvre une phrase
        (début de paragraphe, ou juste après « . », « ! », « ? » + espace)."""
        cursor = self.textCursor()
        pos = cursor.positionInBlock()
        block_text = cursor.block().text()
        if not (0 < pos <= len(block_text)) or block_text[pos - 1] != typed:
            return
        ch = block_text[pos - 1]
        if not ch.islower():
            return
        if pos == 1 or (pos >= 3 and block_text[pos - 3] in ".!?" and block_text[pos - 2] == " "):
            cursor.movePosition(QTextCursor.MoveOperation.Left, QTextCursor.MoveMode.KeepAnchor, 1)
            cursor.insertText(ch.upper())
            self.setTextCursor(cursor)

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

    def set_comments(self, comments: list) -> None:
        """Affecte les commentaires du document courant et rafraîchit leur surlignage."""
        self._comments = [dict(c) for c in comments or []]
        self.refresh_comment_selections()

    def comment_at(self, pos: int) -> dict | None:
        """Retourne le commentaire couvrant la position pos (caractères du texte brut), ou None."""
        for c in self._comments:
            if int(c.get("start") or 0) <= pos < int(c.get("end") or 0):
                return c
        return None

    def refresh_comment_selections(self) -> None:
        """Reconstruit les extra-selections des commentaires : bande de couleur bien visible derrière le texte."""
        selections = []
        for c in self._comments:
            start, end = int(c.get("start") or 0), int(c.get("end") or 0)
            if end <= start:
                continue
            cursor = QTextCursor(self.document())
            cursor.setPosition(start)
            cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
            fmt = QTextCharFormat()
            color = QColor(COMMENT_COLORS.get(c.get("color"), COMMENT_COLORS["yellow"]))
            color.setAlpha(150)  # bande de couleur bien visible derrière le texte commenté
            fmt.setBackground(color)
            sel = QTextEdit.ExtraSelection()
            sel.cursor = cursor
            sel.format = fmt
            selections.append(sel)
        self._comment_selections = selections
        self._apply_extra_selections()

    def set_find_selections(self, selections: list) -> None:
        """Affecte les extra-selections de la barre de recherche (fusionnées avec celles des commentaires)."""
        self._find_selections = list(selections or [])
        self._apply_extra_selections()

    def _apply_extra_selections(self) -> None:
        """Applique toutes les extra-selections (commentaires + recherche) sans s'écraser mutuellement."""
        self.setExtraSelections(self._comment_selections + self._find_selections)

    def focusInEvent(self, event) -> None:
        """Au focus, réapplique le surlignage des commentaires (au cas où un setStyleSheet l'aurait effacé)."""
        super().focusInEvent(event)
        self.refresh_comment_selections()

    def _comment_tooltip(self) -> QLabel:
        """Crée (à la volée) le tooltip personnalisé des commentaires : fenêtre ToolTip, retour à la ligne, fond stylé."""
        if self._comment_tip is None:
            self._comment_tip = QLabel(self)
            self._comment_tip.setWindowFlags(Qt.WindowType.ToolTip | Qt.WindowType.FramelessWindowHint)
            self._comment_tip.setWordWrap(True)
            self._comment_tip.setMaximumWidth(340)
        return self._comment_tip

    def _hide_comment_tooltip(self) -> None:
        """Masque le tooltip de commentaire s'il est affiché."""
        if self._comment_tip is not None:
            self._comment_tip.hide()

    def _schedule_glossary_tip(self, entry: dict, global_pos: QPoint) -> None:
        """Programme l'affichage différé du tooltip glossaire (délai anti-clignotement) pour l'entrée donnée."""
        self._pending_tip = (entry, global_pos)
        self._tip_timer.start(350)

    def _show_pending_glossary_tip(self) -> None:
        """Affiche le tooltip glossaire en attente (terme + description) dans le label partagé,
        sauf si la popup d'autocomplétion est ouverte."""
        if self._pending_tip is None:
            return
        if self._autocompleter is not None and self._autocompleter.popup.isVisible():
            return
        entry, global_pos = self._pending_tip
        self._pending_tip = None
        term = str(entry.get("term") or "")
        description = str(entry.get("description") or "").strip()
        tip = self._comment_tooltip()
        tip.setTextFormat(Qt.TextFormat.RichText)
        tip.setText(f"<b>{escape(term)}</b> :<br>{escape(description)}")
        tip.setStyleSheet(
            "QLabel { background-color: #fff8dc; color: #1a1a1a; padding: 8px; "
            "border: 1px solid #c9b458; border-radius: 4px; font-size: 11pt; }"
        )
        tip.adjustSize()
        tip.move(global_pos + QPoint(12, 12))
        tip.show()

    def _cancel_pending_tip(self) -> None:
        """Annule un tooltip glossaire en attente et masque le tooltip affiché."""
        self._tip_timer.stop()
        self._pending_tip = None
        self._hide_comment_tooltip()

    def eventFilter(self, obj, event):
        """Au survol : tooltip de commentaire (prioritaire, immédiat) sur une zone commentée, sinon tooltip
        glossaire (différé) sur un terme du glossaire — même label partagé, jamais les deux en même temps."""
        if obj is self.viewport() and event.type() == QEvent.Type.MouseMove:
            pos = self.cursorForPosition(event.position().toPoint()).position()
            comment = self.comment_at(pos)
            if comment is not None and comment.get("text"):
                self._tip_timer.stop()
                self._pending_tip = None
                color = COMMENT_COLORS.get(comment.get("color"), COMMENT_COLORS["yellow"])
                tip = self._comment_tooltip()
                tip.setTextFormat(Qt.TextFormat.RichText)
                entry = self.glossary_entry_at(pos)  # définition du glossaire affichée juste en dessous du commentaire
                if entry is not None:
                    tip.setText(
                        f"{escape(str(comment['text']))}<br>"
                        f"<b>{escape(str(entry.get('term') or ''))}</b> :<br>{escape(str(entry.get('description') or '').strip())}"
                    )
                else:
                    tip.setText(escape(str(comment["text"])))
                tip.setStyleSheet(
                    f"QLabel {{ background-color: {color}; color: #1a1a1a; padding: 8px; "
                    "border-radius: 4px; font-size: 12pt; }}"
                )
                tip.adjustSize()
                tip.move(event.globalPosition().toPoint() + QPoint(12, 12))
                tip.show()
            else:
                entry = self.glossary_entry_at(pos)
                if entry is not None:
                    self._schedule_glossary_tip(entry, event.globalPosition().toPoint())
                else:
                    self._cancel_pending_tip()
        elif obj is self.viewport() and event.type() == QEvent.Type.Leave:
            self._cancel_pending_tip()
        return super().eventFilter(obj, event)

    def word_count(self) -> int:
        """Nombre de mots du document courant."""
        return len(self.toPlainText().split())

    def char_count(self) -> int:
        """Nombre de caractères du document courant."""
        return len(self.toPlainText())
