"""Fenêtre principale de Cocoon : QStackedWidget (accueil / éditeur), menus, barre de statut, mode sans distraction."""

import copy
import shutil
import threading
from pathlib import Path

from PySide6.QtCore import QEvent, QSettings, QSize, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QActionGroup, QCloseEvent, QColor, QDesktopServices, QFont, QKeySequence, QShortcut, QTextCursor
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QSlider,
    QSplitter,
    QStackedWidget,
    QToolButton,
    QAbstractItemView,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .. import __version__ as APP_VERSION
from ..core import aichat, backup, cloud, prefs, stats, storage, updater
from ..core.exporters import build_glossary_document, export_docx, export_odt, export_pdf
from ..core.fonts import DEFAULT_FONT
from ..core.i18n import current_language, set_language, tr
from ..core.manuscript import apply_uniform_format, build_manuscript
from ..core.project import (
    DEFAULT_TAB_STOP_CM,
    EDITOR_WARMTH_MAX,
    WARMTH_COLORS,
    WARMTH_TARGETS,
    Project,
    shift_comment_offsets,
)
from ..core.grammar import grammar_suggestions, neighbors_at
from ..core.recents import add_recent, load_recents, remove_recent
from ..core.sound import set_sounds_enabled, sounds_enabled
from ..core.spell import SpellChecker, normalize_word_for_suggest, suggest_with_timeout
from ..core import spell as spell_core
from .autocomplete import WordAutocompleter
from .backup_dialog import BackupDialog
from .character_panel import CharacterPanel
from .comment_dialog import CommentDialog
from . import fit_menu_to_actions
from .editor import Editor
from .glossary_highlighter import GlossaryHighlighter
from .export_dialog import ExportDialog
from .find_bar import FindBar
from .format_bar import FormatBar
from .home_page import HomePage
from .icons import logo_icon, map_icon
from .search_panel import SearchPanel
from .search_mixin import SearchMixin
from .board_mixin import BoardMixin
from .project_options import ProjectOptionsDialog
from .side_panel import SidePanel
from .spell_highlighter import SpellHighlighter
from .stats_dialog import StatsDialog
from .sticker_dialog import StickerDialog
from .themes import THEMES, apply_theme, current_theme, set_theme
from .tree_widget import ROLE_ID, ROLE_PARENT, TRASH_ID, ProjectTree, color_icon

EDITOR_SHEET_PADDING = 28  # marge intérieure de la feuille éditeur (viewport margins) ; la scrollbar reste au bord droit de cette marge
EDITOR_SHEET_BOTTOM_PADDING = 55  # marge BASSE de la feuille : laisse voir le popup d'autocomplétion même en bas de page

MENU_LABEL_MAX = 40  # longueur max d'un label de menu contextuel avant troncature (« … » + tooltip complet)


def _menu_label(text: str, limit: int = MENU_LABEL_MAX) -> str:
    """Tronque un label de menu trop long pour être affiché en entier (« … » final) ; le texte complet passe en tooltip."""
    text = text or ""
    return text if len(text) <= limit else text[: limit - 1] + "…"


EXPORT_EXTENSIONS = {"pdf": ".pdf", "odt": ".odt", "docx": ".docx"}


def _with_export_extension(path: str, kind: str) -> str:
    """Ajoute l'extension du format si le chemin saisi ne la comporte pas (« glossaire » → « glossaire.odt »)."""
    ext = EXPORT_EXTENSIONS.get(kind, "")
    return path if not ext or path.lower().endswith(ext) else path + ext


