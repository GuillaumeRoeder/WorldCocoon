"""Modèle d'un projet Cocoon : arborescence de nodes, corbeilles, notes, wiki, stickers, modes de sauvegarde.

Aucune widget Qt ici : ce module est testable hors interface.
"""

import uuid
from pathlib import Path

from . import board, fonts, spell, stats, storage

DEFAULT_TAB_STOP_CM = 1.25

WARMTH_COLORS = ["orange", "green"]
"""Couleurs de chauffe de page disponibles (menu déroulant à côté du slider)."""

EDITOR_WARMTH_MAX = 40
"""Plafond du slider de chaleur (0–40, soit un ratio max de 0,4) : au-delà, la page est trop teintée pour rester lisible."""

WARMTH_TARGETS = {"orange": (255, 214, 150), "green": (170, 225, 170)}
"""Couleur cible (R,G,B) atteinte à 100 % de chaleur, par couleur choisie."""


def root_title(language: str = "fr") -> str:
    """Titre du node racine du manuscrit selon la langue du projet (« Livre » en FR, « Book » sinon)."""
    return {"fr": "Livre"}.get(language, "Book")


def vrac_root_title(language: str = "fr") -> str:
    """Titre du node racine du vrac (« Vrac »)."""
    return "Vrac"


def character_display_name(firstname: str, lastname: str) -> str:
    """Nom affiché d'un personnage dans la liste : « Prénom Nom » (un seul des deux si l'autre est vide)."""
    return " ".join(part for part in (firstname.strip(), lastname.strip()) if part)


def new_id() -> str:
    """Génère un identifiant court (12 caractères hexadécimaux) pour un node."""
    return uuid.uuid4().hex[:12]


CHARACTER_FIELD_SIZES = ("small", "large")  # tailles d'un champ libre de fiche personnage : petit = ligne (QLineEdit), grand = grande zone (QPlainTextEdit)

COMMENT_COLORS = {  # couleurs prédéfinies des commentaires éditeur (ordre d'affichage dans la popup)
    "yellow": "#ffeb3b",
    "blue": "#90caf9",
    "green": "#a5d6a7",
    "red": "#ef9a9a",
    "magenta": "#ea80fc",
    "pink": "#f48fb1",
}


def shift_comment_offsets(comments: list, pos: int, removed: int, added: int) -> list:
    """Décale les offsets (start/end en caractères du texte brut) des commentaires après une édition du document
    à la position pos (charsRemoved supprimés, charsAdded ajoutés) ; retourne la nouvelle liste (commentaires vidés retirés)."""
    delta = added - removed
    shifted = []
    for c in comments or []:
        start = int(c.get("start") or 0)
        end = int(c.get("end") or 0)
        if pos < start:
            start += delta
            end += delta
        elif pos < end:
            end += delta
        start = max(0, start)
        end = max(start, end)
        if end > start:
            shifted.append({**c, "start": start, "end": end})
    return shifted


