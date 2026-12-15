"""Panneau de chat IA (Mistral) : onglet « Chat IA » du panneau droit, en bas à côté du glossaire.

L'historique est **éphémère** : en mémoire uniquement, « Nouvelle session » l'efface, fermer le projet le perd.
Le panneau est grisé (désactivé) si la clé API est absente ou non fonctionnelle."""

import threading

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from ..core.i18n import tr


class ChatPanel(QWidget):
    """Onglet chat : historique en lecture seule, champ de saisie + envoi, bouton « nouvelle session », état de la clé."""

    answer_received = Signal(str)  # émis depuis le thread réseau, reçu dans le thread UI (queued)

    def __init__(self, parent=None):
        """Construit le panneau ; `send_handler(text, history) -> str` est appelé dans un thread (bloquant)."""
        super().__init__(parent)
        self.answer_received.connect(self._on_answer)
        self._history: list = []  # [{'role': 'user'|'assistant', 'content': str}] — éphémère, jamais persisté
        self._send_handler = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        self.status_label = QLabel()
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)
        self.history_view = QTextBrowser()
        self.history_view.setOpenLinks(False)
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
        self.new_session_btn.clicked.connect(self.new_session)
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

    def new_session(self) -> None:
        """Nouvelle session : efface l'historique en mémoire (rien n'est persisté)."""
        self._history = []
        self.history_view.clear()

    def _on_send(self) -> None:
        """Envoie le message saisi : l'ajoute à l'historique, lance la requête en arrière-plan, affiche la réponse."""
        text = self.input_edit.text().strip()
        if not text or self._send_handler is None:
            return
        self.input_edit.clear()
        self._history.append({"role": "user", "content": text})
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

    def _on_answer(self, answer: str) -> None:
        """Réception de la réponse (thread UI) : l'ajoute à l'historique et réactive la saisie."""
        self._history.append({"role": "assistant", "content": answer})
        self._render()
        self.input_edit.setEnabled(True)
        self.send_btn.setEnabled(True)
        self.input_edit.setFocus()

    def _render(self) -> None:
        """Réaffiche l'historique en mémoire dans la vue (user en gras, assistant normal)."""
        parts = []
        for msg in self._history:
            text = msg["content"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            if msg["role"] == "user":
                parts.append(f"<p><b>{tr('chat_you')} :</b> {text}</p>")
            else:
                parts.append(f"<p><b>{tr('chat_ai')} :</b> {text}</p>")
        self.history_view.setHtml("<html><body>" + "".join(parts) + "</body></html>")
