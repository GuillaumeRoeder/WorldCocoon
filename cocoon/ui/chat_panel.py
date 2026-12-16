"""Panneau de chat IA (Mistral) : onglet « Chat IA » du panneau droit, en bas à côté du glossaire.

UX : bulles de conversation (vous à droite en bleu, IA à gauche en gris), indicatif animé
« L'IA réfléchit… » pendant la requête (pas de streaming : réponse d'un bloc), auto-scroll en bas.
L'historique est **éphémère** : en mémoire uniquement, « Nouvelle session » l'efface, fermer le projet le perd.
Le panneau est grisé (désactivé) si la clé API est absente ou non fonctionnelle."""

import threading

from PySide6.QtCore import Signal, QTimer, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from ..core.i18n import tr
from .help_dialog import markdown_to_html

_USER_BG = "#1a5fb4"
_USER_FG = "#ffffff"
_USER_BORDER = "#174a8f"
_AI_BG = "#f0f0f0"
_AI_FG = "#1a1a1a"
_AI_BORDER = "#c8c8c8"
_THINKING_FG = "#666666"


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _bubble(label: str, content_html: str, bg: str, fg: str, border: str, align_right: bool) -> str:
    """Une bulle façon messagerie : encadré coloré à coins arrondis (80 % de large max), aligné à droite
    (vous) ou à gauche (IA), avec le nom du locuteur en petit au-dessus du contenu."""
    align = "right" if align_right else "left"
    label_html = f"<div style='font-size:8pt; font-weight:bold; margin-bottom:2px;'>{_escape(label)}</div>"
    return (
        f"<table width='100%' cellpadding='0' cellspacing='0'><tr><td align='{align}'>"
        f"<table width='80%' cellpadding='0' cellspacing='0'><tr>"
        f"<td style='background-color:{bg}; color:{fg}; border:1px solid {border}; "
        f"border-radius:12px; padding:8px 12px;'>{label_html}{content_html}</td>"
        f"</tr></table></td></tr></table><div style='margin-bottom:8px;'></div>"
    )


