import uuid
from pathlib import Path

from . import storage


def new_id():
    return uuid.uuid4().hex[:12]


class Project:
    def __init__(self, root, data):
        self.root = root
        self.data = data
        self.autosave = True
        self.view_dir = None

    @classmethod
    def open(cls, root):
        data = storage.load_project(root)
        if data is None:
            return None
        return cls(root, data)

    @classmethod
    def create(cls, root, name, language):
        data = storage.create_project(root, name, language)
        return cls(root, data)

    def save(self):
        if self.autosave:
            storage.save_project(self.root, self.data)

    def get_save_mode(self):
        return self.data.get("save_mode", "auto")

    def set_save_mode(self, mode):
        self.data["save_mode"] = mode
        storage.save_project(self.root, self.data)

    def add_node(self, parent_id=None, title=""):
        node = {"id": new_id(), "type": "node", "title": title, "sticker": None, "children": []}
        storage.write_document(self.root, node["id"], "")
        self._insert(parent_id, node)
        self.save()
        return node

    def _insert(self, parent_id, node):
        if parent_id is None:
            self.data["tree"].append(node)
            return
        parent = self.find(parent_id)
        if parent is not None:
            parent["children"].append(node)

    def wrap_in_parent(self, node_ids, title=""):
        if not node_ids:
            return None
        parent_node = {"id": new_id(), "type": "node", "title": title, "sticker": None, "children": []}
        storage.write_document(self.root, parent_node["id"], "")
        if not self._wrap_into(self.data["tree"], set(node_ids), parent_node):
            return None
        self.save()
        return parent_node

    def _wrap_into(self, nodes, node_ids, parent_node):
        if not any(node["id"] in node_ids for node in nodes):
            for node in nodes:
                if self._wrap_into(node["children"], node_ids, parent_node):
                    return True
            return False
        parent_node["children"] = [node for node in nodes if node["id"] in node_ids]
        new_nodes = []
        inserted = False
        for node in nodes:
            if node["id"] in node_ids:
                if not inserted:
                    new_nodes.append(parent_node)
                    inserted = True
            else:
                new_nodes.append(node)
        nodes[:] = new_nodes
        return True

    def find(self, item_id, nodes=None):
        if nodes is None:
            nodes = self.data["tree"]
        for node in nodes:
            if node["id"] == item_id:
                return node
            found = self.find(item_id, node.get("children", []))
            if found is not None:
                return found
        return None

    def remove(self, item_id):
        def _remove(nodes):
            for index, node in enumerate(nodes):
                if node["id"] == item_id:
                    nodes.pop(index)
                    return True
                if _remove(node.get("children", [])):
                    return True
            return False

        _remove(self.data["tree"])
        self.data["notes"].pop(item_id, None)
        self.save()

    def rename(self, item_id, title):
        node = self.find(item_id)
        if node is not None:
            node["title"] = title
            self.save()

    def list_stickers(self):
        return self.data.setdefault("stickers", [])

    def add_sticker(self, color, label=""):
        sticker = {"id": new_id(), "color": color, "label": label}
        self.data.setdefault("stickers", []).append(sticker)
        self.save()
        return sticker

    def remove_sticker(self, sticker_id):
        self.data["stickers"] = [s for s in self.data.get("stickers", []) if s["id"] != sticker_id]

        def _clear(nodes):
            for node in nodes:
                if node.get("sticker") == sticker_id:
                    node["sticker"] = None
                _clear(node.get("children", []))

        _clear(self.data["tree"])
        self.save()

    def set_node_sticker(self, node_id, sticker_id):
        node = self.find(node_id)
        if node is not None:
            node["sticker"] = sticker_id
            self.save()

    def force_save(self):
        storage.save_project(self.root, self.data)

    def load_document(self, doc_id):
        if self.view_dir is not None:
            overlay = Path(self.view_dir) / "documents" / f"{doc_id}.html"
            if overlay.exists():
                return overlay.read_text(encoding="utf-8")
        return storage.read_document(self.root, doc_id)

    def save_document(self, doc_id, html):
        storage.write_document(self.root, doc_id, html)

    def get_notes(self, doc_id):
        return self.data["notes"].get(doc_id, "")

    def set_notes(self, doc_id, html):
        self.data["notes"][doc_id] = html
        self.save()

    def add_wiki_category(self, title=""):
        category = {"id": new_id(), "title": title, "notes": []}
        self.data["wiki"].append(category)
        self.save()
        return category

    def add_wiki_note(self, category_id, title=""):
        note = {"id": new_id(), "title": title, "content": ""}
        category = self._find_category(category_id)
        if category is not None:
            category["notes"].append(note)
            self.save()
        return note

    def _find_category(self, category_id):
        for category in self.data["wiki"]:
            if category["id"] == category_id:
                return category
        return None

    def get_wiki_note(self, category_id, note_id):
        category = self._find_category(category_id)
        if category is None:
            return None
        for note in category["notes"]:
            if note["id"] == note_id:
                return note
        return None

    def set_wiki_note(self, category_id, note_id, content):
        note = self.get_wiki_note(category_id, note_id)
        if note is not None:
            note["content"] = content
            self.save()
