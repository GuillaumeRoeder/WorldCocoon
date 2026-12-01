"""Barre d'outils de formatage commune (éditeur de nodes et éditeur wiki) : gras, italique, souligné, taille, couleur."""

from PySide6.QtGui import QColor, QFont, QTextCharFormat
from PySide6.QtWidgets import QComboBox, QColorDialog, QTextEdit, QToolBar, QToolButton

from ..core.i18n import tr

FONT_SIZES = ["9", "10", "11", "12", "14", "16", "18", "20", "24", "28", "36"]


class FormatBar(QToolBar):
    """QToolBar de formatage rattachée à un QTextEdit (set_editor) : applique des QTextCharFormat au curseur/sélection."""

    def __init__(self, parent=None):
        """Construit les actions (gras/italique/souligné), la combo de taille et le bouton couleur."""
        super().__init__(parent)
        self.setMovable(False)
        self._editor: QTextEdit | None = None
        self._updating = False

        self.btn_bold = self.addAction("B")
        self.btn_bold.setCheckable(True)
        self.btn_bold.triggered.connect(self._toggle_bold)
        self.btn_italic = self.addAction("I")
        self.btn_italic.setCheckable(True)
        self.btn_italic.triggered.connect(self._toggle_italic)
        self.btn_underline = self.addAction("U")
        self.btn_underline.setCheckable(True)
        self.btn_underline.triggered.connect(self._toggle_underline)

        self.size_box = QComboBox()
        self.size_box.addItems(FONT_SIZES)
        self.size_box.setEditable(True)
        self.size_box.setMaximumWidth(70)
        self.size_box.currentTextChanged.connect(self._apply_size)
        self.addWidget(self.size_box)

        self.color_btn = QToolButton()
        self.color_btn.setText("A")
        self.color_btn.clicked.connect(self._pick_color)
        self.addWidget(self.color_btn)

        self.retranslate()

    def retranslate(self) -> None:
        """Met à jour les infobulles traduites."""
        self.btn_bold.setToolTip(tr("fmt_bold"))
        self.btn_italic.setToolTip(tr("fmt_italic"))
        self.btn_underline.setToolTip(tr("fmt_underline"))
        self.size_box.setToolTip(tr("fmt_size"))
        self.color_btn.setToolTip(tr("fmt_color"))

    def set_editor(self, editor: QTextEdit) -> None:
        """Attache la barre à un éditeur (et la détache de l'ancien) : synchronise l'état à chaque changement de curseur/format."""
        if self._editor is not None:
            try:
                self._editor.currentCharFormatChanged.disconnect(self._refresh)
                self._editor.selectionChanged.disconnect(self._refresh)
            except TypeError:
                pass
        self._editor = editor
        if editor is not None:
            editor.currentCharFormatChanged.connect(self._refresh)
            editor.selectionChanged.connect(self._refresh)
            self._refresh(editor.currentCharFormat())

    def _refresh(self, char_format=None) -> None:
        """Reflète le format de caractère courant de l'éditeur dans les boutons (sans réémettre de signaux)."""
        if self._editor is None or self._updating:
            return
        if char_format is None:
            char_format = self._editor.currentCharFormat()
        self._updating = True
        try:
            font = char_format.font()
            self.btn_bold.setChecked(int(font.weight()) >= int(QFont.Weight.Bold))
            self.btn_italic.setChecked(font.italic())
            self.btn_underline.setChecked(font.underline())
            size = font.pointSizeF()
            self.size_box.setCurrentText(f"{size:g}" if size else "")
            color = char_format.foreground().color()
            if color.isValid():
                self.color_btn.setStyleSheet(f"color: {color.name()}; text-decoration: underline;")
            else:
                self.color_btn.setStyleSheet("")
        finally:
            self._updating = False

    def _merge(self, char_format: QTextCharFormat) -> None:
        """Fusionne un format dans le format courant de l'éditeur (sélection ou texte à venir)."""
        if self._editor is not None:
            self._editor.mergeCurrentCharFormat(char_format)

    def _toggle_bold(self, checked: bool) -> None:
        """Bascule le gras sur la sélection (ou le prochain texte tapé)."""
        fmt = QTextCharFormat()
        fmt.setFontWeight(QFont.Weight.Bold if checked else QFont.Weight.Normal)
        self._merge(fmt)

    def _toggle_italic(self, checked: bool) -> None:
        """Bascule l'italique sur la sélection (ou le prochain texte tapé)."""
        fmt = QTextCharFormat()
        fmt.setFontItalic(checked)
        self._merge(fmt)

    def _toggle_underline(self, checked: bool) -> None:
        """Bascule le souligné sur la sélection (ou le prochain texte tapé)."""
        fmt = QTextCharFormat()
        fmt.setFontUnderline(checked)
        self._merge(fmt)

    def _apply_size(self, text: str) -> None:
        """Applique la taille de police saisie (en points) à la sélection."""
        if self._updating or self._editor is None:
            return
        try:
            size = float(text.replace(",", "."))
        except ValueError:
            return
        if size <= 0:
            return
        fmt = QTextCharFormat()
        fmt.setFontPointSize(size)
        self._merge(fmt)

    def _pick_color(self) -> None:
        """Ouvre le sélecteur de couleur et applique la couleur de texte choisie (QTextCharFormat foreground)."""
        if self._editor is None:
            return
        initial = self._editor.currentCharFormat().foreground().color()
        if not initial.isValid():
            initial = QColor("#000000")
        color = QColorDialog.getColor(initial, self, tr("fmt_color"))
        if not color.isValid():
            return
        fmt = QTextCharFormat()
        fmt.setForeground(color)
        self._merge(fmt)
        self._refresh()