class ChatPanel(QWidget):
    """Onglet chat : bulles de conversation, champ de saisie + envoi, « nouvelle session », état de la clé,
    et indicatif « L'IA réfléchit… » animé pendant la requête (réponse non streamée, affichée d'un bloc)."""

    answer_received = Signal(str)  # émis depuis le thread réseau, reçu dans le thread UI (queued)

    def __init__(self, parent=None):
        """Construit le panneau ; `send_handler(messages) -> str` est appelé dans un thread (bloquant)."""
        super().__init__(parent)
        self._history: list = []  # [{'role': 'user'|'assistant', 'content': str}] — éphémère, jamais persisté
        self._send_handler = None
        self._thinking = False
        self._dots = 0
        self._thinking_timer = QTimer(self)  # animation des points « … » pendant la requête
        self._thinking_timer.timeout.connect(self._tick_thinking)
        self.answer_received.connect(self._on_answer)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        self.status_label = QLabel()
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)
        self.history_view = QTextBrowser()
        self.history_view.setOpenLinks(False)
        self.history_view.setViewportMargins(0, 0, 0, 28)  # espace sous la dernière bulle (« L'IA répond… »)
        self.history_view.anchorClicked.connect(self._on_anchor_clicked)  # liens « Copier » des bulles IA
        layout.addWidget(self.history_view)
        row = QHBoxLayout()
        self.input_edit = QLineEdit()
        self.input_edit.setPlaceholderText(tr("chat_input_placeholder"))
        self.input_edit.returnPressed.connect(self._on_send)
        self.send_btn = QPushButton(tr("chat_send"))
        self.send_btn.clicked.connect(self._on_send)
        row.addWidget(self.input_edit)
        row.addWidget(self.send_btn)
        layout.addLayout(row)
        self.new_session_btn = QPushButton(tr("chat_new_session"))
        self.new_session_btn.clicked.connect(self._ask_new_session)
        layout.addWidget(self.new_session_btn)
        self.set_chat_available(False, tr("chat_no_key"))

    def set_send_handler(self, handler) -> None:
        """`handler(messages) -> str` : fonction bloquante (réseau) appelée dans un thread ; None pour désactiver."""
        self._send_handler = handler

    def set_chat_available(self, available: bool, status: str) -> None:
        """Active/désactive le panneau (clé absente, invalide ou non fonctionnelle → grisé) et affiche l'état."""
        self.status_label.setText(status)
        for w in (self.input_edit, self.send_btn, self.new_session_btn):
            w.setEnabled(available)
        if not available:
            self.new_session()

    def _ask_new_session(self) -> None:
        """Bouton « Nouvelle session » : demande confirmation avant d'effacer la conversation en cours."""
        if not self._history:
            return
        answer = QMessageBox.question(
            self, tr("chat_new_session"), tr("chat_confirm_new_session"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.new_session()

    def new_session(self) -> None:
        """Nouvelle session : efface l'historique en mémoire (rien n'est persisté)."""
        self._stop_thinking()
        self._history = []
        self.history_view.clear()

    def _on_send(self) -> None:
        """Envoie le message saisi : bulle « vous », indicatif « L'IA réfléchit… », requête en arrière-plan."""
        text = self.input_edit.text().strip()
        if not text or self._send_handler is None or self._thinking:
            return
        self.input_edit.clear()
        self._history.append({"role": "user", "content": text})
        self._start_thinking()
        self._render()
        self.input_edit.setEnabled(False)
        self.send_btn.setEnabled(False)
        snapshot = list(self._history)

        def work():
            try:
                answer = self._send_handler(snapshot)
            except Exception as exc:
                answer = f"[{tr('chat_error')}: {exc}]"
            self.answer_received.emit(answer)

        threading.Thread(target=work, daemon=True).start()

    def _on_anchor_clicked(self, url: QUrl) -> None:
        """Clic sur le lien « Copier » d'une bulle IA : copie le texte brut de cette réponse dans le presse-papiers."""
        if url.scheme() == "copy":
            try:
                index = int(url.path())
                text = self._history[index]["content"]
            except (ValueError, IndexError):
                return
            QGuiApplication.clipboard().setText(text)

    def _start_thinking(self) -> None:
        """Démarre l'indicatif animé « L'IA réfléchit… » (un point de plus toutes les 400 ms)."""
        self._thinking = True
        self._dots = 0
        self._thinking_timer.start(400)

    def _stop_thinking(self) -> None:
        self._thinking = False
        self._thinking_timer.stop()

    def _tick_thinking(self) -> None:
        """Fait avancer l'animation des points de l'indicatif de chargement."""
        self._dots = (self._dots % 3) + 1
        self._render()

    def _on_answer(self, answer: str) -> None:
        """Réception de la réponse (thread UI) : retire l'indicatif, ajoute la bulle IA et réactive la saisie."""
        self._stop_thinking()
        self._history.append({"role": "assistant", "content": answer})
        self._render()
        self.input_edit.setEnabled(True)
        self.send_btn.setEnabled(True)
        self.input_edit.setFocus()

    def _render(self) -> None:
        """Réaffiche l'historique en bulles + l'indicatif de chargement, et scrolle en bas."""
        parts = []
        for i, msg in enumerate(self._history):
            if msg["role"] == "user":
                # message de l'utilisateur : texte brut échappé (jamais interprété comme du Markdown/HTML)
                parts.append(_bubble(tr("chat_you"), f"<p style='margin:0;'>{_escape(msg['content'])}</p>", _USER_BG, _USER_FG, _USER_BORDER, True))
            else:
                # réponse de l'IA : Markdown interprété (gras, titres, listes, tableaux) + lien « Copier » de la bulle
                content = markdown_to_html(msg["content"], fragment=True)
                copy_link = f"<div style='text-align:right; font-size:8pt;'><a href='copy:{i}' style='color:{_AI_FG};'>{_escape(tr('chat_copy'))}</a></div>"
                parts.append(_bubble(tr("chat_ai"), content + copy_link, _AI_BG, _AI_FG, _AI_BORDER, False))
        if self._thinking:
            dots = "." * self._dots
            parts.append(_bubble(tr("chat_ai"), f"<i>{_escape(tr('chat_thinking'))}{dots}</i>", _AI_BG, _THINKING_FG, _AI_BORDER, False))
        self.history_view.setHtml("<html><body>" + "".join(parts) + "</body></html>")
        scrollbar = self.history_view.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