def _normalize(data: dict) -> dict:
    """Normalise le dict du projet à l'ouverture : corbeilles par défaut, migration de l'ancien wiki
    catégories/notes en wikinodes, et migration des anciennes fiches personnages (champ « name » seul)
    en « firstname » + « lastname » (1er mot = prénom, le reste = nom)."""
    data.setdefault("trash", [])
    data.setdefault("wiki_trash", [])
    data.setdefault("characters", [])
    for character in data["characters"]:
        if "firstname" not in character:
            parts = str(character.get("name") or "").strip().split(None, 1)
            character["firstname"] = parts[0] if parts else ""
            character["lastname"] = parts[1] if len(parts) > 1 else ""
    vrac = []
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
            vrac.append({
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
            vrac.append(entry)
    data["wiki"] = vrac
    # migration : les anciennes onglets de notes globaux (note_tabs) deviennent les notes du node racine « Livre »
    old_tabs = data.pop("note_tabs", None)
    if old_tabs:
        for node in data.get("tree", []):
            if node.get("root"):
                node.setdefault("notes", []).extend(old_tabs)
                break
    return data


class Project:
    """Un cocon ouvert : racine disque + données en mémoire (`data`), avec autosave optionnel."""

    def __init__(self, root: str | Path, data: dict):
        """Construit le projet depuis un dossier racine et son dict (déjà normalisé)."""
        self.root = root
        self.data = _normalize(data)
        self.ensure_root()
        self.ensure_vrac_root()
        self.autosave = True
        self.view_dir = None

    @classmethod
    def open(cls, root: str | Path) -> "Project | None":
        """Ouvre un cocon existant ; retourne None si le dossier ne contient pas de project.json."""
        data = storage.load_project(root)
        if data is None:
            return None
        return cls(root, data)

    @classmethod
    def create(cls, root: str | Path, name: str, language: str) -> "Project":
        """Crée un nouveau cocon sur le disque et le retourne ouvert."""
        data = storage.create_project(root, name, language)
        return cls(root, data)

    def save(self) -> None:
        """Écrit project.json sur le disque si l'autosave est active."""
        if self.autosave:
            storage.save_project(self.root, self.data)

    def force_save(self) -> None:
        """Écrit project.json sur le disque même si l'autosave est désactivée."""
        storage.save_project(self.root, self.data)

    def rename_project(self, name: str) -> str | None:
        """Renomme le projet (champ `name`) ; retourne le nouveau nom ou None si le nom est vide."""
        name = (name or "").strip()
        if name:
            self.data["name"] = name
            self.save()
            return name
        return None

    def get_editor_warmth(self) -> int:
        """Retourne la chaleur de page persistée (bornée à 0–EDITOR_WARMTH_MAX = 0–40), 0 par défaut."""
        try:
            return max(0, min(EDITOR_WARMTH_MAX, int(self.data.get("editor_warmth", 0))))
        except (TypeError, ValueError):
            return 0

    def set_editor_warmth(self, value: int) -> None:
        """Persiste la chaleur de page (bornée à 0–EDITOR_WARMTH_MAX) dans le projet."""
        try:
            value = max(0, min(EDITOR_WARMTH_MAX, int(value)))
        except (TypeError, ValueError):
            return
        self.data["editor_warmth"] = value
        self.save()

    def get_editor_warmth_color(self) -> str:
        """Retourne la couleur de chauffe de page persistée (« orange » par défaut, « green » sinon) — voir WARMTH_COLORS."""
        color = self.data.get("editor_warmth_color", "orange")
        return color if color in WARMTH_COLORS else "orange"

    def set_editor_warmth_color(self, color: str) -> None:
        """Persiste la couleur de chauffe de page (« orange » ou « green ») dans le projet."""
        if color in WARMTH_COLORS:
            self.data["editor_warmth_color"] = color
            self.save()

    def get_auto_backup_every(self) -> int:
        """Retourne l'intervalle de sauvegarde déclenchant un backup auto (0 = désactivé, défaut 0)."""
        try:
            return max(0, min(1000, int(self.data.get("auto_backup_every", 0))))
        except (TypeError, ValueError):
            return 0

    def set_auto_backup_every(self, every: int) -> None:
        """Persiste l'intervalle de backup auto (nombre de sauvegardes, 0 = désactivé, borné 0–1000)."""
        try:
            every = max(0, min(1000, int(every)))
        except (TypeError, ValueError):
            return
        self.data["auto_backup_every"] = every
        self.save()

    def get_auto_backup_max(self) -> int:
        """Retourne le nombre max de backups auto conservés (rotation), 5 par défaut."""
        try:
            return max(1, min(100, int(self.data.get("auto_backup_max", 5))))
        except (TypeError, ValueError):
            return 5

    def set_auto_backup_max(self, max_auto: int) -> None:
        """Persiste le nombre max de backups auto (borné 1–100) ; la rotation s'applique au prochain backup auto."""
        try:
            max_auto = max(1, min(100, int(max_auto)))
        except (TypeError, ValueError):
            return
        self.data["auto_backup_max"] = max_auto
        self.save()

    def next_save_count(self) -> int:
        """Incrémente et retourne le compteur de sauvegardes du projet (utilisé pour déclencher les backups auto)."""
        try:
            count = int(self.data.get("save_count", 0)) + 1
        except (TypeError, ValueError):
            count = 1
        self.data["save_count"] = count
        self.save()
        return count

    def get_tab_stop_cm(self) -> float:
        """Retourne la tabulation par défaut du projet en cm (retrait de première ligne façon manuscrit : 1,25 cm par défaut)."""
        try:
            return max(0.0, min(10.0, float(self.data.get("tab_stop_cm", DEFAULT_TAB_STOP_CM))))
        except (TypeError, ValueError):
            return DEFAULT_TAB_STOP_CM

    def set_tab_stop_cm(self, cm: float) -> None:
        """Persiste la tabulation par défaut (cm, bornée 0–10) dans le projet."""
        try:
            cm = max(0.0, min(10.0, float(cm)))
        except (TypeError, ValueError):
            return
        self.data["tab_stop_cm"] = round(cm, 2)
        self.save()

    def _glossary_entries_raw(self) -> list:
        """Entrées brutes du glossaire normalisées en {'term', 'description'} : migre à la volée l'ancien
        format (liste de chaînes) sans réécrire le disque — la forme normalisée est persistée à la
        prochaine modification du glossaire."""
        entries = []
        for item in self.data.get("glossary", []):
            if isinstance(item, dict):
                term = str(item.get("term") or "").strip()
                description = str(item.get("description") or "")
            else:
                term, description = str(item or "").strip(), ""
            if term:
                entries.append({"term": term, "description": description})
        return entries

    def get_glossary_entries(self) -> list:
        """Entrées du glossaire triées (insensible à la casse, doublons supprimés) : liste de
        {'term': str, 'description': str}. Le terme peut être une expression de plusieurs mots ;
        la description est optionnelle (vide par défaut)."""
        seen = set()
        unique = []
        for entry in self._glossary_entries_raw():
            key = entry["term"].lower()
            if key not in seen:
                seen.add(key)
                unique.append(entry)
        return sorted(unique, key=lambda e: e["term"].lower())

    def get_glossary(self) -> list:
        """Termes du glossaire « Mots » du projet (liste triée de chaînes uniques, insensible à la casse) :
        source de l'autocomplétion et du correcteur."""
        return [entry["term"] for entry in self.get_glossary_entries()]

    def character_names(self) -> list:
        """Noms des personnages du projet (fond) : prénom ET nom sont deux entités séparées du glossaire
        fonctionnel (autocomplétion + correcteur + surlignage), chacun trouvé seul ; le nom complet
        « Prénom Nom » l'est aussi. Retirés à la suppression."""
        names = set()
        for c in self.list_characters():
            for key in ("firstname", "lastname", "name"):
                value = str(c.get(key) or "").strip()
                if value:
                    names.add(value)
        return sorted(names, key=str.lower)

    def add_glossary_word(self, word: str, description: str = "") -> bool:
        """Ajoute un terme au glossaire (persisté dans project.json) ; retourne False si vide ou déjà présent.
        Le terme peut être une expression de plusieurs mots ; la description est optionnelle."""
        word = (word or "").strip()
        if not word:
            return False
        entries = self.get_glossary_entries()
        if word.lower() in {e["term"].lower() for e in entries}:
            return False
        entries.append({"term": word, "description": (description or "").strip()})
        entries.sort(key=lambda e: e["term"].lower())
        self.data["glossary"] = entries
        self.save()
        return True

    def set_glossary_description(self, term: str, description: str) -> bool:
        """Persiste la description d'un terme du glossaire ; retourne False si le terme est absent."""
        entries = self.get_glossary_entries()
        for entry in entries:
            if entry["term"].lower() == (term or "").lower():
                entry["description"] = (description or "").strip()
                self.data["glossary"] = entries
                self.save()
                return True
        return False

    def remove_glossary_word(self, word: str) -> None:
        """Retire un terme du glossaire (persisté)."""
        entries = [e for e in self.get_glossary_entries() if e["term"].lower() != (word or "").lower()]
        self.data["glossary"] = entries
        self.save()

    def list_node_notes(self, doc_id: str) -> list:
        """Notes (onglets) du node : liste de {id, name, content} stockée DANS le node (persistée avec l'arbre)."""
        node = self.find(doc_id)
        if node is None:
            return []
        return node.setdefault("notes", [])

    def add_node_note(self, doc_id: str, name: str) -> dict | None:
        """Crée une note nommée sur le node (persistée) et la retourne ; None si le node est absent."""
        node = self.find(doc_id)
        if node is None:
            return None
        entry = {"id": new_id(), "name": (name or "").strip(), "content": ""}
        node.setdefault("notes", []).append(entry)
        self.save()
        return entry

    def rename_node_note(self, doc_id: str, note_id: str, name: str) -> bool:
        """Renomme une note du node (persistée) ; retourne True si trouvée."""
        name = (name or "").strip()
        if not name:
            return False
        for note in self.list_node_notes(doc_id):
            if note["id"] == note_id:
                note["name"] = name
                self.save()
                return True
        return False

    def remove_node_note(self, doc_id: str, note_id: str) -> bool:
        """Supprime une note du node (persistée) ; retourne True si elle existait."""
        notes = self.list_node_notes(doc_id)
        remaining = [n for n in notes if n["id"] != note_id]
        if len(remaining) == len(notes):
            return False
        node = self.find(doc_id)
        if node is not None:
            node["notes"] = remaining
            self.save()
            return True
        return False

    def set_node_note_content(self, doc_id: str, note_id: str, content: str) -> bool:
        """Persiste le contenu (rich text) d'une note du node ; retourne True si trouvée."""
        for note in self.list_node_notes(doc_id):
            if note["id"] == note_id:
                note["content"] = content or ""
                self.save()
                return True
        return False

    def get_spell_lang(self) -> str:
        """Retourne la langue du correcteur du projet (« fr » par défaut, « en » si disponible)."""
        lang = self.data.get("spell_lang", "fr")
        return lang if lang in spell.LANG_DICTS else "fr"

    def set_spell_lang(self, lang: str) -> None:
        """Persiste la langue du correcteur dans project.json."""
        if lang in spell.LANG_DICTS:
            self.data["spell_lang"] = lang
            self.save()

    def effective_root(self) -> Path:
        """Racine effective de lecture : le dossier du backup si un backup est ouvert en mémoire (view_dir), sinon la racine du cocon."""
        if self.view_dir is not None:
            return Path(self.view_dir)
        return Path(self.root)

    def user_dic_path(self) -> Path:
        """Chemin du dictionnaire perso (`user.dic`) — lu dans le backup si un backup est ouvert en mémoire."""
        return self.effective_root() / "user.dic"

    def load_user_words(self) -> list:
        """Charge les mots perso du projet (user.dic, un mot par ligne)."""
        path = self.user_dic_path()
        if not path.exists():
            return []
        return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

    def add_user_word(self, word: str) -> None:
        """Ajoute un mot au dictionnaire perso du projet (user.dic), sans doublon."""
        word = (word or "").strip()
        if not word:
            return
        words = self.load_user_words()
        if word.lower() not in {w.lower() for w in words}:
            words.append(word)
            words.sort(key=str.lower)
            if self.view_dir is None:  # un backup gelé n'est jamais modifié
                self.user_dic_path().write_text("\n".join(words) + "\n", encoding="utf-8")

    def get_default_font(self) -> str:
        """Retourne la police par défaut du projet (preset manuscrit/roman ; Times New Roman par défaut)."""
        return fonts.normalize_font(str(self.data.get("default_font", "")))

    def set_default_font(self, name: str) -> None:
        """Persiste la police par défaut du projet dans project.json."""
        self.data["default_font"] = fonts.normalize_font(name)
        self.save()

    def get_enter_indent(self) -> bool:
        """True si chaque Entrée doit démarrer le nouveau paragraphe par une tabulation (retrait manuscrit) — True par défaut."""
        return bool(self.data.get("enter_indent", True))

    def set_enter_indent(self, enabled: bool) -> None:
        """Persiste l'option « Entrée = nouveau paragraphe avec tabulation »."""
        self.data["enter_indent"] = bool(enabled)
        self.save()

    def total_stats(self, overrides: dict | None = None) -> dict:
        """Retourne les statistiques de complexité agrégeées sur tout le manuscrit (voir core/stats.py)."""
        return stats.project_stats(self, overrides)

    def get_save_mode(self) -> str:
        """Retourne le mode de sauvegarde du projet (« auto » ou « manual »)."""
        return self.data.get("save_mode", "auto")

    def set_save_mode(self, mode: str) -> None:
        """Persiste le mode de sauvegarde dans project.json (écrit même en autosave off)."""
        self.data["save_mode"] = mode
        storage.save_project(self.root, self.data)

    def new_root_node(self) -> dict:
        """Crée le dict du node racine « Livre » (marqué root=True), sans l'insérer dans l'arbre."""
        return {
            "id": new_id(),
            "type": "node",
            "title": root_title(self.data.get("language", "fr")),
            "sticker": None,
            "root": True,
            "children": [],
        }

    def ensure_root(self) -> dict:
        """Garantit l'existence du node racine « Livre » (root=True), toujours parent de tous les autres : s'il manque, les nodes existants passent dessous. Retourne la racine."""
        tree = self.data.setdefault("tree", [])
        root = self.root_node()
        if root is not None:
            return root
        root = self.new_root_node()
        root["children"] = list(tree)
        tree[:] = [root]
        return root

    def root_node(self) -> dict | None:
        """Retourne le node racine du manuscrit (root=True, en haut de l'arbre), ou None."""
        for node in self.data.get("tree", []):
            if node.get("root"):
                return node
        return None

    def is_root(self, item_id: str) -> bool:
        """True si l'id donné est celui du node racine « Livre » (non supprimable, non stickerable, toujours parent)."""
        root = self.root_node()
        return root is not None and root.get("id") == item_id

    def sanitize_tree(self, tree: list) -> tuple:
        """Normalise un arbre collecté après glisser-déposer : un seul node racine (root=True) en haut, tous les autres nodes en dessous (même ceux lâchés à la racine), la corbeille (type « trash ») remontée à part. Retourne (tree, trash_extra)."""
        trash_extra: list = []
        found_root: list = []

        def _extract(nodes: list) -> list:
            kept = []
            for node in nodes:
                if node.get("type") == "trash":
                    trash_extra.extend(node.get("children", []))
                    continue
                if node.get("root") and not found_root:
                    found_root.append(node)
                    node["children"] = _extract(node.get("children", []))
                    continue
                node.pop("root", None)
                node["children"] = _extract(node.get("children", []))
                kept.append(node)
            return kept

        others = _extract(list(tree))
        root = found_root[0] if found_root else self.new_root_node()
        root["children"] = root.get("children", []) + others
        return [root], trash_extra

    def add_node(self, parent_id: str | None = None, title: str = "", before_id: str | None = None, after_id: str | None = None) -> dict | None:
        """Ajoute un node (fichier HTML vide créé) sous le parent donné (racine « Livre » si None), éventuellement
        avant before_id / après after_id parmi les enfants du parent ; retourne le node ou None si le titre est vide."""
        title = (title or "").strip()
        if not title:
            return None
        node = {"id": new_id(), "type": "node", "title": title, "sticker": None, "children": []}
        storage.write_document(self.root, node["id"], "")
        self._insert(parent_id or self.ensure_root()["id"], node, before_id=before_id, after_id=after_id)
        self.save()
        return node

    def _insert(self, parent_id: str | None, node: dict, before_id: str | None = None, after_id: str | None = None) -> None:
        """Insère un node à la racine ou sous le parent donné ; before_id/after_id = position exacte parmi les enfants."""
        if parent_id is None:
            self.data["tree"].append(node)
            return
        parent = self.find(parent_id)
        if parent is None:
            return
        children = parent["children"]
        if before_id:
            index = next((i for i, c in enumerate(children) if c["id"] == before_id), None)
            if index is not None:
                children.insert(index, node)
                return
        if after_id:
            index = next((i for i, c in enumerate(children) if c["id"] == after_id), None)
            if index is not None:
                children.insert(index + 1, node)
                return
        children.append(node)

    def wrap_in_parent(self, node_ids: list, title: str = "") -> dict | None:
        """Regroupe les nodes donnés sous un nouveau node parent placé sous la racine « Livre » ; refuse si la racine elle-même est dans la sélection. Retourne le parent ou None."""
        title = (title or "").strip()
        if not node_ids or not title:
            return None
        if any(self.is_root(nid) for nid in node_ids):
            return None
        parent_node = {"id": new_id(), "type": "node", "title": title, "sticker": None, "children": []}
        storage.write_document(self.root, parent_node["id"], "")
        if not self._wrap_into(self.ensure_root()["children"], set(node_ids), parent_node):
            return None
        self.save()
        return parent_node

    def _wrap_into(self, nodes: list, node_ids: set, parent_node: dict) -> bool:
        """Recursion interne de wrap_in_parent : déplace les nodes ciblés sous parent_node, in situ."""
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

    def find(self, item_id: str, nodes: list | None = None) -> dict | None:
        """Recherche un node par id dans l'arborescence (récursif) ; None si absent."""
        if nodes is None:
            nodes = self.data["tree"]
        for node in nodes:
            if node["id"] == item_id:
                return node
            found = self.find(item_id, node.get("children", []))
            if found is not None:
                return found
        return None

    def node_path(self, item_id: str, nodes: list | None = None, trail: list | None = None) -> list:
        """Retourne le fil d'Ariane des titres depuis la racine jusqu'au node (ex. ["Chapitre 1", "Scène 1.1"]) ; liste vide si le node est introuvable."""
        if nodes is None:
            nodes = self.data["tree"]
        if trail is None:
            trail = []
        for node in nodes:
            path = trail + [node.get("title", "")]
            if node.get("id") == item_id:
                return path
            found = self.node_path(item_id, node.get("children", []), path)
            if found:
                return found
        return []

    def _pop(self, item_id: str, nodes: list) -> dict | None:
        """Retire et retourne le node d'id donné dans la liste (récursif)."""
        for index, node in enumerate(nodes):
            if node["id"] == item_id:
                return nodes.pop(index)
            popped = self._pop(item_id, node.get("children", []))
            if popped is not None:
                return popped
        return None

    def move_to_trash(self, item_id: str) -> dict | None:
        """Envoie un node (et ses enfants) dans la corbeille ; refuse la racine « Livre » (non supprimable). Retourne le node déplacé ou None."""
        if self.is_root(item_id):
            return None
        node = self._pop(item_id, self.data["tree"])
        if node is not None:
            self.data.setdefault("trash", []).append(node)
            self.save()
            return node
        return None

    def empty_trash(self) -> None:
        """Vide la corbeille des nodes."""
        self.data["trash"] = []
        self.save()

    def rename(self, item_id: str, title: str) -> None:
        """Renomme un node (titre vide ignoré)."""
        title = (title or "").strip()
        node = self.find(item_id)
        if node is not None and title:
            node["title"] = title
            self.save()

    def list_stickers(self) -> list:
        """Retourne la liste des stickers (couleurs nommées) du projet."""
        return self.data.setdefault("stickers", [])

    def add_sticker(self, color: str, label: str = "") -> dict:
        """Ajoute un sticker (couleur hex + label) et le retourne."""
        sticker = {"id": new_id(), "color": color, "label": label}
        self.data.setdefault("stickers", []).append(sticker)
        self.save()
        return sticker

    def update_sticker(self, sticker_id: str, color: str, label: str = "") -> None:
        """Modifie un sticker existant (couleur + label) en conservant son id : les nodes assignés suivent automatiquement, puisqu'ils ne stockent que l'id."""
        for sticker in self.list_stickers():
            if sticker["id"] == sticker_id:
                sticker["color"] = color
                sticker["label"] = label
                self.save()
                return

    def remove_sticker(self, sticker_id: str) -> None:
        """Supprime un sticker et le retire de tous les nodes qui l'avaient."""
        self.data["stickers"] = [s for s in self.data.get("stickers", []) if s["id"] != sticker_id]

        def _clear(nodes: list) -> None:
            for node in nodes:
                if node.get("sticker") == sticker_id:
                    node["sticker"] = None
                _clear(node.get("children", []))

        _clear(self.data["tree"])
        self.save()

    def set_node_sticker(self, node_id: str, sticker_id: str | None) -> None:
        """Pose (ou retire, sticker_id=None) un sticker sur un node ; refusé sur la racine « Livre »."""
        if self.is_root(node_id):
            return
        node = self.find(node_id)
        if node is not None:
            node["sticker"] = sticker_id
            self.save()

    def load_document(self, doc_id: str) -> str:
        """Lit le HTML d'un document ; si un backup est chargé en mémoire (view_dir), lit d'abord dans le backup."""
        if self.view_dir is not None:
            overlay = Path(self.view_dir) / "documents" / f"{doc_id}.html"
            if overlay.exists():
                return overlay.read_text(encoding="utf-8")
        return storage.read_document(self.root, doc_id)

    def save_document(self, doc_id: str, html: str) -> None:
        """Écrit le HTML d'un document dans le projet (jamais dans le backup)."""
        storage.write_document(self.root, doc_id, html)

    def set_notes(self, doc_id: str, html: str) -> None:
        """Enregistre la note (HTML) d'un node."""
        self.data["notes"][doc_id] = html
        self.save()

    def new_vrac_root(self) -> dict:
        """Crée le dict du wikinode racine « Wiki » (marqué root=True), sans l'insérer."""
        return {
            "id": new_id(),
            "type": "wiki",
            "title": vrac_root_title(self.data.get("language", "fr")),
            "content": "",
            "root": True,
            "children": [],
        }

    def ensure_vrac_root(self) -> dict:
        """Garantit l'existence du wikinode racine « Wiki » (root=True), toujours parent des autres wikinodes : s'il manque, les wikinodes existants passent dessous. Retourne la racine."""
        vrac = self.data.setdefault("wiki", [])
        root = self.vrac_root_node()
        if root is not None:
            return root
        root = self.new_vrac_root()
        root["children"] = list(vrac)
        vrac[:] = [root]
        return root

    def vrac_root_node(self) -> dict | None:
        """Retourne le wikinode racine (root=True), ou None."""
        for node in self.data.get("wiki", []):
            if node.get("root"):
                return node
        return None

    def is_vrac_root(self, wid: str) -> bool:
        """True si l'id donné est celui du wikinode racine « Wiki » (non supprimable, toujours parent)."""
        root = self.vrac_root_node()
        return root is not None and root.get("id") == wid

    def add_vracnode(self, parent_id: str | None = None, title: str = "") -> dict | None:
        """Ajoute un wikinode sous le parent donné, ou sous la racine « Wiki » si parent_id=None ; retourne le node ou None si le titre est vide."""
        title = (title or "").strip()
        if not title:
            return None
        node = {"id": new_id(), "type": "wiki", "title": title, "content": "", "children": []}
        if parent_id is None:
            self.ensure_vrac_root()["children"].append(node)
        else:
            parent = self.get_vracnode(parent_id)
            if parent is not None:
                parent["children"].append(node)
        self.save()
        return node

    def get_vracnode(self, wid: str, nodes: list | None = None) -> dict | None:
        """Recherche un wikinode par id (récursif) ; None si absent."""
        if nodes is None:
            nodes = self.data["wiki"]
        for node in nodes:
            if node["id"] == wid:
                return node
            found = self.get_vracnode(wid, node.get("children", []))
            if found is not None:
                return found
        return None

    def rename_vracnode(self, wid: str, title: str) -> None:
        """Renomme un wikinode (titre vide ignoré)."""
        title = (title or "").strip()
        node = self.get_vracnode(wid)
        if node is not None and title:
            node["title"] = title
            self.save()

    def set_vracnode_content(self, wid: str, content: str) -> None:
        """Enregistre le contenu (rich text HTML) d'un wikinode."""
        node = self.get_vracnode(wid)
        if node is not None:
            node["content"] = content
            self.save()

    def move_vracnode_to_trash(self, wid: str) -> dict | None:
        """Envoie un wikinode (et ses enfants) dans la corbeille wiki ; refuse la racine « Wiki » (non supprimable). Retourne le node déplacé ou None."""
        if self.is_vrac_root(wid):
            return None
        node = self._pop(wid, self.data["wiki"])
        if node is not None:
            self.data.setdefault("wiki_trash", []).append(node)
            self.save()
            return node
        return None

    def empty_vrac_trash(self) -> None:
        """Vide la corbeille wiki."""
        self.data["wiki_trash"] = []
        self.save()

    def list_characters(self) -> list:
        """Retourne la liste des fiches personnages (dicts id/name/age/description)."""
        return self.data.setdefault("characters", [])

    def add_character(self, firstname: str = "", lastname: str = "", age: str = "", description: str = "", sticker: str | None = None) -> dict:
        """Ajoute une fiche personnage (prénom/nom/âge/description/sticker, éditables ensuite) et la retourne.
        `name` reste rempli avec « Prénom Nom » pour l'affichage dans la liste."""
        character = {
            "id": new_id(),
            "firstname": firstname,
            "lastname": lastname,
            "name": character_display_name(firstname, lastname),
            "age": age,
            "description": description,
            "sticker": sticker,
        }
        self.list_characters().append(character)
        self.save()
        return character

    def get_character(self, cid: str) -> dict | None:
        """Recherche une fiche personnage par id ; None si absente."""
        for character in self.list_characters():
            if character["id"] == cid:
                return character
        return None

    def update_character(self, cid: str, firstname: str, lastname: str, age: str, description: str, sticker: str | None = None) -> bool:
        """Met à jour les champs (prénom/nom/âge/description/sticker) d'une fiche personnage ; retourne True si trouvée."""
        character = self.get_character(cid)
        if character is None:
            return False
        character["firstname"] = firstname
        character["lastname"] = lastname
        character["name"] = character_display_name(firstname, lastname)
        character["age"] = age
        character["description"] = description
        character["sticker"] = sticker
        self.save()
        return True

    def list_character_fields(self, cid: str) -> list:
        """Retourne les champs libres d'une fiche personnage (liste de {id, title, size, text}, vide si aucune)."""
        character = self.get_character(cid)
        if character is None:
            return []
        return [dict(f) for f in character.get("fields", [])]

    def add_character_field(self, cid: str, title: str = "", size: str = "small", text: str = "") -> dict | None:
        """Ajoute un champ libre à une fiche personnage (persisté) et le retourne ; None si fiche absente."""
        character = self.get_character(cid)
        if character is None:
            return None
        field = {
            "id": new_id(),
            "title": (title or "").strip(),
            "size": size if size in CHARACTER_FIELD_SIZES else "small",
            "text": text or "",
        }
        character.setdefault("fields", []).append(field)
        self.save()
        return field

    def set_character_fields(self, cid: str, fields: list) -> bool:
        """Remplace tous les champs libres d'une fiche (liste de {id?, title, size, text}, normalisée et persistée) ; True si fiche trouvée."""
        character = self.get_character(cid)
        if character is None:
            return False
        normalized = []
        for f in fields or []:
            fid = str(f.get("id") or "").strip() or new_id()
            size = str(f.get("size") or "small")
            normalized.append({
                "id": fid,
                "title": str(f.get("title") or "").strip(),
                "size": size if size in CHARACTER_FIELD_SIZES else "small",
                "text": str(f.get("text") or ""),
            })
        character["fields"] = normalized
        self.save()
        return True

    def remove_character_field(self, cid: str, fid: str) -> bool:
        """Supprime un champ libre d'une fiche personnage ; retourne True si le champ existait."""
        character = self.get_character(cid)
        if character is None:
            return False
        fields = character.get("fields", [])
        remaining = [f for f in fields if f.get("id") != fid]
        if len(remaining) == len(fields):
            return False
        character["fields"] = remaining
        self.save()
        return True

    def set_character_sticker(self, cid: str, sticker_id: str | None) -> bool:
        """Affecte (ou retire, avec None) un sticker à une fiche personnage ; retourne True si trouvée."""
        character = self.get_character(cid)
        if character is None:
            return False
        character["sticker"] = sticker_id
        self.save()
        return True

    def reorder_characters(self, ids: list) -> None:
        """Réordonne les personnages selon la liste d'ids donnée (persisté) ; ids inconnus ignorés, manquants ajoutés à la fin."""
        chars = self.list_characters()
        by_id = {c["id"]: c for c in chars}
        seen = set()
        ordered = []
        for i in ids:
            if i in by_id and i not in seen:
                ordered.append(by_id[i])
                seen.add(i)
        ordered += [c for c in chars if c["id"] not in seen]
        self.data["characters"] = ordered
        self.save()

    def remove_character(self, cid: str) -> bool:
        """Supprime une fiche personnage ; retourne True si elle existait."""
        characters = self.list_characters()
        remaining = [c for c in characters if c["id"] != cid]
        if len(remaining) == len(characters):
            return False
        self.data["characters"] = remaining
        self.save()
        return True

    def list_comments(self, doc_id: str) -> list:
        """Retourne les commentaires du node (liste de {id, start, end, text, color}, offsets en caractères du texte brut)."""
        return [dict(c) for c in self.data.setdefault("comments", {}).get(doc_id, [])]

    def set_comments(self, doc_id: str, comments: list, persist: bool = True) -> None:
        """Remplace tous les commentaires d'un node ; persisté dans `comments` de project.json sauf si persist=False
        (persistance différée par l'UI pour éviter une écriture disque à chaque frappe)."""
        self.data.setdefault("comments", {})[doc_id] = [dict(c) for c in comments or []]
        if persist:
            self.save()

    def add_comment(self, doc_id: str, start: int, end: int, text: str, color: str = "yellow") -> dict:
        """Ajoute un commentaire sur une plage [start, end[ du node (persisté) et le retourne."""
        comment = {
            "id": new_id(),
            "start": max(0, int(start)),
            "end": max(int(start), int(end)),
            "text": text or "",
            "color": color if color in COMMENT_COLORS else "yellow",
        }
        self.data.setdefault("comments", {}).setdefault(doc_id, []).append(comment)
        self.save()
        return comment

    def remove_comment(self, doc_id: str, comment_id: str) -> bool:
        """Supprime un commentaire d'un node ; retourne True s'il existait."""
        comments = self.data.setdefault("comments", {}).get(doc_id, [])
        remaining = [c for c in comments if c.get("id") != comment_id]
        if len(remaining) == len(comments):
            return False
        self.data["comments"][doc_id] = remaining
        self.save()
        return True

    def list_board_images(self) -> list:
        """Retourne les entrées du board visuel (`board` dans project.json : {id, file, x, y, scale})."""
        return board.list_images(self.data)

    def add_board_image(self, src: str | Path) -> dict:
        """Copie une image dans `board/` du cocon, l'ajoute au board et sauvegarde ; retourne l'entrée créée."""
        entry = board.add_image(self.root, self.data, src)
        self.save()
        return entry

    def remove_board_image(self, image_id: str) -> bool:
        """Retire une image du board (entrée + fichier copié) et sauvegarde ; retourne True si elle existait."""
        ok = board.remove_image(self.root, self.data, image_id)
        if ok:
            self.save()
        return ok

    def set_board_image_geom(self, image_id: str, x: float | None = None, y: float | None = None, scale: float | None = None, z: int | None = None) -> bool:
        """Met à jour position/échelle/ordre z d'une image du board et sauvegarde ; retourne True si trouvée."""
        ok = board.set_image_geom(self.data, image_id, x=x, y=y, scale=scale, z=z)
        if ok:
            self.save()
        return ok

    def list_board_frames(self) -> list:
        """Retourne les encadrements du board (`board_frames` : {id, title, color, dashed, x, y, w, h})."""
        return board.list_frames(self.data)

    def add_board_frame(self, title: str = "", color: str = board.DEFAULT_FRAME_COLOR, dashed: bool = False, x: float = 0.0, y: float = 0.0, w: float = 320.0, h: float = 200.0, image_ids: list | None = None, title_size: int = board.DEFAULT_FRAME_TITLE_SIZE) -> dict:
        """Ajoute un encadrement au board (avec les images groupées éventuelles) et sauvegarde ; retourne l'entrée créée."""
        entry = board.add_frame(self.data, title=title, color=color, dashed=dashed, x=x, y=y, w=w, h=h, image_ids=image_ids, title_size=title_size)
        self.save()
        return entry

    def set_board_frame_images(self, frame_id: str, image_ids: list) -> bool:
        """Définit les images groupées dans un encadrement et sauvegarde ; retourne True si trouvé."""
        ok = board.set_frame_images(self.data, frame_id, image_ids)
        if ok:
            self.save()
        return ok

    def remove_board_frame(self, frame_id: str) -> bool:
        """Supprime un encadrement du board et sauvegarde ; retourne True s'il existait."""
        ok = board.remove_frame(self.data, frame_id)
        if ok:
            self.save()
        return ok

    def set_board_frame_geom(self, frame_id: str, x: float | None = None, y: float | None = None, w: float | None = None, h: float | None = None) -> bool:
        """Met à jour la géométrie d'un encadrement et sauvegarde ; retourne True si trouvé."""
        ok = board.set_frame_geom(self.data, frame_id, x=x, y=y, w=w, h=h)
        if ok:
            self.save()
        return ok

    def set_board_frame_style(self, frame_id: str, title: str | None = None, color: str | None = None, dashed: bool | None = None, title_size: int | None = None) -> bool:
        """Met à jour le titre/la couleur/le pointillé/la taille du titre d'un encadrement et sauvegarde ; retourne True si trouvé."""
        ok = board.set_frame_style(self.data, frame_id, title=title, color=color, dashed=dashed, title_size=title_size)
        if ok:
            self.save()
        return ok

    def list_board_texts(self) -> list:
        """Retourne les blocs de texte du board (`board_texts` : {id, text, x, y, color, size})."""
        return board.list_texts(self.data)

    def add_board_text(self, text: str = "", x: float = 0.0, y: float = 0.0) -> dict:
        """Ajoute un bloc de texte au board et sauvegarde ; retourne l'entrée créée."""
        entry = board.add_text(self.data, text=text, x=x, y=y)
        self.save()
        return entry

    def remove_board_text(self, text_id: str) -> bool:
        """Supprime un bloc de texte du board et sauvegarde ; retourne True s'il existait."""
        ok = board.remove_text(self.data, text_id)
        if ok:
            self.save()
        return ok

    def set_board_text_geom(self, text_id: str, x: float | None = None, y: float | None = None) -> bool:
        """Met à jour la position d'un bloc de texte et sauvegarde ; retourne True si trouvé."""
        ok = board.set_text_geom(self.data, text_id, x=x, y=y)
        if ok:
            self.save()
        return ok

    def set_board_text_content(self, text_id: str, text: str | None = None, color: str | None = None, size: int | None = None) -> bool:
        """Met à jour le contenu d'un bloc de texte et sauvegarde ; retourne True si trouvé."""
        ok = board.set_text_content(self.data, text_id, text=text, color=color, size=size)
        if ok:
            self.save()
        return ok
