import copy
import shutil
from pathlib import Path

from PySide6.QtCore import QSettings, QSize, Qt
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QSplitter,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..core import backup, storage
from ..core.exporters import export_docx, export_odt, export_pdf
from ..core.i18n import current_language, set_language, tr
from ..core.manuscript import build_manuscript
from ..core.project import Project
from ..core.recents import add_recent, load_recents, remove_recent
from .backup_dialog import BackupDialog
from .editor import Editor
from .home_page import HomePage
from .icons import castle_icon
from .side_panel import SidePanel
from .sticker_dialog import StickerDialog
from .tree_widget import ROLE_ID, ROLE_PARENT, ProjectTree, color_icon


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.project = None
        self.current_doc_id = None
        self.current_wiki = None
        self.pending_docs = {}
        self.dirty = False
        self.from_backup = False
        self.backup_save_warned = False
        self.backup_save_refused = False
        self._build_ui()
        self.setWindowIcon(castle_icon(32))
        self._retranslate()
        self.resize(1200, 800)

    def _build_ui(self):
        self.stack = QStackedWidget()
        self.home = HomePage()
        self.home.newProjectRequested.connect(self.new_project)
        self.home.openProjectRequested.connect(self.open_project_dialog)
        self.home.openRecentRequested.connect(self.open_project)
        self.home.openBackupRequested.connect(self._open_backup_from_home)
        self.home.deleteProjectRequested.connect(self._delete_project)
        self.stack.addWidget(self.home)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        tree_container = QWidget()
        tree_layout = QVBoxLayout(tree_container)
        tree_layout.setContentsMargins(0, 0, 0, 0)
        self.tree = ProjectTree()
        self.tree.itemClicked.connect(self._on_tree_clicked)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._on_tree_context_menu)
        self.tree.orderChanged.connect(self._on_tree_order_changed)
        self.btn_delete_node = QPushButton(tr("delete"))
        self.btn_delete_node.clicked.connect(self._delete_selected_nodes)
        tree_layout.addWidget(self.tree)
        tree_layout.addWidget(self.btn_delete_node)
        self.editor = Editor()
        self.editor.textChanged.connect(self._on_text_changed)
        self.side = SidePanel()
        self.side.wiki_tree.itemClicked.connect(self._on_wiki_clicked)
        self.side.wiki_tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.side.wiki_tree.customContextMenuRequested.connect(self._on_wiki_context_menu)
        self.side.wiki_tree.orderChanged.connect(self._on_wiki_order_changed)
        self.side.btn_delete_wiki.clicked.connect(self._delete_selected_wikinodes)
        self.side.notes_edit.textChanged.connect(self._on_notes_changed)
        self.side.wiki_edit.textChanged.connect(self._on_wiki_note_changed)
        splitter.addWidget(tree_container)
        splitter.addWidget(self.editor)
        splitter.addWidget(self.side)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 3)
        splitter.setStretchFactor(2, 1)
        self.editor_page = splitter
        self.stack.addWidget(splitter)
        self.setCentralWidget(self.stack)
        self.stack.setCurrentWidget(self.home)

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
        self.btn_home = QToolButton()
        self.btn_home.setAutoRaise(True)
        self.btn_home.setIcon(castle_icon(22))
        self.btn_home.setIconSize(QSize(22, 22))
        self.btn_home.clicked.connect(self._go_home)
        self._sync_mode_radios()
        self._update_status()

    def _build_menus(self):
        self.menuBar().clear()
        self.menuBar().setCornerWidget(self.btn_home, Qt.Corner.TopLeftCorner)
        menu_file = self.menuBar().addMenu(tr("menu_file"))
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
        self.backup_open_menu.aboutToShow.connect(self._reload_backup_menu)
        action_manage = menu_file.addAction(tr("manage_backups"))
        action_manage.triggered.connect(self._manage_backups)
        menu_file.addSeparator()
        action_quit = menu_file.addAction(tr("quit"))
        action_quit.triggered.connect(self.close)
        menu_lang = self.menuBar().addMenu(tr("menu_language"))
        for lang, label in (("fr", "Français"), ("en", "English")):
            action = menu_lang.addAction(label)
            action.triggered.connect(lambda checked=False, value=lang: self.change_language(value))
        menu_export = self.menuBar().addMenu(tr("menu_export"))
        for kind, key in (("pdf", "export_pdf"), ("odt", "export_odt"), ("docx", "export_docx")):
            action = menu_export.addAction(tr(key))
            action.triggered.connect(lambda checked=False, k=kind: self.export_manuscript(k))

    def _retranslate(self):
        if self.project is None:
            self.setWindowTitle(tr("app_title"))
        else:
            self.setWindowTitle(f"{tr('app_title')} — {self.project.data.get('name', '')}")
        self.home.retranslate()
        self.side.setTabText(0, tr("tab_notes"))
        self.side.setTabText(1, tr("tab_wiki"))
        self.btn_delete_node.setText(tr("delete"))
        self.side.btn_delete_wiki.setText(tr("delete"))
        self.mode_label.setText(tr("save_mode"))
        self.radio_auto.setText(tr("mode_auto"))
        self.radio_manual.setText(tr("mode_manual"))
        self.btn_backup.setText(tr("backup"))
        self.btn_home.setToolTip(tr("home_button"))
        self._build_menus()
        self._update_status()

    def change_language(self, lang):
        set_language(lang)
        self._retranslate()

    def _save_mode(self):
        if self.project is not None:
            return self.project.get_save_mode()
        return QSettings("WorldCocoon", "Cocoon").value("save_mode", "auto")

    def _set_save_mode(self, mode):
        QSettings("WorldCocoon", "Cocoon").setValue("save_mode", mode)
        if self.project is not None:
            self.project.set_save_mode(mode)
            self.project.autosave = mode == "auto" and not self.from_backup
        self._sync_mode_radios()
        if mode == "auto":
            self.save_all()

    def _sync_mode_radios(self):
        mode = self._save_mode()
        self.radio_auto.blockSignals(True)
        self.radio_manual.blockSignals(True)
        self.radio_auto.setChecked(mode == "auto")
        self.radio_manual.setChecked(mode != "auto")
        self.radio_auto.blockSignals(False)
        self.radio_manual.blockSignals(False)

    def save_all(self):
        if self.project is None:
            return
        if not self._confirm_first_save():
            return
        self._flush_pending_docs()
        self.project.save()
        self.dirty = False
        self._update_status()

    def _flush_pending_docs(self):
        for doc_id, html in self.pending_docs.items():
            self.project.save_document(doc_id, html)
        self.pending_docs.clear()

    def _save_current_document(self):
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

    def _confirm_first_save(self):
        if not self.from_backup or self.backup_save_warned:
            return True
        if self.backup_save_refused:
            return False
        answer = QMessageBox.question(
            self,
            tr("app_title"),
            tr("backup_save_warn"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            self.backup_save_refused = True
            return False
        answer = QMessageBox.question(
            self,
            tr("app_title"),
            tr("backup_save_sure"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            self.backup_save_refused = True
            return False
        self.backup_save_warned = True
        if self.project is not None:
            self.project.force_save()
        return True

    def _mark_dirty(self):
        self.dirty = True
        self._update_status()

    def _touch(self):
        if self._save_mode() == "manual":
            self._mark_dirty()

    def new_project(self):
        folder = QFileDialog.getExistingDirectory(self, tr("choose_folder"))
        if not folder:
            return
        if storage.project_file(folder).exists():
            QMessageBox.warning(self, tr("app_title"), tr("project_exists"))
            return
        name, ok = QInputDialog.getText(self, tr("new_project"), tr("project_name"))
        if not ok or not name.strip():
            return
        self.project = Project.create(folder, name.strip(), current_language())
        default_mode = str(QSettings("WorldCocoon", "Cocoon").value("save_mode", "auto"))
        self.project.set_save_mode(default_mode)
        self.project.autosave = default_mode == "auto"
        self._sync_mode_radios()
        self.current_doc_id = None
        self.current_wiki = None
        self.pending_docs.clear()
        self.dirty = False
        self.from_backup = False
        self.backup_save_warned = False
        self.backup_save_refused = False
        default_node = self.project.add_node(title=tr("default_node"))
        add_recent(folder, name.strip())
        self._reload_tree(reveal_id=default_node["id"])
        self._reload_wiki()
        self._reload_backup_menu()
        self.stack.setCurrentWidget(self.editor_page)
        self.setWindowTitle(f"{tr('app_title')} — {name.strip()}")

    def open_project_dialog(self):
        folder = QFileDialog.getExistingDirectory(self, tr("choose_folder"))
        if folder:
            self.open_project(folder)

    def _delete_project(self, path):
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

    def open_project(self, folder, from_backup=False, backup_id=None):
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
        self.from_backup = from_backup or backup_id is not None
        self.backup_save_warned = False
        self.backup_save_refused = False
        self.project.autosave = project.get_save_mode() == "auto" and not self.from_backup
        self._sync_mode_radios()
        self.current_doc_id = None
        self.current_wiki = None
        self.pending_docs.clear()
        self.dirty = False
        self.editor.blockSignals(True)
        self.editor.clear()
        self.editor.blockSignals(False)
        self.side.notes_edit.blockSignals(True)
        self.side.notes_edit.clear()
        self.side.notes_edit.blockSignals(False)
        add_recent(folder, project.data.get("name", ""))
        self._reload_tree()
        self._reload_wiki()
        self._reload_backup_menu()
        self.stack.setCurrentWidget(self.editor_page)
        self.setWindowTitle(f"{tr('app_title')} — {project.data.get('name', '')}")
        self._update_status()
        return True

    def close_project(self):
        if self.dirty:
            self.save_all()
        elif self.project is not None:
            self._save_current_document()
            self.project.save()
        self.project = None
        self.current_doc_id = None
        self.current_wiki = None
        self.pending_docs.clear()
        self.dirty = False
        self.editor.blockSignals(True)
        self.editor.clear()
        self.editor.blockSignals(False)
        self._reload_tree()
        self._reload_wiki()
        self.home.refresh()
        self.stack.setCurrentWidget(self.home)
        self.setWindowTitle(tr("app_title"))
        self._update_status()

    def _go_home(self):
        if self.project is None:
            self.stack.setCurrentWidget(self.home)
            return
        if self.from_backup and not self.backup_save_warned and not self.backup_save_refused:
            if not self._confirm_first_save():
                return
            self.save_all()
        elif self.dirty or self.pending_docs:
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
                self.save_all()
            else:
                self.pending_docs.clear()
                self.dirty = False
        self.close_project()

    def _find_item(self, item_id):
        return self.tree.find_item(item_id)

    def _reload_tree(self, reveal_id=None):
        expanded = set()

        def _collect(item):
            if item.isExpanded():
                expanded.add(item.data(0, ROLE_ID))
            for index in range(item.childCount()):
                _collect(item.child(index))

        for index in range(self.tree.topLevelItemCount()):
            _collect(self.tree.topLevelItem(index))
        self.tree.clear()
        if self.project is not None:
            stickers = {s["id"]: s["color"] for s in self.project.data.get("stickers", [])}
            self.tree.build_with_trash(
                self.project.data["tree"],
                self.project.data.get("trash", []),
                tr("trash"),
                stickers,
            )

        def _apply(item):
            if item.data(0, ROLE_ID) in expanded:
                item.setExpanded(True)
            for index in range(item.childCount()):
                _apply(item.child(index))

        for index in range(self.tree.topLevelItemCount()):
            _apply(self.tree.topLevelItem(index))
        if reveal_id is not None:
            item = self._find_item(reveal_id)
            if item is not None:
                parent = item.parent()
                while parent is not None:
                    parent.setExpanded(True)
                    parent = parent.parent()
                item.setExpanded(True)

    def _reload_wiki(self, reveal_id=None):
        self.side.wiki_tree.clear()
        if self.project is None:
            return
        self.side.wiki_tree.build_with_trash(
            self.project.data["wiki"],
            self.project.data.get("wiki_trash", []),
            tr("trash"),
        )
        if reveal_id is not None:
            item = self.side.wiki_tree.find_item(reveal_id)
            if item is not None:
                parent = item.parent()
                while parent is not None:
                    parent.setExpanded(True)
                    parent = parent.parent()

    def _on_tree_clicked(self, item, column):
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
        self.editor.setHtml(html)
        self.editor.blockSignals(False)
        self.side.notes_edit.blockSignals(True)
        self.side.notes_edit.setHtml(self.project.get_notes(doc_id))
        self.side.notes_edit.blockSignals(False)
        self._update_status()

    def _on_text_changed(self):
        self._save_current_document()
        self._update_status()

    def _on_notes_changed(self):
        if self.project is not None and self.current_doc_id is not None:
            self.project.set_notes(self.current_doc_id, self.side.notes_edit.toHtml())
            self._touch()

    def _update_status(self):
        words = self.editor.word_count()
        chars = self.editor.char_count()
        text = f"{words} {tr('words')} · {chars} {tr('chars')}"
        if self.dirty:
            text += f"  ● {tr('unsaved_changes')}"
        self.status.setText(text)

    def _ask_add_node(self, parent_id):
        title, ok = QInputDialog.getText(self, tr("add_node"), tr("node_name"))
        if not ok or not title.strip():
            return
        node = self.project.add_node(parent_id, title.strip())
        self._touch()
        self._reload_tree(reveal_id=node["id"])

    def _ask_wrap_selection(self):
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

    def _on_tree_context_menu(self, pos):
        if not self._ensure_project():
            return
        item = self.tree.itemAt(pos)
        if item is not None and self.tree.is_in_trash(item):
            menu = QMenu(self)
            action_empty = menu.addAction(tr("empty_trash"))
            chosen = menu.exec(self.tree.viewport().mapToGlobal(pos))
            if chosen == action_empty:
                self.project.empty_trash()
                self._touch()
                self._reload_tree()
            return
        menu = QMenu(self)
        action_add = action_child = action_sibling = action_wrap = None
        action_rename = action_delete = None
        if item is None:
            action_add = menu.addAction(tr("add_node"))
        else:
            action_child = menu.addAction(tr("add_child_node"))
            action_sibling = menu.addAction(tr("add_sibling_node"))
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
                action = sticker_menu.addAction(color_icon(sticker["color"]), sticker.get("label") or sticker["color"])
                action.setCheckable(True)
                action.setChecked(current_sticker == sticker["id"])
                action.setData(sticker["id"])
            menu.addSeparator()
            action_rename = menu.addAction(tr("rename"))
            action_delete = menu.addAction(tr("delete"))
        chosen = menu.exec(self.tree.viewport().mapToGlobal(pos))
        if chosen is None:
            return
        if chosen == action_add:
            self._ask_add_node(None)
        elif chosen == action_child:
            self._ask_add_node(item.data(0, ROLE_ID))
        elif chosen == action_sibling:
            self._ask_add_node(item.data(0, ROLE_PARENT))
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

    def _manage_stickers(self):
        dialog = StickerDialog(self.project, self)
        dialog.changed.connect(self._reload_tree)
        dialog.exec()

    def _ensure_project(self):
        if self.project is None:
            QMessageBox.warning(self, tr("app_title"), tr("no_project"))
            return False
        return True

    def _delete_selected_nodes(self):
        if self.project is None:
            return
        items = [item for item in self.tree.selectedItems() if not self.tree.is_in_trash(item)]
        if not items:
            return
        for item in items:
            self.project.move_to_trash(item.data(0, ROLE_ID))
        self._touch()
        if self.current_doc_id is not None and self.project.find(self.current_doc_id) is None:
            self.current_doc_id = None
            self.editor.blockSignals(True)
            self.editor.clear()
            self.editor.blockSignals(False)
        self._reload_tree()
        self._update_status()

    def _ask_add_wikinode(self, parent_id):
        title, ok = QInputDialog.getText(self, tr("new_wikinode"), tr("node_name"))
        if not ok or not title.strip():
            return
        node = self.project.add_wikinode(parent_id, title.strip())
        self._touch()
        self._reload_wiki(reveal_id=node["id"])

    def _on_wiki_context_menu(self, pos):
        if self.project is None:
            return
        item = self.side.wiki_tree.itemAt(pos)
        if item is not None and self.side.wiki_tree.is_in_trash(item):
            menu = QMenu(self)
            action_empty = menu.addAction(tr("empty_trash"))
            chosen = menu.exec(self.side.wiki_tree.viewport().mapToGlobal(pos))
            if chosen == action_empty:
                self.project.empty_wiki_trash()
                self._touch()
                self._reload_wiki()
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
        chosen = menu.exec(self.side.wiki_tree.viewport().mapToGlobal(pos))
        if chosen is None:
            return
        if chosen == action_add:
            self._ask_add_wikinode(None)
        elif chosen == action_child:
            self._ask_add_wikinode(item.data(0, ROLE_ID))
        elif chosen == action_sibling:
            self._ask_add_wikinode(item.data(0, ROLE_PARENT))
        elif chosen == action_rename and item is not None:
            title, ok = QInputDialog.getText(self, tr("rename"), tr("item_title"), text=item.text(0))
            if ok and title.strip():
                self.project.rename_wikinode(item.data(0, ROLE_ID), title.strip())
                self._touch()
                self._reload_wiki()
        elif chosen == action_delete and item is not None:
            wid = item.data(0, ROLE_ID)
            self.project.move_wikinode_to_trash(wid)
            self._touch()
            if self.current_wiki == wid:
                self.current_wiki = None
                self.side.wiki_edit.blockSignals(True)
                self.side.wiki_edit.clear()
                self.side.wiki_edit.blockSignals(False)
            self._reload_wiki()

    def _on_wiki_clicked(self, item, column):
        if self.project is None or item is None:
            return
        if self.side.wiki_tree.is_in_trash(item):
            return
        wid = item.data(0, ROLE_ID)
        self.current_wiki = wid
        node = self.project.get_wikinode(wid)
        self.side.wiki_edit.blockSignals(True)
        self.side.wiki_edit.setPlainText(node["content"] if node else "")
        self.side.wiki_edit.blockSignals(False)

    def _on_wiki_note_changed(self):
        if self.project is not None and self.current_wiki is not None:
            self.project.set_wikinode_content(self.current_wiki, self.side.wiki_edit.toPlainText())
            self._touch()

    def _delete_selected_wikinodes(self):
        if self.project is None:
            return
        items = [item for item in self.side.wiki_tree.selectedItems() if not self.side.wiki_tree.is_in_trash(item)]
        if not items:
            return
        for item in items:
            self.project.move_wikinode_to_trash(item.data(0, ROLE_ID))
        self._touch()
        if self.current_wiki is not None and self.project.get_wikinode(self.current_wiki) is None:
            self.current_wiki = None
            self.side.wiki_edit.blockSignals(True)
            self.side.wiki_edit.clear()
            self.side.wiki_edit.blockSignals(False)
        self._reload_wiki()

    def _on_wiki_order_changed(self):
        if self.project is None:
            return
        wiki, wiki_trash = self.side.wiki_tree.collect_with_trash()
        self.project.data["wiki"] = wiki
        self.project.data["wiki_trash"] = wiki_trash
        self.project.save()
        self._touch()

    def _on_tree_order_changed(self):
        if self.project is None:
            return
        nodes, trash = self.tree.collect_with_trash()
        self.project.data["tree"] = nodes
        self.project.data["trash"] = trash
        self.project.save()
        self._touch()

    def export_manuscript(self, kind):
        if not self._ensure_project():
            return
        self._save_current_document()
        filters = {"pdf": "PDF (*.pdf)", "odt": "OpenDocument (*.odt)", "docx": "Word (*.docx)"}
        default_name = self.project.data.get("name") or "manuscrit"
        path, _selected = QFileDialog.getSaveFileName(self, tr("menu_export"), default_name, filters[kind])
        if not path:
            return
        manuscript = build_manuscript(self.project, self.pending_docs)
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

    def _reload_backup_menu(self):
        menu = getattr(self, "backup_open_menu", None)
        if menu is None:
            return
        menu.clear()
        if self.project is None:
            return
        for entry in backup.list_backups(self.project.root):
            label = f"{entry.get('label', entry['id'])} — {str(entry.get('created', ''))[:16]}"
            action = menu.addAction(label)
            action.triggered.connect(lambda checked=False, bid=entry["id"]: self._open_backup(bid))

    def _do_backup(self):
        if not self._ensure_project():
            return
        self.save_all()
        label, ok = QInputDialog.getText(self, tr("new_backup"), tr("backup_label"))
        if not ok:
            return
        entry = backup.create_backup(self.project.root, label.strip())
        self._reload_backup_menu()
        QMessageBox.information(self, tr("app_title"), tr("backup_done").format(entry.get("label", entry["id"])))

    def _open_backup(self, bid):
        if not self._ensure_project():
            return
        self.save_all()
        QMessageBox.information(self, tr("app_title"), tr("backup_applied"))
        self.open_project(self.project.root, from_backup=True, backup_id=bid)

    def _open_backup_from_home(self, root, bid):
        self.open_project(root, from_backup=True, backup_id=bid)

    def _manage_backups(self):
        if not self._ensure_project():
            return
        self.save_all()
        dialog = BackupDialog(self.project.root, self)
        dialog.openRequested.connect(self._open_backup)
        dialog.createProjectFromBackupRequested.connect(lambda dest: self.open_project(dest, from_backup=True))
        dialog.exec()
        self._reload_backup_menu()

    def closeEvent(self, event):
        if self.from_backup and not self.backup_save_warned and not self.backup_save_refused:
            if self._confirm_first_save():
                self.save_all()
            super().closeEvent(event)
            return
        if self.dirty:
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
        else:
            self._save_current_document()
            if self.project is not None:
                self.project.save()
        super().closeEvent(event)
