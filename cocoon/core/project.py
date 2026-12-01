import uuid
from pathlib import Path

from . import storage


def new_id():
    return uuid.uuid4().hex[:12]


def _normalize(data):
    data.setdefault("trash", [])
    data.setdefault("wiki_trash", [])
    wiki = []
    for entry in data.setdefault("wiki", []):
        if "notes" in entry:
            children = [
                {
                    "id": note.get("id") or new_id(),
                    "type": "wiki",
                    "title": note.get("title", ""),
                    "content": note.get("content", ""),
                    "children": [],
                }
                for note in entry.pop("notes")
            ]
            wiki.append({
                "id": entry.get("id") or new_id(),
                "type": "wiki",
                "title": entry.get("title", ""),
                "content": "",
                "children": children,
            })
        else:
            entry.setdefault("type", "wiki")
            entry.setdefault("content", "")
            entry.setdefault("children", [])
            wiki.append(entry)
    data["wiki"] = wiki
    return data


class Project:
    def __init__(self, root, data):
        self.root = root
        self.data = _normalize(data)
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

    def force_save(self):
        storage.save_project(self.root, self.data)

    def get_save_mode(self):
        return self.data.get("save_mode", "auto")

    def set_save_mode(self, mode):
        self.data["save_mode"] = mode
        storage.save_project(self.root, self.data)

    def add_node(self, parent_id=None, title=""):
        title = (title or "").strip()
        if not title:
            return None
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
        title = (title or "").strip()
        if not node_ids or not title:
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

    def _pop(self, item_id, nodes):
        for index, node in enumerate(nodes):
            if node["id"] == item_id:
                return nodes.pop(index)
            popped = self._pop(item_id, node.get("children", []))
            if popped is not None:
                return popped
        return None

    def move_to_trash(self, item_id):
        node = self._pop(item_id, self.data["tree"])
        if node is not None:
            self.data.setdefault("trash", []).append(node)
            self.save()
            return node
        return None

    def empty_trash(self):
        self.data["trash"] = []
        self.save()

    def rename(self, item_id, title):
        title = (title or "").strip()
        node = self.find(item_id)
        if node is not None and title:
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

    def list_wiki(self):
        return self.data["wiki"]

    def add_wikinode(self, parent_id=None, title=""):
        title = (title or "").strip()
        if not title:
            return None
        node = {"id": new_id(), "type": "wiki", "title": title, "content": "", "children": []}
        if parent_id is None:
            self.data["wiki"].append(node)
        else:
            parent = self.get_wikinode(parent_id)
            if parent is not None:
                parent["children"].append(node)
        self.save()
        return node

    def get_wikinode(self, wid, nodes=None):
        if nodes is None:
            nodes = self.data["wiki"]
        for node in nodes:
            if node["id"] == wid:
                return node
            found = self.get_wikinode(wid, node.get("children", []))
            if found is not None:
                return found
        return None

    def rename_wikinode(self, wid, title):
        title = (title or "").strip()
        node = self.get_wikinode(wid)
        if node is not None and title:
            node["title"] = title
            self.save()

    def set_wikinode_content(self, wid, content):
        node = self.get_wikinode(wid)
        if node is not None:
            node["content"] = content
            self.save()

    def move_wikinode_to_trash(self, wid):
        node = self._pop(wid, self.data["wiki"])
        if node is not None:
            self.data.setdefault("wiki_trash", []).append(node)
            self.save()
            return node
        return None

    def empty_wiki_trash(self):
        self.data["wiki_trash"] = []
        self.save()
