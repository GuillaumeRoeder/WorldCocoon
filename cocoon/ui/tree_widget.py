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
    pass


class WikiTree(BaseTree):
    def node_from_item(self, item):
        node = super().node_from_item(item)
        node["content"] = item.data(0, ROLE_CONTENT) or ""
        node.pop("sticker", None)
        return node
