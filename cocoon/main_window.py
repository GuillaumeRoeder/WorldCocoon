from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFileDialog,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QSplitter,
    QStackedWidget,
    QTreeWidgetItem,
)

from . import storage
from .editor import Editor
from .home_page import HomePage
from .recents import add_recent
from .exporters import export_docx, export_odt, export_pdf
from .i18n import current_language, set_language, tr
from .manuscript import build_manuscript
from .project import Project
from .side_panel import SidePanel
from .tree_widget import ROLE_ID, ROLE_PARENT, ROLE_TYPE, ProjectTree


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.project = None
        self.current_doc_id = None
        self.current_wiki = None
        self._build_ui()
        self._retranslate()
        self.resize(1200, 800)

    def _build_ui(self):
        self.stack = QStackedWidget()
        self.home = HomePage()
        self.home.newProjectRequested.connect(self.new_project)
        self.home.openProjectRequested.connect(self.open_project_dialog)
        self.home.openRecentRequested.connect(self.open_project)
        self.stack.addWidget(self.home)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.tree = ProjectTree()
        self.tree.itemClicked.connect(self._on_tree_clicked)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._on_tree_context_menu)
        self.tree.orderChanged.connect(self._on_tree_order_changed)
        self.editor = Editor()
        self.editor.textChanged.connect(self._on_text_changed)
        self.side = SidePanel()
        self.side.btn_category.clicked.connect(self._on_new_category)
        self.side.btn_note.clicked.connect(self._on_new_note)
        self.side.wiki_tree.itemClicked.connect(self._on_wiki_clicked)
        self.side.notes_edit.textChanged.connect(self._on_notes_changed)
        self.side.wiki_edit.textChanged.connect(self._on_wiki_note_changed)
        splitter.addWidget(self.tree)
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
        self._update_status()

    def _build_menus(self):
        self.menuBar().clear()
        menu_file = self.menuBar().addMenu(tr("menu_file"))
        action_new = menu_file.addAction(tr("new_project"))
        action_new.triggered.connect(self.new_project)
        action_open = menu_file.addAction(tr("open_project"))
        action_open.triggered.connect(self.open_project_dialog)
        action_close = menu_file.addAction(tr("close_project"))
        action_close.triggered.connect(self.close_project)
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
        self.side.btn_category.setText(tr("new_category"))
        self.side.btn_note.setText(tr("new_note"))
        self._build_menus()
        self._update_status()

    def change_language(self, lang):
        set_language(lang)
        self._retranslate()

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
        self.current_doc_id = None
        self.current_wiki = None
        add_recent(folder, name.strip())
        self._reload_tree()
        self._reload_wiki()
        self.stack.setCurrentWidget(self.editor_page)
        self.setWindowTitle(f"{tr('app_title')} — {name.strip()}")

    def open_project_dialog(self):
        folder = QFileDialog.getExistingDirectory(self, tr("choose_folder"))
        if folder:
            self.open_project(folder)

    def open_project(self, folder):
        project = Project.open(folder)
        if project is None:
            QMessageBox.warning(self, tr("app_title"), tr("not_a_project"))
            return False
        self.project = project
        self.current_doc_id = None
        self.current_wiki = None
        self.editor.blockSignals(True)
        self.editor.clear()
        self.editor.blockSignals(False)
        self.side.notes_edit.blockSignals(True)
        self.side.notes_edit.clear()
        self.side.notes_edit.blockSignals(False)
        add_recent(folder, project.data.get("name", ""))
        self._reload_tree()
        self._reload_wiki()
        self.stack.setCurrentWidget(self.editor_page)
        self.setWindowTitle(f"{tr('app_title')} — {project.data.get('name', '')}")
        self._update_status()
        return True

    def close_project(self):
        self._save_current_document()
        if self.project is not None:
            self.project.save()
        self.project = None
        self.current_doc_id = None
        self.current_wiki = None
        self.editor.blockSignals(True)
        self.editor.clear()
        self.editor.blockSignals(False)
        self._reload_tree()
        self._reload_wiki()
        self.home.refresh()
        self.stack.setCurrentWidget(self.home)
        self.setWindowTitle(tr("app_title"))
        self._update_status()

    def _find_item(self, item_id, parent_item=None):
        if parent_item is None:
            items = [self.tree.topLevelItem(i) for i in range(self.tree.topLevelItemCount())]
        else:
            items = [parent_item.child(i) for i in range(parent_item.childCount())]
        for item in items:
            if item.data(0, ROLE_ID) == item_id:
                return item
            found = self._find_item(item_id, item)
            if found is not None:
                return found
        return None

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
            self.tree.build(self.project.data["tree"])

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

    def _reload_wiki(self):
        self.side.wiki_tree.clear()
        if self.project is None:
            return
        for category in self.project.data["wiki"]:
            cat_item = QTreeWidgetItem(self.side.wiki_tree)
            cat_item.setText(0, category["title"] or tr("untitled"))
            cat_item.setData(0, ROLE_ID, category["id"])
            cat_item.setData(0, ROLE_TYPE, "wiki_category")
            for note in category["notes"]:
                note_item = QTreeWidgetItem(cat_item)
                note_item.setText(0, note["title"] or tr("untitled"))
                note_item.setData(0, ROLE_ID, note["id"])
                note_item.setData(0, ROLE_TYPE, "wiki_note")

    def _on_tree_clicked(self, item, column):
        if self.project is None or item is None:
            return
        self._save_current_document()
        doc_id = item.data(0, ROLE_ID)
        self.current_doc_id = doc_id
        self.editor.blockSignals(True)
        self.editor.setHtml(self.project.load_document(doc_id))
        self.editor.blockSignals(False)
        self.side.notes_edit.blockSignals(True)
        self.side.notes_edit.setHtml(self.project.get_notes(doc_id))
        self.side.notes_edit.blockSignals(False)
        self._update_status()

    def _save_current_document(self):
        if self.project is not None and self.current_doc_id is not None:
            self.project.save_document(self.current_doc_id, self.editor.toHtml())

    def _on_text_changed(self):
        self._save_current_document()
        self._update_status()

    def _on_notes_changed(self):
        if self.project is not None and self.current_doc_id is not None:
            self.project.set_notes(self.current_doc_id, self.side.notes_edit.toHtml())

    def _update_status(self):
        words = self.editor.word_count()
        chars = self.editor.char_count()
        self.status.setText(f"{words} {tr('words')} · {chars} {tr('chars')}")

    def _ask_add_node(self, parent_id):
        title, ok = QInputDialog.getText(self, tr("add_node"), tr("node_name"))
        if not ok or not title.strip():
            return
        node = self.project.add_node(parent_id, title.strip())
        self._reload_tree(reveal_id=node["id"])

    def _ask_wrap_selection(self):
        node_ids = [item.data(0, ROLE_ID) for item in self.tree.selectedItems()]
        if not node_ids:
            return
        title, ok = QInputDialog.getText(self, tr("wrap_selection"), tr("node_name"))
        if not ok or not title.strip():
            return
        parent = self.project.wrap_in_parent(node_ids, title.strip())
        if parent is not None:
            self._reload_tree(reveal_id=parent["id"])

    def _on_tree_context_menu(self, pos):
        if not self._ensure_project():
            return
        item = self.tree.itemAt(pos)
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
        elif chosen == action_rename and item is not None:
            title, ok = QInputDialog.getText(self, tr("rename"), tr("item_title"), text=item.text(0))
            if ok and title.strip():
                self.project.rename(item.data(0, ROLE_ID), title.strip())
                self._reload_tree()
        elif chosen == action_delete and item is not None:
            item_id = item.data(0, ROLE_ID)
            self.project.remove(item_id)
            if item_id == self.current_doc_id:
                self.current_doc_id = None
                self.editor.blockSignals(True)
                self.editor.clear()
                self.editor.blockSignals(False)
            self._reload_tree()
            self._update_status()

    def _ensure_project(self):
        if self.project is None:
            QMessageBox.warning(self, tr("app_title"), tr("no_project"))
            return False
        return True

    def _on_new_category(self):
        if not self._ensure_project():
            return
        title, ok = QInputDialog.getText(self, tr("new_category"), tr("category_name"))
        if not ok:
            return
        self.project.add_wiki_category(title.strip())
        self._reload_wiki()

    def _on_new_note(self):
        if not self._ensure_project():
            return
        wiki = self.project.data["wiki"]
        if not wiki:
            self.project.add_wiki_category(tr("default_category"))
            wiki = self.project.data["wiki"]
        item = self.side.wiki_tree.currentItem()
        if item is not None and item.data(0, ROLE_TYPE) == "wiki_note":
            item = item.parent()
        category_id = item.data(0, ROLE_ID) if item is not None else wiki[0]["id"]
        title, ok = QInputDialog.getText(self, tr("new_note"), tr("note_title"))
        if not ok:
            return
        self.project.add_wiki_note(category_id, title.strip())
        self._reload_wiki()

    def _on_wiki_clicked(self, item, column):
        if self.project is None or item.data(0, ROLE_TYPE) != "wiki_note":
            return
        category_id = item.parent().data(0, ROLE_ID)
        note_id = item.data(0, ROLE_ID)
        self.current_wiki = (category_id, note_id)
        note = self.project.get_wiki_note(category_id, note_id)
        self.side.wiki_edit.blockSignals(True)
        self.side.wiki_edit.setPlainText(note["content"] if note else "")
        self.side.wiki_edit.blockSignals(False)

    def _on_wiki_note_changed(self):
        if self.project is not None and self.current_wiki is not None:
            category_id, note_id = self.current_wiki
            self.project.set_wiki_note(category_id, note_id, self.side.wiki_edit.toPlainText())

    def _on_tree_order_changed(self):
        if not self._ensure_project():
            return
        self.project.data["tree"] = self.tree.collect_nodes()
        self.project.save()

    def export_manuscript(self, kind):
        if not self._ensure_project():
            return
        self._save_current_document()
        filters = {"pdf": "PDF (*.pdf)", "odt": "OpenDocument (*.odt)", "docx": "Word (*.docx)"}
        default_name = self.project.data.get("name") or "manuscrit"
        path, _selected = QFileDialog.getSaveFileName(self, tr("menu_export"), default_name, filters[kind])
        if not path:
            return
        manuscript = build_manuscript(self.project)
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

    def closeEvent(self, event):
        self._save_current_document()
        if self.project is not None:
            self.project.save()
        super().closeEvent(event)
