"""Barre d'outils de formatage commune (éditeur de nodes et éditeur wiki).

- caractères (partout) : gras, italique, souligné, police, taille, couleur de texte ;
- paragraphes (éditeur de nodes seulement, `with_paragraph=True`) : alignements (Ctrl+L/E/R/J), retrait de première ligne, interligne, espace après.
"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QActionGroup, QColor, QFont, QFontDatabase, QTextBlockFormat, QTextCursor, QTextCharFormat

from ..core.fonts import MANUSCRIPT_FONTS
from PySide6.QtWidgets import QComboBox, QColorDialog, QCompleter, QFontComboBox, QMenu, QTextEdit, QToolBar, QToolButton

from ..core.i18n import tr

FONT_SIZES = ["9", "10", "11", "12", "14", "16", "18", "20", "24", "28", "36"]

ALIGNMENTS = (
    ("left", Qt.AlignmentFlag.AlignLeft, "Ctrl+L", "←"),
    ("center", Qt.AlignmentFlag.AlignHCenter, "Ctrl+E", "≡"),
    ("right", Qt.AlignmentFlag.AlignRight, "Ctrl+R", "→"),
    ("justify", Qt.AlignmentFlag.AlignJustify, "Ctrl+J", "☰"),
)

LINE_HEIGHTS = (("single", 100.0), ("115", 115.0), ("150", 150.0), ("double", 200.0))
SPACE_AFTER_PT = (0, 6, 12, 18)
INDENT_STEP = 0.5
INDENT_MAX = 4.0
PT_TO_PX = 96.0 / 72.0


class FormatBar(QToolBar):
    """QToolBar de formatage rattachée à un QTextEdit (set_editor) : applique des QTextCharFormat (caractères) et QTextBlockFormat (paragraphes)."""

    def __init__(self, parent=None, with_paragraph: bool = True):
        """Construit la barre : toujours les actions caractères (gras/italique/souligné/police/taille/couleur) ;
        `with_paragraph=True` ajoute les alignements et le menu paragraphe (éditeur de nodes ; le wiki n'en a pas besoin)."""
        super().__init__(parent)
        self.setMovable(False)
        self.with_paragraph = with_paragraph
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

        self.font_box = QFontComboBox()
        self.font_box.setEditable(True)
        self.font_box.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.font_box.setMinimumWidth(150)
        self.font_box.setMaximumWidth(180)
        # les presets manuscrit (ex. Times New Roman) sont toujours proposés, même si la police
        # n'est pas installée sur le système (Linux) — la combo reste éditable
        existing = {self.font_box.itemText(i) for i in range(self.font_box.count())}
        for name in MANUSCRIPT_FONTS:
            if name not in existing:
                self.font_box.addItem(name)
        font_completer = QCompleter(sorted(QFontDatabase().families()) + [f for f in MANUSCRIPT_FONTS], self.font_box)
        font_completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        font_completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self.font_box.setCompleter(font_completer)
        self.font_box.currentFontChanged.connect(self._apply_font)
        # aperçus des polices trop gros dans la liste déroulante : on réduit la police de la popup
        self.font_box.setStyleSheet(
            "QFontComboBox { font-size: 10pt; } QFontComboBox QLineEdit { font-size: 9pt; } "
            "QFontComboBox QAbstractItemView { font-size: 9pt; }"
        )
        self.addWidget(self.font_box)

        self.size_box = QComboBox()
        self.size_box.addItems(FONT_SIZES)
        self.size_box.setEditable(True)
        self.size_box.setMinimumWidth(64)
        self.size_box.setMaximumWidth(70)
        self.size_box.lineEdit().setMinimumWidth(44)
        self.size_box.currentTextChanged.connect(self._apply_size)
        self.addWidget(self.size_box)

        self.color_btn = QToolButton()
        self.color_btn.setText("A")
        self.color_btn.clicked.connect(self._pick_color)
        self.addWidget(self.color_btn)

        self.btn_perso = self.addAction("Aa")
        self.btn_perso.setCheckable(True)
        self.btn_perso.setChecked(True)
        self.btn_perso.triggered.connect(self._on_perso_highlight)
        self._perso_handler = None

        self._align_group = QActionGroup(self)
        self._align_actions = {}
        self.para_btn = None
        if with_paragraph:
            self.addSeparator()
            for key, alignment, shortcut, icon in ALIGNMENTS:
                action = self.addAction(icon)
                action.setCheckable(True)
                action.setShortcut(shortcut)
                action.triggered.connect(lambda checked=False, a=alignment: self._set_alignment(a))
                self._align_group.addAction(action)
                self._align_actions[key] = action

            self.para_btn = QToolButton()
            self.para_btn.setText("¶")
            self.para_btn.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup)
            self.para_menu = QMenu(self.para_btn)
            self._indent_more = self.para_menu.addAction("")
            self._indent_more.triggered.connect(lambda checked=False: self._indent_step(INDENT_STEP))
            self._indent_less = self.para_menu.addAction("")
            self._indent_less.triggered.connect(lambda checked=False: self._indent_step(-INDENT_STEP))
            self._lh_menu = self.para_menu.addMenu("")
            self._lh_actions = {}
            for key, percent in LINE_HEIGHTS:
                action = self._lh_menu.addAction("")
                action.triggered.connect(lambda checked=False, p=percent: self._set_line_height(p))
                self._lh_actions[key] = action
            self._sa_menu = self.para_menu.addMenu("")
            self._sa_actions = {}
            for pt in SPACE_AFTER_PT:
                action = self._sa_menu.addAction(f"{pt} pt")
                action.triggered.connect(lambda checked=False, p=pt: self._set_space_after(p))
                self._sa_actions[pt] = action
            self.para_btn.setMenu(self.para_menu)
            self.addWidget(self.para_btn)

        self.retranslate()

    def set_character_highlight_handler(self, handler) -> None:
        """Définit le callback appelé avec True/False quand le bouton « noms de personnages en bleu » est basculé."""
        self._perso_handler = handler

    def _on_perso_highlight(self, checked: bool) -> None:
        """Propule l'état du bouton vers le highlighter de glossaire (s'il est câblé)."""
        if self._perso_handler is not None:
            self._perso_handler(checked)

    def retranslate(self) -> None:
        """Met à jour les textes/infobulles traduits (boutons, alignements, menu paragraphe)."""
        self.btn_bold.setToolTip(tr("fmt_bold"))
        self.btn_perso.setToolTip(tr("fmt_perso_highlight"))
        self.btn_italic.setToolTip(tr("fmt_italic"))
        self.btn_underline.setToolTip(tr("fmt_underline"))
        self.font_box.setToolTip(tr("fmt_font"))
        self.size_box.setToolTip(tr("fmt_size"))
        self.color_btn.setToolTip(tr("fmt_color"))
        for key, action in self._align_actions.items():
            action.setToolTip(tr("fmt_align_" + key))
        if self.para_btn is not None:
            self.para_btn.setToolTip(tr("fmt_paragraph"))
            self._indent_more.setText(tr("fmt_indent_more"))
            self._indent_less.setText(tr("fmt_indent_less"))
            self._lh_menu.setTitle(tr("fmt_line_spacing"))
            for key, action in self._lh_actions.items():
                action.setText(tr("fmt_lh_" + key))
            self._sa_menu.setTitle(tr("fmt_space_after"))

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
        """Reflète le format courant de l'éditeur (caractères + alignement du bloc) dans les boutons, sans réémettre de signaux."""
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
            display_font = QFont(font.family())
            if display_font.pointSizeF() <= 0:
                display_font.setPointSize(font.pointSizeF() if font.pointSizeF() > 0 else 12)
            self.font_box.setCurrentFont(display_font)
            size = font.pointSizeF()
            self.size_box.setCurrentText(f"{size:g}" if size else "")
            color = char_format.foreground().color()
            if color.isValid():
                self.color_btn.setStyleSheet(f"color: {color.name()}; text-decoration: underline;")
            else:
                self.color_btn.setStyleSheet("")
            if self._align_actions:
                alignment = self._editor.textCursor().blockFormat().alignment()
                if alignment & Qt.AlignmentFlag.AlignJustify:
                    key = "justify"
                elif alignment & Qt.AlignmentFlag.AlignRight:
                    key = "right"
                elif alignment & Qt.AlignmentFlag.AlignHCenter:
                    key = "center"
                else:
                    key = "left"
                for name, action in self._align_actions.items():
                    action.setChecked(name == key)
        finally:
            self._updating = False

    def _merge(self, char_format: QTextCharFormat) -> None:
        """Fusionne un format de caractère dans le format courant de l'éditeur (sélection ou texte à venir)."""
        if self._editor is not None:
            self._editor.mergeCurrentCharFormat(char_format)

    def _merge_font(self, char_format: QTextCharFormat) -> None:
        """Applique un format de police (famille/taille) : à la sélection si elle existe, sinon au document ENTIER
        (comme ça la police choisie est écrite dans le HTML du node et conservée à la sauvegarde/rechargement)."""
        if self._editor is None:
            return
        cursor = self._editor.textCursor()
        if not cursor.hasSelection():
            doc_cursor = QTextCursor(self._editor.document())
            doc_cursor.select(QTextCursor.SelectionType.Document)
            doc_cursor.mergeCharFormat(char_format)
        self._editor.mergeCurrentCharFormat(char_format)

    def _map_blocks(self, func) -> None:
        """Applique `func(QTextBlockFormat)` à chaque bloc de la sélection, ou au bloc courant s'il n'y a pas de sélection."""
        if self._editor is None:
            return
        cursor = self._editor.textCursor()
        doc = self._editor.document()
        if cursor.hasSelection():
            first = doc.findBlock(cursor.selectionStart())
            last = doc.findBlock(cursor.selectionEnd())
            cursor.beginEditBlock()
            block = first
            while block.isValid():
                block_cursor = QTextCursor(block)
                block_format = block_cursor.blockFormat()
                func(block_format)
                block_cursor.setBlockFormat(block_format)
                if block == last:
                    break
                block = block.next()
            cursor.endEditBlock()
        else:
            block_format = cursor.blockFormat()
            func(block_format)
            cursor.setBlockFormat(block_format)

    def _set_alignment(self, alignment) -> None:
        """Applique l'alignement (gauche/centre/droite/justifié) aux paragraphes sélectionnés."""
        self._map_blocks(lambda fmt: fmt.setAlignment(alignment))
        self._refresh()

    def _indent_step(self, delta: float) -> None:
        """Ajuste le retrait de première ligne (textIndent) des paragraphes sélectionnés, par pas de 0,5 (borné 0–4)."""
        def _apply(fmt: QTextBlockFormat) -> None:
            fmt.setTextIndent(max(0.0, min(INDENT_MAX, fmt.textIndent() + delta)))

        self._map_blocks(_apply)

    def _set_line_height(self, percent: float) -> None:
        """Applique l'interligne (hauteur proportionnelle en % : 100 = simple, 200 = double) aux paragraphes sélectionnés."""
        self._map_blocks(
            lambda fmt: fmt.setLineHeight(percent, QTextBlockFormat.LineHeightTypes.ProportionalHeight.value)
        )

    def _set_space_after(self, pt: float) -> None:
        """Applique l'espace après le paragraphe (en points, converti en px) aux paragraphes sélectionnés."""
        px = pt * PT_TO_PX
        self._map_blocks(lambda fmt: fmt.setBottomMargin(px))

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

    def _apply_font(self, font: QFont) -> None:
        """Applique la famille de police choisie (sélection dans la liste, ou nom tapé/recherché) à la sélection ou au prochain texte tapé."""
        if self._updating or self._editor is None:
            return
        family = font.family()
        if not family:
            return
        fmt = QTextCharFormat()
        fmt.setFontFamily(family)
        self._merge_font(fmt)  # sans sélection : tout le document (conservé dans le HTML du node)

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
        self._merge_font(fmt)  # sans sélection : tout le document (conservé dans le HTML du node)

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
