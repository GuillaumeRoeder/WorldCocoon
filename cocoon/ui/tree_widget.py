"""Arbres concrets : ProjectTree (nodes du manuscrit, avec stickers) et WikiTree (wikinodes, avec contenu)."""

from .base_tree import (
    ROLE_CONTENT,
    ROLE_ID,
    ROLE_PARENT,
    ROLE_STICKER,
    ROLE_TYPE,
    TRASH_ID,
    BaseTree,
    color_icon,
)

__all__ = [
    "ROLE_CONTENT",
    "ROLE_ID",
    "ROLE_PARENT",
    "ROLE_STICKER",
    "ROLE_TYPE",
    "TRASH_ID",
    "BaseTree",
    "ProjectTree",
    "WikiTree",
    "color_icon",
]


class ProjectTree(BaseTree):
    """Arborescence des nodes du manuscrit (sticker pris en charge par BaseTree)."""


class WikiTree(BaseTree):
    """Arborescence des wikinodes : le contenu (rich text HTML) est porté par ROLE_CONTENT, jamais de sticker."""

    def node_from_item(self, item) -> dict:
        """Convertit un item wikinode en dict, avec son contenu et sans sticker."""
        node = super().node_from_item(item)
        node["content"] = item.data(0, ROLE_CONTENT) or ""
        node.pop("sticker", None)
        return node

    def sync_contents(self, nodes: list) -> None:
        """Recopie le contenu du modèle (project.data) vers les items de l'arbre avant une collecte (drag&drop)."""
        for node in nodes:
            item = self.find_item(node["id"])
            if item is not None:
                item.setData(0, ROLE_CONTENT, node.get("content", ""))
            self.sync_contents(node.get("children", []))