class MainWindow(QMainWindow, SearchMixin, BoardMixin):
    chat_check_finished = Signal(bool, str)  # émis depuis le thread de validation de la clé, reçu dans le thread UI
    """Fenêtre principale : page d'accueil ou éditeur (arbre de nodes + éditeur WYSIWYG + panneau latéral)."""

    def __init__(self):
        """Construit l'interface, applique le thème persisté, et part sur la page d'accueil."""
        super().__init__()
        self.project: Project | None = None
        self.current_doc_id: str | None = None
        self.current_vrac: str | None = None
        self.pending_docs: dict = {}
        self.dirty = False
        self.from_backup = False
        self.backup_save_warned = False
        self.backup_save_refused = False
        self._focus_mode = False
        self._focus_sizes: list | None = None
        self._focus_was_fullscreen = False  # plein écran AVANT le mode concentration : à restaurer à la sortie
        self._loading_doc = False  # True pendant le setHtml d'un node (évite de décaler les commentaires au chargement)
        self._comment_color = "yellow"  # couleur utilisée pour le prochain commentaire ajouté
        self._total_words = 0  # total projet mis en cache (recalculé en debounce, pas à chaque frappe)
        self._total_stale = True
        self._comments_dirty = False  # project.json à réécrire (debounce) après décalage des commentaires
        self._status_timer = QTimer(self)
        self._status_timer.setSingleShot(True)
        self._status_timer.timeout.connect(self._refresh_debounced_status)
        self._save_timer = QTimer(self)  # debounce de la sauvegarde auto (évite une écriture disque à chaque frappe)
        self._save_timer.setSingleShot(True)
        self._save_timer.timeout.connect(self._save_current_document)
        self._doc_words = 0  # nombre de mots du document courant, mis en cache (debounce)
        self._suggest_cache: dict = {}  # suggestions orthographiques par mot (évite de relancer spylls au chaque clic droit)
        self._build_ui()
        apply_theme(current_theme())
        self.setWindowIcon(logo_icon(32))
        self._retranslate()
        self.resize(1200, 800)

    def _build_ui(self) -> None:
        """Construit le QStackedWidget (accueil + page éditeur), la barre de statut et les raccourcis."""
        self.stack = QStackedWidget()
        self.home = HomePage()
        self.home.newProjectRequested.connect(self.new_project)
        self.home.openProjectRequested.connect(self.open_project_dialog)
        self.home.openRecentRequested.connect(self.open_project)
        self.home.openBackupRequested.connect(self._open_backup_from_home)
        self.home.deleteProjectRequested.connect(self._delete_project)
        self.stack.addWidget(self.home)

        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.tree = ProjectTree()
        self.tree.itemClicked.connect(self._on_tree_clicked)
        self.tree.itemSelectionChanged.connect(self._on_tree_selection_changed)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._on_tree_context_menu)
        self.tree.orderChanged.connect(self._on_tree_order_changed)
        self.tree.itemDoubleClicked.connect(self._on_tree_double_clicked)
        self.tree.itemChanged.connect(self._on_tree_item_changed)
        # F2 = renommage inline du node sélectionné (comme le double-clic)
        sc_f2 = QShortcut(QKeySequence("F2"), self.tree, context=Qt.ShortcutContext.WidgetWithChildrenShortcut)
        sc_f2.activated.connect(lambda: self._on_tree_double_clicked(self.tree.currentItem(), 0))
        self._inline_edit_id: str | None = None
        self._inline_edit_old = ""
        self.editor = Editor()
        self._set_editor_background(QColor("#ffffff"))
        # marge de la feuille via les marges du viewport (et PAS via le padding QSS, qui inset aussi la
        # scrollbar) : le texte est décalé de 28 px, la scrollbar verticale reste collée au bord droit
        # de la feuille, à droite de la marge d'une distance égale à la marge
        self.editor.setViewportMargins(EDITOR_SHEET_PADDING, EDITOR_SHEET_PADDING, EDITOR_SHEET_PADDING, EDITOR_SHEET_BOTTOM_PADDING)

        self.editor.textChanged.connect(self._on_text_changed)
        self.editor.document().contentsChange.connect(self._on_editor_contents_change)
        self._spell_checker: SpellChecker | None = None
        self.spell_highlighter = SpellHighlighter(
            self.editor.document(), lambda: self._spell_checker if spell_core.spell_enabled() else None
        )
        self.glossary_highlighter = GlossaryHighlighter(
            self.editor.document(),
            self._glossary_entries_for_editor,
            lambda: self.project.character_names() if self.project is not None else [],
        )
        self.editor.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.editor.customContextMenuRequested.connect(self._on_editor_context_menu)
        self.side = SidePanel()
        self.side.vrac_tree.itemClicked.connect(self._on_vrac_clicked)
        self.side.vrac_tree.itemSelectionChanged.connect(self._on_vrac_selection_changed)
        self.side.vrac_tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.side.vrac_tree.customContextMenuRequested.connect(self._on_vrac_context_menu)
        self.side.vrac_tree.orderChanged.connect(self._on_vrac_order_changed)
        self.side.vrac_edit.textChanged.connect(self._on_vrac_note_changed)
        self.side.wordAddRequested.connect(self._on_word_add)
        self.side.wordRemoveRequested.connect(self._on_word_remove)
        self.side.wordDescriptionChangedRequested.connect(self._on_word_description_changed)
        self.autocompleter = WordAutocompleter(
            self.editor, self._autocomplete_words, prefs.ac_enabled, prefs.ac_min_chars
        )
        self.editor.set_autocompleter(self.autocompleter)
        self.editor.set_glossary_terms(self._glossary_entries_for_editor)
        # annuler/refaire explicites dans l'éditeur (Ctrl+Maj+Z ne marche pas nativement partout)
        for seq, slot in (("Ctrl+Z", self.editor.undo), ("Ctrl+Shift+Z", self.editor.redo), ("Ctrl+Y", self.editor.redo)):
            sc = QShortcut(QKeySequence(seq), self.editor, context=Qt.ShortcutContext.WidgetWithChildrenShortcut)
            sc.activated.connect(slot)
        self.editor_container = QWidget()
        self.editor_container.installEventFilter(self)
        editor_layout = QVBoxLayout(self.editor_container)
        editor_layout.setContentsMargins(0, 0, 0, 0)
        self.find_bar = FindBar(self.editor_container)
        self.find_bar.set_editor(self.editor)
        self.find_bar.setMinimumWidth(280)
        self.doc_header = QLabel()
        self.doc_header.setObjectName("doc_header")
        editor_layout.addWidget(self.doc_header)
        self.format_bar = FormatBar()
        self.format_bar.set_editor(self.editor)
        self.format_bar.set_character_highlight_handler(self.glossary_highlighter.set_character_highlight)
        editor_layout.addWidget(self.format_bar)
        editor_layout.addWidget(self.editor)
        self.warmth_bar = QWidget()
        warmth_layout = QHBoxLayout(self.warmth_bar)
        warmth_layout.setContentsMargins(6, 0, 6, 0)
        self.warmth_label = QLabel()
        self.warmth_slider = QSlider(Qt.Orientation.Horizontal)
        self.warmth_slider.setRange(0, EDITOR_WARMTH_MAX)
        self.warmth_slider.setMaximumWidth(220)
        self.warmth_slider.valueChanged.connect(self._on_warmth_changed)
        self.warmth_color_combo = QComboBox()
        for color in WARMTH_COLORS:
            self.warmth_color_combo.addItem(tr("warmth_" + color), color)
        self.warmth_color_combo.currentIndexChanged.connect(self._on_warmth_color_changed)
        warmth_layout.addWidget(self.warmth_label)
        warmth_layout.addWidget(self.warmth_slider)
        warmth_layout.addWidget(self.warmth_color_combo)
        warmth_layout.addStretch(1)
        editor_layout.addWidget(self.warmth_bar)
        self.left_container = QWidget()
        left_layout = QVBoxLayout(self.left_container)
        left_layout.setContentsMargins(0, 0, 0, 0)
        self.project_search = SearchPanel(with_replace=True)
        self.project_search.hide()
        self.project_search.searchRequested.connect(self._on_project_search)
        self.project_search.resultActivated.connect(self._open_node_from_search)
        self.project_search.replaceAllRequested.connect(self._replace_all_in_project)
        left_layout.addWidget(self.project_search)
        left_layout.addWidget(self.tree)
        self.characters_panel = CharacterPanel()
        left_layout.addWidget(self.characters_panel)
        self.splitter.addWidget(self.left_container)
        self.splitter.addWidget(self.editor_container)
        self.splitter.addWidget(self.side)
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 3)
        self.splitter.setStretchFactor(2, 1)
        self.editor_page = self.splitter
        self.stack.addWidget(self.splitter)
        self.setCentralWidget(self.stack)
        self._sync_home_menus()
        self.stack.setCurrentWidget(self.home)
        self._esc_shortcut = QShortcut(QKeySequence("Esc"), self)
        self._esc_shortcut.activated.connect(self._exit_focus_if_active)
        self.chat_check_finished.connect(self._on_chat_check_finished)
        self._zoom_in_shortcut = QShortcut(QKeySequence.StandardKey.ZoomIn, self)
        self._zoom_in_shortcut.activated.connect(lambda: self._scale_ui(1.25))
        self._zoom_out_shortcut = QShortcut(QKeySequence.StandardKey.ZoomOut, self)
        self._zoom_out_shortcut.activated.connect(lambda: self._scale_ui(0.8))
        # raccourcis explicites (selon les plateformes, ZoomIn/ZoomOut ne couvrent pas Ctrl+= / Ctrl+0)
        for seq, slot in (("Ctrl++", lambda: self._scale_ui(1.25)), ("Ctrl+=", lambda: self._scale_ui(1.25)),
                          ("Ctrl+-", lambda: self._scale_ui(0.8)), ("Ctrl+0", lambda: self._reset_ui_scale())):
            sc = QShortcut(QKeySequence(seq), self)
            sc.activated.connect(slot)
            self._zoom_shortcuts = getattr(self, "_zoom_shortcuts", []) + [sc]
        self._ui_base_point_size = None
        self._apply_ui_scale()
        if updater.apply_pending_update():
            self.statusBar().showMessage(tr("update_applied"), 10000)
        QTimer.singleShot(2500, self._check_updates_startup)

        self.status = QLabel("")
        self.statusBar().addPermanentWidget(self.status)
        mode_widget = QWidget()
        mode_layout = QHBoxLayout(mode_widget)
        mode_layout.setContentsMargins(6, 0, 6, 0)
        self.mode_label = QLabel()
        self.radio_auto = QRadioButton()
        self.radio_manual = QRadioButton()
        self.radio_auto.toggled.connect(lambda checked: checked and self._set_save_mode("auto"))
        self.radio_manual.toggled.connect(lambda checked: checked and self._set_save_mode("manual"))
        mode_layout.addWidget(self.mode_label)
        mode_layout.addWidget(self.radio_auto)
        mode_layout.addWidget(self.radio_manual)
        self.statusBar().addPermanentWidget(mode_widget)
        self.btn_backup = QPushButton()
        self.btn_backup.clicked.connect(self._do_backup)
        self.statusBar().addPermanentWidget(self.btn_backup)
        self.save_indicator = QLabel("●")
        self.save_indicator.setObjectName("save_indicator")
        self.save_indicator.setStyleSheet("color: #e8862e; font-size: 12pt;")
        self.statusBar().addPermanentWidget(self.save_indicator)
        self.save_indicator.hide()
        self.cloud_bar = QWidget()
        cloud_layout = QHBoxLayout(self.cloud_bar)
        cloud_layout.setContentsMargins(6, 0, 6, 0)
        self.btn_push = QPushButton(tr("cloud_push"))
        self.btn_push.setToolTip(tr("cloud_push"))
        self.btn_push.clicked.connect(self._do_push)
        self.btn_pull = QPushButton(tr("cloud_pull"))
        self.btn_pull.setToolTip(tr("cloud_pull"))
        self.btn_pull.clicked.connect(self._do_pull)
        self.cloud_status_label = QLabel("")
        cloud_layout.addWidget(self.btn_push)
        cloud_layout.addWidget(self.btn_pull)
        cloud_layout.addWidget(self.cloud_status_label)
        self.statusBar().addWidget(self.cloud_bar)  # addWidget = côté gauche de la barre de statut
        self.cloud_bar.hide()
        self.btn_home = QToolButton()
        self.btn_home.setAutoRaise(True)
        self.btn_home.setIcon(logo_icon(26))
        self.btn_home.setIconSize(QSize(26, 26))
        self.btn_home.clicked.connect(self._go_home)
        self.btn_board = QToolButton()
        self.btn_board.setAutoRaise(True)
        self.btn_board.setIcon(map_icon(20))
        self.btn_board.setEnabled(False)
        self.btn_board.clicked.connect(self._open_board)
        self._board_dialog = None
        self._sync_mode_radios()
        self._update_status()

    def _sync_home_menus(self) -> None:
        """Sur la page d'accueil (aucun projet ouvert), masque les menus qui exigent un projet ouvert
        (Projet, IA, Exporter, Son) : il reste Fichier, Langue, Affichage (thèmes) et Aide."""
        on_home = self.project is None
        for name in ("menu_project", "menu_ai", "menu_export", "menu_sound"):
            menu = getattr(self, name, None)
            if menu is not None:
                menu.menuAction().setVisible(not on_home)

    def _build_menus(self) -> None:
        """Reconstruit la barre de menus (Fichier, Projet, Langue, Exporter, Affichage) avec le bouton logo en coin."""
        self.menuBar().clear()
        self.menuBar().setCornerWidget(self.btn_home, Qt.Corner.TopLeftCorner)
        self.menuBar().setCornerWidget(self.btn_board, Qt.Corner.TopRightCorner)
        menu_file = self.menuBar().addMenu(tr("menu_file"))
        self.menu_file = menu_file
        menu_file.aboutToShow.connect(self._reload_backup_menu)
        action_new = menu_file.addAction(tr("new_project"))
        action_new.triggered.connect(self.new_project)
        action_open = menu_file.addAction(tr("open_project"))
        action_open.triggered.connect(self.open_project_dialog)
        menu_file.addSeparator()
        action_save = menu_file.addAction(tr("save"))
        action_save.setShortcut("Ctrl+S")
        action_save.triggered.connect(self.save_all)
        menu_file.addSeparator()
        action_backup = menu_file.addAction(tr("new_backup"))
        action_backup.triggered.connect(self._do_backup)
        self.backup_open_menu = menu_file.addMenu(tr("open_backup_menu"))
        self.backup_open_menu.setEnabled(False)
        self.backup_open_menu.aboutToShow.connect(self._reload_backup_menu)
        action_manage = menu_file.addAction(tr("manage_backups"))
        action_manage.triggered.connect(self._manage_backups)
        menu_file.addSeparator()
        self.action_update = menu_file.addAction(tr("update_menu"))
        self.action_update.triggered.connect(self.check_update_manual)
        menu_file.addSeparator()
        action_quit = menu_file.addAction(tr("quit"))
        action_quit.triggered.connect(self.close)
        self.menu_project = self.menuBar().addMenu(tr("menu_project"))
        action_options = self.menu_project.addAction(tr("project_options"))
        action_options.triggered.connect(self.open_project_options)
        self.menu_ai = self.menuBar().addMenu(tr("menu_ai"))
        action_chat_config = self.menu_ai.addAction(tr("menu_chat_config"))
        action_chat_config.triggered.connect(self.open_chat_config)
        action_stickers = self.menu_project.addAction(tr("manage_stickers"))
        action_stickers.triggered.connect(self._menu_manage_stickers)
        self.menu_lang = self.menuBar().addMenu(tr("menu_language"))
        for lang, label in (("fr", "Français"), ("en", "English")):
            action = self.menu_lang.addAction(label)
            action.triggered.connect(lambda checked=False, value=lang: self.change_language(value))
        self.menu_export = self.menuBar().addMenu(tr("menu_export"))
        action_export = self.menu_export.addAction(tr("export_action"))
        action_export.triggered.connect(self.open_export_dialog)
        action_export_glossary = self.menu_export.addAction(tr("menu_export_glossary"))
        action_export_glossary.triggered.connect(self.export_glossary)
        self.menu_view = self.menuBar().addMenu(tr("menu_view"))
        self.action_focus = self.menu_view.addAction(tr("focus_mode"))
        self.action_focus.setCheckable(True)
        self.action_focus.setShortcut("F11")
        self.action_focus.triggered.connect(lambda checked=False: self.toggle_focus())
        menu_theme = self.menu_view.addMenu(tr("theme_menu"))
        self._theme_group = QActionGroup(self)
        self._theme_actions = {}
        for name in THEMES:
            action = menu_theme.addAction(tr("theme_" + name))
            action.setCheckable(True)
            action.setChecked(name == current_theme())
            action.triggered.connect(lambda checked=False, value=name: set_theme(value))
            self._theme_group.addAction(action)
            self._theme_actions[name] = action
        self.menu_view.addSeparator()
        self.action_autocomplete = self.menu_view.addAction(tr("autocomplete_enable"))
        self.action_autocomplete.setCheckable(True)
        self.action_autocomplete.setChecked(prefs.ac_enabled())
        self.action_autocomplete.triggered.connect(lambda checked: prefs.set_ac_enabled(checked))
        self.action_spell = self.menu_view.addAction(tr("spell_enable"))
        self.action_spell.setCheckable(True)
        self.action_spell.setChecked(spell_core.spell_enabled())
        self.action_spell.triggered.connect(lambda checked: self._set_spell_enabled(checked))
        menu_spell_lang = self.menu_view.addMenu(tr("spell_lang_menu"))
        self._spell_lang_group = QActionGroup(self)
        self._spell_lang_actions = {}
        for lang in spell_core.available_languages() or ["fr"]:
            label = "Français" if lang == "fr" else "English"
            action = menu_spell_lang.addAction(label)
            action.setCheckable(True)
            action.triggered.connect(lambda checked=False, value=lang: self._set_spell_lang(value))
            self._spell_lang_group.addAction(action)
            self._spell_lang_actions[lang] = action
        self.menu_view.addSeparator()
        self.action_find = self.menu_view.addAction(tr("find_in_editor"))
        self.action_find.setShortcut("Ctrl+F")
        self.action_find.triggered.connect(self.open_find_bar)
        self.action_find_project = self.menu_view.addAction(tr("find_in_project"))
        self.action_find_project.setShortcut("Ctrl+Shift+F")
        self.action_find_project.triggered.connect(self.toggle_project_search)
        self.menu_view.addSeparator()
        action_stats = self.menu_view.addAction(tr("stats_menu"))
        action_stats.triggered.connect(self.open_stats_dialog)
        self.menu_sound = self.menuBar().addMenu(tr("menu_sound"))
        self.action_sounds = self.menu_sound.addAction(tr("typewriter_sounds"))
        self.action_sounds.setCheckable(True)
        self.action_sounds.setChecked(sounds_enabled())
        self.action_sounds.triggered.connect(lambda checked: set_sounds_enabled(checked))

    def _retranslate(self) -> None:
        """Met à jour tous les textes traduits (titre, onglets, barre de statut) et reconstruit les menus."""
        if self.project is None:
            self.setWindowTitle(f"{tr('app_title')} — v{APP_VERSION}")
        else:
            self.setWindowTitle(f"{tr('app_title')} — {self.project.data.get('name', '')} — v{APP_VERSION}")
        self.home.retranslate()
        self.characters_panel.retranslate()
        self.side.tabs.setTabText(0, tr("tab_wiki"))
        self.side.tabs.setTabText(1, tr("tab_glossary"))
        self._update_doc_header()
        self.mode_label.setText(tr("save_mode"))
        self.radio_auto.setText(tr("mode_auto"))
        self.radio_manual.setText(tr("mode_manual"))
        self.btn_backup.setText(tr("backup"))
        self.btn_home.setToolTip(tr("home_button"))
        self.btn_board.setToolTip(tr("board_open"))
        self.warmth_label.setText(tr("warmth"))
        for index, color in enumerate(WARMTH_COLORS):
            self.warmth_color_combo.setItemText(index, tr("warmth_" + color))
        self.format_bar.retranslate()
        self.side.vrac_format_bar.retranslate()
        self.find_bar.retranslate()
        self.project_search.retranslate()
        self._build_menus()
        self._sync_home_menus()
        self.action_focus.setChecked(self._focus_mode)
        self.action_sounds.setChecked(sounds_enabled())
        self.action_spell.setChecked(spell_core.spell_enabled())
        self.action_autocomplete.setChecked(prefs.ac_enabled())
        current_spell_lang = self.project.get_spell_lang() if self.project is not None else "fr"
        for lang, action in self._spell_lang_actions.items():
            action.setChecked(lang == current_spell_lang)
        for name, action in self._theme_actions.items():
            action.setChecked(name == current_theme())
        self._update_status()

    def change_language(self, lang: str) -> None:
        """Change la langue de l'interface (persistée) et retraduit toute la fenêtre."""
        set_language(lang)
        self._retranslate()

    def _save_mode(self) -> str:
        """Mode de sauvegarde courant : celui du projet ouvert, sinon le réglage global (défaut de nouveaux projets)."""
        if self.project is not None:
            return self.project.get_save_mode()
        return QSettings("WorldCocoon", "Cocoon").value("save_mode", "auto")

    def _set_save_mode(self, mode: str) -> None:
        """Change le mode de sauvegarde (persisté globalement + dans le projet) ; « auto » déclenche une sauvegarde."""
        QSettings("WorldCocoon", "Cocoon").setValue("save_mode", mode)
        if self.project is not None:
            self.project.set_save_mode(mode)
            self.project.autosave = mode == "auto" and not self.from_backup
        self._sync_mode_radios()
        if mode == "auto":
            self.save_all()

    def _sync_mode_radios(self) -> None:
        """Synchronise les radios dynamique/contrôlée de la barre de statut avec le mode courant (sans émettre)."""
        mode = self._save_mode()
        self.radio_auto.blockSignals(True)
        self.radio_manual.blockSignals(True)
        self.radio_auto.setChecked(mode == "auto")
        self.radio_manual.setChecked(mode != "auto")
        self.radio_auto.blockSignals(False)
        self.radio_manual.blockSignals(False)

    def save_all(self) -> None:
        """Sauvegarde TOUT (document courant + documents en attente + project.json) et enregistre un snapshot de statistiques."""
        if self.project is None:
            return
        if not self._confirm_first_save():
            return
        self._save_current_document()  # document courant d'abord (stoppe aussi le debounce de sauvegarde auto)
        self._flush_pending_docs()
        self.project.force_save()
        count = self.project.next_save_count()
        backup.maybe_auto_backup(self.project.root, count, self.project.get_auto_backup_every(), self.project.get_auto_backup_max())
        stats.record_snapshot(self.project.root, self.project.total_stats())
        self.dirty = False
        self._update_status()

    def _flush_pending_docs(self) -> None:
        """Écrit sur disque tous les documents modifiés restés en mémoire (mode manuel)."""
        for doc_id, html in self.pending_docs.items():
            self.project.save_document(doc_id, html)
        self.pending_docs.clear()

    def _save_current_document(self) -> None:
        """Sauvegarde le document courant : disque en mode auto, mémoire (pending_docs) en mode manuel."""
        self._save_timer.stop()
        if self.project is None or self.current_doc_id is None:
            return
        if not self._confirm_first_save():
            return
        html = self.editor.toHtml()
        if self._save_mode() == "auto":
            self.project.save_document(self.current_doc_id, html)
        else:
            self.pending_docs[self.current_doc_id] = html
            self._mark_dirty()

    def _confirm_first_save(self) -> bool:
        """Double popup de sécurité à la première sauvegarde d'un projet ouvert depuis un backup ; retourne si on peut écrire."""
        if not self.from_backup or self.backup_save_warned:
            return True
        if self.backup_save_refused:
            return False
        answer = QMessageBox.question(
            self,
            tr("app_title"),
            tr("backup_save_warn"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,  # défaut = Non : Entrée n'écrase pas le projet
        )
        if answer != QMessageBox.StandardButton.Yes:
            self.backup_save_refused = True
            return False
        answer = QMessageBox.question(
            self,
            tr("app_title"),
            tr("backup_save_sure"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,  # défaut = Non, idem
        )
        if answer != QMessageBox.StandardButton.Yes:
            self.backup_save_refused = True
            return False
        self.backup_save_warned = True
        if self.project is not None:
            self.project.force_save()
        return True

    def _mark_dirty(self) -> None:
        """Marque la fenêtre comme ayant des modifications non sauvegardées (indicateur barre de statut)."""
        self.dirty = True
        self._update_status()

    def _touch(self) -> None:
        """Marque dirty uniquement en mode de sauvegarde manuel (en auto, tout est déjà écrit)."""
        if self._save_mode() == "manual":
            self._mark_dirty()

    def new_project(self) -> None:
        """Crée un nouveau projet : on choisit d'abord le dossier racine, puis le nom du projet, et le cocon est créé dans <racine>/<nom nettoyé> ; un node « Première note » est ajouté par défaut."""
        root = QFileDialog.getExistingDirectory(self, tr("choose_root_folder"), options=QFileDialog.Option.DontUseNativeDialog)
        if not root:
            return
        name, ok = QInputDialog.getText(self, tr("new_project"), tr("project_name"))
        if not ok or not name.strip():
            return
        name = name.strip()
        folder = str(Path(root) / storage.sanitize_folder_name(name))
        if storage.project_file(folder).exists() or (Path(folder).exists() and any(Path(folder).iterdir())):
            QMessageBox.warning(self, tr("app_title"), tr("project_exists"))
            return
        self.project = Project.create(folder, name, current_language())
        self.characters_panel.set_project(self.project)
        default_mode = str(QSettings("WorldCocoon", "Cocoon").value("save_mode", "auto"))
        self.project.set_save_mode(default_mode)
        self.project.autosave = default_mode == "auto"
        self._sync_mode_radios()
        self.current_doc_id = None
        self.current_vrac = None
        self.pending_docs.clear()
        self.dirty = False
        self.from_backup = False
        self.backup_save_warned = False
        self.backup_save_refused = False
        default_node = self.project.add_node(title=tr("default_node"))
        add_recent(folder, name.strip())
        self._exit_focus()
        self._refresh_spell_checker()
        self._refresh_glossary()
        self._reload_tree(reveal_id=default_node["id"] if default_node else None)
        self._reload_vrac()
        self._reload_backup_menu()
        self._load_warmth()
        self._apply_tab_stops()
        self._apply_default_font()
        self.stack.setCurrentWidget(self.editor_page)
        self.setWindowTitle(f"{tr('app_title')} — {name.strip()} — v{APP_VERSION}")
        self._update_status()

    def open_project_dialog(self) -> None:
        """Ouvre un projet existant via le sélecteur de dossier."""
        folder = QFileDialog.getExistingDirectory(self, tr("choose_folder"), options=QFileDialog.Option.DontUseNativeDialog)
        if folder:
            self.open_project(folder)

    def _delete_project(self, path: str) -> None:
        """Supprime définitivement un projet (popup de confirmation, dossier supprimé du disque, retiré des récents)."""
        name = Path(path).name
        for recent in load_recents():
            if recent.get("path") == path and recent.get("name"):
                name = recent["name"]
        answer = QMessageBox.question(
            self,
            tr("app_title"),
            tr("delete_project_q").format(name, path),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        if self.project is not None and str(Path(self.project.root)) == str(Path(path)):
            self.close_project()
        if storage.project_file(path).exists():
            shutil.rmtree(path, ignore_errors=True)
        remove_recent(path)
        self.home.refresh()

    def open_project(self, folder: str, from_backup: bool = False, backup_id: str | None = None) -> bool:
        """Ouvre un cocon ; avec backup_id, charge le backup en mémoire par-dessus (view_dir) sans toucher au disque."""
        project = Project.open(folder)
        if project is None:
            QMessageBox.warning(self, tr("app_title"), tr("not_a_project"))
            return False
        if backup_id is not None:
            data = backup.read_backup_data(folder, backup_id)
            if data is None:
                return False
            project.data = copy.deepcopy(data)
            project.view_dir = str(backup.backup_dir_path(folder, backup_id))
        self.project = project
        self.characters_panel.set_project(project)
        self.side.set_project(project)
        self.from_backup = from_backup or backup_id is not None
        self.backup_save_warned = False
        self.backup_save_refused = False
        self.project.autosave = project.get_save_mode() == "auto" and not self.from_backup
        self._sync_mode_radios()
        self.current_doc_id = None
        self.current_vrac = None
        self.pending_docs.clear()
        self.dirty = False
        self.project_search.hide()
        self.project_search.clear()
        self.find_bar.close_bar()
        self.btn_board.setEnabled(True)
        self.editor.blockSignals(True)
        self.editor.clear()
        self.editor.blockSignals(False)
        add_recent(folder, project.data.get("name", ""))
        self._exit_focus()
        self._refresh_spell_checker()
        self._refresh_glossary()
        self._setup_chat()
        self._reload_tree()
        self._reload_vrac()
        self.tree.expandAll()
        self.side.vrac_tree.expandAll()
        self._pin_trash_bottom(self.tree)
        self._pin_trash_bottom(self.side.vrac_tree)
        self._reload_backup_menu()
        self._load_warmth()
        self._apply_tab_stops()
        self._apply_default_font()
        self.stack.setCurrentWidget(self.editor_page)
        self._sync_home_menus()
        self.setWindowTitle(f"{tr('app_title')} — {project.data.get('name', '')} — v{APP_VERSION}")
        self._update_status()
        self._refresh_debounced_status()  # calcule le total du projet dès l'ouverture
        return True

    def _setup_chat(self) -> None:
        """Configure l'onglet Chat IA à l'ouverture du projet : charge la clé (hors cocon), valide-la en arrière-plan
        (list_models) et n'active le panneau que si la clé fonctionne ; grisé sinon. Historique éphémère."""
        if self.project is None:
            self.side.chat_panel.set_send_handler(None)
            self.side.set_chat_available(False, tr("chat_no_key"))
            return
        creds = aichat.load_credentials(self.project.root)
        if not creds["api_key"]:
            self.side.chat_panel.set_send_handler(None)
            self.side.set_chat_available(False, tr("chat_no_key"))
            return

        def handler(messages):
            return aichat.chat(creds["api_key"], creds["model"], messages)

        self.side.chat_panel.set_send_handler(handler)
        self.side.set_chat_available(False, tr("chat_key_invalid"))  # grisé tant que la clé n'est pas validée

        def check():
            try:
                aichat.list_models(creds["api_key"])
                ok, status = True, tr("chat_ready")
            except Exception:
                ok, status = False, tr("chat_key_invalid")
            self.chat_check_finished.emit(ok, status)  # queued vers le thread UI

        threading.Thread(target=check, daemon=True).start()

    def _on_chat_check_finished(self, ok: bool, status: str) -> None:
        """Réception du résultat de validation de la clé API (thread UI) : active ou laisse grisé l'onglet Chat IA."""
        self.side.set_chat_available(ok, status)

    def _refresh_debounced_status(self) -> None:
        """Recalcul différé (debounce 600 ms via _status_timer) : total du projet (lit tous les documents)
        + persistance différée de project.json si des commentaires ont été décalés. Évite les freezes à chaque frappe."""
        if self.project is None:
            return
        self._doc_words = self.editor.word_count()
        self._total_words = self.project.total_stats(self.pending_docs)["words"]
        if self._comments_dirty:
            self.project.force_save()
            self._comments_dirty = False
        self._total_stale = False
        self._update_status()

    def close_project(self, save: bool = True) -> None:
        """Ferme le projet courant et retourne à la page d'accueil ; `save=False` ne touche pas au disque
        (backup ouvert en mémoire mais jamais sauvegardé : rien à écrire, on ferme juste)."""
        self._exit_focus()
        if save:
            if self.dirty:
                self.save_all()
            elif self.project is not None:
                self._save_current_document()
                self.project.force_save()
        self.project = None
        self.characters_panel.set_project(None)
        self.side.set_project(None)  # vide aussi les onglets notes (aucun node ouvert)
        self.side.chat_panel.set_send_handler(None)
        self.side.chat_panel.new_session()  # historique éphémère : fermer le projet ferme la session
        self.side.set_chat_available(False, tr("chat_no_key"))
        self.side.set_current_node(None)
        self.current_doc_id = None
        self.current_vrac = None
        self.pending_docs.clear()
        self.dirty = False
        self.project_search.hide()
        self.project_search.clear()
        self.find_bar.close_bar()
        self._total_words = 0
        self._doc_words = 0
        self._total_stale = True
        self._comments_dirty = False
        self.btn_board.setEnabled(False)
        self.editor.blockSignals(True)
        self.editor.clear()
        self.editor.blockSignals(False)
        self.editor.set_comments([])
        self._reload_tree()
        self._reload_vrac()
        self.home.refresh()
        self._refresh_spell_checker()
        self._refresh_glossary()
        self._load_warmth()
        self._apply_tab_stops()
        self._apply_default_font()
        self._sync_home_menus()
        self.stack.setCurrentWidget(self.home)
        self.setWindowTitle(f"{tr('app_title')} — v{APP_VERSION}")
        self._update_status()

    def _go_home(self) -> None:
        """Retour à la page d'accueil (bouton château) avec popup Sauvegarder/Ignorer/Annuler si besoin."""
        if self.project is None:
            self.stack.setCurrentWidget(self.home)
            return
        backup_unsaved = self.from_backup and not self.backup_save_warned
        if self.dirty or self.pending_docs or backup_unsaved:
            answer = QMessageBox.question(
                self,
                tr("app_title"),
                tr("save_changes_q"),
                QMessageBox.StandardButton.Save
                | QMessageBox.StandardButton.Discard
                | QMessageBox.StandardButton.Cancel,
            )
            if answer == QMessageBox.StandardButton.Cancel:
                return
            if answer == QMessageBox.StandardButton.Save:
                self.save_all()  # depuis un backup, save_all déclenche la double popup de confirmation d'override
            else:
                self.pending_docs.clear()
                self.dirty = False
            # backup non sauvegardé : ne rien écrire au disque quoi qu'il arrive (Ignorer ou override refusé)
            self.close_project(save=not backup_unsaved)
            return
        self.close_project()

    def _find_item(self, item_id: str) -> QTreeWidgetItem | None:
        """Retourne l'item de l'arbre de projet portant l'id donné."""
        return self.tree.find_item(item_id)

    def _reload_tree_widget(self, tree, nodes: list, trash: list, reveal_id: str | None = None, stickers: dict | None = None, reloading_flag: str = "_reloading_tree") -> None:
        """Reconstruit un arbre (nodes + corbeille) en préservant l'état déplié, et révèle reveal_id si fourni."""
        expanded = set()

        def _collect(item: QTreeWidgetItem) -> None:
            if item.isExpanded():
                expanded.add(item.data(0, ROLE_ID))
            for index in range(item.childCount()):
                _collect(item.child(index))

        for index in range(tree.topLevelItemCount()):
            _collect(tree.topLevelItem(index))
        setattr(self, reloading_flag, True)
        try:
            tree.clear()
            if self.project is not None:
                tree.build_with_trash(nodes, trash, tr("trash"), stickers)
        finally:
            setattr(self, reloading_flag, False)

        def _apply(item: QTreeWidgetItem) -> None:
            if item.data(0, ROLE_ID) in expanded:
                item.setExpanded(True)
            for index in range(item.childCount()):
                _apply(item.child(index))

        for index in range(tree.topLevelItemCount()):
            _apply(tree.topLevelItem(index))
        if reveal_id is not None:
            item = tree.find_item(reveal_id)
            if item is not None:
                parent = item.parent()
                while parent is not None:
                    parent.setExpanded(True)
                    parent = parent.parent()
                item.setExpanded(True)

    def _pin_trash_bottom(self, tree) -> None:
        """Corbeille toujours REPLIÉE par défaut et épinglée tout en bas de la fenêtre de l'arbre."""
        root = tree.invisibleRootItem()
        for i in range(root.childCount()):
            item = root.child(i)
            if item.data(0, ROLE_ID) == TRASH_ID:
                tree.collapseItem(item)
                tree.scrollToItem(item, QAbstractItemView.ScrollHint.PositionAtBottom)
                return

    def _reload_tree(self, reveal_id: str | None = None) -> None:
        """Reconstruit l'arbre des nodes (avec corbeille), en préservant l'état déplié et en révélant reveal_id."""
        if self.project is None:
            self._reload_tree_widget(self.tree, [], [], reveal_id)
            return
        stickers = {s["id"]: s["color"] for s in self.project.data.get("stickers", [])}
        self._reload_tree_widget(self.tree, self.project.data["tree"], self.project.data.get("trash", []), reveal_id, stickers, "_reloading_tree")

    def _reload_vrac(self, reveal_id: str | None = None) -> None:
        """Reconstruit l'arbre des wikinodes (avec corbeille wiki) et révèle reveal_id si fourni."""
        if self.project is None:
            self._reload_tree_widget(self.side.vrac_tree, [], [], reveal_id, reloading_flag="_reloading_wiki")
            return
        self._reload_tree_widget(self.side.vrac_tree, self.project.data["wiki"], self.project.data.get("wiki_trash", []), reveal_id, reloading_flag="_reloading_wiki")

    def _on_tree_selection_changed(self) -> None:
        """Clic dans la zone vide de l'arbre (désélection) : ferme le document courant → barre de formatage masquée.

        Ignoré pendant un rechargement d'arbre, et si la sélection ne contient que la corbeille.
        """
        if getattr(self, "_reloading_tree", False) or self.project is None:
            return
        selected = self.tree.selectedItems()
        if selected:
            return
        if self.current_doc_id is not None:
            self._save_current_document()
            self.current_doc_id = None
            self.side.set_current_node(None)  # plus de node ouvert -> notes du node fermées
            self.editor.blockSignals(True)
            self.editor.clear()
            self.editor.blockSignals(False)
            self._update_status()

    def _on_vrac_selection_changed(self) -> None:
        """Clic dans la zone vide de l'arbre wiki (désélection) : ferme le wikinode courant → barre wiki masquée."""
        if getattr(self, "_reloading_wiki", False) or self.project is None:
            return
        if self.side.vrac_tree.selectedItems():
            return
        if self.current_vrac is not None:
            self.current_vrac = None
            self.side.vrac_edit.blockSignals(True)
            self.side.vrac_edit.clear()
            self.side.vrac_edit.blockSignals(False)
            self._sync_editors_enabled()

    def _on_tree_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        """Ouvre le node cliqué dans l'éditeur (sauvegarde le document précédent d'abord) ; corbeille ignorée."""
        if self.project is None or item is None:
            return
        if self.tree.is_in_trash(item):
            return
        self._save_current_document()
        doc_id = item.data(0, ROLE_ID)
        self.current_doc_id = doc_id
        if doc_id in self.pending_docs:
            html = self.pending_docs[doc_id]
        else:
            html = self.project.load_document(doc_id)
        self.editor.blockSignals(True)
        self._loading_doc = True
        self.editor.setHtml(html)
        self._loading_doc = False
        self.editor.blockSignals(False)
        # formatage par node : resynchronise le format courant de l'éditeur sur celui du document chargé
        # (sinon le format du node précédent continuerait de s'appliquer au texte tapé)
        self.editor.setCurrentCharFormat(self.editor.textCursor().charFormat())
        self.format_bar._refresh()
        self.editor.set_comments(self.project.list_comments(doc_id))
        self.side.set_current_node(doc_id)  # affiche les notes DU node ouvert
        self._update_doc_header()
        self._update_status()

    def _on_text_changed(self) -> None:
        """À chaque frappe dans l'éditeur : sauvegarde le document courant et met à jour la barre de statut."""
        if self._save_mode() == "auto":
            self._save_timer.start(800)  # sauvegarde différée (debounce) : pas d'écriture disque à chaque frappe
        else:
            self._save_current_document()
        self.editor.refresh_comment_selections()  # réapplique le surlignage des commentaires à chaque frappe
        self._total_stale = True
        self._update_status()

    def _autocomplete_words(self) -> list:
        """Mots proposés à la complétion : glossaire « Mots » + noms des personnages (en fond, non affichés
        dans l'onglet Mots) ; tri alpha insensible à la casse."""
        if self.project is None:
            return []
        words = self.project.get_glossary() + self.project.character_names()
        return sorted(set(words), key=str.lower)

    def _glossary_entries_for_editor(self) -> list:
        """Entrées « termes » fournies à l'éditeur (tooltip de survol + surlignage bleu) : le glossaire
        + les noms de personnages, déjà connus du glossaire fonctionnel — au survol d'un nom de personnage,
        c'est la description de sa fiche (âge + description) qui s'affiche."""
        if self.project is None:
            return []
        entries = [dict(e) for e in self.project.get_glossary_entries()]
        for c in self.project.list_characters():
            parts = []
            if str(c.get("age") or "").strip():
                parts.append(f"{tr('char_age')} {str(c['age']).strip()}")
            if str(c.get("description") or "").strip():
                parts.append(str(c["description"]).strip())
            description = " — ".join(parts)
            # prénom et nom sont deux termes distincts du glossaire (chacun trouvé seul), plus le nom complet
            for key in ("firstname", "lastname", "name"):
                term = str(c.get(key) or "").strip()
                if term:
                    entries.append({"term": term, "description": description})
        return sorted(entries, key=lambda e: str(e["term"]).lower())

    def _refresh_glossary(self) -> None:
        """Recharge l'onglet Mots depuis le glossaire du projet (source unique de l'autocomplétion)
        et recolore en bleu les termes du glossaire dans l'éditeur."""
        self.side.refresh_glossary(self.project.get_glossary_entries() if self.project is not None else [])
        self.glossary_highlighter.rehighlight()

    def _on_word_add(self, word: str) -> None:
        """Ajoute un mot au glossaire du projet (onglet Mots) et rafraîchit la liste + la complétion."""
        if self.project is not None and self.project.add_glossary_word(word):
            self._refresh_glossary()
            self._refresh_spell_checker()

    def _on_word_remove(self, word: str) -> None:
        """Retire un mot du glossaire du projet (clic droit dans l'onglet Mots)."""
        if self.project is not None:
            self.project.remove_glossary_word(word)
            self._refresh_glossary()
            self._refresh_spell_checker()

    def _on_word_description_changed(self, term: str, description: str) -> None:
        """Persiste la description du terme du glossaire (champ sous la liste de l'onglet Mots)."""
        if self.project is not None:
            self.project.set_glossary_description(term, description)

    def _editing_enabled(self) -> bool:
        """True si un node du projet est actuellement ouvert (sélectionné et hors corbeille) : seul cas où l'on peut écrire."""
        return (
            self.project is not None
            and self.current_doc_id is not None
            and self.project.find(self.current_doc_id) is not None
        )

    def _vrac_editing_enabled(self) -> bool:
        """True si un wikinode est actuellement ouvert (sélectionné et hors corbeille wiki)."""
        return (
            self.project is not None
            and self.current_vrac is not None
            and self.project.get_vracnode(self.current_vrac) is not None
        )

    def _update_doc_header(self) -> None:
        """Met à jour l'en-tête au-dessus de l'éditeur (fil d'Ariane « racine › … › node ») et l'en-tête du bloc Notes (« Notes · <node> » + couleur de son sticker) ; vide les deux sans node ouvert."""
        if self.project is None or self.current_doc_id is None:
            self.doc_header.setText("")
            return
        path = self.project.node_path(self.current_doc_id)
        self.doc_header.setText(" › ".join(path))

    def _sync_editors_enabled(self) -> None:
        """Active/désactive et affiche/masque les outils d'écriture selon qu'un node / un wikinode est ouvert.

        Sans node ouvert : éditeur et notes grisés, barre de formatage (formatage + police) **masquée** ;
        idem côté wiki (éditeur grisé, barre de formatage masquée). Les arbres restent toujours actifs.
        La barre de chaleur (slider de couleur) reste **toujours visible** dès qu'un projet est ouvert.
        En mode sans distraction, les barres sont masquées même avec un node ouvert.
        """
        enabled = self._editing_enabled()
        self.editor.setEnabled(enabled)
        self.format_bar.setEnabled(enabled)
        self.format_bar.setVisible(enabled and not self._focus_mode)
        self.doc_header.setVisible(enabled and not self._focus_mode)
        warmth_on = self.project is not None
        self.warmth_slider.setEnabled(warmth_on)
        self.warmth_bar.setVisible(warmth_on and not self._focus_mode)
        # bloc Notes lié au node ouvert : visible seulement quand un node est ouvert (pas avec le seul projet)
        self.side.notes_container.setVisible(enabled and not self._focus_mode)
        vrac_enabled = self._vrac_editing_enabled()
        self.side.vrac_edit.setEnabled(vrac_enabled)
        self.side.vrac_format_bar.setEnabled(vrac_enabled)
        self.side.vrac_format_bar.setVisible(vrac_enabled and not self._focus_mode)
        self._update_doc_header()

    def _sync_statusbar(self) -> None:
        """Affiche la barre de statut (compteurs, mode de sauvegarde, bouton Backup) uniquement avec un projet ouvert, hors mode sans distraction."""
        if self.project is not None and not self._focus_mode:
            self.statusBar().show()
        else:
            self.statusBar().hide()

    def _apply_tab_stops(self) -> None:
        """Applique la tabulation par défaut du projet (retrait de première ligne façon manuscrit, en cm converti en px selon le DPI) aux trois éditeurs riches.

        PySide6 n'expose pas QTextDocument.setDefaultTabStop : on passe par QTextOption.setTabStopDistance.
        """
        cm = self.project.get_tab_stop_cm() if self.project is not None else DEFAULT_TAB_STOP_CM
        screen = QApplication.primaryScreen()
        dpi = screen.logicalDotsPerInch() if screen is not None else 96.0
        px = cm * dpi / 2.54
        for edit in (self.editor, self.side.vrac_edit):
            option = edit.document().defaultTextOption()
            option.setTabStopDistance(px)
            edit.document().setDefaultTextOption(option)
        self.editor.set_enter_indent(self.project.get_enter_indent() if self.project is not None else True)

    def _check_updates_startup(self) -> None:
        """Au démarrage : lance le check de mises à jour en arrière-plan (ne bloque pas l'UI)."""
        if prefs.check_updates():
            self._start_update_check(notify_none=False)

    def check_update_manual(self) -> None:
        """Menu Fichier → Mettre à jour… : check en arrière-plan puis affiche le résultat."""
        self.statusBar().showMessage(tr("update_checking"), 0)
        self._start_update_check(notify_none=True)

    def _start_update_check(self, notify_none: bool) -> None:
        """Lance latest_release() dans un thread daemon ; le résultat revient sur le thread UI via QTimer."""
        import threading

        def work() -> None:
            try:
                release = updater.latest_release()
            except Exception:
                release = None
            QTimer.singleShot(0, lambda: self._on_update_result(release, notify_none))

        threading.Thread(target=work, daemon=True).start()

    def _on_update_result(self, release, notify_none: bool) -> None:
        """Applique le résultat du check (thread UI) : notif si version plus récente, message sinon."""
        if release is None:
            if notify_none:
                QMessageBox.information(self, tr("update_menu"), tr("update_error"))
            return
        if updater.is_newer(release["tag"], APP_VERSION):
            text = tr("update_available").format(tag=release["tag"], current=APP_VERSION)
            self.statusBar().showMessage(text, 15000)
            box = QMessageBox(self)
            box.setWindowTitle(tr("update_menu"))
            box.setText(text)
            asset_url = updater.find_asset_url(release)
            if asset_url:
                btn_dl = box.addButton(tr("update_download"), QMessageBox.ButtonRole.AcceptRole)
                btn_dl.clicked.connect(lambda: self._download_and_install(asset_url, release["tag"]))
            btn_open = box.addButton(tr("update_open_page"), QMessageBox.ButtonRole.ActionRole)
            box.addButton(QMessageBox.StandardButton.Close)
            box.setWindowModality(Qt.WindowModality.NonModal)
            box.show()
            btn_open.clicked.connect(lambda: self._open_release_page(release["url"]))
        elif notify_none:
            QMessageBox.information(self, tr("update_menu"), tr("update_none").format(current=APP_VERSION))

    def _open_release_page(self, url: str) -> None:
        """Ouvre la page des releases dans le navigateur ; sinon copie l'URL dans le presse-papiers."""
        ok = QDesktopServices.openUrl(QUrl(url))
        if not ok:
            QApplication.clipboard().setText(url)
            self.statusBar().showMessage(url, 10000)

    def _download_and_install(self, url: str, tag: str) -> None:
        """Télécharge la nouvelle version en arrière-plan puis propose de redémarrer pour l'appliquer."""
        import threading

        self.statusBar().showMessage(tr("update_downloading").format(tag=tag), 0)

        def work() -> None:
            ok = updater.prepare_update(url)
            QTimer.singleShot(0, lambda: self._on_download_done(ok, tag))

        threading.Thread(target=work, daemon=True).start()

    def _on_download_done(self, ok: bool, tag: str) -> None:
        """Après téléchargement : succès → propose de redémarrer ; échec → message d'erreur."""
        if ok:
            self.statusBar().showMessage(tr("update_ready").format(tag=tag), 0)
            box = QMessageBox(self)
            box.setWindowTitle(tr("update_menu"))
            box.setText(tr("update_ready").format(tag=tag))
            btn_restart = box.addButton(tr("update_restart"), QMessageBox.ButtonRole.AcceptRole)
            box.addButton(QMessageBox.StandardButton.Close)
            box.exec()
            if box.clickedButton() is btn_restart:
                QApplication.quit()
        else:
            QMessageBox.warning(self, tr("update_menu"), tr("update_download_error"))

    def _apply_ui_scale(self) -> None:
        """Applique le zoom global de l'interface persisté (Ctrl++ / Ctrl+-) à la police de l'application."""
        app = QApplication.instance()
        if app is None:
            return
        if self._ui_base_point_size is None:
            self._ui_base_point_size = app.font().pointSize() or 10
        font = app.font()
        font.setPointSize(max(6, round(self._ui_base_point_size * prefs.ui_scale())))
        app.setFont(font)

    def _scale_ui(self, factor: float) -> None:
        """Zoom/dézoom de l'interface (Ctrl++ / Ctrl+-) : multiplie le facteur global persisté (borné 0.5–2.0)."""
        scale = max(0.5, min(2.0, round(prefs.ui_scale() * factor, 3)))
        prefs.set_ui_scale(scale)
        self._apply_ui_scale()

    def _reset_ui_scale(self) -> None:
        """Ctrl+0 : remet l'échelle de l'interface à 1.0."""
        prefs.set_ui_scale(1.0)
        self._apply_ui_scale()

    def _apply_default_font(self) -> None:
        """Applique la police par défaut du projet (preset manuscrit/roman) comme police par défaut des trois éditeurs riches."""
        name = self.project.get_default_font() if self.project is not None else DEFAULT_FONT
        font = QFont(name)
        font.setPointSize(13)  # texte de l'éditeur plus grand (la famille reste celle du projet)
        for edit in (self.editor, self.side.vrac_edit):
            edit.document().setDefaultFont(font)

    def _update_status(self) -> None:
        """Met à jour la barre de statut (compteurs, total projet, indicateur non sauvegardé), sa visibilité et l'état grisé des outils d'écriture."""
        self._sync_statusbar()
        self._sync_editors_enabled()
        words = self._doc_words  # en cache, recalculé en debounce (évite toPlainText() à chaque frappe)
        chars = max(0, self.editor.document().characterCount() - 1)  # O(1)
        text = f"{words} {tr('words')} · {chars} {tr('chars')}"
        if self.project is not None:
            text += f"  ·  {tr('project_total')} {self._total_words} {tr('words')}"
            if self._total_stale:
                self._status_timer.start(600)  # recalcul différé : total_stats relit tous les documents du projet
            if not self._editing_enabled():
                text += f"  ·  {tr('select_node_hint')}"
        if self.dirty:
            text += f"  ● {tr('unsaved_changes')}"
        self.status.setText(text)
        self.save_indicator.setVisible(self.dirty)
        self.save_indicator.setToolTip(tr("unsaved_indicator"))
        self._sync_cloud_bar()

    def _sync_cloud_bar(self) -> None:
        """Affiche la barre Push/Pull (bas, gauche) uniquement quand un projet est ouvert, avec l'état cloud."""
        if self.project is None:
            self.cloud_bar.hide()
            return
        self.cloud_bar.show()
        st = cloud.cloud_status(self.project.root, self.project.data)
        if not st["configured"]:
            self.cloud_status_label.setText(tr("cloud_status_not_configured"))
        elif st["local_modified"]:
            self.cloud_status_label.setText(tr("cloud_status_local"))
        elif st["remote_newer"]:
            self.cloud_status_label.setText(tr("cloud_status_remote"))
        else:
            self.cloud_status_label.setText(tr("cloud_status_ok"))

    def _ensure_cloud_password(self, title: str) -> str | None:
        """Retourne le mot de passe cloud du projet, en le demandant si absent de la config ; None si annulé.
        Cloud non configuré -> popup d'avertissement pointant vers les Options du projet."""
        cfg = cloud.get_cloud_config(self.project.data)
        if cfg is None:
            QMessageBox.warning(self, title, tr("cloud_not_configured_msg"))
            return None
        password = cfg.get("password") or ""
        if password:
            return password
        text, ok = QInputDialog.getText(self, tr("cloud_password_title"), tr("cloud_password_prompt"),
                                        QLineEdit.EchoMode.Password)
        if ok and text:
            cloud.set_cloud_password(self.project.data, text)
            self.project.save()
            return text
        return None

    def _do_push(self) -> None:
        """Push du projet ouvert vers le dossier cloud (conteneur chiffré) ; avertit si le cloud est plus récent."""
        if self.project is None:
            return
        if self._ensure_cloud_password(tr("cloud_push")) is None:
            return
        if self.dirty:
            self.save_all()
        try:
            result = cloud.push_project(self.project.root, self.project.data)
        except ValueError as exc:
            QMessageBox.warning(self, tr("cloud_push"), str(exc))
            return
        self.project.save()
        if result["cloud_newer_before"]:
            QMessageBox.warning(self, tr("cloud_push"), tr("cloud_cloud_newer"))
        self.statusBar().showMessage(tr("cloud_pushed"), 8000)
        self._sync_cloud_bar()

    def _do_pull(self) -> None:
        """Pull du conteneur cloud dans le projet ouvert ; bloque si des modifs locales non pushées (sauf choix explicite)."""
        if self.project is None:
            return
        if self._ensure_cloud_password(tr("cloud_pull")) is None:
            return
        root = str(self.project.root)
        try:
            result = cloud.pull_project(self.project.root, self.project.data)
        except ValueError as exc:
            QMessageBox.warning(self, tr("cloud_pull"), tr("cloud_wrong_password") if "mot de passe" in str(exc) else str(exc))
            return
        if result["status"] == "not_found":
            self.statusBar().showMessage(tr("cloud_no_remote"), 8000)
            return
        if result["status"] == "local_modified":
            msg_box = QMessageBox(self)
            msg_box.setWindowTitle(tr("cloud_pull"))
            msg_box.setText(tr("cloud_pull_local_modified"))
            btn_push = msg_box.addButton(tr("cloud_push_first"), QMessageBox.ButtonRole.AcceptRole)
            btn_pull = msg_box.addButton(tr("cloud_pull_anyway"), QMessageBox.ButtonRole.DestructiveRole)
            msg_box.addButton(QMessageBox.StandardButton.Cancel)
            msg_box.exec()
            if msg_box.clickedButton() is btn_pull:
                try:
                    result = cloud.pull_project(self.project.root, self.project.data, force=True)
                except ValueError:
                    QMessageBox.warning(self, tr("cloud_pull"), tr("cloud_wrong_password"))
                    return
            elif msg_box.clickedButton() is btn_push:
                self._do_push()
                return
            else:
                return
        self.close_project(save=False)
        self.open_project(root)
        self.project.save()
        self.statusBar().showMessage(tr("cloud_pulled"), 8000)
        self._sync_cloud_bar()

    def _on_warmth_changed(self, value: int) -> None:
        """Slider de chaleur : applique la couleur de page et persiste la valeur dans le projet."""
        self._apply_warmth(value)
        if self.project is not None:
            self.project.set_editor_warmth(value)
            self._touch()

    def _apply_warmth(self, value: int) -> None:
        """Applique au fond de l'éditeur un dégradé blanc → couleur choisie (orange ou vert) selon la valeur 0–100."""
        try:
            ratio = max(0, min(100, int(value))) / 100.0
        except (TypeError, ValueError):
            ratio = 0.0
        warmth_color = self.project.get_editor_warmth_color() if self.project is not None else "orange"
        target = WARMTH_TARGETS.get(warmth_color, WARMTH_TARGETS["orange"])
        color = QColor(
            int(255 + (target[0] - 255) * ratio),
            int(255 + (target[1] - 255) * ratio),
            int(255 + (target[2] - 255) * ratio),
        )
        self._set_editor_background(color)
        self.editor.refresh_comment_selections()  # un setStyleSheet peut vider les extra-selections : on les réapplique

    def _set_editor_background(self, color: QColor) -> None:
        """Applique la couleur de fond de la feuille à l'éditeur ET à son viewport (la marge basse incluse)."""
        self.editor.setStyleSheet(f"QTextEdit {{ background-color: {color.name()}; color: #1a1a1a; border: none; }}")
        self.editor.viewport().setStyleSheet(f"background-color: {color.name()};")

    def _on_warmth_color_changed(self, index: int) -> None:
        """Menu déroulant de couleur de chauffe : persiste le choix dans le projet et réapplique la couleur de page."""
        color = self.warmth_color_combo.itemData(index)
        if color is None:
            return
        if self.project is not None:
            self.project.set_editor_warmth_color(str(color))
            self._touch()
        self._apply_warmth(self.warmth_slider.value())

    def _load_warmth(self) -> None:
        """Charge la chaleur et la couleur persistées du projet (slider + menu déroulant, sans émettre) et applique la couleur."""
        value = self.project.get_editor_warmth() if self.project is not None else 0
        warmth_color = self.project.get_editor_warmth_color() if self.project is not None else "orange"
        self.warmth_slider.blockSignals(True)
        self.warmth_slider.setValue(value)
        self.warmth_slider.blockSignals(False)
        index = self.warmth_color_combo.findData(warmth_color)
        self.warmth_color_combo.blockSignals(True)
        self.warmth_color_combo.setCurrentIndex(index if index >= 0 else 0)
        self.warmth_color_combo.blockSignals(False)
        self._apply_warmth(value)

    def toggle_focus(self) -> None:
        """Bascule le mode sans distraction (plein écran, seul l'éditeur visible)."""
        if self._focus_mode:
            self._exit_focus()
        else:
            self._enter_focus()

    def _enter_focus(self) -> None:
        """Entre en mode sans distraction : masque arbre, panneau, menus, barres, puis plein écran."""
        if self.project is None or self._focus_mode:
            return
        self._focus_mode = True
        self._focus_sizes = self.splitter.sizes()
        self._focus_was_fullscreen = self.isFullScreen()
        self.menuBar().hide()
        self._sync_statusbar()
        self.left_container.hide()
        self.side.hide()
        self._sync_editors_enabled()
        self.showFullScreen()
        self.action_focus.setChecked(True)

    def _exit_focus(self) -> None:
        """Quitte le mode sans distraction : restaure les widgets masqués, la fenêtre et les tailles du splitter.
        Si la fenêtre était déjà en plein écran avant le mode concentration, elle y reste (Échap ne quitte QUE le focus)."""
        if not self._focus_mode:
            return
        self._focus_mode = False
        if self._focus_was_fullscreen:
            self.showFullScreen()
        else:
            self.showNormal()
        self.menuBar().show()
        self._sync_statusbar()
        self.left_container.show()
        self.side.show()
        self._sync_editors_enabled()
        if self._focus_sizes:
            self.splitter.setSizes(self._focus_sizes)
        self.action_focus.setChecked(False)

    def _exit_focus_if_active(self) -> None:
        """Raccourci Échap : ferme d'abord le popup d'autocomplétion, puis la barre de recherche si ouverte, sinon quitte le mode sans distraction."""
        autocompleter = getattr(self, "autocompleter", None)
        if autocompleter is not None and autocompleter.popup.isVisible():
            autocompleter.hide()
            return
        if self.find_bar.isVisible():
            self.find_bar.close_bar()
            return
        if self._focus_mode:
            self._exit_focus()

    def _place_find_bar(self) -> None:
        """Repositionne la barre de recherche flottante en bas à droite de la zone éditeur, en la réduisant
        si besoin pour qu'elle ne dépasse JAMAIS du conteneur (même fenêtre étroite)."""
        w = min(self.find_bar.width(), self.editor_container.width() - 12)
        w = max(w, 200)
        h = self.find_bar.height()
        self.find_bar.resize(w, h)
        self.find_bar.move(self.editor_container.width() - w - 6, self.editor_container.height() - h - 6)
        self.find_bar.raise_()

    def eventFilter(self, obj, event) -> bool:
        """Repositionne la barre de recherche flottante en bas à droite de la zone éditeur à chaque redimensionnement."""
        if obj is self.editor_container and event.type() == QEvent.Type.Resize:
            self._place_find_bar()
        return super().eventFilter(obj, event)

    def open_project_options(self) -> None:
        """Ouvre la boîte de dialogue « Options du projet » (renommage) et met à jour titre + récents si validé."""
        if not self._ensure_project():
            return
        dialog = ProjectOptionsDialog(self.project, self)
        if dialog.exec():
            name = self.project.data.get("name", "")
            add_recent(self.project.root, name)
            self.setWindowTitle(f"{tr('app_title')} — {name} — v{APP_VERSION}")
            self._apply_tab_stops()
            self._apply_default_font()
            self.home.refresh()

    def open_chat_config(self) -> None:
        """Ouvre le dialogue dédié « Chat IA » (clé API + modèle, enregistrés hors du cocon) puis revalide l'onglet chat."""
        if not self._ensure_project():
            return
        from .ai_config_dialog import AIConfigDialog

        dialog = AIConfigDialog(self.project, self)
        if dialog.exec():
            self._setup_chat()  # la clé a pu changer : revalide et active/grise l'onglet Chat IA

    def _refresh_spell_checker(self) -> None:
        """Recrée le SpellChecker (langue du projet + mots perso user.dic + glossaire) et relance le soulignement de l'éditeur."""
        lang = self.project.get_spell_lang() if self.project is not None else spell_core.DEFAULT_LANG
        if self.project is not None:
            user_words = (
                self.project.load_user_words()
                + self.project.get_glossary()
                + self.project.character_names()
                + [w for name in self.project.character_names() for w in name.split()]
            )
        else:
            user_words = []
        self._spell_checker = SpellChecker(lang, user_words)
        self.spell_highlighter.rehighlight()
        if spell_core.spell_enabled() and not self._spell_checker.active:
            self.statusBar().showMessage(tr("spell_unavailable"), 10000)

    def _set_spell_enabled(self, enabled: bool) -> None:
        """Active/désactive le correcteur (persisté globalement) et relance le soulignement."""
        spell_core.set_spell_enabled(enabled)
        self.spell_highlighter.rehighlight()

    def _set_spell_lang(self, lang: str) -> None:
        """Change la langue du correcteur (persistée par projet) et recrée le SpellChecker."""
        if self.project is not None:
            self.project.set_spell_lang(lang)
        self._refresh_spell_checker()
        current = self.project.get_spell_lang() if self.project is not None else spell_core.DEFAULT_LANG
        for name, action in self._spell_lang_actions.items():
            action.setChecked(name == current)

    def _build_editor_context_menu(self, pos, async_suggestions: bool = False) -> QMenu:
        """Construit le menu contextuel de l'éditeur (testable hors UI, sans l'ouvrir) : si le mot sous le curseur est fautif, suggestions + « ajouter au dictionnaire » en tête, puis le menu standard.
        async_suggestions=True (chemin UI) : les suggestions spylls sont calculées en arrière-plan et insérées dans le menu quand elles arrivent (aucun blocage)."""
        menu = QMenu(self)
        cursor = self.editor.cursorForPosition(pos)
        cursor.select(QTextCursor.SelectionType.WordUnderCursor)
        word = cursor.selectedText()
        block_text = cursor.block().text()
        rel_start = cursor.selectionStart() - cursor.block().position()
        prev_word, next_word = neighbors_at(block_text, rel_start, len(word))
        fixes = grammar_suggestions(word, prev_word, next_word)
        for suggestion, hint in fixes[:4]:
            action = menu.addAction(f"{suggestion}  ({hint})")
            action.triggered.connect(lambda checked=False, s=suggestion, c=cursor: self._replace_word(c, s))
        if fixes:
            menu.addSeparator()
        checker = self._spell_checker
        if spell_core.spell_enabled() and checker is not None and checker.active and word and not checker.check(word):
            # spylls (Python pur) peut bloquer longtemps sur certains mots : mot normalisé + cache par mot ;
            # au 1er clic on tente un suggest synchrone court (2 s) pour afficher les corrections tout de suite,
            # et si ça dépasse, calcul en arrière-plan inséré dans le menu à l'arrivée
            sword = normalize_word_for_suggest(word)
            if sword not in self._suggest_cache:
                result = suggest_with_timeout(checker, sword, timeout=2.0)
                self._suggest_cache[sword] = result
                if not result and async_suggestions:
                    self._request_suggestions_async(sword, menu, cursor)
                if len(self._suggest_cache) > 200:
                    self._suggest_cache.pop(next(iter(self._suggest_cache)))
            for suggestion in self._suggest_cache[sword]:
                action = menu.addAction(suggestion)
                action.triggered.connect(lambda checked=False, s=suggestion, c=cursor: self._replace_word(c, s))
            menu.addSeparator()
            action_add = menu.addAction(tr("spell_add_dict"))
            action_add.triggered.connect(lambda checked=False, w=word: self._add_spell_word(w))
            menu.addSeparator()
        menu.addSeparator()
        action_clean = menu.addAction(tr("editor_clean"))
        action_clean.triggered.connect(self._clean_editor_document)
        menu.addSeparator()
        if self.editor.textCursor().hasSelection():
            action_comment = menu.addAction(tr("editor_add_comment"))
            action_comment.triggered.connect(self._ask_add_comment)
        else:
            cursor_pos = self.editor.cursorForPosition(pos).position()
            if self.editor.comment_at(cursor_pos) is not None:
                action_del = menu.addAction(tr("editor_remove_comment"))
                action_del.triggered.connect(lambda checked=False, p=cursor_pos: self._remove_comment_at(p))
        standard = self.editor.createStandardContextMenu()
        menu.addActions(standard.actions())
        fit_menu_to_actions(menu)  # largeur adaptée aux libellés : aucun titre coupé
        return menu

    def _request_suggestions_async(self, word: str, menu: QMenu, cursor) -> None:
        """Calcule les suggestions spylls d'un mot en arrière-plan (thread daemon, aucun blocage de l'UI) ;
        quand le résultat arrive, l'insère en haut du menu contextuel s'il est encore ouvert, et met le cache à jour."""
        checker = self._spell_checker

        def work() -> None:
            try:
                result = checker.suggest(word)[:8] if checker is not None and checker.active else []
            except Exception:
                result = []
            self._suggest_cache[word] = result

            def insert() -> None:
                if menu.isVisible() and result:
                    first = menu.actions()[0] if menu.actions() else None
                    for suggestion in reversed(result):
                        action = menu.addAction(suggestion)
                        action.triggered.connect(lambda checked=False, s=suggestion, c=cursor: self._replace_word(c, s))
                        if first is not None:
                            menu.insertAction(first, action)
                    fit_menu_to_actions(menu)  # suggestions arrivées en retard : on réajuste la largeur

            QTimer.singleShot(0, insert)

        threading.Thread(target=work, daemon=True).start()

    def _on_editor_context_menu(self, pos) -> None:
        """Ouvre le menu contextuel de l'éditeur (suggestions du correcteur en tête si mot fautif, puis menu standard)."""
        menu = self._build_editor_context_menu(pos, async_suggestions=True)  # suggestions spylls en arrière-plan
        menu.exec(self.editor.viewport().mapToGlobal(pos))

    def _clean_editor_document(self) -> None:
        """Menu contextuel éditeur → Nettoyer : reformate tout le document selon les réglages (tab, lignes vides)."""
        self.editor.clean_document()
        self._on_text_changed()

    def _on_editor_contents_change(self, pos: int, removed: int, added: int) -> None:
        """À chaque édition du document : décale les offsets des commentaires (persisté) et rafraîchit le surlignage."""
        if self.project is None or self.current_doc_id is None or self._loading_doc:
            return
        comments = self.project.list_comments(self.current_doc_id)
        shifted = shift_comment_offsets(comments, pos, removed, added)
        if shifted != comments:
            # persistance différée (debounce) : pas d'écriture disque de project.json à chaque frappe
            self.project.set_comments(self.current_doc_id, shifted, persist=False)
            self._comments_dirty = True
            self.editor.set_comments(shifted)

    def _add_comment_at_selection(self, text: str, color: str | None = None) -> dict | None:
        """Ajoute un commentaire sur la sélection courante de l'éditeur (persisté par node) ; retourne le commentaire."""
        if self.project is None or self.current_doc_id is None:
            return None
        cursor = self.editor.textCursor()
        if not cursor.hasSelection():
            return None
        comment = self.project.add_comment(
            self.current_doc_id, cursor.selectionStart(), cursor.selectionEnd(), text, color or self._comment_color
        )
        self.editor.set_comments(self.project.list_comments(self.current_doc_id))
        return comment

    def _ask_add_comment(self) -> None:
        """Menu contextuel éditeur → « Ajouter un commentaire… » : popup avec grande zone de texte + couleur prédéfinie,
        puis commente la sélection courante."""
        dialog = CommentDialog(self)
        if dialog.exec():
            text, color = dialog.values()
            if text:
                self._comment_color = color
                self._add_comment_at_selection(text, color)

    def _remove_comment_at(self, pos: int) -> bool:
        """Supprime le commentaire couvrant la position pos dans l'éditeur ; retourne True si un commentaire a été supprimé."""
        if self.project is None or self.current_doc_id is None:
            return False
        comment = self.editor.comment_at(pos)
        if comment is None:
            return False
        self.project.remove_comment(self.current_doc_id, comment["id"])
        self.editor.set_comments(self.project.list_comments(self.current_doc_id))
        return True

    def _replace_word(self, cursor: QTextCursor, text: str) -> None:
        """Remplace le mot sélectionné par la suggestion choisie."""
        cursor.insertText(text)

    def _add_spell_word(self, word: str) -> None:
        """Ajoute le mot au user.dic du projet et au SpellChecker, puis relance le soulignement."""
        if self.project is not None:
            self.project.add_user_word(word)
        if self._spell_checker is not None:
            self._spell_checker.add_user_word(word)
        self.spell_highlighter.rehighlight()

    def open_stats_dialog(self) -> None:
        """Ouvre le dialogue des statistiques (document courant, projet, historique)."""
        if not self._ensure_project():
            return
        self._save_current_document()
        dialog = StatsDialog(self.project, self.current_doc_id, self.pending_docs, self)
        dialog.exec()

    def _ask_add_node(self, parent_id: str | None, before_id: str | None = None, after_id: str | None = None) -> None:
        """Demande un nom puis ajoute un node (racine si parent_id=None, positionné avant/après si before_id/after_id) et le révèle dans l'arbre."""
        title, ok = QInputDialog.getText(self, tr("add_node"), tr("node_name"))
        if not ok or not title.strip():
            return
        node = self.project.add_node(parent_id, title.strip(), before_id=before_id, after_id=after_id)
        self._touch()
        if node is not None:
            self._reload_tree(reveal_id=node["id"])
            item = self.tree.find_item(node["id"])
            if item is not None:
                self.tree.setCurrentItem(item)  # le nouveau node est sélectionné par défaut
                self._on_tree_clicked(item, 0)  # et on passe dessus : éditeur + notes du node ouvert

    def _ask_wrap_selection(self) -> None:
        """Demande un nom puis crée un node parent pour la sélection multiple de l'arbre."""
        node_ids = [item.data(0, ROLE_ID) for item in self.tree.selectedItems()]
        if not node_ids:
            return
        title, ok = QInputDialog.getText(self, tr("wrap_selection"), tr("node_name"))
        if not ok or not title.strip():
            return
        parent = self.project.wrap_in_parent(node_ids, title.strip())
        self._touch()
        if parent is not None:
            self._reload_tree(reveal_id=parent["id"])
            item = self.tree.find_item(parent["id"])
            if item is not None:
                self.tree.setCurrentItem(item)  # le nouveau node parent est sélectionné par défaut
                self._on_tree_clicked(item, 0)  # et on passe dessus : éditeur + notes du node ouvert

    def _on_tree_double_clicked(self, item, column: int) -> None:
        """Double-clic sur un node (hors corbeille) : passe son titre en édition inline, façon Scrivener."""
        if self.project is None or item is None or self.tree.is_in_trash(item):
            return
        self._inline_edit_id = item.data(0, ROLE_ID)
        self._inline_edit_old = item.text(0)
        self.tree.editItem(item, 0)

    def _on_tree_item_changed(self, item, column: int) -> None:
        """Validation de l'édition inline du titre d'un node : persiste le renommage (titre vide = annulé)."""
        if getattr(self, "_reloading_tree", False) or self.project is None:
            return
        if self._inline_edit_id is None or item.data(0, ROLE_ID) != self._inline_edit_id:
            return
        node_id = self._inline_edit_id
        old_title = self._inline_edit_old
        self._inline_edit_id = None
        title = item.text(0).strip()
        if not title:
            item.setText(0, old_title)  # titre vide -> on restaure l'ancien
            return
        if title != old_title:
            self.project.rename(node_id, title)
            self._touch()

    def _on_tree_context_menu(self, pos) -> None:
        """Menu contextuel de l'arbre : ajouter (dessous/dessus/enfant)/envelopper/renommer/supprimer, stickers, vider la corbeille."""
        if not self._ensure_project():
            return
        item = self.tree.itemAt(pos)
        if item is not None and self.tree.is_in_trash(item):
            menu = QMenu(self)
            action_empty = menu.addAction(tr("empty_trash"))
            fit_menu_to_actions(menu)
            chosen = menu.exec(self.tree.viewport().mapToGlobal(pos))
            if chosen == action_empty:
                self.project.empty_trash()
                self._touch()
                self._reload_tree()
            return
        if item is not None:
            node = self.project.find(item.data(0, ROLE_ID))
            if node is not None and node.get("root"):
                menu = QMenu(self)
                action_child = menu.addAction(tr("add_child_node"))
                action_rename = menu.addAction(tr("rename"))
                fit_menu_to_actions(menu)
                chosen = menu.exec(self.tree.viewport().mapToGlobal(pos))
                if chosen == action_child:
                    self._ask_add_node(item.data(0, ROLE_ID))
                elif chosen == action_rename:
                    title, ok = QInputDialog.getText(self, tr("rename"), tr("item_title"), text=item.text(0))
                    if ok and title.strip():
                        self.project.rename(item.data(0, ROLE_ID), title.strip())
                        self._touch()
                        self._reload_tree()
                return
        menu = QMenu(self)
        action_add = action_child = action_wrap = None
        action_above = action_below = None
        action_rename = action_delete = None
        if item is None:
            action_add = menu.addAction(tr("add_node"))
        else:
            action_child = menu.addAction(tr("add_child_node"))
            action_above = menu.addAction(tr("add_node_above"))
            action_below = menu.addAction(tr("add_node_below"))
            if len(self.tree.selectedItems()) > 1:
                action_wrap = menu.addAction(tr("wrap_selection"))
            sticker_menu = menu.addMenu(tr("sticker_menu"))
            action_manage_stickers = sticker_menu.addAction(tr("manage_stickers"))
            sticker_menu.addSeparator()
            node = self.project.find(item.data(0, ROLE_ID))
            current_sticker = node.get("sticker") if node is not None else None
            action_no_sticker = sticker_menu.addAction(tr("no_sticker"))
            action_no_sticker.setCheckable(True)
            action_no_sticker.setChecked(current_sticker is None)
            for sticker in self.project.list_stickers():
                label = sticker.get("label") or sticker["color"]
                shown = _menu_label(label)
                action = sticker_menu.addAction(color_icon(sticker["color"]), shown)
                if shown != label:
                    action.setToolTip(label)  # label complet en tooltip si tronqué dans le menu
                action.setCheckable(True)
                action.setChecked(current_sticker == sticker["id"])
                action.setData(sticker["id"])
            menu.addSeparator()
            action_rename = menu.addAction(tr("rename"))
            action_delete = menu.addAction(tr("delete"))
        fit_menu_to_actions(menu)
        chosen = menu.exec(self.tree.viewport().mapToGlobal(pos))
        if chosen is None:
            return
        if chosen == action_add:
            self._ask_add_node(None)
        elif chosen == action_child:
            self._ask_add_node(item.data(0, ROLE_ID))
        elif chosen == action_above:
            self._ask_add_node(item.data(0, ROLE_PARENT), before_id=item.data(0, ROLE_ID))
        elif chosen == action_below:
            self._ask_add_node(item.data(0, ROLE_PARENT), after_id=item.data(0, ROLE_ID))
        elif chosen == action_wrap:
            self._ask_wrap_selection()
        elif chosen == action_manage_stickers:
            self._manage_stickers()
        elif chosen == action_no_sticker and item is not None:
            self.project.set_node_sticker(item.data(0, ROLE_ID), None)
            self._touch()
            self._reload_tree()
        elif chosen is not None and item is not None and isinstance(chosen.data(), str):
            self.project.set_node_sticker(item.data(0, ROLE_ID), chosen.data())
            self._touch()
            self._reload_tree()
        elif chosen == action_rename and item is not None:
            title, ok = QInputDialog.getText(self, tr("rename"), tr("item_title"), text=item.text(0))
            if ok and title.strip():
                self.project.rename(item.data(0, ROLE_ID), title.strip())
                self._touch()
                self._reload_tree()
        elif chosen == action_delete and item is not None:
            item_id = item.data(0, ROLE_ID)
            self.project.move_to_trash(item_id)
            self._touch()
            if self.current_doc_id is not None and self.project.find(self.current_doc_id) is None:
                self.current_doc_id = None
                self.editor.blockSignals(True)
                self.editor.clear()
                self.editor.blockSignals(False)
            self._reload_tree()
            self._update_status()

    def _menu_manage_stickers(self) -> None:
        """Ouvre le gestionnaire de stickers depuis le menu Projet (avertissement si aucun projet ouvert)."""
        if not self._ensure_project():
            return
        self._manage_stickers()

    def _manage_stickers(self) -> None:
        """Ouvre le gestionnaire de stickers (ajout/suppression de couleurs)."""
        dialog = StickerDialog(self.project, self)
        dialog.changed.connect(self._reload_tree)
        dialog.changed.connect(self._update_doc_header)
        dialog.changed.connect(self.characters_panel.refresh)
        dialog.exec()

    def _ensure_project(self) -> bool:
        """Vérifie qu'un projet est ouvert ; affiche un avertissement sinon. Retourne True si un projet est ouvert."""
        if self.project is None:
            QMessageBox.warning(self, tr("app_title"), tr("no_project"))
            return False
        return True

    def _ask_add_vracnode(self, parent_id: str | None) -> None:
        """Demande un nom puis ajoute un wikinode (racine si parent_id=None)."""
        title, ok = QInputDialog.getText(self, tr("new_wikinode"), tr("node_name"))
        if not ok or not title.strip():
            return
        node = self.project.add_vracnode(parent_id, title.strip())
        self._touch()
        if node is not None:
            self._reload_vrac(reveal_id=node["id"])

    def _on_vrac_context_menu(self, pos) -> None:
        """Menu contextuel de l'arbre wiki : ajouter/renommer/supprimer, vider la corbeille wiki."""
        if self.project is None:
            return
        item = self.side.vrac_tree.itemAt(pos)
        if item is not None and self.side.vrac_tree.is_in_trash(item):
            menu = QMenu(self)
            action_empty = menu.addAction(tr("empty_trash"))
            fit_menu_to_actions(menu)
            chosen = menu.exec(self.side.vrac_tree.viewport().mapToGlobal(pos))
            if chosen == action_empty:
                self.project.empty_vrac_trash()
                self._touch()
                self._reload_vrac()
            return
        if item is not None:
            wnode = self.project.get_vracnode(item.data(0, ROLE_ID))
            if wnode is not None and wnode.get("root"):
                menu = QMenu(self)
                action_child = menu.addAction(tr("wikinode_child"))
                action_rename = menu.addAction(tr("rename"))
                fit_menu_to_actions(menu)
                chosen = menu.exec(self.side.vrac_tree.viewport().mapToGlobal(pos))
                if chosen == action_child:
                    self._ask_add_vracnode(item.data(0, ROLE_ID))
                elif chosen == action_rename:
                    title, ok = QInputDialog.getText(self, tr("rename"), tr("item_title"), text=item.text(0))
                    if ok and title.strip():
                        self.project.rename_vracnode(item.data(0, ROLE_ID), title.strip())
                        self._touch()
                        self._reload_vrac()
                return
        menu = QMenu(self)
        action_add = action_child = action_sibling = None
        action_rename = action_delete = None
        if item is None:
            action_add = menu.addAction(tr("new_wikinode"))
        else:
            action_child = menu.addAction(tr("wikinode_child"))
            action_sibling = menu.addAction(tr("wikinode_sibling"))
            menu.addSeparator()
            action_rename = menu.addAction(tr("rename"))
            action_delete = menu.addAction(tr("delete"))
        fit_menu_to_actions(menu)
        chosen = menu.exec(self.side.vrac_tree.viewport().mapToGlobal(pos))
        if chosen is None:
            return
        if chosen == action_add:
            self._ask_add_vracnode(None)
        elif chosen == action_child:
            self._ask_add_vracnode(item.data(0, ROLE_ID))
        elif chosen == action_sibling:
            self._ask_add_vracnode(item.data(0, ROLE_PARENT))
        elif chosen == action_rename and item is not None:
            title, ok = QInputDialog.getText(self, tr("rename"), tr("item_title"), text=item.text(0))
            if ok and title.strip():
                self.project.rename_vracnode(item.data(0, ROLE_ID), title.strip())
                self._touch()
                self._reload_vrac()
        elif chosen == action_delete and item is not None:
            wid = item.data(0, ROLE_ID)
            self.project.move_vracnode_to_trash(wid)
            self._touch()
            if self.current_vrac == wid:
                self.current_vrac = None
                self.side.vrac_edit.blockSignals(True)
                self.side.vrac_edit.clear()
                self.side.vrac_edit.blockSignals(False)
            self._reload_vrac()
            self._sync_editors_enabled()

    def _on_vrac_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        """Ouvre le wikinode cliqué dans l'éditeur wiki (rich text HTML) ; corbeille ignorée."""
        if self.project is None or item is None:
            return
        if self.side.vrac_tree.is_in_trash(item):
            return
        wid = item.data(0, ROLE_ID)
        self.current_vrac = wid
        node = self.project.get_vracnode(wid)
        self.side.vrac_edit.blockSignals(True)
        self.side.vrac_edit.setHtml(node["content"] if node else "")
        self.side.vrac_edit.blockSignals(False)
        self.side.vrac_edit.setCurrentCharFormat(self.side.vrac_edit.textCursor().charFormat())  # formatage par node
        self.side.vrac_format_bar._refresh()
        self._sync_editors_enabled()

    def _on_vrac_note_changed(self) -> None:
        """Enregistre le contenu rich text (HTML) du wikinode courant à chaque modification."""
        if self.project is not None and self.current_vrac is not None:
            self.project.set_vracnode_content(self.current_vrac, self.side.vrac_edit.toHtml())
            self._touch()

    def _on_vrac_order_changed(self) -> None:
        """Persiste le nouvel ordre de l'arbre wiki après un drag&drop (contenus resynchronisés d'abord)."""
        if self.project is None:
            return
        self.side.vrac_tree.sync_contents(self.project.data["wiki"])
        self.side.vrac_tree.sync_contents(self.project.data.get("wiki_trash", []))
        vrac, vrac_trash = self.side.vrac_tree.collect_with_trash()
        vrac, vrac_trash_extra = self.project.sanitize_tree(vrac)
        self.project.data["wiki"] = vrac
        self.project.data["wiki_trash"] = vrac_trash + vrac_trash_extra
        self.project.force_save()
        self._touch()

    def _on_tree_order_changed(self) -> None:
        """Persiste le nouvel ordre de l'arbre des nodes après un drag&drop."""
        if self.project is None:
            return
        nodes, trash = self.tree.collect_with_trash()
        nodes, trash_extra = self.project.sanitize_tree(nodes)
        self.project.data["tree"] = nodes
        self.project.data["trash"] = trash + trash_extra
        self.project.force_save()
        self._touch()

    def open_help(self) -> None:
        """Ouvre le manuel utilisateur embarqué (menu Aide → Manuel utilisateur…, F1)."""
        from .help_dialog import HelpDialog

        dialog = HelpDialog(self)
        dialog.exec()

    def open_export_dialog(self) -> None:
        """Ouvre la popup d'export (format, délimiteur entre nodes, police/alignement uniformes) puis lance l'export choisi."""
        if not self._ensure_project():
            return
        dialog = ExportDialog(self, preview_handler=lambda: self._build_preview(dialog))
        if not dialog.exec():
            return
        self.export_manuscript(dialog.selected_format(), dialog.delimiter(), dialog.uniform_options())

    def _build_preview(self, dialog):
        """Construit le manuscrit d'aperçu avec les réglages actuels du dialogue d'export (délimiteur, uniforme)."""
        doc = build_manuscript(self.project, self.pending_docs, dialog.delimiter())
        uniform = dialog.uniform_options()
        if uniform:
            apply_uniform_format(doc, uniform.get("family"), uniform.get("point_size"), uniform.get("alignment"))
        return doc

    def export_manuscript(self, kind: str, delimiter: dict | None = None, uniform: dict | None = None) -> None:
        """Exporte le manuscrit complet en PDF / ODT / DOCX (menu Exporter → popup)."""
        if not self._ensure_project():
            return
        self._save_current_document()
        filters = {"pdf": "PDF (*.pdf)", "odt": "OpenDocument (*.odt)", "docx": "Word (*.docx)"}
        default_name = self.project.data.get("name") or "manuscrit"
        path, _selected = QFileDialog.getSaveFileName(self, tr("menu_export"), default_name, filters[kind], options=QFileDialog.Option.DontUseNativeDialog)
        if not path:
            return
        path = _with_export_extension(path, kind)
        manuscript = build_manuscript(self.project, self.pending_docs, delimiter)
        if uniform:
            apply_uniform_format(manuscript, uniform.get("family"), uniform.get("point_size"), uniform.get("alignment"))
        try:
            if kind == "pdf":
                export_pdf(manuscript, path)
            elif kind == "odt":
                export_odt(manuscript, path)
            else:
                export_docx(manuscript, path)
        except Exception as exc:
            QMessageBox.warning(self, tr("app_title"), str(exc))
            return
        QMessageBox.information(self, tr("app_title"), tr("export_done").format(path))

    def export_glossary(self) -> None:
        """Exporte le glossaire du projet en document dictionnaire (PDF / ODT / DOCX, au choix)."""
        if not self._ensure_project():
            return
        self._save_current_document()
        kinds = (("pdf", "PDF"), ("odt", "ODT"), ("docx", "DOCX"))
        labels = [label for _, label in kinds]
        label, ok = QInputDialog.getItem(self, tr("menu_export_glossary"), tr("export_format"), labels, 1, False)
        if not ok:
            return
        kind = next(k for k, lab in kinds if lab == label)
        filters = {"pdf": "PDF (*.pdf)", "odt": "OpenDocument (*.odt)", "docx": "Word (*.docx)"}
        default_name = (self.project.data.get("name") or "projet") + "-" + tr("tab_glossary").lower()
        path, _selected = QFileDialog.getSaveFileName(self, tr("menu_export_glossary"), default_name, filters[kind], options=QFileDialog.Option.DontUseNativeDialog)
        if not path:
            return
        path = _with_export_extension(path, kind)
        glossary_doc = build_glossary_document(self.project.get_glossary_entries())
        try:
            if kind == "pdf":
                export_pdf(glossary_doc, path)
            elif kind == "odt":
                export_odt(glossary_doc, path)
            else:
                export_docx(glossary_doc, path)
        except Exception as exc:
            QMessageBox.warning(self, tr("app_title"), str(exc))
            return
        QMessageBox.information(self, tr("app_title"), tr("export_done").format(path))

    def _reload_backup_menu(self) -> None:
        """Reconstruit le sous-menu « Ouvrir un backup » ; l'action est grisée s'il n'y a aucun backup (ou aucun projet ouvert)."""
        menu = getattr(self, "backup_open_menu", None)
        if menu is None:
            return
        menu.clear()
        if self.project is None:
            menu.setEnabled(False)
            return
        entries = backup.list_backups(self.project.root)
        menu.setEnabled(bool(entries))
        for entry in entries:
            label = f"{entry.get('label', entry['id'])} — {str(entry.get('created', ''))[:16]}"
            action = menu.addAction(label)
            action.triggered.connect(lambda checked=False, bid=entry["id"]: self._open_backup(bid))

    def _do_backup(self) -> None:
        """Crée un backup (freeze) du projet après sauvegarde, avec label demandé."""
        if not self._ensure_project():
            return
        self.save_all()
        label, ok = QInputDialog.getText(self, tr("new_backup"), tr("backup_label"))
        if not ok:
            return
        entry = backup.create_backup(self.project.root, label.strip())
        self._reload_backup_menu()
        QMessageBox.information(self, tr("app_title"), tr("backup_done").format(entry.get("label", entry["id"])))

    def _open_backup(self, bid: str) -> None:
        """Charge un backup en mémoire par-dessus le projet courant (le disque n'est touché qu'à la sauvegarde)."""
        if not self._ensure_project():
            return
        self.save_all()
        QMessageBox.information(self, tr("app_title"), tr("backup_applied"))
        self.open_project(self.project.root, from_backup=True, backup_id=bid)

    def _open_backup_from_home(self, root: str, bid: str) -> None:
        """Ouvre un projet depuis un backup (depuis la page d'accueil)."""
        self.open_project(root, from_backup=True, backup_id=bid)

    def _manage_backups(self) -> None:
        """Ouvre le gestionnaire de backups (liste, ouvrir, écraser, supprimer, nouveau projet depuis backup)."""
        if not self._ensure_project():
            return
        self.save_all()
        dialog = BackupDialog(self.project.root, self, project=self.project)
        dialog.openRequested.connect(self._open_backup)
        dialog.createProjectFromBackupRequested.connect(lambda dest: self.open_project(dest, from_backup=True))
        dialog.exec()
        self._reload_backup_menu()

    def closeEvent(self, event: QCloseEvent) -> None:
        """À la fermeture : popup sauvegarder/ignorer/annuler si état non sauvegardé (dirty OU backup ouvert non sauvegardé) ;
        « Sauvegarder » depuis un backup passe par la double popup de confirmation d'override (dans save_all)."""
        backup_unsaved = self.from_backup and not self.backup_save_warned
        if self.dirty or backup_unsaved:
            answer = QMessageBox.question(
                self,
                tr("app_title"),
                tr("save_changes_q"),
                QMessageBox.StandardButton.Save
                | QMessageBox.StandardButton.Discard
                | QMessageBox.StandardButton.Cancel,
            )
            if answer == QMessageBox.StandardButton.Cancel:
                event.ignore()
                return
            if answer == QMessageBox.StandardButton.Save:
                self.save_all()
            if backup_unsaved:
                super().closeEvent(event)  # rien d'autre à écrire : le disque reste inchangé
                return
        else:
            self._save_current_document()
            if self.project is not None:
                self.project.force_save()
        super().closeEvent(event)
